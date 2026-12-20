"""Compatibility imports for the legacy Qt screens and notification engine."""

from .core.earbud_notice import NOTICE_SECONDS as STAY
from .core.earbud_notice import charge_progress, matches
from .ui.earbuds import draw_device

__all__ = ["STAY", "charge_progress", "draw_device", "matches"]
