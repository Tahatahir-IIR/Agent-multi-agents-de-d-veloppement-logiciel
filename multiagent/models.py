"""Petits modèles ML et NLP intégrés (pure Python, zéro dépendance externe)."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import re
import time
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REQUESTS_FILE = DATA_DIR / "demandes.csv"            # entraînement du modèle NLP de l'Analyste
REQUESTS_TEST_FILE = DATA_DIR / "demandes_test.csv"  # jeu de test rédigé à la main
EVALUATION_FILE = DATA_DIR / "evaluation_nlp.json"
FREE_SUBJECT = "sujet_libre"   # présent dans le seul jeu de test : sujets que le modèle ne doit pas reconnaître
REQUEST_ALPHA = 1.0            # lissage de Laplace (la validation croisée ne départage pas 1 et 3)
ICF_FLOOR = 0.1                # poids plancher d'un trait présent dans toutes les classes
CHAR_WEIGHT = 0.5              # poids d'un n-gramme de caractères face à un mot entier (validation croisée)
KEYWORD_MIN_DOCS = 3           # un mot discriminant apparaît dans au moins 3 demandes de sa classe…
KEYWORD_MIN_SHARE = 0.6        # … qui représentent au moins 60 % de ses apparitions

# ---------------------------------------------------------------------------
# Petit modèle NLP : TF-IDF + Naive Bayes multinomial (unigrammes, bigrammes, n-grammes de caractères)
# ---------------------------------------------------------------------------

DOMAIN_PLURALS: dict[str, str] = {
    "etudiant": "etudiants",
    "livre": "livres",
    "produit": "produits",
    "tache": "taches",
    "employe": "employes",
}

DOMAIN_SYNONYMS: dict[str, str] = {
    "etudiant": "etudiant",
    "etudiante": "etudiant",
    "eleve": "etudiant",
    "apprenant": "etudiant",
    "student": "etudiant",
    "livre": "livre",
    "ouvrage": "livre",
    "roman": "livre",
    "bouquin": "livre",
    "book": "livre",
    "produit": "produit",
    "article": "produit",
    "marchandise": "produit",
    "product": "produit",
    "tache": "tache",
    "todo": "tache",
    "ticket": "tache",
    "task": "tache",
    "employe": "employe",
    "employes": "employe",
    "salarie": "employe",
    "collaborateur": "employe",
    "personnel": "employe",
    "ressources_humaines": "employe",
    "membre": "employe",
    "employee": "employe",
}


# Mots sans valeur métier : articles, prépositions et vocabulaire logiciel générique.
GENERIC_WORDS: frozenset[str] = frozenset(
    "a au aux avec ce ces cette d dans de des du en et l la le les leur leurs ma mes mon nos notre ou par pour "
    "sa ses son sur un une vos votre the of for and with an to my "
    "ami amis comme date jour lieu nom qui statut temps titre "
    "api app application base bord creer donnees faire gerer gestion gestionnaire interface liste logiciel "
    "management microservice outil plateforme programme service site suivi suivre systeme system tableau web".split()
)


def stem_of(word: str) -> str:
    """Racine grossière : « animaux » -> « animal », « voitures » -> « voiture »."""
    if len(word) > 4 and word.endswith("aux"):
        return word[:-3] + "al"
    return word[:-1] if len(word) > 3 and word[-1] in "sx" else word


_GENERIC_STEMS = frozenset(GENERIC_WORDS | {stem_of(w) for w in GENERIC_WORDS})
# Déterminants pluriels : le nom qui suit désigne la collection à gérer (« gestion des factures »).
PLURAL_DETERMINERS = frozenset("des les mes nos ses vos leurs ces".split())
# Mots qui annoncent explicitement des données à gérer.
MANAGE_WORDS = frozenset(
    "gestion gerer gere suivi suivre lister liste catalogue annuaire inventaire registre repertoire "
    "enregistrer stocker crud collection administrer organiser carnet".split()
)


class SmallTextClassifier:
    """Classificateur de texte léger : Naive Bayes multinomial sur des traits pondérés TF-IDF-ICF."""

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.idf: dict[str, float] = {}
        self.classes: list[str] = []
        self.class_log_prior: dict[str, float] = {}
        self.feature_log_prob: dict[str, dict[str, float]] = {}
        self.unk_log_prob: dict[str, float] = {}
        self.keywords: dict[str, str] = {}

    @staticmethod
    def _normalize(text: str) -> str:
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        text = text.lower()
        text = re.sub(r"(?<=[a-z0-9])-(?=[a-z0-9])", "", text)  # « e-commerce » = « ecommerce »
        text = re.sub(r"[^a-z0-9]+", " ", text)
        return re.sub(r"\s+", " ", text).strip()

    @classmethod
    def _featurize(cls, text: str) -> Counter:
        norm = cls._normalize(text)
        if not norm:
            return Counter()
        words = [w for w in norm.split(" ") if len(w) >= 2]
        feats: Counter = Counter()
        for w in words:
            feats[f"w:{w}"] += 1
        for i in range(len(words) - 1):
            feats[f"b:{words[i]}_{words[i + 1]}"] += 1
        for w in words:  # n-grammes de caractères à l'intérieur de chaque mot (tolère fautes et pluriels)
            padded = f" {w} "
            for n in (3, 4):
                for i in range(len(padded) - n + 1):
                    feats[f"c{n}:{padded[i:i + n]}"] += 1
        return feats

    def fit(self, texts: list[str], labels: list[str]) -> SmallTextClassifier:
        if not texts or len(texts) != len(labels):
            raise ValueError("texts et labels doivent être non vides et de même longueur")
        n_docs = len(texts)
        doc_feats = [self._featurize(t) for t in texts]

        df: Counter = Counter()
        for fc in doc_feats:
            for k in fc:
                df[k] += 1
        class_counts: Counter = Counter(labels)
        self.classes = sorted(class_counts.keys())
        # Poids d'un trait = IDF (rareté dans les demandes) x ICF (rareté parmi les classes). Une tournure
        # présente dans presque toutes les classes (« créer un site pour… ») ne pèse presque plus rien ;
        # un mot propre à une classe (« voitures ») garde tout son poids. Les deux sont appris du corpus.
        seen_in: dict[str, set[str]] = {}
        for fc, lbl in zip(doc_feats, labels):
            for k in fc:
                seen_in.setdefault(k, set()).add(lbl)
        n_classes = len(self.classes)
        self.idf = {
            k: (math.log((n_docs + 1.0) / (freq + 1.0)) + 1.0)
               * (math.log((n_classes + 1.0) / (len(seen_in[k]) + 1.0)) + ICF_FLOOR)
               * (CHAR_WEIGHT if k[0] == "c" else 1.0)
            for k, freq in df.items()
        }
        v_size = max(1, len(self.idf))
        self.class_log_prior = {c: math.log(class_counts[c] / n_docs) for c in self.classes}

        class_weights: dict[str, Counter] = {c: Counter() for c in self.classes}
        class_totals: dict[str, float] = {c: 0.0 for c in self.classes}
        for fc, lbl in zip(doc_feats, labels):
            for k, count in fc.items():
                w = (1.0 + math.log(count)) * self.idf[k]
                class_weights[lbl][k] += w
                class_totals[lbl] += w

        self.feature_log_prob = {}
        self.unk_log_prob = {}
        for c in self.classes:
            denom = class_totals[c] + self.alpha * v_size
            self.unk_log_prob[c] = math.log(self.alpha / denom)
            # Stockage creux : un trait jamais vu dans la classe vaut exactement unk_log_prob (lissage seul).
            self.feature_log_prob[c] = {k: math.log((w + self.alpha) / denom) for k, w in class_weights[c].items()}
        self._learn_keywords(texts, labels)
        return self

    def _learn_keywords(self, texts: list[str], labels: list[str]) -> None:
        """Mots discriminants appris du corpus : ceux qui apparaissent surtout dans une seule classe."""
        per_word: dict[str, Counter] = {}
        for text, label in zip(texts, labels):
            for stem in {stem_of(w) for w in self._normalize(text).split()}:
                per_word.setdefault(stem, Counter())[label] += 1
        self.keywords = {}
        for stem, counts in per_word.items():
            if stem in _GENERIC_STEMS or len(stem) < 2 or stem.isdigit():
                continue
            label, docs = counts.most_common(1)[0]
            if docs >= KEYWORD_MIN_DOCS and docs / sum(counts.values()) >= KEYWORD_MIN_SHARE:
                self.keywords[stem] = label

    def support(self, text: str) -> dict[str, list[str]]:
        """Classes appuyées par un mot discriminant de la demande : {classe: [mots]}."""
        found: dict[str, list[str]] = {}
        for word in self._normalize(text).split():
            label = self.keywords.get(stem_of(word))
            if label and word not in found.setdefault(label, []):
                found[label].append(word)
        return found

    def decide(self, text: str) -> dict:
        """Prédiction avec abstention et priorité à la collection nommée.

        Naive Bayes choisit toujours une classe, même pour un sujet jamais vu. La décision n'est donc
        retenue que parmi les classes dont un mot discriminant (appris du corpus) figure dans la demande ;
        sinon « label » vaut None : le sujet est inconnu du modèle. Deux règles de lecture départagent
        les demandes qui nomment plusieurs choses :
        - la collection introduite par « des / les / mes » l'emporte sur le contexte
          (« Suivi des factures d'un garage » : des factures, pas des voitures) ;
        - une collection explicitement gérée mais inconnue reste un sujet libre
          (« Gestion des patients d'un cabinet médical » : des patients, pas des rendez-vous).
        """
        probs = self.predict_proba(text)
        top = max(probs, key=probs.get)
        support = self.support(text)
        words = self._normalize(text).split()
        named = [(words[i - 1], words[i]) for i in range(1, len(words))
                 if words[i - 1] in PLURAL_DETERMINERS and len(words[i]) >= 3 and words[i] not in GENERIC_WORDS]
        named_classes = {self.keywords[stem_of(w)] for _, w in named if stem_of(w) in self.keywords}
        managed_unknown = any(
            words[i - 2] in MANAGE_WORDS and words[i - 1] in PLURAL_DETERMINERS and words[i] == named[0][1]
            for i in range(2, len(words))) if named and not named_classes else False
        if named_classes:
            candidates = named_classes
        elif managed_unknown:
            candidates = set()
        else:
            candidates = set(support)
        label = max(candidates, key=probs.get) if candidates else None
        return {"label": label, "confidence": probs[label] if label else 0.0, "words": support.get(label, []),
                "top": top, "top_confidence": probs[top], "support": support,
                "rule": "collection nommée" if named_classes and len(support) > 1
                        else "collection inconnue" if managed_unknown and support else None}

    def predict_proba(self, text: str) -> dict[str, float]:
        if not self.classes:
            raise RuntimeError("Le modèle NLP doit être entraîné avant predict_proba")
        fc = self._featurize(text)
        scores: dict[str, float] = {}
        for c in self.classes:
            s = self.class_log_prior[c]
            flp = self.feature_log_prob[c]
            unk = self.unk_log_prob[c]
            for k, count in fc.items():
                if k in self.idf:
                    w = (1.0 + math.log(count)) * self.idf[k]
                    s += w * flp.get(k, unk)
            scores[c] = s
        max_s = max(scores.values())
        exps = {c: math.exp(s - max_s) for c, s in scores.items()}
        total = sum(exps.values()) or 1.0
        return {c: exps[c] / total for c in self.classes}

    def predict(self, text: str) -> tuple[str, float]:
        probs = self.predict_proba(text)
        best = max(probs, key=probs.get)
        return best, probs[best]

    def evaluate(self, texts: list[str], labels: list[str]) -> dict:
        correct = sum(1 for t, y in zip(texts, labels) if self.predict(t)[0] == y)
        total = len(labels)
        return {"accuracy": round(correct / total, 4) if total else 0.0, "correct": correct, "total": total}


def load_requests(path: Path | None = None) -> tuple[list[str], list[str]]:
    """Lit un fichier de demandes étiquetées (colonnes « texte » et « classe »)."""
    with (path or REQUESTS_FILE).open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [r["texte"] for r in rows], [r["classe"] for r in rows]


def train_request_model(texts: list[str], labels: list[str]) -> SmallTextClassifier:
    return SmallTextClassifier(alpha=REQUEST_ALPHA).fit(texts, labels)


@lru_cache(maxsize=1)
def build_domain_classifier() -> SmallTextClassifier:
    """Modèle NLP de l'Analyste, entraîné sur data/demandes.csv (une fois par processus)."""
    started = time.perf_counter()
    model = train_request_model(*load_requests())
    model.training = {"file": "data/" + REQUESTS_FILE.name, "requests": sum(1 for _ in load_requests()[0]),
                      "classes": len(model.classes), "keywords": len(model.keywords),
                      "seconds": round(time.perf_counter() - started, 2)}
    return model


def _stratified_folds(labels: list[str], folds: int, seed: int) -> list[list[int]]:
    """Répartit les indices en `folds` paquets qui respectent la proportion de chaque classe."""
    by_class: dict[str, list[int]] = {}
    for index, label in enumerate(labels):
        by_class.setdefault(label, []).append(index)
    rng = random.Random(seed)
    parts: list[list[int]] = [[] for _ in range(folds)]
    for label in sorted(by_class):
        indices = by_class[label]
        rng.shuffle(indices)
        for position, index in enumerate(indices):
            parts[position % folds].append(index)
    return parts


def _dataset_signature() -> str:
    """Empreinte des deux fichiers de demandes (indépendante des fins de ligne)."""
    digest = hashlib.sha256()
    for path in (REQUESTS_FILE, REQUESTS_TEST_FILE):
        for text, label in zip(*load_requests(path)):
            digest.update(f"{text}\t{label}\n".encode("utf-8"))
    return digest.hexdigest()[:16]


def evaluate_request_model(folds: int = 5, seed: int = 42) -> dict:
    """Évalue le modèle NLP de l'Analyste.

    - validation croisée stratifiée sur data/demandes.csv (le premier pli sert aussi de hold-out 80/20) ;
    - jeu de test data/demandes_test.csv, rédigé à la main et jamais vu à l'entraînement : exactitude du
      modèle seul, puis de la décision complète (avec abstention pour les sujets libres).
    """
    texts, labels = load_requests()
    parts = _stratified_folds(labels, folds, seed)
    scores: list[float] = []
    for held in parts:
        held_set = set(held)
        train = [i for i in range(len(texts)) if i not in held_set]
        model = train_request_model([texts[i] for i in train], [labels[i] for i in train])
        scores.append(model.evaluate([texts[i] for i in held], [labels[i] for i in held])["accuracy"])
    mean = sum(scores) / len(scores)
    std = math.sqrt(sum((s - mean) ** 2 for s in scores) / len(scores))

    model = build_domain_classifier()
    test_texts, test_labels = load_requests(REQUESTS_TEST_FILE)
    known = [(t, y) for t, y in zip(test_texts, test_labels) if y != FREE_SUBJECT]
    raw = model.evaluate([t for t, _ in known], [y for _, y in known])

    names = model.classes + [FREE_SUBJECT]
    matrix = {expected: {predicted: 0 for predicted in names} for expected in names}
    errors: list[dict] = []
    for text, expected in zip(test_texts, test_labels):
        decision = model.decide(text)
        predicted = decision["label"] or FREE_SUBJECT
        matrix[expected][predicted] += 1
        if predicted != expected:
            errors.append({"text": text, "expected": expected, "predicted": predicted})
    correct = sum(matrix[name][name] for name in names)
    per_class = {}
    for name in names:
        total = sum(matrix[name].values())
        claimed = sum(matrix[other][name] for other in names)
        per_class[name] = {"total": total, "correct": matrix[name][name],
                           "recall": round(matrix[name][name] / total, 3) if total else None,
                           "precision": round(matrix[name][name] / claimed, 3) if claimed else None}
    per_source = Counter()
    with REQUESTS_FILE.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            per_source[row.get("source") or "manuel"] += 1
    return {
        "signature": _dataset_signature(),
        "algorithm": "Naive Bayes multinomial, traits pondérés TF-IDF-ICF (mots, bigrammes, n-grammes de caractères)",
        "train": {"file": "data/" + REQUESTS_FILE.name, "requests": len(texts), "classes": len(model.classes),
                  "per_class": dict(sorted(Counter(labels).items())), "handwritten": per_source["manuel"],
                  "generated": per_source["genere"], "keywords": len(model.keywords)},
        "holdout": {"train": len(texts) - len(parts[0]), "test": len(parts[0]), "accuracy": scores[0]},
        "cv": {"folds": folds, "accuracy": round(mean, 4), "std": round(std, 4), "scores": scores},
        "test": {"file": "data/" + REQUESTS_TEST_FILE.name, "requests": len(test_texts), "known": raw["total"],
                 "free": len(test_texts) - raw["total"], "model_accuracy": raw["accuracy"], "model_correct": raw["correct"],
                 "decision_accuracy": round(correct / len(test_texts), 4), "decision_correct": correct,
                 "classes": names, "matrix": [[matrix[a][b] for b in names] for a in names],
                 "per_class": per_class, "errors": errors},
    }


def save_request_evaluation(evaluation: dict | None = None) -> dict:
    evaluation = evaluation or evaluate_request_model()
    EVALUATION_FILE.write_text(json.dumps(evaluation, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return evaluation


def request_evaluation() -> dict | None:
    """Évaluation enregistrée par « main.py --evaluation-nlp », si elle correspond encore aux données."""
    try:
        evaluation = json.loads(EVALUATION_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return evaluation if evaluation.get("signature") == _dataset_signature() else None


def evaluation_summary() -> dict | None:
    """Chiffres clés de l'évaluation enregistrée (None si elle est absente ou périmée)."""
    evaluation = request_evaluation()
    if not evaluation:
        return None
    test = evaluation["test"]
    return {"cv_accuracy": evaluation["cv"]["accuracy"], "cv_folds": evaluation["cv"]["folds"],
            "test_requests": test["requests"], "test_known": test["known"], "model_accuracy": test["model_accuracy"],
            "decision_accuracy": test["decision_accuracy"]}


def build_feedback_classifier() -> SmallTextClassifier:
    """Construit le classificateur NLP associant un retour à une capacité du Développeur."""
    samples: list[tuple[str, str]] = [
        # validation
        ("Échec test_missing_required_field_400 : comportement attendu (validation -> HTTP 400) non respecté", "validation"),
        ("Échec test_invalid_email_400 : comportement attendu (validation -> HTTP 400) non respecté", "validation"),
        ("Échec test_out_of_range_400 : comportement attendu (validation -> HTTP 400) non respecté", "validation"),
        ("Échec test_predict_invalid_400 : comportement attendu (validation -> HTTP 400) non respecté", "validation"),
        ("Aucune validation des entrées utilisateur", "validation"),
        ("Champ obligatoire manquant non rejeté avec le code 400", "validation"),
        ("Format d'email invalide accepté sans erreur", "validation"),
        ("Valeur hors plage min max non contrôlée", "validation"),
        ("Type incorrect dans le payload JSON : validation métier absente", "validation"),
        ("Missing required field or invalid input should return 400", "validation"),
        # body_limit
        ("Pas de limite de taille des requêtes (risque de DoS par corps volumineux)", "body_limit"),
        ("Risque de déni de service par payload trop volumineux", "body_limit"),
        ("Absence de MAX_BODY sur le serveur HTTP", "body_limit"),
        ("Corps de requête surdimensionné non bloqué par erreur 413", "body_limit"),
        ("Protection DoS manquante : limiter la taille des requêtes entrantes", "body_limit"),
        ("Saturation mémoire possible si le Content-Length est trop grand", "body_limit"),
        ("Payload too large not rejected with HTTP 413", "body_limit"),
        ("Vérifier la borne maximale en octets du corps de la requête", "body_limit"),
        ("Défense contre les requêtes volumineuses et attaques DoS", "body_limit"),
        ("Ajouter une limite maximale de taille pour les requêtes POST et PUT", "body_limit"),
    ]
    texts, labels = zip(*samples)
    return SmallTextClassifier(alpha=0.8).fit(list(texts), list(labels))


# ---------------------------------------------------------------------------
# Petit modèle ML tabulaire : Régression Ridge + Régression Logistique L2 + CV 5-fold
# ---------------------------------------------------------------------------

def _solve_linear(A: list[list[float]], b: list[float]) -> list[float]:
    """Résout Ax = b par élimination de Gauss avec pivot partiel."""
    n = len(b)
    mat = [list(row) + [float(b[i])] for i, row in enumerate(A)]
    for col in range(n):
        pivot_row = max(range(col, n), key=lambda r: abs(mat[r][col]))
        mat[col], mat[pivot_row] = mat[pivot_row], mat[col]
        pivot = mat[col][col]
        if abs(pivot) < 1e-12:
            pivot = 1e-12 if pivot >= 0 else -1e-12
        for j in range(col, n + 1):
            mat[col][j] /= pivot
        for r in range(n):
            if r == col:
                continue
            factor = mat[r][col]
            if factor != 0.0:
                for j in range(col, n + 1):
                    mat[r][j] -= factor * mat[col][j]
    return [mat[i][n] for i in range(n)]


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def mention_for_grade(grade: float, max_grade: float = 20.0) -> str:
    """Retourne la mention académique française associée à une note."""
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


class TabularMLModel:
    """Modèle ML léger (Ridge + Régression Logistique L2) sur données tabulaires."""

    def __init__(self):
        self.target: str = ""
        self.pass_threshold: float = 10.0
        self.target_min: float = 0.0
        self.target_max: float = 20.0
        self.feature_fields: list[dict] = []
        self.encoder: dict = {}
        self.ridge_weights: list[float] = []
        self.logistic_weights: list[float] = []
        self.metrics: dict = {}
        self.top_features: list[dict] = []
        self.n_samples: int = 0

    @staticmethod
    def _fit_encoder(rows: list[dict], feature_fields: list[dict]) -> dict:
        num_stats: dict[str, dict[str, float]] = {}
        cat_values: dict[str, list[str]] = {}
        feature_names: list[str] = []

        for f in feature_fields:
            col = f["name"]
            if f["type"] == "int":
                vals = [float(r[col]) for r in rows if col in r and isinstance(r[col], (int, float))]
                mean = sum(vals) / len(vals) if vals else 0.0
                var = sum((v - mean) ** 2 for v in vals) / len(vals) if vals else 1.0
                std = math.sqrt(var)
                if std < 1e-9:
                    std = 1.0
                num_stats[col] = {"mean": mean, "std": std}
                feature_names.append(col)
            else:
                distinct = sorted({str(r[col]) for r in rows if col in r and r[col] is not None})
                cat_values[col] = distinct
                for val in distinct:
                    feature_names.append(f"{col}={val}")

        return {
            "order": [{"name": f["name"], "type": f["type"]} for f in feature_fields],
            "num_stats": num_stats,
            "cat_values": cat_values,
            "feature_names": feature_names,
        }

    @staticmethod
    def _encode_row(row: dict, encoder: dict) -> list[float]:
        vec = [1.0]  # terme de biais
        num_stats = encoder["num_stats"]
        cat_values = encoder["cat_values"]
        for spec in encoder["order"]:
            col = spec["name"]
            if spec["type"] == "int":
                st = num_stats[col]
                raw = row.get(col)
                if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                    vec.append((float(raw) - st["mean"]) / st["std"])
                else:
                    vec.append(0.0)
            else:
                raw = str(row.get(col, ""))
                for val in cat_values[col]:
                    vec.append(1.0 if raw == val else 0.0)
        return vec

    @staticmethod
    def _fit_ridge(X: list[list[float]], y: list[float], alpha: float = 1.0) -> list[float]:
        d = len(X[0])
        XtX = [[0.0] * d for _ in range(d)]
        Xty = [0.0] * d
        for xi, yi in zip(X, y):
            for j in range(d):
                xj = xi[j]
                if xj == 0.0:
                    continue
                Xty[j] += xj * yi
                for k in range(j, d):
                    XtX[j][k] += xj * xi[k]
        for j in range(d):
            for k in range(j):
                XtX[j][k] = XtX[k][j]
            if j >= 1:
                XtX[j][j] += alpha
        return _solve_linear(XtX, Xty)

    @staticmethod
    def _fit_logistic(
        X: list[list[float]], y_bin: list[int], lr: float = 0.2, epochs: int = 400, reg: float = 0.05
    ) -> list[float]:
        n = len(X)
        d = len(X[0])
        w = [0.0] * d
        for _ in range(epochs):
            grad = [0.0] * d
            for xi, yi in zip(X, y_bin):
                p = _sigmoid(_dot(w, xi))
                err = p - yi
                for j in range(d):
                    if xi[j] != 0.0:
                        grad[j] += err * xi[j]
            for j in range(d):
                g = grad[j] / n + (reg * w[j] if j >= 1 else 0.0)
                w[j] -= lr * g
        return w

    @staticmethod
    def _regression_metrics(y_true: list[float], y_pred: list[float]) -> dict:
        n = len(y_true)
        mae = sum(abs(yt - yp) for yt, yp in zip(y_true, y_pred)) / n
        mse = sum((yt - yp) ** 2 for yt, yp in zip(y_true, y_pred)) / n
        rmse = math.sqrt(mse)
        mean_y = sum(y_true) / n
        ss_tot = sum((yt - mean_y) ** 2 for yt in y_true)
        r2 = 1.0 - (sum((yt - yp) ** 2 for yt, yp in zip(y_true, y_pred)) / ss_tot) if ss_tot > 1e-12 else 0.0
        return {"mae": round(mae, 4), "rmse": round(rmse, 4), "r2": round(r2, 4)}

    @staticmethod
    def _classification_metrics(y_true: list[int], y_prob: list[float]) -> dict:
        tp = tn = fp = fn = 0
        for yt, p in zip(y_true, y_prob):
            yp = 1 if p >= 0.5 else 0
            if yt == 1 and yp == 1:
                tp += 1
            elif yt == 0 and yp == 0:
                tn += 1
            elif yt == 0 and yp == 1:
                fp += 1
            else:
                fn += 1
        total = len(y_true) or 1
        acc = (tp + tn) / total
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        return {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
        }

    def _clamp(self, value: float) -> float:
        return max(self.target_min, min(self.target_max, value))

    def fit(
        self,
        rows: list[dict],
        fields: list[dict],
        target: str,
        pass_threshold: float = 10.0,
        seed: int = 42,
        ridge_alpha: float = 1.0,
    ) -> dict:
        if not rows:
            raise ValueError("Dataset vide : impossible d'entraîner TabularMLModel")
        self.target = target
        self.pass_threshold = float(pass_threshold)
        self.n_samples = len(rows)

        target_field = next((f for f in fields if f["name"] == target), {})
        y_all = [float(r[target]) for r in rows]
        self.target_min = float(target_field.get("min", min(y_all)))
        self.target_max = float(target_field.get("max", max(y_all)))
        if self.target_max <= 20.0:
            self.target_max = 20.0
            self.target_min = min(self.target_min, 0.0)

        self.feature_fields = [dict(f) for f in fields if f["name"] in rows[0] and f["name"] != target]

        indices = list(range(len(rows)))
        random.Random(seed).shuffle(indices)
        shuffled = [rows[i] for i in indices]

        test_size = max(1, round(0.2 * len(shuffled)))
        train_rows = shuffled[:-test_size]
        test_rows = shuffled[-test_size:]

        # 1) Évaluation hold-out (80/20) : encodeur ajusté uniquement sur train_rows
        split_enc = self._fit_encoder(train_rows, self.feature_fields)
        X_train = [self._encode_row(r, split_enc) for r in train_rows]
        y_train = [float(r[target]) for r in train_rows]
        y_train_bin = [1 if y >= self.pass_threshold else 0 for y in y_train]

        X_test = [self._encode_row(r, split_enc) for r in test_rows]
        y_test = [float(r[target]) for r in test_rows]
        y_test_bin = [1 if y >= self.pass_threshold else 0 for y in y_test]

        split_ridge = self._fit_ridge(X_train, y_train, alpha=ridge_alpha)
        split_log = self._fit_logistic(X_train, y_train_bin)

        y_pred = [self._clamp(_dot(split_ridge, x)) for x in X_test]
        y_prob = [_sigmoid(_dot(split_log, x)) for x in X_test]

        reg_metrics = self._regression_metrics(y_test, y_pred)
        clf_metrics = self._classification_metrics(y_test_bin, y_prob)

        # 2) Validation croisée 5-fold sur le jeu complet (encodeur dans chaque pli)
        k_folds = min(5, len(shuffled))
        cv_y_true: list[float] = []
        cv_y_pred: list[float] = []
        cv_bin_true: list[int] = []
        cv_bin_prob: list[float] = []
        for fold in range(k_folds):
            val_fold = [r for idx, r in enumerate(shuffled) if idx % k_folds == fold]
            tr_fold = [r for idx, r in enumerate(shuffled) if idx % k_folds != fold]
            f_enc = self._fit_encoder(tr_fold, self.feature_fields)
            f_X_tr = [self._encode_row(r, f_enc) for r in tr_fold]
            f_y_tr = [float(r[target]) for r in tr_fold]
            f_b_tr = [1 if y >= self.pass_threshold else 0 for y in f_y_tr]
            f_ridge = self._fit_ridge(f_X_tr, f_y_tr, alpha=ridge_alpha)
            f_log = self._fit_logistic(f_X_tr, f_b_tr)
            f_X_val = [self._encode_row(r, f_enc) for r in val_fold]
            for x, r in zip(f_X_val, val_fold):
                yt = float(r[target])
                cv_y_true.append(yt)
                cv_y_pred.append(self._clamp(_dot(f_ridge, x)))
                cv_bin_true.append(1 if yt >= self.pass_threshold else 0)
                cv_bin_prob.append(_sigmoid(_dot(f_log, x)))

        cv_reg = self._regression_metrics(cv_y_true, cv_y_pred)
        cv_clf = self._classification_metrics(cv_bin_true, cv_bin_prob)

        # 3) Ré-entraînement final sur 100 % des données pour le déploiement
        self.encoder = self._fit_encoder(rows, self.feature_fields)
        X_full = [self._encode_row(r, self.encoder) for r in rows]
        y_full = [float(r[target]) for r in rows]
        y_full_bin = [1 if y >= self.pass_threshold else 0 for y in y_full]
        self.ridge_weights = self._fit_ridge(X_full, y_full, alpha=ridge_alpha)
        self.logistic_weights = self._fit_logistic(X_full, y_full_bin)

        named_weights = [
            {"feature": name, "weight": round(w, 4)}
            for name, w in zip(self.encoder["feature_names"], self.ridge_weights[1:])
        ]
        named_weights.sort(key=lambda item: abs(item["weight"]), reverse=True)
        self.top_features = named_weights[:5]

        self.metrics = {
            "train_size": len(train_rows),
            "test_size": len(test_rows),
            "regression": reg_metrics,
            "classification": clf_metrics,
            "cv": {
                "folds": k_folds,
                "mae": cv_reg["mae"],
                "rmse": cv_reg["rmse"],
                "r2": cv_reg["r2"],
                "accuracy": cv_clf["accuracy"],
                "f1": cv_clf["f1"],
            },
        }
        return self.summary()

    def predict(self, sample: dict) -> dict:
        if not self.ridge_weights or not self.logistic_weights:
            raise RuntimeError("Le modèle ML doit être entraîné ou chargé avant predict")
        x = self._encode_row(sample, self.encoder)
        pred = round(self._clamp(_dot(self.ridge_weights, x)), 2)
        prob = round(_sigmoid(_dot(self.logistic_weights, x)), 4)
        return {
            "target": self.target,
            "prediction": pred,
            f"{self.target}_predite": pred,
            "reussite": prob >= 0.5,
            "probabilite_reussite": prob,
            "mention": mention_for_grade(pred, self.target_max),
        }

    def summary(self) -> dict:
        return {
            "algorithm": "Ridge + Régression Logistique L2 (pure Python)",
            "target": self.target,
            "pass_threshold": self.pass_threshold,
            "target_min": self.target_min,
            "target_max": self.target_max,
            "n_samples": self.n_samples,
            "feature_fields": self.feature_fields,
            "metrics": self.metrics,
            "top_features": self.top_features,
        }

    def to_dict(self) -> dict:
        return {
            **self.summary(),
            "encoder": self.encoder,
            "ridge_weights": self.ridge_weights,
            "logistic_weights": self.logistic_weights,
        }

    @classmethod
    def from_dict(cls, data: dict) -> TabularMLModel:
        m = cls()
        m.target = data["target"]
        m.pass_threshold = float(data["pass_threshold"])
        m.target_min = float(data["target_min"])
        m.target_max = float(data["target_max"])
        m.n_samples = int(data["n_samples"])
        m.feature_fields = list(data["feature_fields"])
        m.encoder = data["encoder"]
        m.ridge_weights = [float(w) for w in data["ridge_weights"]]
        m.logistic_weights = [float(w) for w in data["logistic_weights"]]
        m.metrics = data["metrics"]
        m.top_features = list(data["top_features"])
        return m

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> TabularMLModel:
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))
