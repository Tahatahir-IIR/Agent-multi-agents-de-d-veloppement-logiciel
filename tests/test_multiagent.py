"""Suite de tests unitaires et d'intégration du système multi-agents."""
from __future__ import annotations

import importlib.util
import io
import json
import socket
import tempfile
import threading
import unittest
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path

from multiagent import report
from multiagent.agents import (
    Analyst,
    Architect,
    DataScientist,
    Developer,
    DevOps,
    Security,
    Tester,
    infer_fields,
    load_dataset,
    typed,
)
from multiagent.core import Orchestrator, SharedMemory
from multiagent.models import (
    TabularMLModel,
    build_domain_classifier,
    build_feedback_classifier,
)


def raw_post(port: int, path: str, body: bytes, length: int | None = None) -> int:
    """Envoie un POST brut (Content-Length libre) et retourne le code HTTP reçu."""
    head = f"POST {path} HTTP/1.1\r\nHost: localhost\r\nContent-Length: {len(body) if length is None else length}\r\n\r\n"
    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        sock.sendall(head.encode() + body)
        return int(sock.recv(64).split()[1])


class SmallModelsTest(unittest.TestCase):
    def test_domain_classifier_standard_and_freeform(self):
        clf = build_domain_classifier()
        cases = [
            ("Créer une API de gestion des étudiants", "etudiant"),
            ("Application pour suivre les notes et absences des élèves", "etudiant"),
            ("Catalogue de bibliothèque pour gérer des ouvrages", "livre"),
            ("Boutique e-commerce pour vendre des articles", "produit"),
            ("Outil kanban pour suivre les tickets et sprints", "tache"),
            ("Annuaire RH des salariés et départements", "employe"),
        ]
        texts, labels = zip(*cases)
        ev = clf.evaluate(list(texts), list(labels))
        self.assertEqual(ev["accuracy"], 1.0, f"Échec classification : {ev}")

        # Demande -> ressource retenue par l'analyste (articles ignorés, sujets inconnus non forcés)
        analyst = Analyst()
        for request, resource in [
            ("Créer une API de gestion des étudiants", "etudiants"),
            ("API de gestion d'une bibliothèque", "livres"),
            ("Application de gestion pour une boutique", "produits"),
            ("Système de gestion de stock", "produits"),
            ("Gestion de projet kanban", "taches"),
            ("Gestion des ressources humaines", "employes"),
            ("Suivi des tickets de support", "taches"),
            ("creer un site ecommerce", "produits"),
            ("application RH", "employes"),
            ("Créer une API de gestion des voitures", "voitures"),
            ("Application météo", "ressources"),
        ]:
            with self.subTest(request=request):
                self.assertEqual(analyst.identify(request)[1], resource)

    def test_feedback_classifier(self):
        clf = build_feedback_classifier()
        cap_val, conf_val = clf.predict("Échec test_invalid_email_400 : comportement attendu (validation -> HTTP 400)")
        cap_dos, conf_dos = clf.predict("Pas de limite de taille des requêtes (risque de DoS par corps volumineux)")
        self.assertEqual(cap_val, "validation")
        self.assertGreater(conf_val, 0.7)
        self.assertEqual(cap_dos, "body_limit")
        self.assertGreater(conf_dos, 0.7)

    def test_tabular_ml_model_uci_students_and_roundtrip(self):
        meta, raw_rows = load_dataset("etudiants")
        self.assertIsNotNone(meta)
        fields = infer_fields(raw_rows)
        rows = [typed(r, fields) for r in raw_rows]

        model = TabularMLModel()
        summary = model.fit(rows, fields, target=meta["target"], pass_threshold=meta["pass_threshold"])
        reg = summary["metrics"]["regression"]
        clf = summary["metrics"]["classification"]
        cv = summary["metrics"]["cv"]

        self.assertGreaterEqual(reg["r2"], 0.75)
        self.assertLessEqual(reg["mae"], 1.2)
        self.assertGreaterEqual(cv["r2"], 0.75)
        self.assertGreaterEqual(clf["accuracy"], 0.85)
        self.assertGreaterEqual(clf["f1"], 0.85)

        sample = {f["name"]: rows[0][f["name"]] for f in model.feature_fields}
        pred_before = model.predict(sample)
        self.assertGreaterEqual(pred_before["prediction"], 0.0)
        self.assertLessEqual(pred_before["prediction"], 20.0)
        self.assertGreaterEqual(pred_before["probabilite_reussite"], 0.0)
        self.assertLessEqual(pred_before["probabilite_reussite"], 1.0)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            model.save(path)
            loaded = TabularMLModel.load(path)
            pred_after = loaded.predict(sample)
            self.assertEqual(pred_before, pred_after)


