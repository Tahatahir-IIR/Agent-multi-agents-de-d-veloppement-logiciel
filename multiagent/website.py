"""Conception du site web généré : type de site, mise en page, libellés et données de démonstration.

L'Architecte appelle design_website() pour produire la spécification du site ; le Développeur
la transmet telle quelle au moteur JavaScript du site (site.js) et écrit seed_rows() dans seed.json.
"""
from __future__ import annotations

import unicodedata
from pathlib import Path

from .designs import pick_design

# Libellés lisibles des champs (les autres sont déduits du nom : « note_t1 » → « Note t1 »).
LABELS = {
    "nom": "Nom", "prenom": "Prénom", "email": "Email", "age": "Âge", "filiere": "Filière",
    "titre": "Titre", "auteur": "Auteur", "annee": "Année", "contact_email": "Contact",
    "prix_centimes": "Prix", "fournisseur_email": "Fournisseur",
    "description": "Description", "priorite": "Priorité", "statut": "Statut",
    "poste": "Poste", "departement": "Département", "salaire_mensuel": "Salaire mensuel",
    "ecole": "École", "sexe": "Sexe", "milieu": "Milieu", "temps_etude": "Temps d'étude",
    "echecs": "Échecs", "vise_etudes_sup": "Études supérieures", "absences": "Absences",
    "note_t1": "Note T1", "note_t2": "Note T2", "note_finale": "Note finale",
}

VALUE_LABELS = {
    "statut": {"a_faire": "À faire", "en_cours": "En cours", "termine": "Terminé"},
    "vise_etudes_sup": {"yes": "Oui", "no": "Non"},
    "milieu": {"U": "Urbain", "R": "Rural"},
    "ecole": {"GP": "Gabriel Pereira", "MS": "Mousinho da Silveira"},
}

ENTITY_LABELS = {
    "etudiant": ("élève", "élèves"), "livre": ("livre", "livres"), "produit": ("produit", "produits"),
    "tache": ("tâche", "tâches"), "employe": ("employé", "employés"),
}

# Un type de site par domaine connu ; les autres entités reçoivent un site « liste ».
KINDS = {
    "produit": {
        "kind": "boutique", "layout": "grid", "title": "Boutique en ligne",
        "tagline": "Parcourez le catalogue, remplissez votre panier et commandez en quelques clics.",
        "title_fields": ["nom"], "search": ["nom"], "sort": ["nom", "prix_asc", "prix_desc"],
    },
    "livre": {
        "kind": "catalogue", "layout": "grid", "title": "Catalogue de la bibliothèque",
        "tagline": "Recherchez un ouvrage par titre, auteur ou année de parution.",
        "title_fields": ["titre"], "subtitle": "auteur", "badge": "annee",
        "search": ["titre", "auteur"], "sort": ["titre", "annee_desc", "annee_asc", "auteur"],
    },
    "tache": {
        "kind": "kanban", "layout": "board", "title": "Tableau des tâches",
        "tagline": "Suivez l'avancement de l'équipe, de « À faire » à « Terminé ».",
        "title_fields": ["titre"], "subtitle": "description", "badge": "priorite", "badge_prefix": "Priorité ",
        "group": "statut", "search": ["titre", "description"], "sort": ["priorite_asc", "titre"], "create": True,
    },
    "employe": {
        "kind": "annuaire", "layout": "grid", "title": "Annuaire du personnel",
        "tagline": "Retrouvez un collègue par nom, poste ou département.",
        "title_fields": ["prenom", "nom"], "subtitle": "poste", "badge": "departement", "meta": ["email"],
        "search": ["nom", "prenom", "poste", "departement"], "filters": ["departement"],
        "sort": ["nom", "departement"], "private": ["salaire_mensuel"],
    },
    "etudiant": {
        "kind": "scolarite", "layout": "table", "title": "Espace scolarité",
        "tagline": "Consultez les élèves et leurs résultats, puis prédisez une note finale avec le modèle ML.",
        "title_fields": ["prenom", "nom"],
        "columns": ["ecole", "age", "absences", "note_t1", "note_t2", "note_finale", "filiere"],
        "search": ["nom", "prenom"], "filters": ["ecole", "sexe", "milieu"],
        "sort": ["note_finale_desc", "nom", "absences_desc"],
    },
}


SORT_LABELS = {
    "annee_desc": "Plus récents", "annee_asc": "Plus anciens", "priorite_asc": "Priorité la plus haute",
    "note_finale_desc": "Meilleures notes", "absences_desc": "Plus d'absences",
}


def label(name: str) -> str:
    return LABELS.get(name) or name.replace("_", " ").capitalize()


def _sort_option(key: str, names: list[str], price: str | None) -> dict | None:
    """« prix_asc » → tri par prix croissant, « nom » → ordre alphabétique, etc."""
    if key in ("prix_asc", "prix_desc"):
        if not price:
            return None
        asc = key.endswith("_asc")
        return {"field": price, "dir": "asc" if asc else "desc", "label": "Prix croissant" if asc else "Prix décroissant"}
    field, _, direction = key.rpartition("_") if key.endswith(("_asc", "_desc")) else (key, "", "asc")
    if field not in names:
        return None
    text = SORT_LABELS.get(key) or f"{label(field)} ({'A → Z' if direction == 'asc' else 'Z → A'})"
    return {"field": field, "dir": direction, "label": text}


