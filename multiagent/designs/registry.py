"""Registre des 10 designs UI du Design Engine.

Ce module définit le contrat DesignTemplate ainsi que les métadonnées des 10 designs.
Chaque design peut enregistrer sa propre structure HTML et sa propre feuille CSS via
register_design() lors de l'implémentation des lots de thèmes.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DesignTemplate:
    """Description complète d'un design UI géré par le Design Engine."""

    id: str
    name: str
    category: str
    nav_style: str
    layout_mode: str
    description: str
    html_template: str | None = None
    css_template: str = ""

    def metadata(self) -> dict[str, str]:
        """Métadonnées sérialisables (stockées dans spec['design'] et memory.json)."""
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "nav_style": self.nav_style,
            "layout_mode": self.layout_mode,
        }


# Les 10 designs officiels du Design Engine (ordre canonique).
_INITIAL_DESIGNS: tuple[DesignTemplate, ...] = (
    DesignTemplate(
        id="swiss_minimal",
        name="Swiss Minimal",
        category="minimal",
        nav_style="topbar_rule",
        layout_mode="swiss_grid",
        description="Grille suisse 12 colonnes asymétrique, filets nets, typographie serrée, zéro ombre.",
    ),
    DesignTemplate(
        id="corporate_pro",
        name="Corporate Professional",
        category="corporate",
        nav_style="dual_bar",
        layout_mode="sidebar_filters",
        description="Double barre institutionnelle, bande KPI 4 colonnes et panneau de filtres dédié.",
    ),
    DesignTemplate(
        id="editorial",
        name="Editorial",
        category="editorial",
        nav_style="centered_masthead",
        layout_mode="editorial_column",
        description="Masthead centré type revue, titres serif, colonne de lecture généreuse.",
    ),
    DesignTemplate(
        id="scandinavian",
        name="Scandinavian",
        category="calm",
        nav_style="open_minimal",
        layout_mode="airy_canvas",
        description="Canevas lin aéré, grands espaces blancs, surfaces douces et rythme calme.",
    ),
    DesignTemplate(
        id="dark_pro",
        name="Dark Professional",
        category="dark",
        nav_style="console_tabs",
        layout_mode="elevated_dark",
        description="Interface sombre native étagée, onglets soulignés et métriques monospace.",
    ),
    DesignTemplate(
        id="data_focused",
        name="Data Focused",
        category="analytics",
        nav_style="dense_toolbar",
        layout_mode="high_density",
        description="Barre d'outils compacte avec fil d'Ariane ressource et haute densité tabulaire.",
    ),
    DesignTemplate(
        id="bento_layout",
        name="Bento Layout",
        category="modular",
        nav_style="grid_header",
        layout_mode="bento_mosaic",
        description="En-tête en mosaïque Bento (tuiles titre, CTA, KPIs) et grille modulaire.",
    ),
    DesignTemplate(
        id="productivity_workspace",
        name="Productivity Workspace",
        category="workspace",
        nav_style="left_sidebar",
        layout_mode="workspace_split",
        description="Sidebar applicative fixe à gauche et espace de travail scrollable à droite.",
    ),
    DesignTemplate(
        id="premium_commerce",
        name="Premium Commerce",
        category="commerce",
        nav_style="storefront_centered",
        layout_mode="gallery_showcase",
        description="Barre vitrine 3 zones, marque centrée en capitales espacées et cartes galerie.",
    ),
    DesignTemplate(
        id="modern_asymmetric",
        name="Modern Asymmetric",
        category="asymmetric",
        nav_style="sticky_rail",
        layout_mode="asymmetric_split",
        description="Split-screen asymétrique 30/70 : rail contextuel sticky à gauche, flux à droite.",
    ),
)

REGISTRY: dict[str, DesignTemplate] = {d.id: d for d in _INITIAL_DESIGNS}
DESIGN_IDS: tuple[str, ...] = tuple(REGISTRY.keys())


def register_design(template: DesignTemplate) -> None:
    """Enregistre ou met à jour un design dans le registre."""
    REGISTRY[template.id] = template


def list_designs() -> list[DesignTemplate]:
    """Retourne tous les designs enregistrés dans leur ordre canonique."""
    return [REGISTRY[design_id] for design_id in DESIGN_IDS]


def get_design(design_id: str) -> DesignTemplate:
    """Retourne le DesignTemplate correspondant à design_id ou lève ValueError."""
    if not isinstance(design_id, str) or design_id not in REGISTRY:
        valid = ", ".join(DESIGN_IDS)
        raise ValueError(f"Design inconnu : {design_id!r}. Valeurs acceptées : {valid}")
    return REGISTRY[design_id]