class OrchestratorAndPipelineTest(unittest.TestCase):
    def _run_pipeline(self, request: str, sequential: bool = False):
        with tempfile.TemporaryDirectory() as tmp:
            wd = Path(tmp)
            memory = SharedMemory(request, wd)
            if sequential:
                stages = [Analyst(), DataScientist(), Architect(), Developer(), Tester(), Security(), DevOps()]
            else:
                stages = [Analyst(), DataScientist(), Architect(), Developer(), (Tester(), Security()), DevOps()]
            orch = Orchestrator(stages)
            with redirect_stdout(io.StringIO()):
                result = orch.run(memory)
            report.build(memory, result, wd / "rapport.html")

            snapshot = {
                "result": result,
                "requirements": memory.get("requirements"),
                "ml_model": memory.get("ml_model"),
                "test_report": memory.get("test_report"),
                "security_report": memory.get("security_report"),
                "devops_report": memory.get("devops_report"),
                "files": {p.name: p.read_text(encoding="utf-8") for p in wd.iterdir() if p.is_file()},
                "site": {p.name: p.read_text(encoding="utf-8") for p in (wd / "site").iterdir()},
                "website": memory.get("architecture")["website"],
                "has_tests": (wd / "tests" / "test_api.py").exists(),
            }
            return snapshot

    def test_parallel_vs_sequential_reworks(self):
        par = self._run_pipeline("Créer une API de gestion des étudiants", sequential=False)
        seq = self._run_pipeline("Créer une API de gestion des étudiants", sequential=True)

        self.assertEqual(par["result"]["reworks"], 1)
        self.assertEqual(seq["result"]["reworks"], 2)
        self.assertTrue(any(s.get("parallel") for s in par["result"]["timeline"]))
        self.assertGreaterEqual(par["result"]["parallel_stats"]["groups"], 1)

    def test_end_to_end_student_dataset_pipeline(self):
        snap = self._run_pipeline("Créer une API de gestion des étudiants", sequential=False)
        res = snap["result"]
        self.assertGreaterEqual(res["quality"]["score"], 95)
        self.assertIsNotNone(snap["ml_model"])
        self.assertIn("app.py", snap["files"])
        self.assertIn("model.json", snap["files"])
        self.assertIn("rapport.html", snap["files"])
        self.assertIn("COPY model.json .", snap["files"]["Dockerfile"])
        self.assertTrue(snap["has_tests"])
        self.assertEqual(snap["test_report"]["passed"], snap["test_report"]["total"])
        self.assertEqual(snap["test_report"]["total"], 17)
        self.assertEqual(snap["security_report"]["checks"], 13)
        self.assertEqual(snap["website"]["kind"], "scolarite")
        self.assertTrue(snap["website"]["features"]["predict"])
        self.assertIn("COPY seed.json .", snap["files"]["Dockerfile"])
        self.assertEqual(len(json.loads(snap["files"]["seed.json"])), 649)
        self.assertEqual(snap["security_report"]["findings"], [])
        self._check_generated_api(snap)

    def _check_generated_api(self, snap: dict):
        """Démarre l'app.py livrée : prédiction identique au modèle entraîné et résistance aux requêtes hostiles."""
        tmp_dir = tempfile.TemporaryDirectory()  # gardé jusqu'à l'arrêt du serveur : il sert les fichiers du site
        self.addCleanup(tmp_dir.cleanup)
        tmp = tmp_dir.name
        for name in ("app.py", "model.json"):
            (Path(tmp) / name).write_text(snap["files"][name], encoding="utf-8")
        (Path(tmp) / "site").mkdir()
        for name, content in snap["site"].items():
            (Path(tmp) / "site" / name).write_text(content, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("generated_app", Path(tmp) / "app.py")
        app = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(app)
        trained = TabularMLModel.load(Path(tmp) / "model.json")

        sample = snap["ml_model"]["sample_input"]
        self.assertEqual(app.predict_sample(sample), trained.predict(sample))

        server = app.make_server(0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as page:
                self.assertEqual(page.status, 200)
                self.assertIn("default-src 'self'", page.headers["Content-Security-Policy"])
                self.assertIn("Espace scolarité", page.read().decode("utf-8"))
            self.assertEqual(raw_post(port, "/etudiants/predict", json.dumps(sample).encode()), 200)
            self.assertEqual(raw_post(port, "/etudiants", b"", length=app.MAX_BODY + 1), 413)
            self.assertEqual(raw_post(port, "/etudiants", b"{}", length=-1), 400)
            self.assertEqual(raw_post(port, "/etudiants", b"[" * 9000), 400)
            self.assertEqual(raw_post(port, "/etudiants/" + "9" * 30, b"{}"), 404)
        finally:
            server.shutdown()
            server.server_close()
            app.Handler.repo.conn.close()

    def test_end_to_end_freeform_non_dataset_pipeline(self):
        snap = self._run_pipeline("Catalogue de bibliothèque pour ouvrages", sequential=False)
        res = snap["result"]
        self.assertEqual(snap["requirements"]["entity"], "livre")
        self.assertIsNone(snap["ml_model"])
        self.assertNotIn("model.json", snap["files"])
        self.assertEqual(snap["website"]["kind"], "catalogue")
        self.assertEqual(snap["test_report"]["passed"], snap["test_report"]["total"])

        shop = self._run_pipeline("creer un site ecommerce", sequential=False)
        self.assertEqual(shop["requirements"]["entity"], "produit")
        self.assertEqual(shop["website"]["kind"], "boutique")
        self.assertTrue(shop["website"]["features"]["cart"])
        self.assertGreaterEqual(shop["result"]["quality"]["score"], 95)
        # 3 tests de commande exécutés (total serveur, entrées invalides, jeton admin) et tous réussis
        self.assertEqual(shop["test_report"]["skipped"], 4)
        self.assertEqual(shop["test_report"]["passed"], shop["test_report"]["total"])
        self.assertEqual(shop["security_report"]["findings"], [])
        self.assertIn("ADMIN_TOKEN", shop["files"]["docker-compose.yml"])
        self.assertNotIn("COPY model.json .", snap["files"]["Dockerfile"])
        self.assertGreaterEqual(res["quality"]["score"], 95)
        self.assertEqual(snap["test_report"]["passed"], snap["test_report"]["total"])
        self.assertEqual(snap["security_report"]["findings"], [])


if __name__ == "__main__":
    unittest.main()
