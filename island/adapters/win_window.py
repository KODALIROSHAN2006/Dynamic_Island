"""Win32 window styling, DPI animation queries, and source application focusing."""

from __future__ import annotations

import ctypes as ct
import subprocess
from ctypes import wintypes as wt
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

import psutil

if TYPE_CHECKING:
    import psutil


def animations_enabled() -> bool:
    if not hasattr(ct, "windll"):
        return True
    value = ct.c_int(1)
    ct.windll.user32.SystemParametersInfoW(0x1042, 0, ct.byref(value), 0)
    return bool(value.value)


def system_uses_dark_theme() -> bool:
    """Read Windows Personalize AppsUseLightTheme registry key (True = Dark, False = Light)."""
    if not hasattr(ct, "windll"):
        return True
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return not bool(val)
    except OSError:
        return True


def disable_frame(hwnd: int) -> None:
    if not hasattr(ct, "windll"):
        return
    dwm = ct.windll.dwmapi.DwmSetWindowAttribute
    for attribute, value in ((2, 1), (34, 0xFFFFFFFE)):
        setting = wt.DWORD(value)
        dwm(wt.HWND(hwnd), attribute, ct.byref(setting), ct.sizeof(setting))


@lru_cache(maxsize=32)
def source_target(source: str) -> str:
    from comtypes.client import CreateObject

    try:
        apps = CreateObject("Shell.Application", dynamic=True).NameSpace(
            "shell:AppsFolder"
        )
        entry = apps.ParseName(source)
        return str(entry.ExtendedProperty("System.Link.TargetParsingPath") or "")
    except (OSError, AttributeError):
        return ""


def source_owns_process(source: str, proc: psutil.Process | None) -> bool:
    if not source or proc is None:
        return False
    import psutil

    try:
        executable = proc.exe().casefold()
        folded_source = source.casefold()
        if Path(executable).name == folded_source or executable == folded_source:
            return True
        target = source_target(source)
        if target and target.casefold() == executable:
            return True

        kernel = ct.windll.kernel32
        kernel.OpenProcess.restype = wt.HANDLE
        handle = kernel.OpenProcess(0x1000, False, proc.pid)
        if handle:
            try:
                app_id = ct.create_unicode_buffer(1024)
                size = wt.UINT(len(app_id))
                status = kernel.GetApplicationUserModelId(
                    wt.HANDLE(handle), ct.byref(size), app_id
                )
                return status == 0 and app_id.value.casefold() == folded_source
            finally:
                kernel.CloseHandle(wt.HANDLE(handle))
    except (psutil.Error, OSError):
        pass
    return False


def open_source_app(source: str, title: str = "") -> None:
    """Bring the source media app window to foreground or launch via AppsFolder."""
    if not source or not hasattr(ct, "windll"):
        return
    import psutil

    user = ct.windll.user32
    found: wt.HWND | None = None

    def visit(hwnd: Any, _: Any) -> bool:
        nonlocal found
        handle = wt.HWND(hwnd)
        if (
            user.IsWindowVisible(handle)
            and not user.GetWindow(handle, 4)
            and not (user.GetWindowLongW(handle, -20) & 0x80)
            and user.GetWindowTextLengthW(handle)
        ):
            pid = wt.DWORD()
            user.GetWindowThreadProcessId(handle, ct.byref(pid))
            try:
                matches = source_owns_process(source, psutil.Process(pid.value))
            except psutil.Error:
                matches = False
            if matches:
                caption = ct.create_unicode_buffer(user.GetWindowTextLengthW(handle) + 1)
                user.GetWindowTextW(handle, caption, len(caption))
                if title and title.casefold() in caption.value.casefold():
                    found = handle
                    return False
                if found is None:
                    found = handle
        return True

    user.EnumWindows(ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)(visit), 0)
    if found is None:
        subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{source}"])
    else:
        if user.IsIconic(found):
            user.ShowWindow(found, 9)
        user.SetForegroundWindow(found)


_STARTUP_LINK_NAME = "Dynamic Island for Windows.lnk"
_STARTUP_DESCRIPTION = "Dynamic Island for Windows - launch at startup"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _startup_launch() -> tuple[Path, list[str], Path]:
    # WScript normalizes ".." when it writes a shortcut. Keep the venv path
    # (resolving symlinks here can select the base interpreter instead).
    import os
    import sys

    executable = Path(os.path.abspath(sys.executable))
    if getattr(sys, "frozen", False):
        return executable, [], executable.parent
    if executable.name.lower() == "python.exe":
        windowed = executable.with_name("pythonw.exe")
        if windowed.exists():
            executable = windowed
    script = Path(__file__).resolve().parents[2] / "main.py"
    return executable, ["-B", str(script)], script.parent


def _autostart_command() -> str:
    target, args, _ = _startup_launch()
    return subprocess.list2cmdline([str(target), *args])


def _startup_link_path() -> Path:
    # CSIDL_STARTUP: the current user's Windows Startup folder.
    folder = ct.create_unicode_buffer(260)
    resolve = ct.windll.shell32.SHGetFolderPathW
    resolve.argtypes = (wt.HWND, ct.c_int, wt.HANDLE, wt.DWORD, wt.LPWSTR)
    resolve.restype = wt.LONG
    if resolve(None, 7, None, 0, folder) != 0 or not folder.value:
        raise OSError("The Windows Startup folder is unavailable.")
    return Path(folder.value) / _STARTUP_LINK_NAME


def _open_shortcut(path: Path) -> Any:
    from comtypes.client import CreateObject

    return CreateObject("WScript.Shell", dynamic=True).CreateShortcut(str(path))


