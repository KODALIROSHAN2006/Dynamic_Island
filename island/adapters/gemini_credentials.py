"""Store the user's Gemini key in the current Windows account's Credential Manager."""
from __future__ import annotations

import ctypes as ct
import sys
from ctypes import wintypes as wt

TARGET = "WindowsDynamicIsland/Gemini"
OPENROUTER_TARGET = "WindowsDynamicIsland/OpenRouter"
GENERIC = 1
LOCAL_MACHINE = 2  # Persistent on this device, isolated to the current Windows user.
NOT_FOUND = 1168


class _Credential(ct.Structure):
    _fields_ = [
        ("Flags", wt.DWORD), ("Type", wt.DWORD), ("TargetName", wt.LPWSTR),
        ("Comment", wt.LPWSTR), ("LastWritten", wt.FILETIME),
        ("CredentialBlobSize", wt.DWORD), ("CredentialBlob", ct.POINTER(ct.c_ubyte)),
        ("Persist", wt.DWORD), ("AttributeCount", wt.DWORD), ("Attributes", ct.c_void_p),
        ("TargetAlias", wt.LPWSTR), ("UserName", wt.LPWSTR),
    ]


def _api() -> ct.WinDLL:
    api = ct.WinDLL("advapi32", use_last_error=True)
    api.CredReadW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.POINTER(ct.POINTER(_Credential))]
    api.CredReadW.restype = wt.BOOL
    api.CredWriteW.argtypes = [ct.POINTER(_Credential), wt.DWORD]
    api.CredWriteW.restype = wt.BOOL
    api.CredDeleteW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD]
    api.CredDeleteW.restype = wt.BOOL
    api.CredFree.argtypes = [ct.c_void_p]
    api.CredFree.restype = None
    return api


def _read_key(target: str) -> str:
    if sys.platform != "win32":
        return ""
    api = _api()
    current = ct.POINTER(_Credential)()
    if not api.CredReadW(target, GENERIC, 0, ct.byref(current)):
        if ct.get_last_error() == NOT_FOUND:
            return ""
        raise ct.WinError(ct.get_last_error())
    try:
        value = current.contents
        return ct.string_at(value.CredentialBlob, value.CredentialBlobSize).decode("utf-8")
    finally:
        api.CredFree(current)


def _write_key(target: str, key: str) -> None:
    api = _api()
    if not key:
        if not api.CredDeleteW(target, GENERIC, 0):
            err = ct.get_last_error()
            if err != NOT_FOUND:
                raise ct.WinError(err)
        return
    raw = key.encode("utf-8")
    blob = (ct.c_ubyte * len(raw)).from_buffer_copy(raw)
    value = _Credential()
    value.Type = GENERIC
    value.TargetName = target
    value.CredentialBlobSize = len(blob)
    value.CredentialBlob = ct.cast(blob, ct.POINTER(ct.c_ubyte))
    value.Persist = LOCAL_MACHINE
    try:
        if not api.CredWriteW(ct.byref(value), 0):
            raise ct.WinError(ct.get_last_error())
    finally:
        ct.memset(ct.addressof(blob), 0, len(blob))


def read_gemini_key() -> str:
    return _read_key(TARGET)


def write_gemini_key(key: str) -> None:
    _write_key(TARGET, key)


def read_openrouter_key() -> str:
    return _read_key(OPENROUTER_TARGET)


def write_openrouter_key(key: str) -> None:
    _write_key(OPENROUTER_TARGET, key)
