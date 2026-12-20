"""Lightweight OBS Studio WebSocket v5 client built exclusively on Python stdlib."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import socket
import struct
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..core.models import ObsState


def prove_obs_auth(password: str, salt: str, challenge: str) -> str:
    """Compute the OBS WebSocket v5 SHA-256 authentication secret challenge response."""
    secret_raw = hashlib.sha256((password + salt).encode("utf-8")).digest()
    secret_b64 = base64.b64encode(secret_raw).decode("ascii")
    auth_raw = hashlib.sha256((secret_b64 + challenge).encode("utf-8")).digest()
    return base64.b64encode(auth_raw).decode("ascii")


def format_bytes(byte_count: int) -> str:
    gb = 1 << 30
    mb = 1 << 20
    if byte_count >= gb:
        return f"{byte_count / gb:.1f} GB"
    if byte_count > 0:
        return f"{max(1, round(byte_count / mb))} MB"
    return ""


def _build_ws_frame(payload: bytes, opcode: int = 0x1) -> bytes:
    """Encode a masked RFC-6455 client WebSocket frame."""
    header = bytearray([0x80 | (opcode & 0x0F)])
    length = len(payload)
    if length < 126:
        header.append(0x80 | length)
    elif length < 65536:
        header.append(0x80 | 126)
        header.extend(struct.pack("!H", length))
    else:
        header.append(0x80 | 127)
        header.extend(struct.pack("!Q", length))
    mask = os.urandom(4)
    header.extend(mask)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return bytes(header) + masked


def _recv_exact(sock: socket.socket, count: int) -> bytes:
    buf = bytearray()
    while len(buf) < count:
        chunk = sock.recv(count - len(buf))
        if not chunk:
            raise ConnectionError("WebSocket connection closed")
        buf.extend(chunk)
    return bytes(buf)


def _read_ws_frame(sock: socket.socket) -> tuple[int, bytes]:
    first, second = _recv_exact(sock, 2)
    opcode = first & 0x0F
    length = second & 0x7F
    if length == 126:
        (length,) = struct.unpack("!H", _recv_exact(sock, 2))
    elif length == 127:
        (length,) = struct.unpack("!Q", _recv_exact(sock, 8))
    if second & 0x80:
        mask = _recv_exact(sock, 4)
        raw = _recv_exact(sock, length)
        payload = bytes(b ^ mask[i % 4] for i, b in enumerate(raw))
    else:
        payload = _recv_exact(sock, length)
    return opcode, payload


class ObsClient:
    """Background OBS WebSocket v5 controller tracking recording status, scene, and file bytes."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 4455,
        password: str = "",
        on_change: Callable[[ObsState], None] | None = None,
        on_saved: Callable[[str, float], None] | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.password = password
        self._on_change = on_change
        self._on_saved = on_saved
        self._lock = threading.Lock()
        self._sock: socket.socket | None = None
        self._req_id = 0
        self._record_file: str | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.state = ObsState()
        self._status_duration = 0.0
        self._status_stamp = 0.0

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="obs-ws", daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        with self._lock:
            sock = self._sock
            self._sock = None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        if self._thread is not None:
            self._thread.join(timeout=1.5)

    def current_elapsed(self) -> float:
        if not self.state.recording:
            return 0.0
        if self.state.paused:
            return self._status_duration
        return max(0.0, self._status_duration + (time.monotonic() - self._status_stamp))

    def _emit(self, **updates: Any) -> None:
        data: dict[str, Any] = {
            "link": self.state.link,
            "recording": self.state.recording,
            "paused": self.state.paused,
            "busy": self.state.busy,
            "scene": self.state.scene,
            "elapsed": self.current_elapsed(),
            "byte_count": self.state.byte_count,
        }
        data.update(updates)
        self.state = ObsState(**data)
        if self._on_change is not None:
            self._on_change(self.state)

    def _send(self, op: int, payload: dict[str, Any]) -> None:
        wire = json.dumps({"op": op, "d": payload}).encode("utf-8")
        frame = _build_ws_frame(wire, 0x1)
        with self._lock:
            if self._sock is None:
                return
            self._sock.sendall(frame)

    def request(self, request_type: str) -> None:
        with self._lock:
            self._req_id += 1
            req_id = str(self._req_id)
        try:
            self._send(6, {"requestType": request_type, "requestId": req_id})
        except OSError:
            pass

    def start_record(self) -> None:
        if self.state.link == "Ready" and not self.state.recording and not self.state.busy:
            self._emit(busy=True)
            self.request("StartRecord")

    def stop_record(self) -> None:
        if self.state.link == "Ready" and self.state.recording and not self.state.busy:
            self._emit(busy=True)
            self.request("StopRecord")

    def toggle_pause(self) -> None:
        if self.state.link == "Ready" and self.state.recording and not self.state.busy:
            self.request("ToggleRecordPause")

    def _measure_output(self) -> int:
        if not self._record_file:
            return 0
        try:
            return Path(self._record_file).stat().st_size
        except OSError:
            return 0

    def _handle_message(self, payload: dict[str, Any]) -> None:
        op = payload.get("op")
        data = payload.get("d", {})
        if op == 0:  # Hello
            auth = data.get("authentication")
            proof = (
                prove_obs_auth(
                    self.password,
                    str(auth["salt"]),
                    str(auth["challenge"]),
                )
                if isinstance(auth, dict)
                else None
            )
            ident: dict[str, Any] = {
                "rpcVersion": 1,
                "eventSubscriptions": 1 | (1 << 2) | (1 << 6),
            }
            if proof is not None:
                ident["authentication"] = proof
            self._send(1, ident)
        elif op == 2:  # Identified
            self._emit(link="Ready")
            self.request("GetRecordStatus")
            self.request("GetCurrentProgramScene")
        elif op == 5:  # Event
            etype = data.get("eventType")
            ed = data.get("eventData") or {}
            if etype == "CurrentProgramSceneChanged":
                self._emit(scene=str(ed.get("sceneName") or ""))
            elif etype == "RecordFileChanged":
                self._record_file = ed.get("newOutputPath")
            elif etype == "RecordStateChanged":
                out_state = ed.get("outputState")
                out_path = ed.get("outputPath")
                if out_state in ("OBS_WEBSOCKET_OUTPUT_STARTING", "OBS_WEBSOCKET_OUTPUT_STOPPING"):
                    self._emit(busy=True)
                elif out_state == "OBS_WEBSOCKET_OUTPUT_STARTED":
                    self._record_file = out_path
                    self._status_duration = 0.0
                    self._status_stamp = time.monotonic()
                    self._emit(busy=False, paused=False, recording=True, byte_count=0)
                elif out_state == "OBS_WEBSOCKET_OUTPUT_PAUSED":
                    self._status_duration = self.current_elapsed()
                    self._status_stamp = time.monotonic()
                    self._emit(paused=True)
                elif out_state == "OBS_WEBSOCKET_OUTPUT_RESUMED":
                    self._status_stamp = time.monotonic()
                    self._emit(paused=False)
                elif out_state == "OBS_WEBSOCKET_OUTPUT_STOPPED":
                    length = self.current_elapsed()
                    self._record_file = None
                    self._status_duration = 0.0
                    self._emit(busy=False, recording=False, paused=False, elapsed=0.0, byte_count=0)
                    if out_path and self._on_saved is not None:
                        self._on_saved(str(out_path), length)
        elif op == 7:  # RequestResponse
            rdata = data.get("responseData") or {}
            rtype = data.get("requestType")
            if rtype == "GetRecordStatus":
                active = bool(rdata.get("outputActive"))
                paused = active and bool(rdata.get("outputPaused"))
                dur = float(rdata.get("outputDuration") or 0.0) / 1000.0 if active else 0.0
                self._status_duration = dur
                self._status_stamp = time.monotonic()
                self._emit(
                    recording=active,
                    paused=paused,
                    busy=False,
                    elapsed=dur,
                    byte_count=self._measure_output() if active else 0,
                )
            elif rtype == "GetCurrentProgramScene":
                scene = str(rdata.get("sceneName") or rdata.get("currentProgramSceneName") or "")
                self._emit(scene=scene)

    def _connect_once(self) -> None:
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        sock = socket.create_connection((self.host, self.port), timeout=3.0)
        sock.settimeout(None)
        req = (
            f"GET / HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")
        sock.sendall(req)
        raw_head = bytearray()
        while b"\r\n\r\n" not in raw_head:
            chunk = sock.recv(1024)
            if not chunk:
                raise ConnectionError("Handshake closed")
            raw_head.extend(chunk)
        with self._lock:
            self._sock = sock
        self._emit(link="Connecting")
        while not self._stop.is_set():
            opcode, payload = _read_ws_frame(sock)
            if opcode == 0x8:  # Close
                if len(payload) >= 2 and struct.unpack("!H", payload[:2])[0] == 4009:
                    self._emit(link="Refused", recording=False, paused=False, busy=False)
                break
            if opcode == 0x9:  # Ping
                with self._lock:
                    if self._sock is not None:
                        self._sock.sendall(_build_ws_frame(payload, 0xA))
                continue
            if opcode == 0x1:
                try:
                    self._handle_message(json.loads(payload.decode("utf-8")))
                except (ValueError, KeyError):
                    pass

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self._connect_once()
            except OSError:
                if self.state.link not in ("Refused", "Disabled"):
                    self._emit(link="Closed", recording=False, paused=False, busy=False)
            except Exception:
                self._emit(link="Closed", recording=False, paused=False, busy=False)
            finally:
                with self._lock:
                    if self._sock is not None:
                        try:
                            self._sock.close()
                        except OSError:
                            pass
                        self._sock = None
            if self.state.link == "Ready":
                self._emit(link="Closed", recording=False, paused=False, busy=False)
            self._stop.wait(4.0)
