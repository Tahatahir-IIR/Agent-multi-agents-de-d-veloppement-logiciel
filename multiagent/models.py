"""Petits modèles ML et NLP intégrés (pure Python, zéro dépendance externe)."""
from __future__ import annotations

import json
import math
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path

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
    "sa ses son sur un une vos votre the of for and with "
    "api app application base bord creer donnees faire gerer gestion gestionnaire interface liste logiciel "
    "management microservice outil plateforme programme service site suivi suivre systeme system tableau web".split()
)


class SmallTextClassifier:
    """Classificateur de texte léger TF-IDF + Naive Bayes multinomial."""

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.idf: dict[str, float] = {}
        self.classes: list[str] = []
        self.class_log_prior: dict[str, float] = {}
        self.feature_log_prob: dict[str, dict[str, float]] = {}
        self.unk_log_prob: dict[str, float] = {}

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
        padded = f" {norm} "
        for n in (3, 4):
            for i in range(len(padded) - n + 1):
                gram = padded[i:i + n]
                if gram.strip():
                    feats[f"c{n}:{gram}"] += 1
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
        self.idf = {k: math.log((n_docs + 1.0) / (freq + 1.0)) + 1.0 for k, freq in df.items()}
        vocab = list(self.idf.keys())
        v_size = max(1, len(vocab))

        class_counts: Counter = Counter(labels)
        self.classes = sorted(class_counts.keys())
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
            self.feature_log_prob[c] = {
                k: math.log((class_weights[c][k] + self.alpha) / denom)
                for k in vocab
            }
        return self

    def word_classes(self, word: str) -> set[str]:
        """Classes dont le corpus d'entraînement contient ce mot (au singulier ou au pluriel)."""
        variants = {f"w:{word}", f"w:{word}s", f"w:{word.rstrip('s')}"}
        return {
            c for c in self.classes
            if any(self.feature_log_prob[c].get(v, self.unk_log_prob[c]) > self.unk_log_prob[c] for v in variants)
        }

    def evidence(self, text: str, max_classes: int = 2) -> set[str]:
        """Classes appuyées par un mot métier de la demande, présent dans au plus `max_classes` classes.

        Naive Bayes choisit toujours une classe, même pour un sujet inconnu : ce contrôle évite
        de ranger « Application météo » dans l'un des domaines connus.
        """
        found: set[str] = set()
        for word in self._normalize(text).split():
            classes = set() if word in GENERIC_WORDS else self.word_classes(word)
            if len(classes) <= max_classes:
                found |= classes
        return found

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


def build_domain_classifier() -> SmallTextClassifier:
    """Construit et entraîne le classificateur NLP de domaines métier."""
    samples: list[tuple[str, str]] = [
        # etudiant
        ("Créer une API de gestion des étudiants", "etudiant"),
        ("Application pour suivre les notes et absences des élèves", "etudiant"),
        ("Plateforme universitaire de scolarité et examens", "etudiant"),
        ("Suivi académique des lycéens, bulletins et filières", "etudiant"),
        ("API pour consulter le dossier étudiant et ses résultats", "etudiant"),
        ("Prédire la réussite scolaire et la note finale d'un élève", "etudiant"),
        ("Gestion des inscriptions à l'université et campus", "etudiant"),
        ("Student performance tracker with grades and GPA", "etudiant"),
        ("Système de gestion des cours et des apprenants", "etudiant"),
        ("Base de données des étudiants d'une école d'ingénieurs", "etudiant"),
        ("Enregistrer les absences et moyennes trimestrielles", "etudiant"),
        # livre
        ("Créer une API de gestion des livres", "livre"),
        ("Catalogue de bibliothèque pour gérer des ouvrages", "livre"),
        ("Application de médiathèque avec auteurs et ISBN", "livre"),
        ("Suivi des lectures, romans et emprunts de bibliothèque", "livre"),
        ("Base documentaire de livres anciens et éditeurs", "livre"),
        ("Library books management API with author and year", "livre"),
        ("Librairie en ligne : référencer les parutions et romans", "livre"),
        ("Inventaire des ouvrages disponibles en salle de lecture", "livre"),
        ("Gérer une collection personnelle de livres et bandes dessinées", "livre"),
        ("Registre des publications littéraires et bibliographies", "livre"),
        ("API pour cataloguer des livres par titre et auteur", "livre"),
        # produit
        ("Créer une API de gestion des produits", "produit"),
        ("Boutique e-commerce pour vendre des articles", "produit"),
        ("Gestion d'inventaire, stock et prix du catalogue", "produit"),
        ("Suivi des marchandises et fournisseurs en entrepôt", "produit"),
        ("Catalogue commercial avec tarifs en centimes et références", "produit"),
        ("Store inventory and product pricing microservice", "produit"),
        ("Plateforme de vente en ligne pour articles et promotions", "produit"),
        ("Gérer le réapprovisionnement et les stocks d'un magasin", "produit"),
        ("API e-commerce des articles en rayon et fiches produit", "produit"),
        ("Suivi des commandes fournisseurs et prix unitaires", "produit"),
        ("Inventaire des produits vendus en boutique", "produit"),
        # tache
        ("Créer une API de gestion des tâches", "tache"),
        ("Application todo list et suivi de projet kanban", "tache"),
        ("Gestionnaire de tickets, priorités et deadlines", "tache"),
        ("Suivi d'avancement des sprints et backlog d'équipe", "tache"),
        ("Planificateur de tâches quotidiennes et échéances", "tache"),
        ("Task manager API with priorities and status", "tache"),
        ("Outil de suivi des incidents et tickets de support", "tache"),
        ("Tableau de bord des actions à réaliser et jalons", "tache"),
        ("Organiser les tâches d'un projet agile par statut", "tache"),
        ("Liste des choses à faire avec date limite", "tache"),
        ("Suivi des livrables et tickets techniques", "tache"),
        # employe
        ("Créer une API de gestion des employés", "employe"),
        ("Annuaire du personnel et gestion des ressources humaines", "employe"),
        ("Suivi des salariés, postes et départements RH", "employe"),
        ("Plateforme RH pour gérer l'équipe et les salaires", "employe"),
        ("Registre des collaborateurs et contrats de travail", "employe"),
        ("Staff directory and employee HR management API", "employe"),
        ("Gérer les effectifs de l'entreprise et les services", "employe"),
        ("Fiche salarié : poste, salaire et département", "employe"),
        ("Administration du personnel et organigramme interne", "employe"),
        ("Base des employés et managers d'une société", "employe"),
        ("Suivi des embauches et collaborateurs par équipe", "employe"),
    ]
    texts, labels = zip(*samples)
    return SmallTextClassifier(alpha=0.8).fit(list(texts), list(labels))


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
