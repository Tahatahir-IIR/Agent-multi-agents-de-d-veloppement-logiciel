"""Sélection aléatoire (avec anti-répétition) et déterministe des designs UI."""
from __future__ import annotations

import json
import secrets
from pathlib import Path

from .registry import DESIGN_IDS, DesignTemplate, get_design

_LAST_SELECTED_ID: str | None = None


def _last_design_from_output(output_dir: Path | None) -> str | None:
    """Lit l'identifiant du design du projet généré le plus récemment dans output_dir."""
    if not output_dir or not output_dir.is_dir():
        return None
    latest_mtime = -1.0
    latest_design: str | None = None
    for child in output_dir.iterdir():
        mem_path = child / "memory.json"
        if not mem_path.is_file():
            continue
        try:
            mtime = mem_path.stat().st_mtime
            if mtime <= latest_mtime:
                continue
            data = json.loads(mem_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        site = ((data.get("artifacts") or {}).get("architecture") or {}).get("website") or {}
        design = site.get("design")
        design_id = design.get("id") if isinstance(design, dict) else None
        if design_id in DESIGN_IDS:
            latest_mtime = mtime
            latest_design = design_id
    return latest_design


def pick_design(
    design_id: str | None = None,
    *,
    exclude_id: str | None = None,
    output_dir: Path | None = None,
    chooser=None,
) -> DesignTemplate:
    """Sélectionne un design UI.

    - Si design_id est fourni (et différent de None / "" / "auto"), retourne ce design de manière déterministe.
    - Sinon, choisit aléatoirement parmi les 10 designs en évitant de répéter immédiatement
      exclude_id (ou le dernier design généré en mémoire / dans output_dir).
    """
    global _LAST_SELECTED_ID

    if design_id and design_id != "auto":
        chosen = get_design(design_id)
        _LAST_SELECTED_ID = chosen.id
        return chosen

    avoid = exclude_id or _last_design_from_output(output_dir) or _LAST_SELECTED_ID
    candidates = [did for did in DESIGN_IDS if did != avoid] or list(DESIGN_IDS)
    pick_fn = chooser or secrets.choice
    chosen = get_design(pick_fn(candidates))
    _LAST_SELECTED_ID = chosen.id
    return chosen


def reset_last_selected() -> None:
    """Réinitialise la mémoire interne d'anti-répétition (utile pour les tests)."""
    global _LAST_SELECTED_ID
    _LAST_SELECTED_ID = None
