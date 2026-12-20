"""Capture real Qt renderers with a reproducible demo session."""

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageQt
from PySide6.QtCore import QDateTime, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

GALLERY = {
    "IdleBig": "clock", "MediaBig": "media", "Menu": "menu", "StudyHub": "study",
    "Clipboard": "clipboard", "TimerSet": "timer-setup", "Quick": "quick-controls",
    "Weather": "weather", "Resources": "system-monitor", "Qr": "screen-qr",
    "AiSearch": "ai-assistant", "Look": "appearance", "Headset": "bluetooth-connected",
    "Disconnected": "bluetooth-disconnected", "Toast": "now-playing", "Charge": "charging",
    "Volume": "volume", "Brightness": "brightness", "Finished": "timer-finished",
    "Network": "network-connected", "Settings": "settings", "Media": "compact",
}


def sample_session(window):
    from island.core.models import SystemStats
    from island.core.study import TodoItem
    from island.services.ai_search import AssistantMessage

    window.autostart_active = False
    window.study.todos = [TodoItem("1", "Review lecture notes"), TodoItem("2", "Finish practice quiz", True)]
    window.history.ingest("Reading list")
    window.history.ingest("Meet at the library at 4")
    window.coordinator.system_stats = SystemStats(
        24, 48, 7.7, 16, 8, (22, 27, 21, 40, 55, 28, 24), (45, 46, 48, 48, 47, 48, 48)
    )
    window.ai_messages = [
        AssistantMessage("1", "user", "How can I review a chapter in 25 minutes?", 1),
        AssistantMessage("2", "assistant", "Spend 5 minutes skimming the headings, 15 recalling the key ideas from memory, and 5 checking what you missed.", 2),
    ]


def capture(u, ratio):
    image = QImage(
        round(u.width() * ratio),
        round(u.height() * ratio),
        QImage.Format.Format_ARGB32_Premultiplied,
    )
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.GlobalColor.transparent)
    u.render(image)
    return ImageQt.fromqimage(image).convert("RGBA")


def render(src, out):
    sys.path.insert(0, str(src.resolve()))
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["QT_QPA_FONTDIR"] = r"C:\Windows\Fonts"
    import main

    if os.environ.get("ISLAND_COMPARE_VERSION"):
        import island.ui.screens.settings

        island.ui.screens.settings.__version__ = os.environ["ISLAND_COMPARE_VERSION"]

    app = QApplication([])
    with (
        tempfile.TemporaryDirectory() as tmp,
        patch("island.ui.screens.clock.QDateTime") as clock,
    ):
        clock.currentDateTime.return_value = QDateTime(2026, 12, 12, 18, 32, 0)
        u = main.IslandWindow(Path(tmp), False)
        u.frame.stop()
        u.motion = False
        sample_session(u)
        for name in main.SIZES:
            with (
                patch("time.monotonic", return_value=100.0),
                patch("time.time", return_value=123456.0),
            ):
                main.preview(u, name, 84, "Earbuds")
                if name == "Charge":
                    u.coordinator.system = main.SystemStatus(charge=(True, 64))
                notices = {"Charge": ("Charging", "64%"), "Network": ("Wi-Fi", "Campus"),
                           "Toast": ("Night Drive", "Demo session")}
                if name in notices:
                    u.coordinator.notice = main.ToastNotice(name, *notices[name], 100, 200)
                u.changed = 0
                u.adjust()
                for r in (1, 1.25, 1.5, 2):
                    dest = out / str(round(r * 100))
                    dest.mkdir(parents=True, exist_ok=True)
                    image = capture(u, r)
                    image.save(dest / (name + ".png"))
                    if r == 2 and name in GALLERY:
                        gallery = out / "gallery"
                        gallery.mkdir(exist_ok=True)
                        image.save(gallery / f"preview-{GALLERY[name]}.png")
                    w, h = u.target()
                    for hit in u.hits:
                        b = hit.rect
                        assert (
                            0 <= b.left() <= b.right() <= w
                            and 0 <= b.top() <= b.bottom() <= h
                        ), (name, hit.key)
        print(len(main.SIZES), "views x 4 scales")
        u.shutdown()
    if "--animations" in sys.argv:
        for scene in ("earbuds", "timer", "shelf", "music"):
            with tempfile.TemporaryDirectory() as tmp:
                u = main.IslandWindow(Path(tmp), False)
                u.frame.stop()
                u.motion = True
                frames = []
                for i in range(120):
                    with (
                        patch("time.monotonic", return_value=100 + i * 0.04),
                        patch("time.time", return_value=1000 + i * 0.04),
                    ):
                        if i == 10:
                            if scene == "earbuds":
                                u.coordinator.output = main.AudioState(device="Earbuds", level=46)
                                u.coordinator.apply_headset("Earbuds", ("Earbuds", 84))
                            elif scene == "timer":
                                u.start_timer(9)
                            elif scene == "shelf":
                                u.open_page("Shelf")
                            else:
                                main.preview(u, "Media", 84, "Earbuds")
                                u.coordinator.notice = None
                                u.demo = ""
                        if scene == "shelf" and i == 34:
                            u.shelf.ingest((out / "150/Weather.png").resolve())
                        if scene == "music" and i == 38:
                            u.open_page("MediaBig")
                        if scene == "timer" and i == 43:
                            u.open_page("TimerBig")
                        if i == 96:
                            u.close_page()
                        u.tick()
                        im = capture(u, 1.25)
                        canvas = Image.new(
                            "RGB",
                            (544, 368) if scene in ("music", "shelf") else (460, 150),
                            "#242428",
                        )
                        canvas.paste(
                            im,
                            (
                                (canvas.width - im.width) // 2,
                                (canvas.height - im.height) // 2,
                            ),
                            im.getchannel("A"),
                        )
                        frames.append(canvas)
                frames[0].save(
                    out / (scene + ".gif"),
                    save_all=True,
                    append_images=frames[1:],
                    duration=40,
                    loop=0,
                )
                u.shutdown()
    app.quit()


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
