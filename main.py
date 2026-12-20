"""Desktop entry point, CLI flags, preview fixtures, and single-instance lock."""

from __future__ import annotations

import argparse
import ctypes as ct
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from island.core import theme as t
from island.core.models import (
    AudioState,
    MediaSnapshot,
    Place,
    SystemStatus,
    ToastNotice,
)
from island.core.strings import LABELS as S
from island.ui import resources as res
from island.ui.screens import SIZES
from island.ui.window import IslandWindow


def preview(
    u: IslandWindow,
    name: str,
    level: int = 70,
    device: str = "Headphones",
) -> None:
    now = time.monotonic()
    coord = u.coordinator
    u.demo = name
    u.cfg.place = Place(S["Vijayawada"], S["India"], 16.50745, 80.6466, 1253184)
    coord.forecast = {
        "current": {
            "temperature_2m": 26,
            "apparent_temperature": 28,
            "is_day": 0,
            "weather_code": 0,
            "wind_speed_10m": 3,
        },
        "hourly": {
            "time": [f"2026-01-01T{h}:00" for h in range(18, 24)],
            "temperature_2m": [26, 26, 25, 25, 24, 24],
            "weather_code": [0, 0, 1, 2, 2, 0],
            "is_day": [0] * 6,
        },
    }
    coord.media = MediaSnapshot(
        title=S["NightDrive"],
        artist=S["Demosession"],
        source="Demo",
        length=213.0,
        playing=True,
    )
    coord.clock.report("Demo", now, 75.0, 1.0)
    coord.lines = [
        (65.0, S["Streetlightsalongtheriver"]),
        (73.0, S["Thecityrollsquietlyby"]),
        (82.0, S["Onemoremilebeforethebridge"]),
    ]
    coord.bands = [0.22, 0.54, 0.83, 0.61, 0.30]
    coord.headset = (device, level)
    coord.output = AudioState(device=device, level=46)
    coord.player_audio = AudioState(device=device, level=46, mute=False, player=True)

    u.cover = QPixmap(256, 256)
    u.cover.fill(QColor(t.DEEP))
    with QPainter(u.cover) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for i, color in enumerate((t.SKY, t.ICE, t.WHITE)):
            p.setBrush(QColor(color))
            p.drawEllipse(20 + 32 * i, 36 + 14 * i, 184 - 54 * i, 184 - 54 * i)
        for i in range(9):
            p.fillRect(0, 142 + 14 * i, 256, 4 + i, QColor(t.DEEP))

    coord.light = 64
    coord.system = SystemStatus(charge=(False, 64))
    coord.notice = ToastNotice(
        kind=name,
        title=S.get(name, device),
        detail=S["Connected"] if name == "Headset" else device,
        start=now,
        until=float("inf"),
    )
    if name in ("Timer", "TimerBig"):
        u.timer.start(90)
        u.started = now
    else:
        u.timer.stop()
    u.adjust()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timer", type=int, help=S["Startacountdowninseconds"])
    parser.add_argument("--view", choices=SIZES)
    parser.add_argument("--approved-visual", type=int, choices=range(1, 6), help="Show an exact original reference, without live data.")
    parser.add_argument("--headset", type=int)
    parser.add_argument("--local-connected-test", action="store_true", help="Play the locally approved animation once with demo battery data.")
    parser.add_argument(
        "--gadget",
        choices=["Earbuds", "Headphones", "Speaker"],
        default="Headphones",
    )
    parser.add_argument("--finish-update", help=argparse.SUPPRESS)
    parser.add_argument("--smoke-test", action="store_true")
    parser.add_argument("--export-notices", type=Path, help="Copy embedded notices to a new directory.")
    parser.add_argument("--gemini-setup", action="store_true", help="Open the Gemini key dialog.")
    dev = not getattr(sys, "frozen", False)
    if dev:
        parser.add_argument("--test-timer", type=int, choices=[15])
    args = parser.parse_args()

    if args.export_notices:
        try:
            shutil.copytree(res.resource_root() / "notices", args.export_notices)
        except OSError:
            return 1
        return 0

    if args.finish_update:
        from island.services.updater import finish_update

        return finish_update(args.finish_update)

    if hasattr(ct, "windll"):
        ct.windll.user32.SetProcessDpiAwarenessContext(ct.c_void_p(-4))

    if args.smoke_test:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        if sys.platform == "win32":
            os.environ["QT_QPA_FONTDIR"] = r"C:\Windows\Fonts"

    offline = bool(
        args.smoke_test
        or args.view
        or args.approved_visual
        or args.local_connected_test
        or args.headset is not None
        or getattr(args, "test_timer", None)
    )

    kernel = ct.windll.kernel32 if hasattr(ct, "windll") else None
    handle = None
    if not offline and kernel is not None:
        kernel.CloseHandle.argtypes = [ct.c_void_p]
        kernel.CreateMutexW.restype = ct.c_void_p
        handle = kernel.CreateMutexW(
            None, False, r"Local\DynamicIslandPython.SingleInstance"
        )
        if kernel.GetLastError() == 183:
            kernel.CloseHandle(handle)
            return 0
        if not handle:
            raise ct.WinError()

    app = QApplication([])
    # Qt.Tool does not count as a primary window once a modal dialog closes.
    app.setQuitOnLastWindowClosed(False)
    icon_path = res.resource_root() / "assets" / "island.ico"
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))
    with tempfile.TemporaryDirectory() as temp:
        base_appdata = Path(
            os.environ.get("LOCALAPPDATA") or (Path.home() / ".local" / "share")
        )
        root = (
            Path(temp)
            if offline
            else base_appdata / "DynamicIslandPython"
        )
        if args.local_connected_test:
            from island.ui.earbuds import local_connected_duration

            source = base_appdata / "DynamicIslandPython" / "desktop-v2"
            if local_connected_duration(source / "extended.json") is None:
                return 1
            local_test_assets = root / "desktop-v2"
            local_test_assets.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / "connected-approval.gif", local_test_assets / "connected-approval.gif")
        u: IslandWindow
        if args.approved_visual:
            from island.ui.approved_preview import ApprovedWindow

            u = ApprovedWindow(root, args.approved_visual - 1)
        else:
            u = IslandWindow(root, not offline)
        app.aboutToQuit.connect(u.shutdown)
        app.commitDataRequest.connect(lambda _: u.shelf.flush())
        try:
            if args.smoke_test:
                u.motion = False
                for name in SIZES:
                    preview(u, name, device="Earbuds" if name == "Headset" else "Headphones")
                    u.changed = 0.0
                    u.adjust()
                    if u.grab().isNull():
                        return 1
                return 0
            if args.local_connected_test:
                from PySide6.QtCore import QTimer

                u.motion = True
                preview(u, "Headset", 84, "Earbuds")
                QTimer.singleShot(5200, app.quit)
            elif args.view or args.headset is not None:
                preview(
                    u,
                    args.view or "Headset",
                    70 if args.headset is None else max(0, min(100, args.headset)),
                    args.gadget,
                )
            if args.timer and args.timer > 0:
                u.start_timer(args.timer)
            if dev:
                try:
                    from timer_dev import enable

                    enable(u, getattr(args, "test_timer", None))
                except ModuleNotFoundError:
                    pass
            if args.gemini_setup and not offline:
                from PySide6.QtCore import QTimer

                def open_gemini_setup() -> None:
                    u.open_page("AiSettings")
                    u.configure_gemini_key()

                QTimer.singleShot(350, open_gemini_setup)
            return app.exec()
        finally:
            u.shutdown()
            if handle and kernel is not None:
                kernel.CloseHandle(ct.c_void_p(handle))


if __name__ == "__main__":
    raise SystemExit(main())
