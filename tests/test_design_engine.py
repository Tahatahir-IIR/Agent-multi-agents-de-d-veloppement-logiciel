"""Tests unitaires du socle du Design Engine (`multiagent.designs`)."""
from __future__ import annotations

import json
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from multiagent import templates as T
from multiagent import website
from multiagent.agents import Analyst, Security
from multiagent.designs import (
    DESIGN_IDS,
    get_design,
    list_designs,
    pick_design,
    render_site_files,
    reset_last_selected,
    safe_json_for_script,
    switch_project_design,
)

EXPECTED_DESIGN_IDS = (
    "swiss_minimal",
    "corporate_pro",
    "editorial",
    "scandinavian",
    "dark_pro",
    "data_focused",
    "bento_layout",
    "productivity_workspace",
    "premium_commerce",
    "modern_asymmetric",
)

REQUIRED_SITE_SLOTS = (
    'id="spec"',
    'id="nav-links"',
    'id="eyebrow"',
    'id="hero-actions"',
    'id="stats"',
    'id="section-title"',
    'id="result-count"',
    'id="toolbar"',
    'id="content"',
    'id="create"',
    'id="predict"',
    'id="cart-btn"',
    'id="cart-count"',
    'id="detail"',
    'id="cart"',
    'id="toast"',
)

FORBIDDEN_JS_PATTERNS = (
    r"\.innerHTML\s*=",
    r"\bouterHTML\b",
    r"\binsertAdjacentHTML\b",
    r"\bdocument\.write\b",
    r"\beval\(",
    r"\bnew Function\(",
    r"\.setProperty\(",
)


