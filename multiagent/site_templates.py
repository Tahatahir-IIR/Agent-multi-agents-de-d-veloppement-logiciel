"""Façade rétro-compatible vers le Design Engine (`multiagent.designs`)."""
from __future__ import annotations

from .designs import (
    ADMIN_CSS,
    ADMIN_HTML,
    ADMIN_JS,
    BASE_CSS,
    COMMON_JS as _COMMON_JS,
    DEFAULT_INDEX_HTML as SITE_INDEX,
    SITE_JS,
)

STYLE_CSS = BASE_CSS + "\n" + ADMIN_CSS

__all__ = ["ADMIN_HTML", "ADMIN_JS", "SITE_INDEX", "SITE_JS", "STYLE_CSS", "_COMMON_JS"]
