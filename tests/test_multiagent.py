"""Suite de tests unitaires et d'intégration du système multi-agents."""
from __future__ import annotations

import importlib.util
import io
import json
import re
import socket
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

from multiagent import knowledge, report, website
from multiagent import templates as T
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
from multiagent import models
from multiagent.models import (
    TabularMLModel,
    build_domain_classifier,
    build_feedback_classifier,
)

ROOT = Path(__file__).resolve().parents[1]


def raw_post(port: int, path: str, body: bytes, length: int | None = None) -> int:
    """Envoie un POST brut (Content-Length libre) et retourne le code HTTP reçu."""
    head = f"POST {path} HTTP/1.1\r\nHost: localhost\r\nContent-Length: {len(body) if length is None else length}\r\n\r\n"
    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        sock.sendall(head.encode() + body)
        return int(sock.recv(64).split()[1])


def post_json(port: int, path: str, payload: dict) -> int:
    """POST JSON et retourne le code HTTP (réponse lue en entier)."""
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request) as response:
            response.read()
            return response.status
    except urllib.error.HTTPError as error:
        error.read()
        return error.code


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


class RequestDatasetTest(unittest.TestCase):
    """Dataset de demandes, entraînement et évaluation du modèle NLP de l'Analyste."""

    def test_dataset_integrity(self):
        texts, labels = models.load_requests()
        test_texts, test_labels = models.load_requests(models.REQUESTS_TEST_FILE)
        counts = {label: labels.count(label) for label in set(labels)}
        self.assertEqual(len(counts), 22)
        self.assertEqual(set(counts), set(models.DOMAIN_PLURALS) | set(knowledge.CATALOG) | {"jeu", "hors_perimetre"})
        self.assertGreaterEqual(min(counts.values()), 100, counts)
        self.assertEqual(set(test_labels), set(counts) | {models.FREE_SUBJECT})
        normalize = models.SmallTextClassifier._normalize
        self.assertFalse({normalize(t) for t in texts} & {normalize(t) for t in test_texts},
                         "une demande du jeu de test figure dans l'entraînement")
        self.assertEqual(len({normalize(t) for t in texts}), len(texts), "doublons dans le dataset")

        # Le fichier versionné est exactement celui que produit le script (tirage déterministe).
        spec = importlib.util.spec_from_file_location("generer_demandes", ROOT / "tools" / "generer_demandes.py")
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        rows = generator.build()
        self.assertEqual([r[0] for r in rows], texts)
        self.assertEqual([r[1] for r in rows], labels)

    def test_training_and_evaluation(self):
        model = build_domain_classifier()
        self.assertEqual((model.training["requests"], model.training["classes"]), (len(models.load_requests()[0]), 22))
        self.assertIs(build_domain_classifier(), model, "un seul entraînement par processus")

        evaluation = models.evaluate_request_model()
        self.assertGreaterEqual(evaluation["cv"]["accuracy"], 0.93)
        self.assertGreaterEqual(evaluation["test"]["model_accuracy"], 0.90)
        self.assertGreaterEqual(evaluation["test"]["decision_accuracy"], 0.88)
        size = len(evaluation["test"]["classes"])
        self.assertEqual(size, 23)
        self.assertEqual(sum(map(sum, evaluation["test"]["matrix"])), evaluation["test"]["requests"])
        # L'évaluation enregistrée (affichée par le rapport et le studio) correspond aux données actuelles.
        saved = models.request_evaluation()
        self.assertIsNotNone(saved, "relancer : python main.py --evaluation-nlp")
        self.assertEqual(saved["cv"], evaluation["cv"])
        self.assertEqual(saved["test"]["matrix"], evaluation["test"]["matrix"])

    def test_decision_abstains_on_unknown_subjects(self):
        model = build_domain_classifier()
        for request in ("Gestion des ruches d'un apiculteur", "Catalogue de timbres de collection", "site de voyage"):
            with self.subTest(request=request):
                decision = model.decide(request)
                self.assertIsNone(decision["label"])
                self.assertIn(decision["top"], model.classes, "Naive Bayes, lui, propose toujours une classe")
        named = model.decide("Suivi des factures d'un garage")
        self.assertEqual((named["label"], named["rule"]), ("facture", "collection nommée"))
        self.assertEqual(set(named["support"]), {"facture", "voiture"})
        self.assertEqual(model.decide("Gestion des patients d'un cabinet médical")["rule"], "collection inconnue")


