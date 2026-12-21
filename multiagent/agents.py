"""Les sept agents spécialisés."""
from __future__ import annotations

import csv
import html
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from . import knowledge as K
from . import site_templates as S
from . import templates as T
from . import website
from .core import Agent, AgentResult, SharedMemory, say
from .models import (
    DOMAIN_PLURALS,
    TabularMLModel,
    build_domain_classifier,
    build_feedback_classifier,
    evaluation_summary,
)

# Connaissance métier de l'analyste : champs typiques par entité.
DOMAIN_FIELDS = {
    "etudiant": [
        {"name": "nom", "type": "str", "required": True},
        {"name": "prenom", "type": "str", "required": True},
        {"name": "email", "type": "email", "required": True},
        {"name": "age", "type": "int", "required": True, "min": 15, "max": 99},
        {"name": "filiere", "type": "str", "required": False},
    ],
    "livre": [
        {"name": "titre", "type": "str", "required": True},
        {"name": "auteur", "type": "str", "required": True},
        {"name": "annee", "type": "int", "required": True, "min": 0, "max": 2100},
        {"name": "contact_email", "type": "email", "required": False},
    ],
    "produit": [
        {"name": "nom", "type": "str", "required": True},
        {"name": "prix_centimes", "type": "int", "required": True, "min": 0, "max": 10_000_000},
        {"name": "fournisseur_email", "type": "email", "required": False},
    ],
    "tache": [
        {"name": "titre", "type": "str", "required": True},
        {"name": "description", "type": "str", "required": False},
        {"name": "priorite", "type": "int", "required": True, "min": 1, "max": 5},
        {"name": "statut", "type": "str", "required": True, "choices": ["a_faire", "en_cours", "termine"]},
    ],
    "employe": [
        {"name": "nom", "type": "str", "required": True},
        {"name": "prenom", "type": "str", "required": True},
        {"name": "email", "type": "email", "required": True},
        {"name": "poste", "type": "str", "required": True},
        {"name": "departement", "type": "str", "required": True},
        {"name": "salaire_mensuel", "type": "int", "required": True, "min": 1000, "max": 50_000},
    ],
}
DEFAULT_FIELDS = [{"name": "nom", "type": "str", "required": True},
                  {"name": "email", "type": "email", "required": False}]
IDENTITY_FIELDS = [{"name": "nom", "type": "str", "required": True},
                   {"name": "prenom", "type": "str", "required": True},
                   {"name": "email", "type": "email", "required": True}]
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_dataset(resource: str):
    """Charge data/<resource>.json + CSV s'ils existent. Retourne (meta, lignes renommées) ou (None, [])."""
    meta_path = DATA_DIR / f"{resource}.json"
    if not meta_path.exists():
        return None, []
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    with open(DATA_DIR / meta["file"], encoding="utf-8", newline="") as fh:
        rows = [{new: row[old] for old, new in meta["columns"].items()}
                for row in csv.DictReader(fh, delimiter=meta["separator"])]
    return meta, rows


def infer_fields(rows: list[dict]) -> list[dict]:
    """Déduit type, bornes et valeurs autorisées de chaque colonne à partir des données réelles."""
    fields = []
    for col in rows[0]:
        values = [r[col] for r in rows]
        if all(re.fullmatch(r"-?\d+", v) for v in values):
            nums = [int(v) for v in values]
            fields.append({"name": col, "type": "int", "required": True, "min": min(nums), "max": max(nums)})
        else:
            distinct = sorted(set(values))
            f = {"name": col, "type": "str", "required": True}
            if len(distinct) <= 10:
                f["choices"] = distinct
            fields.append(f)
    return fields


def typed(row: dict, fields: list[dict]) -> dict:
    return {f["name"]: int(row[f["name"]]) if f["type"] == "int" else row[f["name"]]
            for f in fields if f["name"] in row}


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


