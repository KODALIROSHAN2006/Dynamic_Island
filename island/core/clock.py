"""Countdown timer and monotonic playback position drift-correction clock."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class CountdownTimer:
    """Countdown timer supporting start, pause/resume, and stop."""

    total: float = 0.0
    end: float | None = None
    held: float = 0.0
    now_fn: Callable[[], float] = time.time

    def start(self, seconds: float) -> None:
        self.held = self.total = max(0.0, float(seconds))
        self.end = self.now_fn() + self.total

    def left(self) -> float:
        if self.end is None:
            return self.held
        return max(0.0, self.end - self.now_fn())

    def toggle(self) -> None:
        if self.end is None:
            self.end = self.now_fn() + self.held
        else:
            self.held = self.left()
            self.end = None

    def stop(self) -> None:
        self.end = None
        self.held = 0.0
        self.total = 0.0


@dataclass
class PlaybackClock:
    """Monotonic playback clock interpolating smoothly between player reports."""

    anchor: float = 0.0
    stamp: float = 0.0
    rate: float = 0.0
    key: str = ""
    correction: float = 0.0

    def read(self, now: float) -> float:
        dt = max(0.0, now - self.stamp)
        ramp = min(1.0, dt / 0.4)
        return max(0.0, self.anchor + dt * self.rate + self.correction * ramp)

    def report(
        self,
        key: str,
        stamp: float,
        value: float,
        rate: float,
        force: bool = False,
    ) -> None:
        if stamp < self.stamp:
            return
        predicted = self.read(stamp)
        delta = value - predicted
        snap = (
            force
            or self.key != key
            or self.rate != rate
            or rate == 0.0
            or abs(delta) > 0.15
        )
        self.anchor = value if snap else predicted
        self.correction = 0.0 if snap else delta
        self.stamp = stamp
        self.rate = rate
        self.key = key