def design_website(
    requirements: dict,
    ml: dict | None,
    design_id: str | None = None,
    output_dir: Path | None = None,
) -> dict:
    """Spécification du site public : sert de contrat entre l'Architecte et le moteur site.js."""
    entity, resource, fields = requirements["entity"], requirements["resource"], requirements["fields"]
    chosen_design = pick_design(design_id, output_dir=output_dir)
    names = [f["name"] for f in fields]
    by_name = {f["name"]: f for f in fields}
    text_fields = [f["name"] for f in fields if f["type"] == "str" and "choices" not in f]
    base = KINDS.get(entity, {
        "kind": "liste", "layout": "grid", "title": resource.replace("_", " ").capitalize(),
        "tagline": f"Consultez, recherchez et ajoutez des {resource.replace('_', ' ')}.", "create": True,
    })

    def keep(candidates):
        return [n for n in candidates if n in names]

    title = keep(base.get("title_fields", [])) or text_fields[:1] or names[:1]
    price = next((n for n in names if n.startswith("prix")), None)
    group = base.get("group") if base.get("group") in names and by_name[base["group"]].get("choices") else None
    layout = "grid" if base["layout"] == "board" and not group else base["layout"]
    private = keep(base.get("private", []))
    used = set(title) | {base.get("subtitle"), base.get("badge"), price, group} | set(private)
    meta = keep(base.get("meta", [])) if base["kind"] != "liste" else [
        n for n in names if n not in used and by_name[n]["type"] != "email"][:3]
    columns = keep(base.get("columns", [])) or [n for n in names if n not in title and n not in private][:6]
    filters = keep(base.get("filters", [])) or [n for n in names if by_name[n].get("choices") and n != group][:3]
    sort = [s for key in base.get("sort", [title[0]]) if (s := _sort_option(key, names, price))]
    target = (requirements.get("dataset") or {}).get("target")
    singular, plural = ENTITY_LABELS.get(entity, (entity.replace("_", " "), resource.replace("_", " ")))

    spec = {
        "kind": base["kind"],
        "layout": layout,
        "title": base["title"],
        "tagline": base["tagline"],
        "resource": resource,
        "entity_label": [singular, plural],
        "fields": [dict(f, label=label(f["name"])) for f in fields if f["name"] not in private],
        "form": [dict(f, label=label(f["name"]), **({"hint": "en centimes"} if f["name"] == price else {})) for f in fields],
        "title_fields": title,
        "subtitle": base.get("subtitle") if base.get("subtitle") in names else None,
        "badge": base.get("badge") if base.get("badge") in names else None,
        "badge_prefix": base.get("badge_prefix", ""),
        "meta": meta,
        "price": price,
        "group": group,
        "columns": columns,
        "search": keep(base.get("search", [])) or text_fields[:3],
        "filters": filters,
        "sort": sort,
        "value_labels": {n: v for n, v in VALUE_LABELS.items() if n in names},
        "stats": {"field": target, "threshold": requirements["dataset"].get("pass_threshold", 10), "max": 20}
        if target in names else None,
        "features": {
            "cart": base["kind"] == "boutique" and price is not None,
            "create": bool(base.get("create")),
            "move": group is not None,
            "predict": bool(ml),
        },
        "ml": {"features": ml["feature_fields"], "sample": ml["sample_input"], "target": ml["target"]} if ml else None,
    }
    spec["design"] = chosen_design.metadata()
    spec["pages"] = ["/", "/admin"]
    return spec