# ---------------------------------------------------------------------------
class Analyst(Agent):
    name, role = "Analyste", "préciser les besoins"

    def __init__(self):
        self.domain_classifier = build_domain_classifier()

    def identify(self, request: str) -> tuple[str, str, str, str, float]:
        """Retourne (entité, ressource, méthode, classe prédite, confiance)."""
        return self.understand(request)[:5]

    def understand(self, request: str) -> tuple[str, str, str, str, float, list[dict]]:
        """identify() + les champs que la demande décrit (« … avec marque, modèle et prix »).

        Le sujet est décidé par le modèle NLP entraîné sur data/demandes.csv (22 classes). Quand il
        s'abstient (aucun mot appris dans la demande), le nom de la collection est repris tel quel.
        """
        described, head = K.parse_fields(request)
        decision = self.decision = self.domain_classifier.decide(head)
        label, conf = decision["label"], decision["confidence"]
        if label == "jeu":
            return "score", "scores", "mini-jeux", label, conf, []
        if label == "hors_perimetre":
            return "ressource", "ressources", "hors périmètre", label, conf, described
        if label in K.CATALOG:
            return label, K.CATALOG[label]["plural"], "catalogue de sujets", label, conf, described
        if label:
            return label, DOMAIN_PLURALS[label], "modèle NLP", label, conf, described
        entity, resource, method = "ressource", "ressources", "défaut"
        free = K.free_noun(head, bool(described))
        if free:
            entity, resource, method = free[0], free[1], "extraction libre"
        if resource in K.RESERVED_RESOURCES:
            resource = entity + "_items"
        return entity, resource, method, decision["top"], decision["top_confidence"], described

    def run(self, memory: SharedMemory, feedback):
        request = memory.request
        singular, plural, method, pred_domain, conf, described = self.understand(request)
        game = method == "mini-jeux"
        known = method in ("modèle NLP", "catalogue de sujets", "mini-jeux")
        scope = K.analyse_scope(request, game)

        decision, training = self.decision, self.domain_classifier.training
        words = ", ".join(decision["words"])
        say(self.name, f"Modèle NLP entraîné sur {training['requests']} demandes ({training['classes']} classes, "
                       f"{training['seconds']} s)")
        if known:
            if decision["rule"] and decision["top"] != pred_domain:
                say(self.name, f"Modèle NLP : classe « {pred_domain} » (mots reconnus : {words}), collection nommée "
                               f"dans la demande ; le modèle seul proposait « {decision['top']} »")
            else:
                say(self.name, f"Modèle NLP : classe « {pred_domain} » (confiance {conf:.0%}, mots reconnus : {words})")
        elif method == "hors périmètre":
            say(self.name, f"Modèle NLP : demande classée hors périmètre (mots reconnus : {words})")
        else:  # Naive Bayes propose toujours une classe : sans mot appris dans la demande, elle n'est pas retenue
            say(self.name, f"Modèle NLP : aucun sujet connu reconnu (méthode : {method})")

        # Hors périmètre : le dire plutôt que livrer un projet qui ne répond pas à la demande.
        if method in ("défaut", "hors périmètre") or (scope["blocking"] and not known):
            reasons = scope["blocking"] or [{
                "label": "une demande que le système ne sait pas réaliser",
                "text": "Le modèle NLP range cette demande parmi celles qui ne sont pas des applications de gestion "
                        f"de données (mots reconnus : {words}).",
            } if method == "hors périmètre" else {
                "label": "un sujet que l'Analyste ne reconnaît pas",
                "text": "Aucune collection de données à gérer n'a été identifiée. Nommez ce que le site doit gérer "
                        "et, si possible, ses champs : « Gérer des plantes avec nom, espèce et prix ».",
            }]
            memory.put("scope", {"in_scope": False, "reasons": reasons, "suggestions": K.SUGGESTIONS})
            return AgentResult(False, "Demande hors périmètre : " + " ; ".join(r["label"] for r in reasons),
                               issues=[r["text"] for r in reasons], stop=True)

        meta, rows = load_dataset(plural)
        taken: list[str] = []
        if rows:
            # Modèle = identité + champs déduits du dataset réel
            fields = IDENTITY_FIELDS + infer_fields(rows)
            dataset = {
                "source": meta["source"],
                "url": meta["url"],
                "rows": len(rows),
                "target": meta.get("target"),
                "pass_threshold": meta.get("pass_threshold", 10),
                "samples": [typed(r, fields) for r in rows],
            }
            say(self.name, f"Dataset trouvé : {meta['source']} ({len(rows)} lignes)")
            for f in fields[len(IDENTITY_FIELDS):]:
                rule = f"{f['min']}..{f['max']}" if f["type"] == "int" else f"∈ {f['choices']}" if "choices" in f else "texte"
                print(f"{' ' * 16}  déduit : {f['name']:<16} {f['type']:<4} {rule}")
        else:
            dataset = None
            if game:
                fields = [dict(f) for f in K.GAME_FIELDS]
            elif singular in K.CATALOG:
                fields = K.merge_fields(K.CATALOG[singular]["fields"], described)
            elif singular in DOMAIN_FIELDS:
                fields = K.merge_fields(DOMAIN_FIELDS[singular], described)
            else:
                fields = described or [dict(f) for f in DEFAULT_FIELDS]
            taken = [f["name"] for f in fields if any(f["name"] == d["name"] for d in described)]
            if taken:
                say(self.name, f"Champs repris de la demande : {', '.join(taken)}")

        custom = K.original_label(request, singular, plural) if method == "extraction libre" else None
        label = K.entity_label(singular) or custom or (singular.replace("_", " "), plural.replace("_", " "))
        a, one, many = K.article(singular), label[0], label[1]
        if game:
            stories = [
                "En tant que joueur, je veux choisir un mini-jeu et y jouer dans mon navigateur",
                "En tant que joueur, je veux enregistrer mon score à la fin d'une partie",
                "En tant que visiteur, je veux consulter le classement des scores",
                "En tant que visiteur, je veux filtrer le classement par jeu",
                "En tant qu'administrateur, je veux corriger ou supprimer un score",
            ]
        else:
            stories = [
                f"En tant qu'administrateur, je veux créer {a} {one}",
                f"En tant qu'utilisateur, je veux lister les {many}",
                f"En tant qu'utilisateur, je veux consulter {a} {one} par son identifiant",
                f"En tant qu'administrateur, je veux modifier {a} {one}",
                f"En tant qu'administrateur, je veux supprimer {a} {one}",
            ]
        nfr = [
            "Validation stricte des entrées (types, champs obligatoires, email)",
            "Réponses JSON et codes HTTP standards (201, 400, 404…)",
            "Persistance des données",
            "Déployable en conteneur",
        ]
        if dataset and dataset.get("target"):
            stories.append(f"En tant qu'utilisateur, je veux prédire {dataset['target']} d'{a} {one} via le modèle ML")
            nfr.append("Exposition d'un modèle ML entraîné et évalué (inférence JSON)")
        stories.append("En tant que visiteur, je veux utiliser le site sur ordinateur comme sur téléphone" if game
                       else f"En tant que visiteur, je veux parcourir et rechercher les {many} sur un site web")
        if website.base_design(singular)["kind"] == "boutique":
            stories.append("En tant que client, je veux remplir un panier et passer commande")
        nfr.append("Site web responsive et accessible (clavier, contraste, mode sombre)")

        # Compréhension de la demande : indicateur distinct du score de qualité technique.
        warnings = list(scope["warnings"]) + ([] if not known else list(scope["blocking"]))
        others = [] if game or not known else [c for c in decision["support"] if c not in (singular, "jeu", "hors_perimetre")]
        if others:
            names = ", ".join("« " + (K.entity_label(o) or (o, o))[1] + " »" for o in others)
            warnings.append({"label": "plusieurs entités dans un même projet",
                             "text": f"Un projet gère une seule entité principale : {names} n'a pas été généré."})
        if not known and not taken:
            warnings.append({"label": "des champs non précisés",
                             "text": f"Sujet « {one} » repris tel quel avec des champs par défaut (nom, email). "
                                     "Décrivez-les pour un résultat fidèle : « … avec marque, modèle, année et prix »."})
        basis = {"mini-jeux": "demande de jeu : quatre mini-jeux originaux et un classement",
                 "catalogue de sujets": f"sujet du catalogue (« {many} »)",
                 "extraction libre": f"sujet libre (« {many} »)"}.get(method, f"domaine connu (« {many} »)")
        if taken:
            basis += f", {len(taken)} champ(s) repris de la demande"
        understanding = {"level": "partielle" if warnings else "élevée", "basis": basis, "warnings": warnings}
        say(self.name, f"Compréhension {understanding['level']} : {basis}")
        for w in warnings:
            print(f"{' ' * 16}! Non pris en charge : {w['label']}. {w['text']}")

        memory.put("requirements", {
            "entity": singular,
            "resource": plural,
            "fields": fields,
            "user_stories": stories,
            "non_functional": nfr,
            "dataset": dataset,
            "nlp": {"predicted_domain": pred_domain, "confidence": round(conf, 3), "method": method,
                    "words": decision["words"], "rule": decision["rule"], "training": training,
                    "evaluation": evaluation_summary()},
            "understanding": understanding,
            "label": list(custom) if custom else None,
            "game": K.game_spec(request) if game else None,
        })
        for s in stories:
            print(f"{' ' * 16}• {s}")
        return AgentResult(
            True,
            f"Entité « {singular} » identifiée ({method}), {len(fields)} champs"
            f"{' (dont ' + str(len(fields) - len(IDENTITY_FIELDS)) + ' issus du dataset)' if dataset else ''}, "
            f"{len(stories)} user stories, {len(nfr)} exigences non fonctionnelles",
        )


