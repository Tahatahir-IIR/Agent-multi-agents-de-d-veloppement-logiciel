"""Rendu des fichiers du site et persistance / changement de design sans perte de données."""
from __future__ import annotations

import html
import json
from pathlib import Path

from .admin_template import ADMIN_CSS, ADMIN_HTML
from .base_css import BASE_CSS, DEFAULT_INDEX_HTML
from .common_js import ADMIN_JS, SITE_JS
from .registry import DesignTemplate, get_design


def safe_json_for_script(data: object) -> str:
    """Sérialise un objet en JSON sûr pour <script type="application/json">.

    Échappe <, >, &, U+2028 et U+2029 afin qu'aucune séquence (ex. '</script>' ou '<!--')
    ne puisse fermer la balise script ou casser le parseur HTML/JS.
    """
    raw = json.dumps(data, ensure_ascii=False)
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _resolve_design(site_spec: dict) -> DesignTemplate:
    design = site_spec.get("design")
    design_id = design.get("id") if isinstance(design, dict) else (design if isinstance(design, str) else "swiss_minimal")
    return get_design(design_id)


def _fill_page(template: str, site_spec: dict, payload: dict, design: DesignTemplate) -> str:
    return (
        template
        .replace("__TITLE__", html.escape(site_spec["title"]))
        .replace("__TAGLINE__", html.escape(site_spec["tagline"]))
        .replace("__KIND__", html.escape(site_spec["kind"]))
        .replace("__RESOURCE__", html.escape(site_spec["resource"]))
        .replace("__DESIGN__", html.escape(design.id))
        .replace("__DESIGN_NAME__", html.escape(design.name))
        .replace("__SPEC__", safe_json_for_script(payload))
    )


def render_site_files(site_spec: dict) -> dict[str, str]:
    """Assemble les 5 fichiers statiques du site (index.html, admin.html, style.css, site.js, admin.js)."""
    design = _resolve_design(site_spec)
    admin_spec = {key: site_spec[key] for key in ("title", "resource", "price", "value_labels", "ml")}
    admin_spec.update(fields=site_spec["form"], orders=site_spec["features"]["cart"])
    index_tpl = design.html_template or DEFAULT_INDEX_HTML
    css_parts = [BASE_CSS, ADMIN_CSS]
    if design.css_template:
        css_parts.append(design.css_template)
    return {
        "index.html": _fill_page(index_tpl, site_spec, site_spec, design),
        "admin.html": _fill_page(ADMIN_HTML, site_spec, admin_spec, design),
        "style.css": "\n".join(css_parts),
        "site.js": SITE_JS,
        "admin.js": ADMIN_JS,
    }


def switch_project_design(project_dir: Path, design_id: str) -> dict[str, str]:
    """Change uniquement le design visuel d'un projet déjà généré sans toucher aux données ni à l'API.

    Met à jour :
    - memory.json (artifacts.architecture.website.design)
    - site/index.html et site/style.css

    Ne touche jamais à data.db, seed.json, model.json, app.py, site/site.js ni site/admin.js.
    """
    design = get_design(design_id)
    mem_path = project_dir / "memory.json"
    if not mem_path.is_file():
        raise FileNotFoundError(f"memory.json introuvable dans {project_dir}")

    memory = json.loads(mem_path.read_text(encoding="utf-8"))
    site_spec = ((memory.get("artifacts") or {}).get("architecture") or {}).get("website")
    if not isinstance(site_spec, dict):
        raise ValueError("Spécification website introuvable dans memory.json")

    site_spec["design"] = design.metadata()
    files = render_site_files(site_spec)

    site_dir = project_dir / "site"
    site_dir.mkdir(exist_ok=True)
    (site_dir / "index.html").write_text(files["index.html"], encoding="utf-8")
    (site_dir / "style.css").write_text(files["style.css"], encoding="utf-8")
    mem_path.write_text(json.dumps(memory, indent=2, ensure_ascii=False), encoding="utf-8")
    return design.metadata()