class KnowledgeTest(unittest.TestCase):
    """Sujets du catalogue, champs décrits librement, mini-jeux et périmètre."""

    def test_subjects_beyond_the_five_domains(self):
        analyst = Analyst()
        for request, entity, resource, method in [
            ("Catalogue de films", "film", "films", "catalogue de sujets"),
            ("Site de réservation pour un restaurant", "reservation", "reservations", "catalogue de sujets"),
            ("site pour un restaurant", "plat", "plats", "catalogue de sujets"),
            ("inventaire du matériel informatique", "materiel", "materiels", "catalogue de sujets"),
            ("suivi de mes dépenses", "depense", "depenses", "catalogue de sujets"),
            ("gestion d'un hôtel", "chambre", "chambres", "catalogue de sujets"),
            ("creer un jeux video", "score", "scores", "mini-jeux"),
            ("site de quiz", "score", "scores", "mini-jeux"),
            ("site pour mes plantes avec nom, espèce et prix", "plante", "plantes", "extraction libre"),
            ("gestion des journaux", "journal", "journaux", "extraction libre"),
            # Deux sujets reconnus : le modèle arbitre (une boutique de jeux reste une boutique)…
            ("Boutique de jeux vidéo", "produit", "produits", "modèle NLP"),
            # … sauf si la demande nomme la collection à gérer (« des / les / mes … »).
            ("boutique pour mes clients", "client", "clients", "catalogue de sujets"),
            ("Suivi des factures d'un garage", "facture", "factures", "catalogue de sujets"),
            # Collection nommée mais inconnue du modèle : reprise telle quelle, pas rangée dans le contexte.
            ("Gestion des patients d'un cabinet médical", "patient", "patients", "extraction libre"),
            # Ni collection à gérer ni sujet connu : rien n'est inventé.
            ("site de voyage", "ressource", "ressources", "défaut"),
            ("clone de Netflix", "ressource", "ressources", "hors périmètre"),
        ]:
            with self.subTest(request=request):
                self.assertEqual(analyst.identify(request)[:3], (entity, resource, method))

    def test_described_fields(self):
        fields, head = knowledge.parse_fields("Gérer des voitures avec marque, modèle, année et prix")
        self.assertEqual(head, "Gérer des voitures")
        self.assertEqual([(f["name"], f["type"]) for f in fields],
                         [("marque", "str"), ("modele", "str"), ("annee", "int"), ("prix_centimes", "int")])
        self.assertEqual(fields[1]["label"], "Modèle")
        self.assertTrue(fields[0]["required"])

        fields, _ = knowledge.parse_fields("API de gestion des plantes (âge, nom, email du vendeur, date d'achat, disponible, statut)")
        by_name = {f["name"]: f for f in fields}
        self.assertEqual(fields[0]["name"], "nom", "le premier champ sert de titre : un texte")
        self.assertEqual(by_name["age"]["max"], 150)
        self.assertEqual(by_name["email_vendeur"]["type"], "email")
        self.assertEqual(by_name["date_achat"]["type"], "date")
        self.assertEqual(by_name["disponible"]["choices"], ["Oui", "Non"])
        self.assertEqual(by_name["statut"]["choices"], knowledge.STATUS_CHOICES)

        # Des fonctionnalités ou d'autres entités ne sont pas des champs ; un mot SQL réservé est renommé.
        for request in ("Boutique avec panier et paiement", "Site ecommerce avec produits et commandes",
                        "Créer une API de gestion des étudiants"):
            self.assertEqual(knowledge.parse_fields(request)[0], [], request)
        names = [f["name"] for f in knowledge.parse_fields("réservations avec nom, table et index")[0]]
        self.assertEqual(names, ["nom", "champ_table", "champ_index"])

        # Sujet connu : ses champs sont conservés, ceux de la demande s'y ajoutent sans doublon.
        merged = knowledge.merge_fields(knowledge.CATALOG["voiture"]["fields"],
                                        knowledge.parse_fields("voitures avec marque, prix et couleur")[0])
        self.assertEqual([f["name"] for f in merged][-2:], ["prix_centimes", "couleur"])
        self.assertEqual(len(merged), len(knowledge.CATALOG["voiture"]["fields"]) + 1)

    def test_scope_analysis(self):
        blocked = knowledge.analyse_scope("Application mobile de météo")
        self.assertEqual(len(blocked["blocking"]), 1)
        self.assertIn("application mobile", blocked["warnings"][0]["label"])
        self.assertEqual(knowledge.analyse_scope("Créer une API de gestion des étudiants"), {"blocking": [], "warnings": []})
        game = knowledge.analyse_scope("jeu Minecraft en 3D", game=True)
        self.assertEqual(len(game["warnings"]), 2)
        self.assertEqual(knowledge.game_spec("un quiz de culture générale")["default"], "quiz")
        self.assertEqual(knowledge.game_spec("créer un jeu vidéo")["default"], "esquive")
        for question in knowledge.QUIZ:
            self.assertEqual(len(question["choices"]), 4)
            self.assertIn(question["answer"], range(4))

    def test_catalog_sites_and_demo_rows_are_valid(self):
        """Chaque sujet du catalogue : site cohérent et données de démonstration acceptées par l'API générée."""
        for entity, item in knowledge.CATALOG.items():
            with self.subTest(entity=entity):
                fields = item["fields"]
                names = {f["name"] for f in fields}
                self.assertTrue(fields[0]["type"] == "str" and fields[0]["required"] and "choices" not in fields[0])
                self.assertTrue(all(re.fullmatch(r"[a-z][a-z0-9_]*", n) for n in names))
                requirements = {"entity": entity, "resource": item["plural"], "fields": fields}
                spec = website.design_website(requirements, None)
                self.assertEqual(len(spec["sort"]), len(item["site"]["sort"]), "chaque tri déclaré doit exister")
                for key in ("title_fields", "search", "filters", "meta", "columns"):
                    self.assertLessEqual(set(spec[key]), names, key)
                self.assertEqual(spec["features"]["cart"], item["site"]["kind"] == "boutique")
                # La validation est celle que le Développeur écrit dans app.py.
                scope = {"re": re, "datetime": datetime, "FIELDS": fields, "COLUMNS": [f["name"] for f in fields]}
                exec(T.VALIDATION_FULL.replace("\\\\", "\\"), scope)
                rows = website.seed_rows(requirements)
                self.assertGreaterEqual(len(rows), 6)
                for row in rows:
                    self.assertEqual(scope["validate"](row), [])
        self.assertEqual(len(knowledge.CATALOG), 15)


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
            if result["stopped"]:  # hors périmètre : aucun livrable à inspecter
                return {"result": result, "scope": memory.get("scope"), "requirements": memory.get("requirements"),
                        "files": {p.name for p in wd.iterdir()}}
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
        self.assertEqual(shop["test_report"]["skipped"], 5)
        self.assertNotIn("playDodge", shop["site"]["site.js"], "le moteur des mini-jeux n'est livré qu'aux sites de jeu")
        self.assertEqual(shop["test_report"]["passed"], shop["test_report"]["total"])
        self.assertEqual(shop["security_report"]["findings"], [])
        self.assertIn("ADMIN_TOKEN", shop["files"]["docker-compose.yml"])
        self.assertNotIn("COPY model.json .", snap["files"]["Dockerfile"])
        self.assertGreaterEqual(res["quality"]["score"], 95)
        self.assertEqual(snap["test_report"]["passed"], snap["test_report"]["total"])
        self.assertEqual(snap["security_report"]["findings"], [])

    def test_out_of_scope_request_stops_without_deliverable(self):
        for request in ("Application mobile de météo", "site de voyage"):
            with self.subTest(request=request):
                snap = self._run_pipeline(request)
                res = snap["result"]
                self.assertEqual(res["stopped"]["agent"], "Analyste")
                self.assertEqual((res["steps"], res["reworks"]), (1, 0))
                self.assertIsNone(res["quality"]["score"], "pas de livrable, donc pas de score")
                self.assertIsNone(snap["requirements"])
                self.assertEqual(snap["files"], {"memory.json"})
                self.assertFalse(snap["scope"]["in_scope"])
                self.assertTrue(snap["scope"]["reasons"] and snap["scope"]["suggestions"])

    def test_end_to_end_catalog_subject_with_described_fields(self):
        snap = self._run_pipeline("Gérer des voitures avec marque, modèle, année, prix et couleur")
        req = snap["requirements"]
        self.assertEqual((req["entity"], req["resource"], req["nlp"]["method"]), ("voiture", "voitures", "catalogue de sujets"))
        self.assertEqual([f["name"] for f in req["fields"]][-1], "couleur")
        self.assertEqual(req["understanding"]["level"], "élevée")
        self.assertEqual(snap["website"]["kind"], "vitrine")
        self.assertEqual(snap["website"]["price"], "prix_centimes")
        self.assertIn("couleur", snap["website"]["meta"])
        self.assertEqual(len(json.loads(snap["files"]["seed.json"])), 7)
        self.assertEqual(snap["test_report"]["passed"], snap["test_report"]["total"])
        self.assertEqual(snap["security_report"]["findings"], [])
        self.assertGreaterEqual(snap["result"]["quality"]["score"], 95)
        self.assertIn("Compréhension de la demande", snap["files"]["rapport.html"])

    def test_end_to_end_free_subject_with_dates_and_warnings(self):
        snap = self._run_pipeline("Application mobile pour gérer mes plantes avec nom, espèce, arrosage et date d'achat")
        req = snap["requirements"]
        self.assertEqual((req["entity"], req["resource"], req["nlp"]["method"]), ("plante", "plantes", "extraction libre"))
        self.assertEqual([(f["name"], f["type"]) for f in req["fields"]],
                         [("nom", "str"), ("espece", "str"), ("arrosage", "str"), ("date_achat", "date")])
        # Demande comprise, mais l'application mobile n'est pas générée : c'est dit, sans toucher au score.
        self.assertEqual(req["understanding"]["level"], "partielle")
        self.assertIn("application mobile", req["understanding"]["warnings"][0]["label"])
        self.assertEqual(snap["website"]["kind"], "liste")
        self.assertEqual(snap["website"]["entity_label"], ["plante", "plantes"])
        self.assertEqual(snap["website"]["form"][1]["label"], "Espèce")
        self.assertEqual(len(json.loads(snap["files"]["seed.json"])), 6)
        # 13 tests applicables, dont le refus d'une date impossible (30 février).
        self.assertEqual((snap["test_report"]["passed"], snap["test_report"]["total"]), (13, 13))
        self.assertIn("valid_date", snap["files"]["app.py"])
        self.assertGreaterEqual(snap["result"]["quality"]["score"], 95)

    def test_end_to_end_game_request(self):
        snap = self._run_pipeline("Créer un jeu vidéo")
        req = snap["requirements"]
        self.assertEqual((req["entity"], req["resource"], req["nlp"]["method"]), ("score", "scores", "mini-jeux"))
        self.assertEqual(snap["website"]["kind"], "jeu")
        self.assertTrue(snap["website"]["features"]["game"])
        self.assertEqual([g["id"] for g in snap["website"]["game"]["games"]], ["esquive", "memoire", "quiz", "reflexes"])
        for engine in ("playDodge", "playMemory", "playQuiz", "playReflex"):
            self.assertIn(engine, snap["site"]["site.js"])
        self.assertNotIn("__GAMES__", snap["site"]["site.js"])
        self.assertEqual(snap["test_report"]["passed"], snap["test_report"]["total"])
        self.assertEqual(snap["security_report"]["findings"], [], "les mini-jeux respectent les règles XSS et CSP")
        self.assertGreaterEqual(snap["result"]["quality"]["score"], 95)

        # Le site livré enregistre un score valide et refuse un score impossible.
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        tmp = Path(tmp_dir.name)
        (tmp / "app.py").write_text(snap["files"]["app.py"], encoding="utf-8")
        (tmp / "site").mkdir()
        for name, content in snap["site"].items():
            (tmp / "site" / name).write_text(content, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("generated_game", tmp / "app.py")
        app = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(app)
        server = app.make_server(0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as page:
                self.assertIn("Salle d&#x27;arcade", page.read().decode("utf-8"))
            self.assertEqual(post_json(port, "/scores", {"joueur": "Ada", "jeu": "Quiz", "points": 650}), 201)
            for bad in ({"joueur": "Ada", "jeu": "Quiz", "points": 10 ** 9}, {"joueur": "Ada", "jeu": "Inconnu", "points": 5}):
                self.assertEqual(post_json(port, "/scores", bad), 400)
        finally:
            server.shutdown()
            server.server_close()
            app.Handler.repo.conn.close()


if __name__ == "__main__":
    unittest.main()