# ---------------------------------------------------------------------------
class DataScientist(Agent):
    name, role = "DataScientist", "entraîner et évaluer le modèle ML"

    def run(self, memory: SharedMemory, feedback):
        r = memory.get("requirements")
        dataset = r.get("dataset")
        if not dataset or not dataset.get("target"):
            memory.put("ml_model", None)
            return AgentResult(True, "Aucun dataset tabulaire avec cible — étape ML ignorée")

        model = TabularMLModel()
        summary = model.fit(
            dataset["samples"],
            r["fields"],
            target=dataset["target"],
            pass_threshold=dataset.get("pass_threshold", 10),
        )
        model.save(memory.workdir / "model.json")

        sample_row = dataset["samples"][0]
        sample_input = {
            f["name"]: sample_row[f["name"]]
            for f in model.feature_fields
            if f["name"] in sample_row
        }
        ml_meta = {**summary, "file": "model.json", "sample_input": sample_input}
        memory.put("ml_model", ml_meta)

        reg = summary["metrics"]["regression"]
        clf = summary["metrics"]["classification"]
        cv = summary["metrics"]["cv"]
        top_str = ", ".join(f"{t['feature']} ({t['weight']:+.2f})" for t in summary["top_features"][:3])
        say(self.name, f"Régression Ridge : R²={reg['r2']:.3f}, MAE={reg['mae']:.3f}, CV R²={cv['r2']:.3f}")
        say(self.name, f"Classification L2 : exactitude={clf['accuracy']:.1%}, F1={clf['f1']:.3f} ; Top variables : {top_str}")

        issues = []
        if reg["r2"] < 0.3:
            issues.append(f"Qualité de régression insuffisante (R²={reg['r2']:.2f} < 0.30)")
        if clf["accuracy"] < 0.65:
            issues.append(f"Qualité de classification insuffisante (exactitude={clf['accuracy']:.1%} < 65%)")
        if issues:
            return AgentResult(False, "Modèle ML sous le seuil de qualité", rework_to="Analyste", issues=issues)

        return AgentResult(
            True,
            f"Modèle ML entraîné (Ridge R²={reg['r2']:.2f}, MAE={reg['mae']:.2f} ; "
            f"Logistique acc={clf['accuracy']:.0%}, F1={clf['f1']:.2f}) → model.json",
        )


