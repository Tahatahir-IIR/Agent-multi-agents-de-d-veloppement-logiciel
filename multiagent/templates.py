"""Gabarits de code utilisés par l'agent développeur, l'agent testeur et l'agent DevOps.

Les marqueurs __XXX__ sont remplacés par les agents (pas de .format pour éviter les conflits d'accolades).
"""

APP = '''"""Site web et API REST __TITLE__ — générés par le système multi-agents (itération __ITER__).

Pile : Python standard (http.server + sqlite3), aucune dépendance externe.
Lancer :  python app.py   puis   http://localhost:8000   (site)   ·   /admin   ·   /__RESOURCE__ (API)
"""
import hmac
import json
import math
import os
import re
import secrets
import sqlite3
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TITLE = "__TITLE__"
RESOURCE = "__RESOURCE__"
FIELDS = __FIELDS__
BASE_DIR = Path(__file__).resolve().parent
SEED_PATH = BASE_DIR / "seed.json"
# Pages du site : liste fermée, aucun chemin de fichier n'est construit à partir de l'URL.
PAGES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/admin": ("admin.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/site.js": ("site.js", "text/javascript; charset=utf-8"),
    "/admin.js": ("admin.js", "text/javascript; charset=utf-8"),
}
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; object-src 'none'; "
                               "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}
__BODY_LIMIT__
COLUMNS = [f["name"] for f in FIELDS]
# Nom de table entre guillemets : accepte aussi les mots réservés SQL (ex. « index »)
SQL_CREATE = 'CREATE TABLE IF NOT EXISTS "__RESOURCE__" (id INTEGER PRIMARY KEY AUTOINCREMENT, ' + ", ".join(
    f"{f['name']} {'INTEGER' if f['type'] == 'int' else 'TEXT'}{' NOT NULL' if f['required'] else ''}" for f in FIELDS) + ")"
SQL_INSERT = 'INSERT INTO "__RESOURCE__" (' + ", ".join(COLUMNS) + ") VALUES (" + ", ".join("?" for _ in COLUMNS) + ")"
SQL_UPDATE = 'UPDATE "__RESOURCE__" SET ' + ", ".join(c + " = ?" for c in COLUMNS) + " WHERE id = ?"
SQL_SELECT_ALL = "SELECT id, " + ", ".join(COLUMNS) + ' FROM "__RESOURCE__" ORDER BY id'
SQL_SELECT_ONE = "SELECT id, " + ", ".join(COLUMNS) + ' FROM "__RESOURCE__" WHERE id = ?'
SQL_DELETE = 'DELETE FROM "__RESOURCE__" WHERE id = ?'


class Repository:
    """Couche d'accès aux données (requêtes paramétrées uniquement)."""

    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        with self.lock:
            self.conn.execute(SQL_CREATE)

    def _row(self, row):
        return dict(zip(["id"] + COLUMNS, row)) if row else None

    def list(self):
        with self.lock:
            return [self._row(r) for r in self.conn.execute(SQL_SELECT_ALL)]

    def get(self, item_id):
        with self.lock:
            return self._row(self.conn.execute(SQL_SELECT_ONE, (item_id,)).fetchone())

    def create(self, data):
        with self.lock:
            cur = self.conn.execute(SQL_INSERT, [data.get(c) for c in COLUMNS])
            self.conn.commit()
            new_id = cur.lastrowid
        return self.get(new_id)

    def update(self, item_id, data):
        with self.lock:
            cur = self.conn.execute(SQL_UPDATE, [data.get(c) for c in COLUMNS] + [item_id])
            self.conn.commit()
            changed = cur.rowcount
        return self.get(item_id) if changed else None

    def delete(self, item_id):
        with self.lock:
            cur = self.conn.execute(SQL_DELETE, (item_id,))
            self.conn.commit()
            return cur.rowcount > 0


__VALIDATION__


__ML_BLOCK__


__ML_VALIDATION__


__ORDERS_BLOCK__


class Handler(BaseHTTPRequestHandler):
    repo: Repository = None

    def log_message(self, *args):  # silencieux
        pass

    def _send(self, code, payload=None, content_type="application/json; charset=utf-8"):
        if isinstance(payload, bytes):
            body = payload
        else:
            body = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length < 0:  # read(-1) lirait jusqu'à la fermeture de la connexion
            raise ValueError("Content-Length invalide")
__BODY_CHECK__
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except (json.JSONDecodeError, RecursionError):
            raise ValueError("JSON invalide")
        if not isinstance(data, dict):
            raise ValueError("Un objet JSON est attendu")
        return data

    def _route(self):
        path = self.path.split("?")[0]
        if (path.rstrip("/") or "/") in PAGES:
            return True, None, "page"
        if ORDERS_ENABLED and re.fullmatch(r"/commandes/?", path):
            return True, None, "orders"
        if ML_ENABLED:
            if re.fullmatch(r"/" + RESOURCE + r"/predict/?", path):
                return True, None, "predict"
            if re.fullmatch(r"/" + RESOURCE + r"/model/?", path):
                return True, None, "model"
        m = re.fullmatch(r"/" + RESOURCE + r"/?(\\d{1,18})?/?", path)  # 18 chiffres : tient dans un INTEGER SQLite
        if not m:
            return False, None, None
        return True, int(m.group(1)) if m.group(1) else None, None

    def _handle(self, method):
        found, item_id, action = self._route()
        if not found:
            return self._send(404, {"error": "Route inconnue"})
        try:
            if action == "page":
                if method != "GET":
                    return self._send(405, {"error": "Méthode non autorisée"})
                name, content_type = PAGES[self.path.split("?")[0].rstrip("/") or "/"]
                try:
                    return self._send(200, (BASE_DIR / "site" / name).read_bytes(), content_type)
                except OSError:
                    return self._send(404, {"error": "Page introuvable"})
__ORDERS_HANDLE__
__ML_HANDLE__
            if method == "GET":
                if item_id is None:
                    return self._send(200, self.repo.list())
                item = self.repo.get(item_id)
                return self._send(200, item) if item else self._send(404, {"error": "Introuvable"})
            if method == "DELETE" and item_id is not None:
                return self._send(204) if self.repo.delete(item_id) else self._send(404, {"error": "Introuvable"})
            if method in ("POST", "PUT"):
                data = self._read_json()
                errors = validate(data)
                if errors:
                    return self._send(400, {"errors": errors})
                if method == "POST" and item_id is None:
                    return self._send(201, self.repo.create(data))
                if method == "PUT" and item_id is not None:
                    item = self.repo.update(item_id, data)
                    return self._send(200, item) if item else self._send(404, {"error": "Introuvable"})
            return self._send(405, {"error": "Méthode non autorisée"})
        except PayloadTooLarge:
            return self._send(413, {"error": "Requête trop volumineuse"})
        except ValueError as exc:
            return self._send(400, {"error": str(exc)})

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")


class PayloadTooLarge(Exception):
    pass


def make_server(port=8000, db_path=":memory:", host="127.0.0.1", seed=False):
    repo = Repository(db_path)
    if ORDERS_ENABLED:
        setup_orders(repo)
    if seed and SEED_PATH.exists() and not repo.list():
        # Premier démarrage : la base vide reçoit les données de démonstration du site.
        for row in json.loads(SEED_PATH.read_text(encoding="utf-8")):
            repo.create(row)
    Handler.repo = repo
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    srv = make_server(int(os.environ.get("PORT", 8000)), os.environ.get("DB_PATH", "data.db"),
                      os.environ.get("HOST", "127.0.0.1"), seed=os.environ.get("SEED", "1") != "0")
    host, port = srv.server_address[:2]
    print(f"Site __TITLE__ : http://{host}:{port}/   ·   administration : /admin   ·   API : /{RESOURCE}")
    if ORDERS_ENABLED and ADMIN_TOKEN_GENERATED:
        print(f"Jeton administrateur (liste des commandes) : {ADMIN_TOKEN}")
    srv.serve_forever()
'''

