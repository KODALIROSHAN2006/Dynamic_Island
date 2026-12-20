"""PySide6 UI presentation layer for Windows Dynamic Island."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .window import IslandWindow, SelectRegion

__all__ = ["IslandWindow", "SelectRegion"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from . import window

        return getattr(window, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