# ---------------------------------------------------------------------------
class Architect(Agent):
    name, role = "Architecte", "concevoir la structure"

    def run(self, memory, feedback):
        r = memory.get("requirements")
        res = r["resource"]
        ml = memory.get("ml_model")
        layers = ["HTTP Handler (routage, sérialisation)", "Validation", "Repository (SQLite, requêtes paramétrées)"]
        endpoints = [
            ["POST", f"/{res}", "Créer"], ["GET", f"/{res}", "Lister"], ["GET", f"/{res}/{{id}}", "Consulter"],
            ["PUT", f"/{res}/{{id}}", "Modifier"], ["DELETE", f"/{res}/{{id}}", "Supprimer"],
        ]
        files = ["app.py", "site/index.html", "site/admin.html", "site/style.css", "site/site.js", "site/admin.js",
                 "tests/test_api.py", "Dockerfile", "docker-compose.yml", ".github/workflows/ci.yml"]
        site = website.design_website(r, ml)
        layers.insert(0, f"Site web « {site['kind']} » (HTML/CSS/JS statiques, sans script en ligne)")
        endpoints.insert(0, ["GET", "/admin", "Administration du site"])
        endpoints.insert(0, ["GET", "/", f"Site web : {site['title']}"])
        if site["features"]["cart"]:
            endpoints.append(["POST", "/commandes", "Passer commande (total recalculé par le serveur)"])
            endpoints.append(["GET", "/commandes", "Lister les commandes (jeton administrateur)"])
        if ml:
            layers.append("Inférence ML (modèle Ridge + Logistique chargé depuis model.json)")
            endpoints.append(["POST", f"/{res}/predict", f"Prédire {ml['target']} (modèle ML)"])
            endpoints.append(["GET", f"/{res}/model", "Informations et métriques du modèle ML"])
            files.insert(1, "model.json")

        arch = {
            "style": "API REST, architecture en couches",
            "layers": layers,
            "stack": "Python 3.11, bibliothèque standard uniquement",
            "endpoints": endpoints,
            "files": files,
            "website": site,
        }
        memory.put("architecture", arch)
        for verb, path, desc in arch["endpoints"]:
            print(f"{' ' * 16}• {verb:<6} {path:<22} {desc}")
        return AgentResult(True, f"Site « {site['kind']} » ({site['layout']}), {len(arch['layers'])} couches, "
                                 f"{len(arch['endpoints'])} endpoints, stack : {arch['stack']}")