def _shortcut_matches(path: Path) -> bool:
    if not path.is_file():
        return False
    target, args, _ = _startup_launch()
    shortcut = _open_shortcut(path)
    return (
        Path(str(shortcut.TargetPath)) == target
        and str(shortcut.Arguments).strip() == subprocess.list2cmdline(args)
    )


def _registry_autostart() -> bool:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
            val, _ = winreg.QueryValueEx(key, "DynamicIsland")
            return isinstance(val, str) and val.strip().casefold() == _autostart_command().casefold()
    except OSError:
        return False


def _startup_allowed(group: str, name: str) -> bool:
    """Respect a user-disabled Startup entry without overriding Task Manager."""
    import winreg

    path = rf"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\{group}"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            data, kind = winreg.QueryValueEx(key, name)
    except FileNotFoundError:
        return True  # New registrations do not need an approval record.
    except OSError:
        return False
    return kind == winreg.REG_BINARY and int.from_bytes(data[:4], "little") in (2, 6)


def autostart_enabled() -> bool:
    """Report the shortcut or a matching legacy registration."""
    if not hasattr(ct, "windll"):
        return False
    from _ctypes import COMError

    try:
        path = _startup_link_path()
        if _shortcut_matches(path) and _startup_allowed("StartupFolder", path.name):
            return True
    except (OSError, COMError):
        pass
    return _registry_autostart() and _startup_allowed("Run", "DynamicIsland")


def set_autostart(enabled: bool) -> bool:
    """Use the supported per-user Startup folder for new registrations."""
    if not hasattr(ct, "windll"):
        return False
    import winreg
    from _ctypes import COMError

    try:
        if enabled and not _startup_allowed("StartupFolder", _STARTUP_LINK_NAME):
            return autostart_enabled()
        old_registration = _registry_autostart()
        if enabled and old_registration:
            return autostart_enabled()  # Do not create a duplicate legacy launch.
        if not enabled and old_registration:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                _RUN_KEY,
                0,
                winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE,
            ) as key:
                val, _ = winreg.QueryValueEx(key, "DynamicIsland")
                if isinstance(val, str) and val.strip().casefold() == _autostart_command().casefold():
                    winreg.DeleteValue(key, "DynamicIsland")

        path = _startup_link_path()
        if enabled and not _shortcut_matches(path):
            target, args, working_dir = _startup_launch()
            link = _open_shortcut(path)
            if path.exists() and str(link.Description) != _STARTUP_DESCRIPTION:
                return autostart_enabled()  # Preserve an unrelated shortcut.
            link.TargetPath = str(target)
            link.Arguments = subprocess.list2cmdline(args)
            link.WorkingDirectory = str(working_dir)
            link.Description = _STARTUP_DESCRIPTION
            link.Save()
        elif not enabled and _shortcut_matches(path):
            path.unlink()
    except (OSError, COMError):
        pass
    return autostart_enabled()


def is_foreground_fullscreen(self_hwnd: int = 0) -> bool:
    """Check if the foreground window occupies the full monitor bounds."""
    if not hasattr(ct, "windll"):
        return False
    user = ct.windll.user32
    hwnd = user.GetForegroundWindow()
    if not hwnd or hwnd == self_hwnd or hwnd == user.GetShellWindow():
        return False
    rect = wt.RECT()
    if not user.GetWindowRect(hwnd, ct.byref(rect)):
        return False
    mon = user.MonitorFromWindow(hwnd, 2)
    if not mon:
        return False

    class _MONITORINFO(ct.Structure):
        _fields_ = [
            ("cbSize", wt.DWORD),
            ("rcMonitor", wt.RECT),
            ("rcWork", wt.RECT),
            ("dwFlags", wt.DWORD),
        ]

    info = _MONITORINFO(cbSize=ct.sizeof(_MONITORINFO))
    if not user.GetMonitorInfoW(mon, ct.byref(info)):
        return False
    m = info.rcMonitor
    return bool(
        rect.left <= m.left
        and rect.top <= m.top
        and rect.right >= m.right
        and rect.bottom >= m.bottom
    )




def _fullscreen_foreground(self_hwnd: int) -> int:
    if not is_foreground_fullscreen(self_hwnd):
        return 0
    user = ct.windll.user32
    user.GetForegroundWindow.restype = wt.HWND
    hwnd = user.GetForegroundWindow()
    if not hwnd:
        return 0
    # A maximized resizable desktop window can cover the monitor when its taskbar is hidden.
    if user.IsZoomed(wt.HWND(hwnd)) and user.GetWindowLongW(wt.HWND(hwnd), -16) & 0x40000:
        return 0
    user.MonitorFromWindow.restype = wt.HMONITOR
    if self_hwnd and user.MonitorFromWindow(wt.HWND(self_hwnd), 2) != user.MonitorFromWindow(wt.HWND(hwnd), 2):
        return 0
    return int(hwnd)


def _owner(hwnd: int) -> psutil.Process | None:
    pid = wt.DWORD()
    ct.windll.user32.GetWindowThreadProcessId(wt.HWND(hwnd), ct.byref(pid))
    try:
        return psutil.Process(pid.value) if pid.value else None
    except psutil.Error:
        return None


def fullscreen_video_candidate(self_hwnd: int) -> tuple[int, int] | None:
    """Get the fullscreen foreground HWND and its process ID, or no candidate."""
    hwnd = _fullscreen_foreground(self_hwnd)
    if not hwnd:
        return None
    owner = _owner(hwnd)
    return (hwnd, owner.pid) if owner is not None else None


def is_foreground_fullscreen_video(
    self_hwnd: int, *, playing: bool, source: str, video: bool
) -> bool:
    if not playing or not source or not video:
        return False
    hwnd = _fullscreen_foreground(self_hwnd)
    return bool(hwnd and source_owns_process(source, _owner(hwnd)))
