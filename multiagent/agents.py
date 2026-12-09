"""Les six agents spécialisés."""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from . import templates as T
from .core import Agent, AgentResult, SharedMemory, say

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

    def run(self, memory: SharedMemory, feedback):
        m = re.search(r"gestion (?:des |de |du |d')?([\wéèêàç]+)", memory.request, re.I)
        plural = slug(m.group(1)) if m else "ressources"
        singular = plural[:-1] if plural.endswith("s") else plural
        meta, rows = load_dataset(plural)
        if rows:
            # Modèle = identité + champs déduits du dataset réel
            fields = IDENTITY_FIELDS + infer_fields(rows)
            dataset = {"source": meta["source"], "url": meta["url"], "rows": len(rows),
                       "samples": [typed(r, fields) for r in rows]}
            say(self.name, f"Dataset trouvé : {meta['source']} ({len(rows)} lignes)")
            for f in fields[len(IDENTITY_FIELDS):]:
                rule = f"{f['min']}..{f['max']}" if f["type"] == "int" else f"∈ {f['choices']}" if "choices" in f else "texte"
                print(f"{' ' * 16}  déduit : {f['name']:<16} {f['type']:<4} {rule}")
        else:
            fields = DOMAIN_FIELDS.get(singular, DEFAULT_FIELDS)
            dataset = None
        stories = [
            f"En tant qu'administrateur, je veux créer un {singular}",
            f"En tant qu'utilisateur, je veux lister les {plural}",
            f"En tant qu'utilisateur, je veux consulter un {singular} par son identifiant",
            f"En tant qu'administrateur, je veux modifier un {singular}",
            f"En tant qu'administrateur, je veux supprimer un {singular}",
        ]
        nfr = ["Validation stricte des entrées (types, champs obligatoires, email)",
               "Réponses JSON et codes HTTP standards (201, 400, 404…)",
               "Persistance des données", "Déployable en conteneur"]
        memory.put("requirements", {"entity": singular, "resource": plural, "fields": fields,
                                    "user_stories": stories, "non_functional": nfr, "dataset": dataset})
        for s in stories:
            print(f"{' ' * 16}• {s}")
        return AgentResult(True, f"Entité « {singular} » identifiée, {len(fields)} champs"
                                 f"{' (dont ' + str(len(fields) - len(IDENTITY_FIELDS)) + ' issus du dataset)' if dataset else ''}, "
                                 f"{len(stories)} user stories, {len(nfr)} exigences non fonctionnelles")


# ---------------------------------------------------------------------------
class Architect(Agent):
    name, role = "Architecte", "concevoir la structure"

    def run(self, memory, feedback):
        r = memory.get("requirements")
        res = r["resource"]
        arch = {
            "style": "API REST, architecture en couches",
            "layers": ["HTTP Handler (routage, sérialisation)", "Validation", "Repository (SQLite, requêtes paramétrées)"],
            "stack": "Python 3.11, bibliothèque standard uniquement",
            "endpoints": [
                ["POST", f"/{res}", "Créer"], ["GET", f"/{res}", "Lister"], ["GET", f"/{res}/{{id}}", "Consulter"],
                ["PUT", f"/{res}/{{id}}", "Modifier"], ["DELETE", f"/{res}/{{id}}", "Supprimer"],
            ],
            "files": ["app.py", "tests/test_api.py", "Dockerfile", "docker-compose.yml", ".github/workflows/ci.yml"],
        }
        memory.put("architecture", arch)
        for verb, path, desc in arch["endpoints"]:
            print(f"{' ' * 16}• {verb:<6} {path:<22} {desc}")
        return AgentResult(True, f"{len(arch['layers'])} couches, {len(arch['endpoints'])} endpoints, stack : {arch['stack']}")


# ---------------------------------------------------------------------------
class Developer(Agent):
    """Stratégie incrémentale : un MVP CRUD d'abord, puis enrichissement selon les retours."""
    name, role = "Développeur", "écrire le code"

    def __init__(self):
        self.capabilities: set[str] = set()
        self.iteration = 0

    def run(self, memory, feedback):
        self.iteration += 1
        for issue in feedback:
            low = issue.lower()
            if "400" in low or "valid" in low:
                self.capabilities.add("validation")
            if "taille" in low or "dos" in low:
                self.capabilities.add("body_limit")
        if feedback:
            say(self.name, f"Prise en compte des retours, ajout : {', '.join(sorted(self.capabilities))}")

        r = memory.get("requirements")
        code = (T.APP
                .replace("__TITLE__", f"de gestion des {r['resource']}")
                .replace("__RESOURCE__", r["resource"])
                .replace("__ITER__", str(self.iteration))
                .replace("__FIELDS__", repr(r["fields"]))
                .replace("__VALIDATION__", T.VALIDATION_FULL if "validation" in self.capabilities else T.VALIDATION_NONE)
                .replace("__BODY_LIMIT__", T.BODY_LIMIT if "body_limit" in self.capabilities else "")
                .replace("__BODY_CHECK__", T.BODY_CHECK if "body_limit" in self.capabilities else ""))
        out = memory.workdir / "app.py"
        out.write_text(code, encoding="utf-8")
        memory.put("code_iteration", self.iteration)
        mode = "MVP CRUD" if not self.capabilities else "CRUD + " + ", ".join(sorted(self.capabilities))
        return AgentResult(True, f"app.py v{self.iteration} écrit ({len(code.splitlines())} lignes, {mode})")


