# Agent multi-agents de développement logiciel

Plusieurs agents spécialisés collaborent, supervisés par un **orchestrateur**, pour produire un projet logiciel complet à partir d'une simple phrase : un **site web** adapté au domaine, son API REST, ses tests et ses fichiers de déploiement.

Le système reconnaît 20 sujets (5 domaines entraînés et 15 sujets du catalogue), accepte tout autre sujet décrit par ses champs, génère une salle de mini-jeux quand on lui demande un jeu, et **refuse proprement** ce qu'il ne sait pas faire au lieu de livrer un projet hors sujet.

## Installation et exécution

Prérequis : Python 3.10+ (aucune dépendance, voir `requirements.txt`). Docker est optionnel.

```
git clone https://github.com/Tahatahir-IIR/Agent-multi-agents-de-d-veloppement-logiciel.git
cd Agent-multi-agents-de-d-veloppement-logiciel

python main.py "Créer une API de gestion des étudiants"                # vérification parallèle
python main.py --sequential "Créer une API de gestion des étudiants"   # pour comparer
python main.py "Gérer des voitures avec marque, modèle, année et prix"  # champs décrits dans la demande
python main.py "Créer un jeu vidéo"                                    # quatre mini-jeux et un classement
python main.py --capacites                                             # ce que le système sait faire, et ses limites
python main.py --evaluation-nlp                                        # évalue le modèle NLP de l'Analyste (matrice de confusion)
python tools/generer_demandes.py                                       # reconstruit le dataset de demandes
python -m unittest discover -s tests -v                                # tests du système (17 tests)
```

Ou depuis le navigateur, avec le **studio web** :

```
python studio.py               # ouvre http://127.0.0.1:8765
```