class DesignEngineFoundationTest(unittest.TestCase):
    def setUp(self):
        reset_last_selected()

    def test_registry_has_10_distinct_designs(self):
        designs = list_designs()
        self.assertEqual(len(designs), 10)
        self.assertEqual(DESIGN_IDS, EXPECTED_DESIGN_IDS)
        self.assertEqual(len({d.name for d in designs}), 10)
        self.assertEqual(len({d.nav_style for d in designs}), 10)
        self.assertEqual(len({d.layout_mode for d in designs}), 10)

    def test_deterministic_selection_of_all_10_designs_and_invalid_id(self):
        for design_id in EXPECTED_DESIGN_IDS:
            chosen = pick_design(design_id)
            self.assertEqual(chosen.id, design_id)
            self.assertEqual(get_design(design_id).id, design_id)

        with self.assertRaises(ValueError):
            pick_design("design_inexistant")
        with self.assertRaises(ValueError):
            get_design("")

    def test_random_selection_anti_repetition_and_reachability(self):
        # 1) Anti-répétition explicite via exclude_id
        for _ in range(25):
            chosen = pick_design(exclude_id="editorial")
            self.assertNotEqual(chosen.id, "editorial")
            self.assertIn(chosen.id, DESIGN_IDS)

        # 2) Anti-répétition consécutive en mémoire
        reset_last_selected()
        prev = pick_design().id
        for _ in range(25):
            nxt = pick_design().id
            self.assertNotEqual(nxt, prev)
            prev = nxt

        # 3) Anti-répétition basée sur le projet le plus récent dans output_dir
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            proj = out / "dernier_projet"
            proj.mkdir()
            (proj / "memory.json").write_text(
                json.dumps({"artifacts": {"architecture": {"website": {"design": {"id": "bento_layout"}}}}}),
                encoding="utf-8",
            )
            reset_last_selected()
            for _ in range(20):
                self.assertNotEqual(pick_design(output_dir=out).id, "bento_layout")

        # 4) Accessibilité déterministe des 10 designs (non bloquant statistiquement)
        seen = set()
        for idx, target in enumerate(DESIGN_IDS):
            chosen = pick_design(chooser=lambda c, t=target: t if t in c else c[idx % len(c)])
            seen.add(chosen.id)
        self.assertEqual(seen, set(DESIGN_IDS))

    def test_safe_json_for_script_prevents_tag_breakout(self):
        hostile = {
            "title": "</script><script>alert(1)</script><!-- -->",
            "amp": "A & B < C > D",
            "sep": "ligne1\u2028ligne2\u2029ligne3",
        }
        serialized = safe_json_for_script(hostile)
        self.assertNotIn("</script>", serialized.lower())
        self.assertNotIn("<", serialized)
        self.assertNotIn(">", serialized)
        self.assertNotIn("&", serialized)
        self.assertNotIn("\u2028", serialized)
        self.assertNotIn("\u2029", serialized)
        self.assertEqual(json.loads(serialized), hostile)

    def test_strict_csp_headers_and_zero_forbidden_patterns(self):
        self.assertIn("default-src 'self'", T.APP)
        self.assertIn("script-src 'self'", T.APP)
        self.assertIn("style-src 'self'", T.APP)
        self.assertNotIn("'unsafe-inline'", T.APP)

        analyst = Analyst()
        domain_requests = [
            "creer un site ecommerce",
            "Catalogue de bibliothèque pour ouvrages",
            "Gestion de projet kanban",
            "Gérer les salariés de mon entreprise",
            "Créer une API de gestion des étudiants",
            "Créer une API de gestion des voitures",
        ]
        for req_text in domain_requests:
            entity, resource, *_ = analyst.identify(req_text)
            fields = [{"name": "nom", "type": "str", "required": True}]
            if entity == "produit":
                fields = [
                    {"name": "nom", "type": "str", "required": True},
                    {"name": "prix_centimes", "type": "int", "required": True, "min": 1},
                ]
            elif entity == "tache":
                fields = [
                    {"name": "titre", "type": "str", "required": True},
                    {"name": "statut", "type": "str", "required": True, "choices": ["a_faire", "en_cours", "termine"]},
                ]
            reqs = {"entity": entity, "resource": resource, "fields": fields}
            spec = website.design_website(reqs, ml=None, design_id="swiss_minimal")
            files = render_site_files(spec)

            for slot in REQUIRED_SITE_SLOTS:
                self.assertIn(slot, files["index.html"], f"Slot manquant {slot} pour {entity}")

            for page_name in ("index.html", "admin.html"):
                page = files[page_name]
                self.assertNotRegex(page, r'\sstyle\s*=', f"Attribut style interdit dans {page_name}")
                # Seuls <script id="spec" type="application/json"> et <script src="..."> sont autorisés
                scripts = re.findall(r"<script\b[^>]*>", page, re.I)
                for tag in scripts:
                    self.assertTrue(
                        'type="application/json"' in tag or 'src="/' in tag,
                        f"Script inline non autorisé dans {page_name}: {tag}",
                    )

            for js_name in ("site.js", "admin.js"):
                js = files[js_name]
                for pat in FORBIDDEN_JS_PATTERNS:
                    self.assertNotRegex(js, pat, f"Pattern interdit {pat} dans {js_name}")
                for pat, msg in Security.SITE_RULES:
                    self.assertNotRegex(js, pat, f"Règle sécurité violée ({msg}) dans {js_name}")

    def test_switch_project_design_preserves_data_and_logic(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            reqs = {
                "entity": "produit",
                "resource": "produits",
                "fields": [
                    {"name": "nom", "type": "str", "required": True},
                    {"name": "prix_centimes", "type": "int", "required": True, "min": 1},
                ],
            }
            spec = website.design_website(reqs, ml=None, design_id="swiss_minimal")
            files = render_site_files(spec)
            (proj / "site").mkdir()
            for name, content in files.items():
                (proj / "site" / name).write_text(content, encoding="utf-8")

            # Simule les fichiers de données et de logique métier du projet
            db_path = proj / "data.db"
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE produits (id INTEGER PRIMARY KEY, nom TEXT, prix_centimes INTEGER)")
            conn.execute("INSERT INTO produits (nom, prix_centimes) VALUES ('Casque', 7990)")
            conn.commit()
            conn.close()

            app_marker = "# app.py intact"
            seed_marker = '[{"nom": "Casque", "prix_centimes": 7990}]'
            (proj / "app.py").write_text(app_marker, encoding="utf-8")
            (proj / "seed.json").write_text(seed_marker, encoding="utf-8")
            (proj / "memory.json").write_text(
                json.dumps({"request": "Boutique", "artifacts": {"architecture": {"website": spec}}}),
                encoding="utf-8",
            )

            # Changement de design vers editorial puis dark_pro
            meta = switch_project_design(proj, "editorial")
            self.assertEqual(meta["id"], "editorial")
            self.assertIn("design-editorial", (proj / "site" / "index.html").read_text(encoding="utf-8"))

            meta2 = switch_project_design(proj, "dark_pro")
            self.assertEqual(meta2["id"], "dark_pro")
            self.assertIn("design-dark_pro", (proj / "site" / "index.html").read_text(encoding="utf-8"))

            # Vérifie que la persistance memory.json a été mise à jour
            mem_after = json.loads((proj / "memory.json").read_text(encoding="utf-8"))
            self.assertEqual(mem_after["artifacts"]["architecture"]["website"]["design"]["id"], "dark_pro")

            # Vérifie que les données SQLite, seed.json, app.py et site.js sont strictement intacts
            conn = sqlite3.connect(db_path)
            rows = conn.execute("SELECT nom, prix_centimes FROM produits").fetchall()
            conn.close()
            self.assertEqual(rows, [("Casque", 7990)])
            self.assertEqual((proj / "app.py").read_text(encoding="utf-8"), app_marker)
            self.assertEqual((proj / "seed.json").read_text(encoding="utf-8"), seed_marker)
            self.assertEqual((proj / "site" / "site.js").read_text(encoding="utf-8"), files["site.js"])


if __name__ == "__main__":
    unittest.main()
