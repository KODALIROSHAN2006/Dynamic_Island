"""Device classification and motion for the vector earbud notice."""

from __future__ import annotations

import re
from dataclasses import dataclass

NOTICE_SECONDS = 3.2
_EARBUD_TERMS = (
    "airpod", "bud", "in-ear", "in ear", "pods", "tws", "earphone", "wf-",
    "nothing ear", "freeclip", "airdopes", "ear (", "earfun",
)


@dataclass(frozen=True)
class BudPose:
    x: float
    y: float
    angle: float
    opacity: float
    width_scale: float = 1.0


def matches(name: str) -> bool:
    folded = name.casefold()
    return any(term in folded for term in _EARBUD_TERMS)



_WINDOWS_HANDS_FREE = re.compile(
    r"(?ix)(?:\s*[-\u2013\u2014]\s*)?"
    r"\b(?:hands[\s-]*free|headset\s+profile)(?:\s+AG\s+Audio)?\b"
)


def bluetooth_display_name(name: str) -> str:
    """Strip Windows' headset profile label from the popup, not the audio route."""
    if not _WINDOWS_HANDS_FREE.search(name):
        return name
    label = _WINDOWS_HANDS_FREE.sub("", name)
    label = re.sub(r"\s*\(\s*\)", "", label).strip(" \t-\u2013\u2014")
    wrapped = re.fullmatch(r"(?i)(?:headset|headphones|earbuds)\s*\((.+)\)", label)
    return (wrapped.group(1).strip() if wrapped else label) or "Bluetooth"


def bluetooth_device_icon(name: str, form_factor: int | None = None) -> str:
    """Prefer the device name for earbuds and the Windows endpoint type for speakers."""
    label = bluetooth_display_name(name)
    if matches(label):
        return "earbuds"
    # Windows EndpointFormFactor.Speakers is 1.
    if "speaker" in label.casefold() or form_factor == 1:
        return "speaker"
    return "headphones"


def _unit(value: float) -> float:
    return max(0.0, min(1.0, value))


def _ease(value: float) -> float:
    t = _unit(value)
    return t * t * (3.0 - 2.0 * t)


# These positions are independent keyframes for the vector artwork. The long,
# quiet middle phase keeps the notice legible rather than spinning the pair.
_HOVER = (
    (0.33, 0.0), (0.46, 1.8), (0.69, 0.0), (1.12, -0.35),
    (1.67, -1.65), (2.03, -1.1), (2.52, 0.25), (2.93, -1.1), (3.15, 0.0),
)


def _hover_y(age: float) -> float:
    for (start, y0), (end, y1) in zip(_HOVER, _HOVER[1:]):
        if age < end:
            return y0 + (y1 - y0) * _ease((age - start) / (end - start))
    return 0.0


def bud_pose(age: float | None, right: bool) -> BudPose:
    """Drop in, gently settle, then float without a full rotation or sprite."""
    side = 1 if right else -1
    if age is None or age >= NOTICE_SECONDS:
        return BudPose(side * 10, 0, 0, 1)
    t = max(0.0, age - (0.03 if right else 0.0))
    remaining = 1.0 - _ease((t - 0.06) / 0.36)
    hover = _hover_y(t)
    return BudPose(
        side * (10.0 + 0.9 * remaining),
        -26.0 * remaining + hover,
        side * (11.0 * remaining - 0.72 * hover),
        _ease((t - 0.085) / 0.136),
        1.0 - 0.10 * remaining,
    )


def charge_progress(age: float | None) -> float:
    """Begin the battery cue after the pair appears; skip it in reduced motion."""
    return 1.0 if age is None else _ease((age - 0.32) / 0.42)