VALIDATION_NONE = '''def validate(data):
    """MVP : pas encore de validation métier."""
    return []'''

VALIDATION_FULL = '''EMAIL_RE = re.compile(r"^[^@\\s]+@[^@\\s]+\\.[a-zA-Z]{2,}$")


def valid_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d") == value
    except ValueError:
        return False


def validate(data):
    """Validation des entrées selon la spécification de l'analyste."""
    errors = []
    unknown = set(data) - set(COLUMNS) - {"id"}
    if unknown:
        errors.append(f"Champs inconnus : {sorted(unknown)}")
    for f in FIELDS:
        value = data.get(f["name"])
        if value is None or value == "":
            if f["required"]:
                errors.append(f"'{f['name']}' est obligatoire")
            continue
        if f["type"] == "int":
            if not isinstance(value, int) or isinstance(value, bool):
                errors.append(f"'{f['name']}' doit être un entier")
            elif not f.get("min", value) <= value <= f.get("max", value):
                errors.append(f"'{f['name']}' doit être entre {f['min']} et {f['max']}")
        elif not isinstance(value, str) or len(value) > 120:
            errors.append(f"'{f['name']}' doit être un texte (≤ 120 caractères)")
        elif "choices" in f and value not in f["choices"]:
            errors.append(f"'{f['name']}' doit valoir l'une de : {f['choices']}")
        elif f["type"] == "email" and not EMAIL_RE.match(value):
            errors.append(f"'{f['name']}' n'est pas un email valide")
        elif f["type"] == "date" and not valid_date(value):
            errors.append(f"'{f['name']}' doit être une date au format AAAA-MM-JJ")
    return errors'''