# ---------------------------------------------------------------------------
# Données de démonstration : le site n'est pas vide au premier lancement
# ---------------------------------------------------------------------------
DEMO_ROWS = {
    "produit": [
        {"nom": "Casque audio sans fil", "prix_centimes": 7990, "fournisseur_email": "ventes@sonora.example"},
        {"nom": "Clavier mécanique compact", "prix_centimes": 8950, "fournisseur_email": "contact@tactile.example"},
        {"nom": "Souris ergonomique", "prix_centimes": 3490, "fournisseur_email": "contact@tactile.example"},
        {"nom": "Lampe de bureau LED", "prix_centimes": 2990, "fournisseur_email": "pro@lumen.example"},
        {"nom": "Gourde isotherme 750 ml", "prix_centimes": 2450, "fournisseur_email": "hello@nomade.example"},
        {"nom": "Sac à dos 20 L", "prix_centimes": 5900, "fournisseur_email": "hello@nomade.example"},
        {"nom": "Carnet ligné A5", "prix_centimes": 890, "fournisseur_email": "atelier@papier.example"},
        {"nom": "Stylo plume", "prix_centimes": 3200, "fournisseur_email": "atelier@papier.example"},
    ],
    "livre": [
        {"titre": "Les Misérables", "auteur": "Victor Hugo", "annee": 1862},
        {"titre": "Madame Bovary", "auteur": "Gustave Flaubert", "annee": 1857},
        {"titre": "Germinal", "auteur": "Émile Zola", "annee": 1885},
        {"titre": "Le Comte de Monte-Cristo", "auteur": "Alexandre Dumas", "annee": 1844},
        {"titre": "Notre-Dame de Paris", "auteur": "Victor Hugo", "annee": 1831},
        {"titre": "Candide", "auteur": "Voltaire", "annee": 1759},
        {"titre": "Le Rouge et le Noir", "auteur": "Stendhal", "annee": 1830},
        {"titre": "Les Fleurs du mal", "auteur": "Charles Baudelaire", "annee": 1857},
    ],
    "tache": [
        {"titre": "Rédiger le cahier des charges", "description": "Valider le périmètre avec l'encadrant", "priorite": 1, "statut": "termine"},
        {"titre": "Préparer le jeu de données", "description": "Nettoyer et documenter les colonnes", "priorite": 2, "statut": "termine"},
        {"titre": "Entraîner le modèle", "description": "Comparer Ridge et régression logistique", "priorite": 1, "statut": "en_cours"},
        {"titre": "Écrire les tests d'intégration", "description": "Couvrir les cas d'erreur de l'API", "priorite": 2, "statut": "en_cours"},
        {"titre": "Configurer la CI", "description": "Lancer les tests à chaque push", "priorite": 3, "statut": "a_faire"},
        {"titre": "Préparer la soutenance", "description": "Diapositives et démonstration", "priorite": 2, "statut": "a_faire"},
        {"titre": "Relire le rapport", "description": None, "priorite": 4, "statut": "a_faire"},
    ],
    "employe": [
        {"nom": "Martin", "prenom": "Claire", "email": "claire.martin@entreprise.example", "poste": "Développeuse back-end", "departement": "Informatique", "salaire_mensuel": 3800},
        {"nom": "Benali", "prenom": "Yassine", "email": "yassine.benali@entreprise.example", "poste": "Data scientist", "departement": "Informatique", "salaire_mensuel": 4100},
        {"nom": "Dubois", "prenom": "Sophie", "email": "sophie.dubois@entreprise.example", "poste": "Responsable RH", "departement": "Ressources humaines", "salaire_mensuel": 3900},
        {"nom": "Leroy", "prenom": "Thomas", "email": "thomas.leroy@entreprise.example", "poste": "Comptable", "departement": "Finance", "salaire_mensuel": 3200},
        {"nom": "Amrani", "prenom": "Nadia", "email": "nadia.amrani@entreprise.example", "poste": "Chargée de recrutement", "departement": "Ressources humaines", "salaire_mensuel": 2900},
        {"nom": "Petit", "prenom": "Lucas", "email": "lucas.petit@entreprise.example", "poste": "Commercial", "departement": "Ventes", "salaire_mensuel": 3100},
        {"nom": "Moreau", "prenom": "Inès", "email": "ines.moreau@entreprise.example", "poste": "Directrice financière", "departement": "Finance", "salaire_mensuel": 5600},
    ],
}

# Prénoms et noms portugais (le dataset UCI vient de deux lycées portugais) : identités fictives.
_FIRST = {
    "F": ["Ana", "Beatriz", "Carolina", "Inês", "Joana", "Mariana", "Rita", "Sofia", "Leonor", "Matilde", "Catarina", "Marta"],
    "M": ["João", "Pedro", "Tiago", "Miguel", "Rui", "Diogo", "Afonso", "Duarte", "Gonçalo", "Rodrigo", "Tomás", "André"],
}
_LAST = ["Silva", "Santos", "Ferreira", "Pereira", "Oliveira", "Costa", "Rodrigues", "Martins", "Sousa", "Fernandes",
         "Gonçalves", "Gomes", "Lopes", "Marques", "Almeida", "Ribeiro", "Pinto", "Carvalho", "Teixeira", "Moreira"]


def _ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def seed_rows(requirements: dict) -> list[dict]:
    """Lignes insérées au premier démarrage de l'API (base vide) : dataset réel ou démonstration."""
    names = {f["name"] for f in requirements["fields"]}
    dataset = requirements.get("dataset")
    if dataset and {"nom", "prenom", "email"} <= names:
        rows = []
        for i, sample in enumerate(dataset["samples"], start=1):
            first = _FIRST.get(sample.get("sexe"), _FIRST["F"] + _FIRST["M"])
            prenom, nom = first[(i * 7) % len(first)], _LAST[(i * 13) % len(_LAST)]
            identity = {"nom": nom, "prenom": prenom, "email": f"{_ascii(prenom)}.{_ascii(nom)}{i}@example.org"}
            rows.append({k: v for k, v in {**identity, **sample}.items() if k in names})
        return rows
    demo = DEMO_ROWS.get(requirements["entity"], [])
    required = {f["name"] for f in requirements["fields"] if f["required"]}
    if demo and required <= set(demo[0]) and set(demo[0]) <= names:
        return [dict(row) for row in demo]
    return []
