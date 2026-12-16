# Agent multi-agents de développement logiciel

Plusieurs agents spécialisés collaborent, supervisés par un **orchestrateur**, pour produire un projet logiciel complet à partir d'une simple phrase : un **site web** adapté au domaine, son API REST, ses tests et ses fichiers de déploiement.

## Installation et exécution

Prérequis : Python 3.10+ (aucune dépendance, voir `requirements.txt`). Docker est optionnel.

```
git clone https://github.com/Tahatahir-IIR/Agent-multi-agents-de-d-veloppement-logiciel.git
cd Agent-multi-agents-de-d-veloppement-logiciel

python main.py "Créer une API de gestion des étudiants"                # vérification parallèle
python main.py --sequential "Créer une API de gestion des étudiants"   # pour comparer
python -m unittest discover -s tests -v                                # tests du système
```

Ou depuis le navigateur, avec le **studio web** :

```
python studio.py               # ouvre http://127.0.0.1:8765
```

Le studio offre une zone de saisie pour décrire le projet, suit les sept agents en direct (journal et étapes, retours en arrière compris) et affiche le score. Il liste les projets déjà générés, ouvre leur rapport et démarre leur site sur un port libre en un clic. Il n'écoute que sur la machine locale.

Le projet généré se trouve dans `output/<demande>/` et le rapport interactif dans `output/<demande>/rapport.html`. Chaque exécution régénère entièrement ce dossier.

Lancer le site généré, puis ouvrir http://localhost:8000 (site), `/admin` (administration) ou `/<ressource>` (API JSON) :

```
cd output/creer_une_api_de_gestion_des_etudiants
python app.py                  # en local
docker compose up --build      # ou en conteneur
```

### Sites générés

L'Architecte choisit le type de site selon le domaine détecté ; un seul moteur JavaScript (`site.js`) l'affiche à partir de sa spécification.

| Demande (exemple) | Site | Fonctionnalités |
|---|---|---|
| « creer un site ecommerce » | Boutique | Catalogue, recherche, tri par prix, panier, commande (total recalculé par le serveur) |
| « Catalogue de bibliothèque pour ouvrages » | Catalogue | Recherche par titre ou auteur, tri par année |
| « Gestion de projet kanban » | Tableau kanban | Colonnes par statut, ajout de tâches, changement de statut |
| « Gérer les salariés de mon entreprise » | Annuaire | Fiches, filtre par département (salaires non affichés) |
| « Créer une API de gestion des étudiants » | Espace scolarité | 649 élèves, filtres, moyenne et taux de réussite, prédiction ML |
| Autre sujet (« … gestion des voitures ») | Liste | Recherche et ajout |

Chaque site a une page d'administration (`/admin`) et démarre avec des données de démonstration (`seed.json`, désactivable avec `SEED=0`). Pour une boutique, la liste des commandes exige le jeton `ADMIN_TOKEN` (généré et affiché au démarrage s'il n'est pas fourni). Les pages n'ont aucun script en ligne : le serveur envoie une politique CSP stricte (`default-src 'self'`).

Limites : un site gère une seule entité (pas de comptes clients ni de paiement en ligne) et les opérations d'ajout, modification et suppression de l'API ne sont pas protégées par authentification.

## Architecture

```
                   ┌────────────────────────── Orchestrateur ──────────────────────────┐
                                                             ┌─► Testeur  ──┐
 Demande ──► Analyste ─► DataScientist ─► Architecte ─► Développeur         ├─► DevOps ──► Livrable + score
                                           ▲                 └─► Sécurité ──┘
                                           └───────────── REWORK (consolidé) ─┘
                         Mémoire partagée (blackboard thread-safe) : besoins, modèle ML, rapports
```

| Agent | Rôle | Produit |
|---|---|---|
| Analyste | Détecte le domaine par NLP, déduit l'entité, les champs et les user stories | `requirements` |
| DataScientist | Entraîne et évalue un petit modèle ML sur le dataset tabulaire (si présent) | `model.json`, `ml_model` |
| Architecte | Type et spécification du site web, architecture en couches, endpoints REST (+ `/predict`, `/model`, `/commandes`), fichiers | `architecture` |
| Développeur | Écrit `app.py` incrémentalement, le site (`site/`) et les données de démonstration ; interprète les retours par NLP | `app.py`, `site/`, `seed.json` |
| Testeur | Génère les tests CRUD, validation, dataset, inférence ML, pages du site et commandes, puis **les exécute** | `tests/`, `test_report` |
| Sécurité | Audit statique (injection SQL, eval, pickle, secrets, DoS, validation, XSS, CSP, jeton des commandes, `model.json`) | `security_report` |
| DevOps | Dockerfile non-root + healthcheck (site, `seed.json` et `model.json` inclus), compose, CI | fichiers de déploiement |