BODY_LIMIT = "MAX_BODY = 10_000  # octets — protection contre les requêtes surdimensionnées (DoS)"
BODY_CHECK = '''        if length > MAX_BODY:
            raise PayloadTooLarge()'''

ML_BLOCK = '''ML_ENABLED = True
MODEL_PATH = Path(__file__).resolve().parent / "model.json"
MODEL_DATA = json.loads(MODEL_PATH.read_text(encoding="utf-8"))
MODEL_FEATURES = MODEL_DATA["feature_fields"]


def _ml_sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def _ml_encode(sample):
    enc = MODEL_DATA["encoder"]
    vec = [1.0]
    for spec in enc["order"]:
        col = spec["name"]
        if spec["type"] == "int":
            st = enc["num_stats"][col]
            raw = sample.get(col)
            if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                vec.append((float(raw) - st["mean"]) / st["std"])
            else:
                vec.append(0.0)
        else:
            raw = str(sample.get(col, ""))
            for val in enc["cat_values"][col]:
                vec.append(1.0 if raw == val else 0.0)
    return vec


def _ml_mention(grade, max_grade=20.0):
    if max_grade <= 20.0:
        if grade < 10.0:
            return "Ajourné"
        if grade < 12.0:
            return "Passable"
        if grade < 14.0:
            return "Assez bien"
        if grade < 16.0:
            return "Bien"
        return "Très bien"
    return "Réussi" if grade >= max_grade * 0.5 else "Insuffisant"


def predict_sample(data):
    x = _ml_encode(data)
    raw = sum(w * xi for w, xi in zip(MODEL_DATA["ridge_weights"], x))
    pred = round(max(MODEL_DATA["target_min"], min(MODEL_DATA["target_max"], raw)), 2)
    z = sum(w * xi for w, xi in zip(MODEL_DATA["logistic_weights"], x))
    prob = round(_ml_sigmoid(z), 4)
    target = MODEL_DATA["target"]
    return {
        "target": target,
        "prediction": pred,
        f"{target}_predite": pred,
        "reussite": prob >= 0.5,
        "probabilite_reussite": prob,
        "mention": _ml_mention(pred, MODEL_DATA["target_max"]),
    }'''

