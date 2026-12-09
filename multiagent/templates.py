"""Gabarits de code utilisés par l'agent développeur, l'agent testeur et l'agent DevOps.

Les marqueurs __XXX__ sont remplacés par les agents (pas de .format pour éviter les conflits d'accolades).
"""

APP = '''"""API REST __TITLE__ — générée par le système multi-agents (itération __ITER__).

Pile : Python standard (http.server + sqlite3), aucune dépendance externe.
Lancer :  python app.py   puis   http://localhost:8000/__RESOURCE__
"""
import json
import re
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RESOURCE = "__RESOURCE__"
FIELDS = __FIELDS__
__BODY_LIMIT__
COLUMNS = [f["name"] for f in FIELDS]
SQL_CREATE = "CREATE TABLE IF NOT EXISTS __RESOURCE__ (id INTEGER PRIMARY KEY AUTOINCREMENT, " + ", ".join(
    f"{f['name']} {'INTEGER' if f['type'] == 'int' else 'TEXT'}{' NOT NULL' if f['required'] else ''}" for f in FIELDS) + ")"
SQL_INSERT = "INSERT INTO __RESOURCE__ (" + ", ".join(COLUMNS) + ") VALUES (" + ", ".join("?" for _ in COLUMNS) + ")"
SQL_UPDATE = "UPDATE __RESOURCE__ SET " + ", ".join(c + " = ?" for c in COLUMNS) + " WHERE id = ?"
SQL_SELECT_ALL = "SELECT id, " + ", ".join(COLUMNS) + " FROM __RESOURCE__ ORDER BY id"
SQL_SELECT_ONE = "SELECT id, " + ", ".join(COLUMNS) + " FROM __RESOURCE__ WHERE id = ?"
SQL_DELETE = "DELETE FROM __RESOURCE__ WHERE id = ?"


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


class Handler(BaseHTTPRequestHandler):
    repo: Repository = None

    def log_message(self, *args):  # silencieux
        pass

    def _send(self, code, payload=None):
        body = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
__BODY_CHECK__
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            raise ValueError("JSON invalide")
        if not isinstance(data, dict):
            raise ValueError("Un objet JSON est attendu")
        return data

    def _route(self):
        m = re.fullmatch(r"/" + RESOURCE + r"/?(\\d+)?/?", self.path.split("?")[0])
        if not m:
            return False, None
        return True, int(m.group(1)) if m.group(1) else None

    def _handle(self, method):
        found, item_id = self._route()
        if not found:
            return self._send(404, {"error": "Route inconnue"})
        try:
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


def make_server(port=8000, db_path=":memory:", host="127.0.0.1"):
    Handler.repo = Repository(db_path)
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    import os
    srv = make_server(int(os.environ.get("PORT", 8000)), os.environ.get("DB_PATH", "data.db"),
                      os.environ.get("HOST", "127.0.0.1"))
    print(f"API __TITLE__ sur http://{srv.server_address[0]}:{srv.server_address[1]}/{RESOURCE}")
    srv.serve_forever()
'''

VALIDATION_NONE = '''def validate(data):
    """MVP : pas encore de validation métier."""
    return []'''

VALIDATION_FULL = '''EMAIL_RE = re.compile(r"^[^@\\s]+@[^@\\s]+\\.[a-zA-Z]{2,}$")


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
    return errors'''

BODY_LIMIT = "MAX_BODY = 10_000  # octets — protection contre les requêtes surdimensionnées (DoS)"
BODY_CHECK = '''        if length > MAX_BODY:
            raise PayloadTooLarge()'''

TESTS = '''"""Tests générés automatiquement par l'agent testeur à partir des user stories."""
import json
import threading
import unittest
import urllib.error
import urllib.request

from app import make_server

RESOURCE = "__RESOURCE__"
VALID = __VALID__
INVALID_EMAIL = __INVALID_EMAIL__
MISSING_FIELD = __MISSING_FIELD__
OUT_OF_RANGE = __OUT_OF_RANGE__
DATASET_ROWS = __DATASET_ROWS__  # vrais enregistrements issus du dataset (vide si aucun dataset)


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}/{RESOURCE}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def call(self, method, path="", body=None, raw=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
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

    # --- Données réelles ---
    @unittest.skipUnless(DATASET_ROWS, "aucun dataset")
    def test_import_dataset(self):
        codes = [self.call("POST", body=row)[0] for row in DATASET_ROWS]
        self.assertEqual(codes.count(201), len(DATASET_ROWS), "toutes les lignes réelles doivent être acceptées")

    def test_invalid_json_400(self):
        self.assertEqual(self.call("POST", raw=b"{pas du json")[0], 400)

    def test_unknown_route_404(self):
        req = urllib.request.Request(self.base.rsplit("/", 1)[0] + "/inconnu")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
'''

DOCKERFILE = '''FROM python:3.11-slim
WORKDIR /app
COPY app.py .
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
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
    restart: unless-stopped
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