# ---------------------------------------------------------------------------
class Developer(Agent):
    """Stratégie incrémentale : un MVP CRUD d'abord, puis enrichissement selon les retours."""
    name, role = "Développeur", "écrire le code"

    def __init__(self):
        self.capabilities: set[str] = set()
        self.iteration = 0
        self.feedback_classifier = build_feedback_classifier()

    def run(self, memory, feedback):
        self.iteration += 1
        if feedback:
            inferred = []
            for issue in feedback:
                cap, conf = self.feedback_classifier.predict(issue)
                self.capabilities.add(cap)
                inferred.append(f"{cap} ({conf:.0%})")
            say(self.name, f"Retours interprétés par NLP : {', '.join(inferred)} → capacités : {', '.join(sorted(self.capabilities))}")

        r = memory.get("requirements")
        site = memory.get("architecture")["website"]
        orders = site["features"]["cart"]
        has_ml = bool(memory.get("ml_model"))
        val_ml = (T.ML_VALIDATION_FULL if "validation" in self.capabilities else T.ML_VALIDATION_NONE) if has_ml else ""
        code = (
            T.APP
            .replace("__TITLE__", f"de gestion des {r['resource']}")
            .replace("__RESOURCE__", r["resource"])
            .replace("__ITER__", str(self.iteration))
            .replace("__FIELDS__", repr(r["fields"]))
            .replace("__VALIDATION__", T.VALIDATION_FULL if "validation" in self.capabilities else T.VALIDATION_NONE)
            .replace("__BODY_LIMIT__", T.BODY_LIMIT if "body_limit" in self.capabilities else "")
            .replace("__BODY_CHECK__", T.BODY_CHECK if "body_limit" in self.capabilities else "")
            .replace("__ML_BLOCK__", T.ML_BLOCK if has_ml else "ML_ENABLED = False")
            .replace("__ML_VALIDATION__", val_ml)
            .replace("__ML_HANDLE__", T.ML_HANDLE if has_ml else "")
            .replace("__ORDERS_BLOCK__", T.ORDERS_BLOCK if orders else T.ORDERS_NONE)
            .replace("__ORDERS_HANDLE__", T.ORDERS_HANDLE if orders else "")
            .replace("__PRICE_FIELD__", site["price"] or "")
            .replace("__NAME_FIELD__", site["title_fields"][0])
        )
        out = memory.workdir / "app.py"
        out.write_text(code, encoding="utf-8")
        pages = self.write_site(memory.workdir, r, site)
        memory.put("code_iteration", self.iteration)
        mode = "MVP CRUD" if not self.capabilities else "CRUD + " + ", ".join(sorted(self.capabilities))
        if has_ml:
            mode += " + ML"
        if orders:
            mode += " + commandes"
        return AgentResult(True, f"app.py v{self.iteration} écrit ({len(code.splitlines())} lignes, {mode}) "
                                 f"+ site « {site['kind']} » ({pages} fichiers)")

    @staticmethod
    def write_site(workdir: Path, requirements: dict, site: dict) -> int:
        """Écrit le site (pages, style, scripts) et les données de démonstration ; retourne le nombre de fichiers."""
        def as_json(data):  # sûr dans un bloc <script> : « </script> » ne peut pas y apparaître
            return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")

        def fill(page, spec):
            return (page.replace("__TITLE__", html.escape(site["title"])).replace("__TAGLINE__", html.escape(site["tagline"]))
                    .replace("__KIND__", site["kind"]).replace("__RESOURCE__", site["resource"]).replace("__SPEC__", as_json(spec)))

        admin = {key: site[key] for key in ("title", "resource", "price", "value_labels", "ml", "icon")}
        admin.update(fields=site["form"], orders=site["features"]["cart"])
        files = {
            "index.html": fill(S.SITE_INDEX, site),
            "admin.html": fill(S.ADMIN_HTML, admin),
            "style.css": S.STYLE_CSS,
            # Le moteur des mini-jeux n'est livré qu'aux sites de type « jeu ».
            "site.js": S.SITE_JS.replace("/*__GAMES__*/", S.GAMES_JS if site["features"].get("game") else ""),
            "admin.js": S.ADMIN_JS,
        }
        site_dir = workdir / "site"
        site_dir.mkdir(exist_ok=True)
        for name, content in files.items():
            (site_dir / name).write_text(content, encoding="utf-8")
        seed = website.seed_rows(requirements)
        if seed:
            (workdir / "seed.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1), encoding="utf-8")
        return len(files) + bool(seed)


# ---------------------------------------------------------------------------
class Tester(Agent):
    name, role = "Testeur", "générer et exécuter les tests"

    @staticmethod
    def sample(field):
        if "choices" in field and field["choices"]:
            return field["choices"][0]
        low = field.get("min", 0)
        value = min(low + 5, field.get("max", low + 5))  # toujours dans les bornes (ex. priorité 1..5)
        return {"int": value, "email": "jean.dupont@exemple.fr", "date": "2027-01-15"}.get(field["type"], "Exemple")

    def run(self, memory, feedback):
        r = memory.get("requirements")
        fields = r["fields"]
        dataset = r.get("dataset")
        identity = {f["name"]: self.sample(f) for f in fields}
        # Données de test : de vrais étudiants du dataset quand il existe
        real_rows = [dict(identity, **row) for row in dataset["samples"]] if dataset else []
        valid = real_rows[0] if real_rows else identity
        email_field = next((f["name"] for f in fields if f["type"] == "email"), None)
        invalid_email = dict(valid, **({email_field: "pas-un-email"} if email_field else {fields[0]["name"]: 123}))
        required = next(f["name"] for f in fields if f["required"])
        missing = {k: v for k, v in valid.items() if k != required}
        bounded = next((f for f in fields if f["type"] == "int" and "max" in f), None)
        out_of_range = dict(valid, **{bounded["name"]: bounded["max"] + 1}) if bounded else None
        dated = next((f["name"] for f in fields if f["type"] == "date"), None)
        invalid_date = dict(valid, **{dated: "2027-02-30"}) if dated else None  # le 30 février n'existe pas

        site = memory.get("architecture")["website"]
        seed_path = memory.workdir / "seed.json"
        seed = json.loads(seed_path.read_text(encoding="utf-8")) if seed_path.exists() else []
        ml = memory.get("ml_model")
        ml_sample = ml["sample_input"] if ml else None
        ml_invalid = None
        if ml and ml_sample:
            ml_bounded = next((f for f in ml["feature_fields"] if f["type"] == "int" and "max" in f), None)
            if ml_bounded:
                ml_invalid = dict(ml_sample, **{ml_bounded["name"]: ml_bounded["max"] + 10})
            else:
                first_key = next(iter(ml_sample))
                ml_invalid = {k: v for k, v in ml_sample.items() if k != first_key}

        tests_dir = memory.workdir / "tests"
        tests_dir.mkdir(exist_ok=True)
        (tests_dir / "__init__.py").write_text("", encoding="utf-8")
        (tests_dir / "test_api.py").write_text(
            T.TESTS.replace("__RESOURCE__", r["resource"]).replace("__VALID__", repr(valid))
            .replace("__INVALID_EMAIL__", repr(invalid_email)).replace("__MISSING_FIELD__", repr(missing))
            .replace("__DATASET_ROWS__", repr(real_rows)).replace("__OUT_OF_RANGE__", repr(out_of_range))
            .replace("__INVALID_DATE__", repr(invalid_date))
            .replace("__ML_SAMPLE__", repr(ml_sample)).replace("__ML_INVALID__", repr(ml_invalid))
            .replace("__SITE_TITLE__", repr(html.escape(site["title"]))).replace("__SEED_ROWS__", repr(seed[:20]))
            .replace("__ORDERS__", repr(site["features"]["cart"])),
            encoding="utf-8")

        proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"],
                              cwd=memory.workdir, capture_output=True, text=True, timeout=60)
        output = proc.stderr
        skipped = int(m.group(1)) if (m := re.search(r"skipped=(\d+)", output)) else 0
        ran = int(m.group(1)) if (m := re.search(r"Ran (\d+) test", output)) else 0
        total = ran - skipped  # un test ignoré (pas de dataset / modèle ML) n'est pas un test réussi
        failed = re.findall(r"^(?:FAIL|ERROR): (\w+)", output, re.M)
        passed = total - len(failed)
        memory.put("test_report", {"total": total, "passed": passed, "skipped": skipped, "failed": failed})
        if failed:
            return AgentResult(False, f"{passed}/{total} tests réussis", rework_to="Développeur",
                               issues=[f"Échec {t} : comportement attendu (validation → HTTP 400) non respecté" for t in failed])
        return AgentResult(True, f"{passed}/{total} tests réussis" + (f" ({skipped} sans objet)" if skipped else ""))