## Petits modèles intégrés (pure Python, zéro dépendance)

1. **`TabularMLModel`** (`multiagent/models.py`) — entraîné automatiquement par l'agent **DataScientist** lorsqu'un dataset tabulaire possède une colonne cible (`data/etudiants.json` → `note_finale`) :
   - **Régression Ridge** (prédiction de la note finale) + **Régression Logistique L2** (probabilité de réussite ≥ 10/20 et mention).
   - Évaluation hold-out 80/20 **et** validation croisée 5-fold (encodeur ajusté dans chaque pli pour éviter toute fuite de données).
   - Sérialisé dans `model.json` et exposé par l'API générée via `POST /<ressource>/predict` et `GET /<ressource>/model`.
2. **`SmallTextClassifier`** (`multiagent/models.py`) — classificateur TF-IDF + Naive Bayes multinomial (unigrammes, bigrammes et n-grammes de caractères) :
   - Utilisé par l'**Analyste** pour reconnaître le domaine métier même sur des demandes libres (ex. *« Catalogue de bibliothèque pour ouvrages »* → `livre`).
   - Utilisé par le **Développeur** pour associer les messages d'échec aux capacités à activer (`validation`, `body_limit`).

## Points clés

- **Exécution parallèle** : `(Testeur, Sécurité)` s'exécutent en parallèle via `ThreadPoolExecutor` sur une `SharedMemory` thread-safe ; leurs retours sont consolidés en **1 seul cycle de REWORK** (contre 2 en mode `--sequential`).
- **Rôles clairs** : chaque agent hérite de `Agent` et implémente `run(memory, feedback)` (`multiagent/agents.py`).
- **Protocole de communication** : messages typés `TASK / RESULT / REWORK` (`Message`, `AgentResult` dans `multiagent/core.py`).
- **Mémoire partagée** : `SharedMemory` (blackboard), sauvegardée dans `memory.json`.
- **Évaluation de la qualité** : score /100 (tests, sécurité, performance du modèle ML, couverture des besoins, déploiement, efficacité).

## Dataset

[UCI Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance) (Cortez & Silva, 2008, CC BY 4.0) : 649 étudiants réels, dans `data/` (voir `data/README.md`).

- L'**Analyste** déduit le modèle des données : types, bornes (`age` 15..22, `note_finale` 0..19…) et valeurs autorisées (`sexe ∈ {F, M}`).
- Le **DataScientist** entraîne `TabularMLModel` sur les 649 étudiants pour prédire `note_finale` (`R² ≈ 0.80`, `CV R² ≈ 0.85`, exactitude de réussite `≈ 94 %`).
- Le **Testeur** utilise de vrais étudiants comme données de test, vérifie l'import des 649 lignes et teste les endpoints `/predict` et `/model`.
- Sans dataset pour une entité, l'Analyste utilise le classificateur NLP + sa connaissance métier intégrée.

## Exemple d'exécution

1. Analyste (NLP + UCI 649 lignes) → **DataScientist** (`model.json` : Ridge R² ≈ 0.80, Logistique ≈ 94 %) → Architecte (site « scolarité », 9 endpoints dont 2 pages)
2. Développeur v1 (MVP CRUD + ML + site) → **Testeur || Sécurité (en parallèle)** : échec validation + absence `MAX_BODY` → **1 seul REWORK consolidé**
3. Développeur v2 (+ validation + `MAX_BODY`) → Testeur 17/17 OK || Sécurité 13/13 contrôles OK → DevOps → **score ≥ 97/100**

## Suite prévue

- Brancher un connecteur optionnel vers un LLM externe tout en conservant le repli 100 % local.
- Plus de types de projets (front-end, CLI…).
- Persistance et comparaison multi-exécutions des métriques ML.
