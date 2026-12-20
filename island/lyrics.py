"""Legacy desktop lyric interfaces, routed to the current documented provider."""

from .services.lyrics import (
    SOURCES,
    Lines,
)
from .services.lyrics import LyricsCatalog as Catalogues
from .services.lyrics import lookup_provider as lookup
from .services.lyrics import parse_lrc as parse

__all__ = ["SOURCES", "Catalogues", "Lines", "lookup", "parse"]