# ---------------------------------------------------------------------------
class Security(Agent):
    name, role = "Sécurité", "auditer le code"

    RULES = [
        (r"execute\(\s*f[\"']", "Injection SQL : requête construite par f-string"),
        (r"execute\([^)]*%\s", "Injection SQL : requête construite par formatage %"),
        (r"execute\([^)]*\.format\(", "Injection SQL : requête construite par .format()"),
        (r"\beval\(|\bexec\(", "Exécution de code dynamique (eval/exec)"),
        (r"\bpickle\.load", "Désérialisation non sécurisée (pickle)"),
        (r"(?i)(password|secret|api_key)\s*=\s*[\"'][^\"']+[\"']", "Secret codé en dur"),
        (r"0\.0\.0\.0\"\)", "Écoute sur toutes les interfaces par défaut"),
    ]
    SITE_RULES = [
        (r"\.innerHTML\s*=|outerHTML|insertAdjacentHTML|document\.write", "XSS : insertion de HTML brut dans le site"),
        (r"\beval\(|new Function\(|setTimeout\(\s*[\"'`]", "Exécution de code dynamique dans le site (eval)"),
    ]

    def run(self, memory, feedback):
        code = (memory.workdir / "app.py").read_text(encoding="utf-8")
        findings = [msg for pattern, msg in self.RULES if re.search(pattern, code)]
        if not re.search(r"if length > MAX_BODY:\s+raise PayloadTooLarge", code):
            findings.append("Pas de limite de taille des requêtes (risque de DoS par corps volumineux)")
        if "def validate" in code and "errors.append" not in code:
            findings.append("Aucune validation des entrées utilisateur")

        checks = len(self.RULES) + 2
        site_dir = memory.workdir / "site"
        scripts = "\n".join(p.read_text(encoding="utf-8") for p in sorted(site_dir.glob("*.js"))) if site_dir.is_dir() else ""
        findings += [msg for pattern, msg in self.SITE_RULES if re.search(pattern, scripts)]
        if "Content-Security-Policy" not in code or "'unsafe-inline'" in code:
            findings.append("Site sans politique de sécurité du contenu (CSP) stricte")
        checks += len(self.SITE_RULES) + 1
        if "ORDERS_ENABLED = True" in code:
            checks += 1
            if "hmac.compare_digest" not in code or "Jeton administrateur requis" not in code:
                findings.append("Liste des commandes (données personnelles) accessible sans jeton administrateur")
        ml = memory.get("ml_model")
        model_path = memory.workdir / "model.json"
        if ml and model_path.exists():
            checks += 1
            try:
                json.loads(model_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                findings.append("Fichier model.json corrompu ou invalide")

        memory.put("security_report", {"checks": checks, "findings": findings})
        if findings:
            return AgentResult(False, f"{len(findings)} vulnérabilité(s) sur {checks} contrôles",
                               rework_to="Développeur", issues=findings)
        return AgentResult(True, f"Audit OK : {checks} contrôles passés (OWASP : injection, DoS, secrets, validation, XSS, CSP)")


# ---------------------------------------------------------------------------
class DevOps(Agent):
    name, role = "DevOps", "préparer le déploiement"

    def run(self, memory, feedback):
        res = memory.get("requirements")["resource"]
        has_ml = bool(memory.get("ml_model"))
        wd = memory.workdir
        copy_model = "COPY model.json .\n" if has_ml else ""
        copy_seed = "COPY seed.json .\n" if (wd / "seed.json").exists() else ""
        orders = memory.get("architecture")["website"]["features"]["cart"]
        (wd / "Dockerfile").write_text(
            T.DOCKERFILE.replace("__RESOURCE__", res).replace("__COPY_MODEL__", copy_model).replace("__COPY_SEED__", copy_seed),
            encoding="utf-8",
        )
        # Jeton admin fourni par l'environnement (sinon généré au démarrage et affiché dans les logs)
        env = "    environment:\n      ADMIN_TOKEN: ${ADMIN_TOKEN:-}\n" if orders else ""
        (wd / "docker-compose.yml").write_text(T.COMPOSE.replace("__COMPOSE_ENV__", env), encoding="utf-8")
        ci = wd / ".github" / "workflows"
        ci.mkdir(parents=True, exist_ok=True)
        (ci / "ci.yml").write_text(T.CI.replace("__RESOURCE__", res), encoding="utf-8")
        files = ["Dockerfile", "docker-compose.yml", ".github/workflows/ci.yml"]
        ready = all((wd / f).exists() for f in files) and (wd / "site" / "index.html").exists()
        memory.put("devops_report", {"files": files, "ready": ready})
        return AgentResult(ready, "Dockerfile (utilisateur non-root, healthcheck), docker-compose, pipeline CI GitHub Actions",
                           rework_to=None if ready else "DevOps")
