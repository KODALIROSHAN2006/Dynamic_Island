"""Measure one offscreen app process. Do not log media, clipboard or user data."""

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path
from statistics import median

import psutil
from PySide6.QtCore import QEventLoop, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--seconds", type=int, default=30)
    options = parser.parse_args()
    sys.path.insert(0, str(options.source.resolve()))
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["QT_QPA_FONTDIR"] = r"C:\Windows\Fonts"
    import main

    app = QApplication([])

    class Window(getattr(main, "Island", None) or main.IslandWindow):
        paints = 0

        def paintEvent(self, event):
            self.paints += 1
            super().paintEvent(event)

    def wait(ms):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    with tempfile.TemporaryDirectory() as tmp:
        w = Window(Path(tmp), options.live)
        w.motion = True
        try:
            wait(5000 if options.live else 1100)
            p = psutil.Process()
            p.cpu_percent()
            w.paints = 0
            before = p.memory_info().rss
            views = set()
            for _ in range(options.seconds):
                wait(1000)
                views.add(w.view)
            print(
                dict(
                    cpu=p.cpu_percent() / psutil.cpu_count(),
                    paints=w.paints,
                    rss0=before,
                    rss1=p.memory_info().rss,
                    views=list(views),
                    cores=psutil.cpu_count(),
                ),
                flush=True,
            )
            if not options.live:
                samples = []
                for _ in range(15):
                    start = time.perf_counter()
                    QTest.mouseClick(w, Qt.MouseButton.RightButton)
                    app.processEvents()
                    samples.append(1000 * (time.perf_counter() - start))
                    QTest.keyClick(w, Qt.Key.Key_Escape)
                    app.processEvents()
                print("Median menu dispatch ms", median(samples))
                w.start_timer(20)
                wait(500)
                w.paints = 0
                start = time.perf_counter()
                wait(5000)
                print("Timer paints/s", w.paints / (time.perf_counter() - start))
        finally:
            w.shutdown()
            app.quit()


if __name__ == "__main__":
    run()