ORDERS_BLOCK = '''ORDERS_ENABLED = True
PRICE_FIELD = "__PRICE_FIELD__"
NAME_FIELD = "__NAME_FIELD__"
ADMIN_TOKEN_GENERATED = not os.environ.get("ADMIN_TOKEN")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN") or secrets.token_urlsafe(18)
ORDER_EMAIL_RE = re.compile(r"^[^@\\s]+@[^@\\s]+\\.[a-zA-Z]{2,}$")
SQL_ORDERS = ("CREATE TABLE IF NOT EXISTS commandes (id INTEGER PRIMARY KEY AUTOINCREMENT, client TEXT NOT NULL, "
              "lignes TEXT NOT NULL, total_centimes INTEGER NOT NULL, creee_le TEXT NOT NULL)")


def setup_orders(repo):
    with repo.lock:
        repo.conn.execute(SQL_ORDERS)


def is_admin(headers):
    """Jeton administrateur (en-tête Authorization: Bearer …), comparé en temps constant."""
    auth = headers.get("Authorization", "")
    return auth.startswith("Bearer ") and hmac.compare_digest(auth[7:].encode(), ADMIN_TOKEN.encode())


def validate_order(data, repo):
    """Contrôle la commande et recalcule le total côté serveur : les prix envoyés par le client sont ignorés."""
    errors = []
    client = data.get("client")
    if not isinstance(client, dict):
        return ["'client' est obligatoire"], None
    for key, limit in (("nom", 80), ("email", 120), ("adresse", 200)):
        value = client.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            errors.append(f"'client.{key}' est obligatoire ({limit} caractères au plus)")
    if not errors and not ORDER_EMAIL_RE.match(client["email"].strip()):
        errors.append("'client.email' n'est pas un email valide")
    articles = data.get("articles")
    if not isinstance(articles, list) or not 1 <= len(articles) <= 50:
        return errors + ["'articles' doit contenir entre 1 et 50 lignes"], None
    quantities = {}
    for article in articles:
        item_id = article.get("id") if isinstance(article, dict) else None
        quantity = article.get("quantite") if isinstance(article, dict) else None
        if not isinstance(item_id, int) or isinstance(item_id, bool) or not 1 <= item_id <= 10 ** 12:
            errors.append("Chaque article doit avoir un 'id' entier")
        elif not isinstance(quantity, int) or isinstance(quantity, bool) or not 1 <= quantity <= 99:
            errors.append("'quantite' doit être un entier entre 1 et 99")
        else:
            quantities[item_id] = quantities.get(item_id, 0) + quantity
    lines = []
    for item_id, quantity in quantities.items():
        item = repo.get(item_id)
        if item is None:
            errors.append(f"Article {item_id} introuvable")
        elif quantity > 99:
            errors.append(f"Article {item_id} : 99 exemplaires au plus")
        elif not isinstance(item.get(PRICE_FIELD), int):
            errors.append(f"Article {item_id} sans prix")
        else:
            price = item[PRICE_FIELD]
            lines.append({"id": item_id, "nom": item.get(NAME_FIELD), "quantite": quantity,
                          "prix_unitaire": price, "total": price * quantity})
    if errors:
        return errors, None
    customer = {key: client[key].strip() for key in ("nom", "email", "adresse")}
    return [], {"client": customer, "lignes": lines, "total_centimes": sum(line["total"] for line in lines)}


def save_order(repo, order):
    order["creee_le"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with repo.lock:
        cur = repo.conn.execute(
            "INSERT INTO commandes (client, lignes, total_centimes, creee_le) VALUES (?, ?, ?, ?)",
            (json.dumps(order["client"], ensure_ascii=False), json.dumps(order["lignes"], ensure_ascii=False),
             order["total_centimes"], order["creee_le"]))
        repo.conn.commit()
        order["id"] = cur.lastrowid
    return order


def list_orders(repo):
    with repo.lock:
        rows = repo.conn.execute(
            "SELECT id, client, lignes, total_centimes, creee_le FROM commandes ORDER BY id DESC").fetchall()
    return [{"id": r[0], "client": json.loads(r[1]), "lignes": json.loads(r[2]), "total_centimes": r[3], "creee_le": r[4]}
            for r in rows]'''