Le studio offre une zone de saisie pour décrire le projet, suit les sept agents en direct (journal et étapes, retours en arrière compris) et affiche le score ainsi que le niveau de compréhension de la demande. Un encart annonce ce qu'il sait générer et ses limites ; une demande hors périmètre affiche la raison du refus et des exemples qui fonctionnent. Il liste les projets déjà générés, ouvre leur rapport et démarre leur site sur un port libre en un clic. Il n'écoute que sur la machine locale.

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
| « Gérer des voitures avec marque, modèle, année et prix » | Vitrine | Fiches illustrées, filtres par carburant et marque, tri par prix |
| « Site de commande en ligne pour un restaurant » | Boutique | La carte, le panier et la commande |
| « Site de réservation pour un restaurant » | Tableau kanban | Demande en ligne, suivi « En attente → Confirmée → Terminée » |
| « Suivi des factures », « suivi de mes dépenses » | Registre | Tableau, filtres, total des montants |
| « Créer un jeu vidéo », « site de quiz » | Salle d'arcade | Esquive, Mémoire, Quiz, Réflexes ; scores enregistrés par l'API et classement |
| Autre sujet (« Gérer mes plantes avec nom, espèce et date d'achat ») | Liste | Champs repris de la demande, recherche et ajout |
| « Application mobile de météo » | Aucun | Arrêt à l'Analyste : raison du refus et exemples de demandes prises en charge |

#### Ce que l'Analyste comprend

Le sujet d'une demande est reconnu par un **modèle NLP entraîné sur 3 701 demandes étiquetées** (`data/demandes.csv`, 22 classes : les 20 sujets ci-dessous, les jeux et le hors périmètre). Voir « Dataset de demandes » plus bas.

1. **Cinq domaines dotés d'un site dédié** (étudiants, livres, produits, tâches, employés).
2. **Quinze sujets du catalogue** (`multiagent/knowledge.py`) : voitures, clients, films, recettes, événements, réservations, cours, factures, biens immobiliers, animaux, matériel, adhérents, chambres d'hôtel, plats de restaurant, dépenses. Chacun a ses champs typés, son site et ses données de démonstration.
3. **Champs décrits dans la demande** : « … avec marque, modèle, année et prix » ou « … (nom, espèce, date d'achat) ». Le type est déduit du nom : texte, entier borné (`âge`, `année`, `quantité`…), montant en centimes (`prix`, `tarif`, `montant`…), `email`, date `AAAA-MM-JJ`, oui/non (`disponible`…), statut (le site devient alors un tableau kanban). Pour un sujet connu, ces champs s'ajoutent aux siens.
4. **Demandes de jeu** : quatre mini-jeux originaux dans le navigateur (canvas 2D, sans bibliothèque), dont les scores passent par la même API validée que les autres sites.
5. **Périmètre** : si aucune collection de données n'est identifiée (« site de voyage ») ou si le modèle range la demande dans la classe « hors périmètre » (météo en temps réel, chatbot, streaming, logiciel système, site vitrine), le pipeline s'arrête sans livrable ni score.
6. **Sujet inconnu du modèle** (« Gérer des plantes… ») : le modèle s'abstient et l'Analyste reprend le nom de la collection tel quel, avec les champs décrits.

Le rapport et le studio affichent un indicateur **« Compréhension de la demande »** (élevée ou partielle), distinct du score : le score mesure la qualité technique du livrable, pas sa fidélité à la demande. Ce qui a été demandé mais non généré (application mobile, paiement, comptes, seconde entité…) y est listé.

Chaque site a une page d'administration (`/admin`) et démarre avec des données de démonstration (`seed.json`, désactivable avec `SEED=0`). Pour une boutique, la liste des commandes exige le jeton `ADMIN_TOKEN` (généré et affiché au démarrage s'il n'est pas fourni). Les pages n'ont aucun script en ligne : le serveur envoie une politique CSP stricte (`default-src 'self'`).

Limites : un site gère une seule entité (pas de comptes clients ni de paiement en ligne) et les opérations d'ajout, modification et suppression de l'API ne sont pas protégées par authentification. Le code vient de gabarits, sans modèle de langage : un sujet hors catalogue donne un site de gestion générique, pas une application sur mesure. Les scores des mini-jeux sont calculés dans le navigateur ; le serveur en vérifie le format et les bornes, pas la partie jouée. Le modèle ML n'existe que pour le domaine doté d'un dataset (étudiants).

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
| Analyste | Reconnaît le sujet avec un modèle NLP entraîné sur 3 701 demandes (22 classes), lit les champs décrits, évalue la compréhension, arrête le pipeline si la demande est hors périmètre | `requirements` ou `scope` |
| DataScientist | Entraîne et évalue un petit modèle ML sur le dataset tabulaire (si présent) | `model.json`, `ml_model` |
| Architecte | Type et spécification du site web, architecture en couches, endpoints REST (+ `/predict`, `/model`, `/commandes`), fichiers | `architecture` |
| Développeur | Écrit `app.py` incrémentalement, le site (`site/`) et les données de démonstration ; interprète les retours par NLP | `app.py`, `site/`, `seed.json` |
| Testeur | Génère 21 tests (CRUD, validation dont dates, dataset, inférence ML, pages du site, commandes), **exécute** ceux qui s'appliquent | `tests/`, `test_report` |
| Sécurité | Audit statique (injection SQL, eval, pickle, secrets, DoS, validation, XSS, CSP, jeton des commandes, `model.json`) | `security_report` |
| DevOps | Dockerfile non-root + healthcheck (site, `seed.json` et `model.json` inclus), compose, CI | fichiers de déploiement |

## Petits modèles intégrés (pure Python, zéro dépendance)

1. **`TabularMLModel`** (`multiagent/models.py`) — entraîné automatiquement par l'agent **DataScientist** lorsqu'un dataset tabulaire possède une colonne cible (`data/etudiants.json` → `note_finale`) :
   - **Régression Ridge** (prédiction de la note finale) + **Régression Logistique L2** (probabilité de réussite ≥ 10/20 et mention).
   - Évaluation hold-out 80/20 **et** validation croisée 5-fold (encodeur ajusté dans chaque pli pour éviter toute fuite de données).
   - Sérialisé dans `model.json` et exposé par l'API générée via `POST /<ressource>/predict` et `GET /<ressource>/model`.
2. **`SmallTextClassifier`** (`multiagent/models.py`) — Naive Bayes multinomial sur des traits pondérés TF-IDF-ICF (mots, bigrammes et n-grammes de caractères) :
   - Utilisé par l'**Analyste** pour reconnaître le sujet de la demande parmi 22 classes. Il est entraîné à chaque exécution sur `data/demandes.csv` (environ 0,5 s).
   - Utilisé par le **Développeur** pour associer les messages d'échec aux capacités à activer (`validation`, `body_limit` ; 20 exemples rédigés à la main).

## Points clés

- **Exécution parallèle** : `(Testeur, Sécurité)` s'exécutent en parallèle via `ThreadPoolExecutor` sur une `SharedMemory` thread-safe ; leurs retours sont consolidés en **1 seul cycle de REWORK** (contre 2 en mode `--sequential`).
- **Rôles clairs** : chaque agent hérite de `Agent` et implémente `run(memory, feedback)` (`multiagent/agents.py`).
- **Protocole de communication** : messages typés `TASK / RESULT / REWORK` (`Message`, `AgentResult` dans `multiagent/core.py`).
- **Mémoire partagée** : `SharedMemory` (blackboard), sauvegardée dans `memory.json`.
- **Évaluation de la qualité** : score /100 (tests, sécurité, performance du modèle ML, couverture des besoins, déploiement, efficacité), complété par l'indicateur de compréhension de la demande.
- **Arrêt contrôlé** : un agent peut rendre `AgentResult(stop=True)` ; l'orchestrateur termine alors sans livrable ni score (demande hors périmètre).

## Dataset de demandes (modèle NLP de l'Analyste)

Aucun dataset public de demandes de projets en français n'existe : celui-ci est **construit par l'équipe**.

| Fichier | Contenu |
|---|---|
| `data/demandes.csv` | Entraînement : 3 701 demandes étiquetées, 22 classes. 261 sont rédigées à la main ; 3 440 sont produites par `tools/generer_demandes.py`, qui combine le vocabulaire de chaque sujet avec des tournures de demande et du bruit réaliste (accents oubliés, minuscules, fautes de frappe, anglais). Tirage déterministe. |
| `data/demandes_test.csv` | Test : 170 demandes rédigées à la main, dans un autre style, jamais vues à l'entraînement. 16 portent sur des sujets absents de l'entraînement (plantes, ruches, timbres…) : le modèle doit s'y abstenir. |
| `data/evaluation_nlp.json` | Dernière évaluation, écrite par `python main.py --evaluation-nlp` et affichée dans `rapport.html` et dans le studio (page `/nlp`). |

Résultats mesurés :

| Mesure | Exactitude |
|---|---|
| Validation croisée, 5 plis stratifiés, sur `demandes.csv` | 97,2 % (écart-type 0,8 %) |
| Hold-out 80/20 sur `demandes.csv` | 98,4 % |
| Jeu de test manuel, modèle seul (154 demandes sur les 22 classes) | 95,5 % (147 / 154) |
| Jeu de test manuel, décision complète de l'Analyste (170 demandes, abstention comprise) | 92,3 % (157 / 170) |

Comment la décision est prise (`SmallTextClassifier.decide`) :

- Naive Bayes choisit toujours une classe, même pour un sujet jamais vu. Le modèle apprend donc aussi **349 mots discriminants** (ceux qui apparaissent dans au moins 3 demandes d'une classe et y concentrent 60 % de leurs apparitions). Sans l'un de ces mots dans la demande, il s'abstient.
- Quand plusieurs classes sont appuyées, la plus probable selon le modèle est retenue.
- Deux règles de lecture restent écrites à la main : la collection introduite par « des / les / mes » l'emporte sur le contexte (« Suivi des factures d'un garage » → factures), et une collection explicitement gérée mais inconnue reste un sujet libre (« Gestion des patients d'un cabinet médical » → patients).

Limites à connaître : les demandes d'entraînement sont en grande partie générées à partir de gabarits, donc moins variées que de vraies demandes d'utilisateurs ; le jeu de test manuel a aussi servi à diagnostiquer les erreurs pendant la mise au point, ce n'est donc pas une mesure totalement indépendante. Les erreurs restantes viennent surtout de formulations sans aucun mot du sujet (« Où passe mon argent chaque mois ? »). Le modèle reconnaît le sujet ; le code, lui, reste produit par des gabarits.

## Dataset étudiants (modèle ML)

[UCI Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance) (Cortez & Silva, 2008, CC BY 4.0) : 649 étudiants réels, dans `data/` (voir `data/README.md`).

- L'**Analyste** déduit le modèle des données : types, bornes (`age` 15..22, `note_finale` 0..19…) et valeurs autorisées (`sexe ∈ {F, M}`).
- Le **DataScientist** entraîne `TabularMLModel` sur les 649 étudiants pour prédire `note_finale` (`R² ≈ 0.80`, `CV R² ≈ 0.85`, exactitude de réussite `≈ 94 %`).
- Le **Testeur** utilise de vrais étudiants comme données de test, vérifie l'import des 649 lignes et teste les endpoints `/predict` et `/model`.
- Sans dataset pour une entité, l'Analyste utilise les champs typiques du sujet reconnu par le modèle NLP.

## Exemple d'exécution

1. Analyste (NLP + UCI 649 lignes) → **DataScientist** (`model.json` : Ridge R² ≈ 0.80, Logistique ≈ 94 %) → Architecte (site « scolarité », 9 endpoints dont 2 pages)
2. Développeur v1 (MVP CRUD + ML + site) → **Testeur || Sécurité (en parallèle)** : échec validation + absence `MAX_BODY` → **1 seul REWORK consolidé**
3. Développeur v2 (+ validation + `MAX_BODY`) → Testeur 17/17 OK || Sécurité 13/13 contrôles OK → DevOps → **score ≥ 97/100**

## Suite prévue

- Brancher un connecteur optionnel vers un LLM externe tout en conservant le repli 100 % local.
- Plusieurs entités liées dans un même projet (clients et commandes, cours et inscrits).
- Comptes utilisateurs et protection des opérations d'écriture.
- Persistance et comparaison multi-exécutions des métriques ML.
