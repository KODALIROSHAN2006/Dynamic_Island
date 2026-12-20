"""Core Audio endpoint/app volume, WASAPI loopback spectrum FFT, and timer alarm playback."""

from __future__ import annotations

import ctypes as ct
import io
import os
import wave
from collections.abc import Callable
from threading import Event

try:
    from pycaw.pycaw import AudioUtilities
except ImportError:  # pragma: no cover - non-Windows environments
    AudioUtilities = None

from ..core.models import AudioState
from .win_window import source_owns_process

_FORM_FACTOR_KEY = "{1DA5D803-D492-4EDD-8C23-E0C0FFEE7F0E} 0"
_form_factor_cache: dict[str, int] = {}


def output_form_factor(device_id: str, device: object) -> int | None:
    """Read and cache the Windows endpoint category without re-enumerating on each tick."""
    if not device_id:
        return None
    if device_id not in _form_factor_cache:
        try:
            value = getattr(device, "properties", {}).get(_FORM_FACTOR_KEY)
            if not isinstance(value, int):
                return None
            if len(_form_factor_cache) >= 32:
                _form_factor_cache.clear()
            _form_factor_cache[device_id] = value
        except (AttributeError, OSError, TypeError, ValueError):
            return None
    return _form_factor_cache[device_id]


def adjust_volume(action: str = "", value: int = 0, source: str = "") -> AudioState:
    if AudioUtilities is None:
        raise RuntimeError("Core Audio unavailable")
    try:
        speaker = AudioUtilities.GetSpeakers()
    except Exception as exc:
        # Core Audio E_NOTFOUND when the last output disappears, for example
        # during Airplane mode. Other failures are not disconnect evidence.
        if not action and not source and getattr(exc, "hresult", 0) & 0xFFFFFFFF == 0x80070490:
            return AudioState()
        raise
    control = speaker.EndpointVolume
    if source:
        for session in AudioUtilities.GetAllSessions():
            if source_owns_process(source, session.Process):
                control = session.SimpleAudioVolume
                break
        else:
            raise LookupError(source)

    read = control.GetMasterVolume if source else control.GetMasterVolumeLevelScalar
    write = control.SetMasterVolume if source else control.SetMasterVolumeLevelScalar

    if action == "mute":
        control.SetMute(int(not control.GetMute()), None)
    elif action in ("step", "set"):
        base = round(read() * 100) if action == "step" else 0
        target = max(0, min(100, base + value))
        write(target / 100.0, None)
        if target:
            control.SetMute(0, None)

    return AudioState(
        device=speaker.FriendlyName,
        level=round(read() * 100),
        mute=bool(control.GetMute()),
        player=bool(source),
        form_factor=output_form_factor(speaker.id, speaker),
        endpoint_id=speaker.id,
    )


def capture_loopback_spectrum(
    stop: Event,
    emit: Callable[[list[float]], None],
) -> None:
    """Read default output WASAPI loopback stream into 5 FFT bands and discard audio."""
    import numpy as np
    import pyaudiowpatch as pa

    with pa.PyAudio() as audio:
        device = audio.get_default_wasapi_loopback()
        rate = int(device["defaultSampleRate"])
        channels = int(device["maxInputChannels"])
        with audio.open(
            format=pa.paInt16,
            channels=channels,
            rate=rate,
            input=True,
            input_device_index=device["index"],
            frames_per_buffer=2048,
        ) as stream:
            freqs = np.fft.rfftfreq(2048, 1.0 / rate)
            bands = [
                np.where((freqs >= lo) & (freqs < hi))[0]
                for lo, hi in zip(
                    (40, 180, 480, 1300, 4500),
                    (180, 480, 1300, 4500, 15000),
                )
            ]
            window = np.hanning(2048)
            while not stop.is_set():
                if stream.get_read_available() < 2048:
                    stop.wait(0.015)
                    continue
                block = np.frombuffer(
                    stream.read(2048, exception_on_overflow=False),
                    dtype=np.int16,
                )
                mono = block.reshape(-1, channels).mean(axis=1) / 32768.0
                bins = np.abs(np.fft.rfft(mono * window)) / 512.0
                emit([min(1.0, float(np.sqrt(bins[idx].max(initial=0)))) for idx in bands])


class AlarmPlayer:
    """Synthesizes a soft lead-in on Windows SystemExclamation WAV and loops asynchronously."""

    def __init__(self) -> None:
        self.buffer: ct.Array[ct.c_char] | None = None
        self.wave = b""
        self._load_system_chime()

    def _load_system_chime(self) -> None:
        try:
            import winreg

            import numpy as np

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"AppEvents\Schemes\Apps\.Default\SystemExclamation\.Current",
            ) as key:
                filename = os.path.expandvars(winreg.QueryValue(key, None))

            with wave.open(filename, "rb") as wav_in:
                rate = wav_in.getframerate()
                channels = wav_in.getnchannels()
                if wav_in.getsampwidth() != 2:
                    return
                pcm = np.frombuffer(
                    wav_in.readframes(wav_in.getnframes()), dtype="<i2"
                ).reshape(-1, channels)

            lead = pcm.copy()
            fade_samples = min(len(lead), round(rate * 0.3))
            if fade_samples > 0:
                ramp = np.linspace(0.0, 1.0, fade_samples)[:, None]
                lead[:fade_samples] = (lead[:fade_samples] * ramp).astype("<i2")

            out_buf = io.BytesIO()
            with wave.open(out_buf, "wb") as wav_out:
                wav_out.setparams((channels, 2, rate, 0, "NONE", ""))
                wav_out.writeframes(lead.tobytes() + pcm.tobytes() * 2)
            self.wave = out_buf.getvalue()
        except (OSError, wave.Error, EOFError, ImportError):
            self.wave = b""

    def play(self) -> bool:
        self.stop()
        if not hasattr(ct, "windll"):
            return False
        import winsound

        if self.wave:
            self.buffer = ct.create_string_buffer(self.wave)
            flags = winsound.SND_MEMORY | winsound.SND_LOOP | winsound.SND_ASYNC
            return bool(ct.windll.winmm.PlaySoundW(self.buffer, None, flags))
        try:
            winsound.PlaySound(
                "SystemExclamation",
                winsound.SND_ALIAS | winsound.SND_LOOP | winsound.SND_ASYNC,
            )
            return True
        except RuntimeError:
            return False

    def stop(self) -> None:
        if hasattr(ct, "windll"):
            ct.windll.winmm.PlaySoundW(None, None, 0)
        self.buffer = None
