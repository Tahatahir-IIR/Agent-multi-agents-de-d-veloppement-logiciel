"""Design Engine — gestion modulaire des 10 designs UI générés."""
from __future__ import annotations

from .admin_template import ADMIN_CSS, ADMIN_HTML
from .base_css import BASE_CSS, DEFAULT_INDEX_HTML
from .common_js import ADMIN_JS, COMMON_JS, SITE_JS
from .persistence import render_site_files, safe_json_for_script, switch_project_design
from .registry import DESIGN_IDS, REGISTRY, DesignTemplate, get_design, list_designs, register_design
from .selector import pick_design, reset_last_selected

__all__ = [
    "ADMIN_CSS",
    "ADMIN_HTML",
    "ADMIN_JS",
    "BASE_CSS",
    "COMMON_JS",
    "DEFAULT_INDEX_HTML",
    "DESIGN_IDS",
    "REGISTRY",
    "SITE_JS",
    "DesignTemplate",
    "get_design",
    "list_designs",
    "pick_design",
    "register_design",
    "render_site_files",
    "reset_last_selected",
    "safe_json_for_script",
    "switch_project_design",
]