# ---------------------------------------------------------------------------
class Tester(Agent):
    name, role = "Testeur", "générer et exécuter les tests"

    @staticmethod
    def sample(field):
        return {"int": field.get("min", 0) + 5, "email": "jean.dupont@exemple.fr"}.get(field["type"], "Exemple")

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

        tests_dir = memory.workdir / "tests"
        tests_dir.mkdir(exist_ok=True)
        (tests_dir / "__init__.py").write_text("", encoding="utf-8")
        (tests_dir / "test_api.py").write_text(
            T.TESTS.replace("__RESOURCE__", r["resource"]).replace("__VALID__", repr(valid))
            .replace("__INVALID_EMAIL__", repr(invalid_email)).replace("__MISSING_FIELD__", repr(missing))
            .replace("__DATASET_ROWS__", repr(real_rows)).replace("__OUT_OF_RANGE__", repr(out_of_range)),
            encoding="utf-8")

        proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"],
                              cwd=memory.workdir, capture_output=True, text=True, timeout=60)
        output = proc.stderr
        total = int(m.group(1)) if (m := re.search(r"Ran (\d+) test", output)) else 0
        failed = re.findall(r"^(?:FAIL|ERROR): (\w+)", output, re.M)
        passed = total - len(failed)
        memory.put("test_report", {"total": total, "passed": passed, "failed": failed})
        if failed:
            return AgentResult(False, f"{passed}/{total} tests réussis", rework_to="Développeur",
                               issues=[f"Échec {t} : comportement attendu (validation → HTTP 400) non respecté" for t in failed])
        return AgentResult(True, f"{passed}/{total} tests réussis")


# ---------------------------------------------------------------------------
class Security(Agent):
    name, role = "Sécurité", "auditer le code"

    RULES = [
        (r"execute\(\s*f[\"']", "Injection SQL : requête construite par f-string"),
        (r"execute\([^)]*%\s", "Injection SQL : requête construite par formatage %"),
        (r"execute\([^)]*\.format\(", "Injection SQL : requête construite par .format()"),
        (r"\beval\(|\bexec\(", "Exécution de code dynamique (eval/exec)"),
        (r"(?i)(password|secret|api_key)\s*=\s*[\"'][^\"']+[\"']", "Secret codé en dur"),
        (r"0\.0\.0\.0\"\)", "Écoute sur toutes les interfaces par défaut"),
    ]

    def run(self, memory, feedback):
        code = (memory.workdir / "app.py").read_text(encoding="utf-8")
        findings = [msg for pattern, msg in self.RULES if re.search(pattern, code)]
        if "MAX_BODY" not in code:
            findings.append("Pas de limite de taille des requêtes (risque de DoS par corps volumineux)")
        if "def validate" in code and "errors.append" not in code:
            findings.append("Aucune validation des entrées utilisateur")
        checks = len(self.RULES) + 2
        memory.put("security_report", {"checks": checks, "findings": findings})
        if findings:
            return AgentResult(False, f"{len(findings)} vulnérabilité(s) sur {checks} contrôles",
                               rework_to="Développeur", issues=findings)
        return AgentResult(True, f"Audit OK : {checks} contrôles passés (OWASP : injection, DoS, secrets, validation)")


# ---------------------------------------------------------------------------
class DevOps(Agent):
    name, role = "DevOps", "préparer le déploiement"

    def run(self, memory, feedback):
        res = memory.get("requirements")["resource"]
        wd = memory.workdir
        (wd / "Dockerfile").write_text(T.DOCKERFILE.replace("__RESOURCE__", res), encoding="utf-8")
        (wd / "docker-compose.yml").write_text(T.COMPOSE, encoding="utf-8")
        ci = wd / ".github" / "workflows"
        ci.mkdir(parents=True, exist_ok=True)
        (ci / "ci.yml").write_text(T.CI.replace("__RESOURCE__", res), encoding="utf-8")
        files = ["Dockerfile", "docker-compose.yml", ".github/workflows/ci.yml"]
        ready = all((wd / f).exists() for f in files)
        memory.put("devops_report", {"files": files, "ready": ready})
        return AgentResult(ready, "Dockerfile (utilisateur non-root, healthcheck), docker-compose, pipeline CI GitHub Actions",
                           rework_to=None if ready else "DevOps")