ORDERS_NONE = '''ORDERS_ENABLED = False'''

ORDERS_HANDLE = '''            if action == "orders":
                if method == "POST":
                    errors, order = validate_order(self._read_json(), self.repo)
                    if errors:
                        return self._send(400, {"errors": errors})
                    return self._send(201, save_order(self.repo, order))
                if method == "GET":
                    if not is_admin(self.headers):
                        return self._send(401, {"error": "Jeton administrateur requis"})
                    return self._send(200, list_orders(self.repo))
                return self._send(405, {"error": "Méthode non autorisée"})'''

ML_VALIDATION_NONE = '''def validate_prediction(data):
    """MVP : pas encore de validation des variables ML."""
    return []'''

ML_VALIDATION_FULL = '''def validate_prediction(data):
    """Validation stricte des variables d'entrée pour l'inférence ML."""
    errors = []
    allowed = {f["name"] for f in MODEL_FEATURES}
    unknown = set(data) - allowed
    if unknown:
        errors.append(f"Variables inconnues : {sorted(unknown)}")
    for f in MODEL_FEATURES:
        value = data.get(f["name"])
        if value is None or value == "":
            errors.append(f"'{f['name']}' est obligatoire pour la prédiction")
            continue
        if f["type"] == "int":
            if not isinstance(value, int) or isinstance(value, bool):
                errors.append(f"'{f['name']}' doit être un entier")
            elif not f.get("min", value) <= value <= f.get("max", value):
                errors.append(f"'{f['name']}' doit être entre {f['min']} et {f['max']}")
        elif not isinstance(value, str) or len(value) > 120:
            errors.append(f"'{f['name']}' doit être un texte (≤ 120 caractères)")
        elif "choices" in f and value not in f["choices"]:
            errors.append(f"'{f['name']}' doit valoir l'une de : {f['choices']}")
    return errors'''

ML_HANDLE = '''            if action == "model":
                if method == "GET":
                    return self._send(200, {
                        "target": MODEL_DATA["target"],
                        "pass_threshold": MODEL_DATA["pass_threshold"],
                        "n_samples": MODEL_DATA["n_samples"],
                        "features": [f["name"] for f in MODEL_FEATURES],
                        "metrics": MODEL_DATA["metrics"],
                        "top_features": MODEL_DATA["top_features"],
                    })
                return self._send(405, {"error": "Méthode non autorisée"})
            if action == "predict":
                if method == "POST":
                    data = self._read_json()
                    errors = validate_prediction(data)
                    if errors:
                        return self._send(400, {"errors": errors})
                    return self._send(200, predict_sample(data))
                return self._send(405, {"error": "Méthode non autorisée"})'''

