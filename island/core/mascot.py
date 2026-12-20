"""Pure state machine for the Bass mascot companion (expressions, sleep, rhythm, pointer gaze)."""

from __future__ import annotations

import math
from dataclasses import dataclass

NAP_SECONDS = 25.0
YAWN_LEAD = 2.6
BLINK_SECONDS = 0.22
GREETING_SECONDS = 1.6
YAWN_SECONDS = 1.6
TWITCH_SECONDS = 0.42
LOOK_SECONDS = 1.8
ENJOY_SECONDS = 1.4
SHAKE_SECONDS = 0.65


@dataclass(frozen=True)
class MascotFrame:
    expression: str = "awake"  # "awake" | "blink" | "yawn" | "sleep" | "happy" | "enjoy" | "shake"
    gaze: float = 0.0  # -1.0 .. +1.0
    ear_flick: float = 0.0  # -1.0 .. +1.0
    head_bob: float = 0.0  # -1.0 .. +1.0
    sleep_amount: float = 0.0  # 0.0 .. 1.0
    smile_amount: float = 0.0  # 0.0 .. 1.0
    shake_x: float = 0.0  # -1.0 .. +1.0


class BassCompanionState:
    """Deterministic, UI-independent state tracker for the mascot companion."""

    def __init__(self) -> None:
        self.mode: str = "idle"  # "idle" | "playing" | "paused"
        self.active_since: float = 0.0
        self.last_interaction: float = 0.0
        self.last_track: str = ""
        self.shake_until: float = 0.0
        self.greet_until: float = 0.0
        self.blink_until: float = 0.0
        self.next_blink: float = 4.0
        self.pointer_x_norm: float = 0.0  # -1..1

    def notify_hover(self, now: float, pointer_x_norm: float = 0.0) -> None:
        self.greet_until = now + GREETING_SECONDS
        self.last_interaction = now
        self.pointer_x_norm = max(-1.0, min(1.0, pointer_x_norm))

    def sync_media(self, track_key: str, playing: bool, now: float, economy: bool = False) -> None:
        if track_key and track_key != self.last_track:
            self.last_track = track_key
            if not economy:
                self.shake_until = now + SHAKE_SECONDS
        next_mode = "playing" if playing else ("paused" if track_key else "idle")
        if next_mode != self.mode:
            self.mode = next_mode
            self.active_since = now

    def tick(
        self,
        now: float,
        bass_energy: float = 0.0,
        economy: bool = False,
        game_mode: bool = False,
    ) -> MascotFrame:
        if game_mode:
            return MascotFrame()

        idle_anchor = max(self.active_since, self.last_interaction)
        nap_at = (
            float("inf")
            if self.mode == "playing"
            else (
                self.active_since + (0.0 if economy else YAWN_LEAD)
                if self.mode == "paused"
                else idle_anchor + NAP_SECONDS
            )
        )

        asleep = now >= nap_at
        yawning = not asleep and now >= nap_at - YAWN_LEAD and not economy
        shaking = not economy and now < self.shake_until
        smiling = now < self.greet_until

        if not asleep and now >= self.next_blink:
            self.blink_until = now + BLINK_SECONDS
            self.next_blink = now + 4.5
        blinking = not asleep and now < self.blink_until

        if economy:
            bob = 0.0
            flick = 0.0
        else:
            bob = (
                math.sin(now * 9.0) * min(1.0, max(0.0, bass_energy))
                if self.mode == "playing" and bass_energy > 0.15
                else 0.0
            )
            flick = 0.8 if (int(now) % 9 == 0 and (now % 1.0) < TWITCH_SECONDS) else 0.0

        shake_x = (
            math.sin((self.shake_until - now) * 28.0) * ((self.shake_until - now) / SHAKE_SECONDS)
            if shaking
            else 0.0
        )

        if shaking:
            expression = "shake"
        elif smiling:
            expression = "happy"
        elif asleep:
            expression = "sleep"
        elif yawning:
            expression = "yawn"
        elif blinking:
            expression = "blink"
        elif self.mode == "playing" and bass_energy > 0.65 and not economy:
            expression = "enjoy"
        else:
            expression = "awake"

        return MascotFrame(
            expression=expression,
            gaze=0.0 if asleep else self.pointer_x_norm,
            ear_flick=flick,
            head_bob=bob,
            sleep_amount=1.0 if asleep else 0.0,
            smile_amount=1.0 if smiling else 0.0,
            shake_x=shake_x,
        )