TESTS = '''"""Tests générés automatiquement par l'agent testeur à partir des user stories."""
import json
import threading
import unittest
import urllib.error
import urllib.request

import app as application
from app import make_server

RESOURCE = "__RESOURCE__"
SITE_TITLE = __SITE_TITLE__
SEED_ROWS = __SEED_ROWS__  # échantillon des données de démonstration du site
ORDERS = __ORDERS__  # boutique : panier et commandes
VALID = __VALID__
INVALID_EMAIL = __INVALID_EMAIL__
MISSING_FIELD = __MISSING_FIELD__
OUT_OF_RANGE = __OUT_OF_RANGE__
INVALID_DATE = __INVALID_DATE__
DATASET_ROWS = __DATASET_ROWS__  # vrais enregistrements issus du dataset (vide si aucun dataset)
ML_SAMPLE = __ML_SAMPLE__
ML_INVALID = __ML_INVALID__


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.root = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.base = f"{cls.root}/{RESOURCE}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def call(self, method, path="", body=None, raw=None, url=None, headers=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(url or self.base + path, data=data, method=method,
                                     headers=dict({"Content-Type": "application/json"}, **(headers or {})))
        try:
            with urllib.request.urlopen(req) as r:
                txt = r.read()
                return r.status, json.loads(txt) if txt else None
        except urllib.error.HTTPError as e:
            txt = e.read()
            return e.code, json.loads(txt) if txt else None

    # --- User stories CRUD ---
    def test_create(self):
        code, body = self.call("POST", body=VALID)
        self.assertEqual(code, 201)
        self.assertIn("id", body)

    def test_list(self):
        self.call("POST", body=VALID)
        code, body = self.call("GET")
        self.assertEqual(code, 200)
        self.assertGreaterEqual(len(body), 1)

    def test_get_by_id(self):
        _, created = self.call("POST", body=VALID)
        code, body = self.call("GET", f"/{created['id']}")
        self.assertEqual((code, body["id"]), (200, created["id"]))

    def test_get_not_found(self):
        self.assertEqual(self.call("GET", "/999999")[0], 404)

    def test_update(self):
        _, created = self.call("POST", body=VALID)
        code, _ = self.call("PUT", f"/{created['id']}", VALID)
        self.assertEqual(code, 200)

    def test_delete(self):
        _, created = self.call("POST", body=VALID)
        self.assertEqual(self.call("DELETE", f"/{created['id']}")[0], 204)
        self.assertEqual(self.call("GET", f"/{created['id']}")[0], 404)

    # --- Exigences de validation ---
    def test_missing_required_field_400(self):
        self.assertEqual(self.call("POST", body=MISSING_FIELD)[0], 400)

    def test_invalid_email_400(self):
        self.assertEqual(self.call("POST", body=INVALID_EMAIL)[0], 400)

    @unittest.skipUnless(OUT_OF_RANGE, "aucun champ numérique borné")
    def test_out_of_range_400(self):
        self.assertEqual(self.call("POST", body=OUT_OF_RANGE)[0], 400)

    @unittest.skipUnless(INVALID_DATE, "aucun champ date")
    def test_invalid_date_400(self):
        self.assertEqual(self.call("POST", body=INVALID_DATE)[0], 400)

    # --- Données réelles ---
    @unittest.skipUnless(DATASET_ROWS, "aucun dataset")
    def test_import_dataset(self):
        codes = [self.call("POST", body=row)[0] for row in DATASET_ROWS]
        self.assertEqual(codes.count(201), len(DATASET_ROWS), "toutes les lignes réelles doivent être acceptées")

    def test_invalid_json_400(self):
        self.assertEqual(self.call("POST", raw=b"{pas du json")[0], 400)

    # --- Site web ---
    def page(self, path):
        with urllib.request.urlopen(self.root + path) as r:
            return r.status, r.headers, r.read().decode("utf-8")

    def test_site_home_and_unknown_route(self):
        status, headers, body = self.page("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
        self.assertIn(SITE_TITLE, body)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(self.root + "/inconnu")
        self.assertEqual(ctx.exception.code, 404)

    def test_site_assets_and_admin(self):
        for path, kind in (("/style.css", "text/css"), ("/site.js", "javascript"), ("/admin.js", "javascript")):
            status, headers, body = self.page(path)
            self.assertEqual(status, 200)
            self.assertIn(kind, headers["Content-Type"])
            self.assertTrue(body.strip())
        status, _, body = self.page("/admin")
        self.assertEqual(status, 200)
        self.assertIn(RESOURCE, body)

    @unittest.skipUnless(SEED_ROWS, "aucune donnée de démonstration")
    def test_seed_rows_valid(self):
        codes = [self.call("POST", body=row)[0] for row in SEED_ROWS]
        self.assertEqual(codes.count(201), len(SEED_ROWS), "les données de démonstration doivent être valides")

    # --- Boutique : commandes ---
    def order(self, articles, client=None):
        client = client or {"nom": "Camille Client", "email": "camille@example.org", "adresse": "1 rue de la Paix, Paris"}
        return self.call("POST", url=self.root + "/commandes", body={"client": client, "articles": articles})

    @unittest.skipUnless(ORDERS, "pas de boutique")
    def test_order_total_computed_by_server(self):
        _, product = self.call("POST", body=VALID)
        code, order = self.order([{"id": product["id"], "quantite": 3, "prix_unitaire": 1}])
        self.assertEqual(code, 201)
        self.assertEqual(order["total_centimes"], 3 * product[application.PRICE_FIELD])

    @unittest.skipUnless(ORDERS, "pas de boutique")
    def test_order_invalid_400(self):
        _, product = self.call("POST", body=VALID)
        cases = {
            "article inconnu": ([{"id": 10 ** 9, "quantite": 1}], None),
            "quantité nulle": ([{"id": product["id"], "quantite": 0}], None),
            "panier vide": ([], None),
            "email invalide": ([{"id": product["id"], "quantite": 1}], {"nom": "A", "email": "x", "adresse": "B"}),
        }
        for name, (articles, client) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.order(articles, client)[0], 400)

    @unittest.skipUnless(ORDERS, "pas de boutique")
    def test_orders_require_admin_token(self):
        url = self.root + "/commandes"
        self.assertEqual(self.call("GET", url=url)[0], 401)
        self.assertEqual(self.call("GET", url=url, headers={"Authorization": "Bearer mauvais"})[0], 401)
        code, orders = self.call("GET", url=url, headers={"Authorization": "Bearer " + application.ADMIN_TOKEN})
        self.assertEqual(code, 200)
        self.assertIsInstance(orders, list)

    # --- Inférence ML ---
    @unittest.skipUnless(ML_SAMPLE, "aucun modèle ML")
    def test_model_info(self):
        code, body = self.call("GET", "/model")
        self.assertEqual(code, 200)
        self.assertIn("target", body)
        self.assertIn("metrics", body)
        self.assertIn("top_features", body)

    @unittest.skipUnless(ML_SAMPLE, "aucun modèle ML")
    def test_predict_valid(self):
        code, body = self.call("POST", "/predict", body=ML_SAMPLE)
        self.assertEqual(code, 200)
        self.assertGreaterEqual(body["prediction"], 0.0)
        self.assertLessEqual(body["prediction"], 20.0)
        self.assertIsInstance(body["reussite"], bool)
        self.assertGreaterEqual(body["probabilite_reussite"], 0.0)
        self.assertLessEqual(body["probabilite_reussite"], 1.0)
        self.assertIn("mention", body)

    @unittest.skipUnless(ML_SAMPLE, "aucun modèle ML")
    def test_predict_invalid_400(self):
        self.assertEqual(self.call("POST", "/predict", body=ML_INVALID)[0], 400)


if __name__ == "__main__":
    unittest.main()
'''

DOCKERFILE = '''FROM python:3.11-slim
WORKDIR /app
COPY app.py .
COPY site/ ./site/
__COPY_MODEL____COPY_SEED__RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser
ENV PORT=8000 DB_PATH=/data/data.db HOST=0.0.0.0
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request,os; urllib.request.urlopen('http://localhost:'+os.environ['PORT']+'/__RESOURCE__')"
CMD ["python", "app.py"]
'''

COMPOSE = '''services:
  api:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - data:/data
__COMPOSE_ENV__    restart: unless-stopped
volumes:
  data:
'''

CI = '''name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: python -m unittest discover -s tests -t . -v
  docker:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t __RESOURCE__-api .
'''
