# Datasets

Deux jeux de données alimentent le système : des **demandes de projets étiquetées** (modèle NLP de l'Analyste) et le dataset **Student Performance** (modèle ML du domaine « étudiants »).

## 1. Demandes de projets étiquetées

Aucun dataset public de demandes de projets en français n'existe : celui-ci est construit par l'équipe.

- `demandes.csv` (colonnes `texte`, `classe`, `source`) : 3 701 demandes d'entraînement, 22 classes (20 sujets, `jeu`, `hors_perimetre`). `source` vaut `manuel` (261 demandes rédigées à la main) ou `genere` (3 440 demandes produites par `tools/generer_demandes.py`).
- `demandes_manuelles.csv` : les 55 premières demandes rédigées à la main, reprises dans `demandes.csv`.
- `demandes_test.csv` (colonnes `texte`, `classe`) : 170 demandes de test rédigées à la main, jamais vues à l'entraînement. La classe `sujet_libre` (16 demandes) désigne des sujets absents de l'entraînement, pour lesquels le modèle doit s'abstenir.
- `evaluation_nlp.json` : dernière évaluation (`python main.py --evaluation-nlp`).

Reconstruire le dataset : `python tools/generer_demandes.py` (tirage déterministe ; `--verifier` contrôle que le fichier présent est bien celui du script). Le générateur combine, pour chaque classe, du vocabulaire et des phrases rédigés à la main avec des tournures de demande et du bruit réaliste (accents oubliés, minuscules, fautes de frappe, anglais).

Limite : des demandes générées à partir de gabarits sont moins variées que de vraies demandes d'utilisateurs. C'est pourquoi l'évaluation s'appuie aussi sur le jeu de test rédigé à la main.

## 2. Student Performance (UCI)

- **Source** : UCI Machine Learning Repository — https://archive.ics.uci.edu/dataset/320/student+performance
- **Auteurs** : P. Cortez et A. Silva, *Using Data Mining to Predict Secondary School Student Performance*, 2008
- **Licence** : CC BY 4.0
- **Contenu** : 649 étudiants de deux lycées portugais (cours de portugais), 33 colonnes : profil, contexte familial, temps d'étude, absences, notes G1/G2/G3 sur 20.

Fichiers :
- `student-por.csv` : données originales (séparateur `;`)
- `student-description.txt` : description officielle des colonnes
- `etudiants.json` : colonnes retenues et leur nom en français

### Utilisation dans le système multi-agents

- **Agent analyste** : déduit le modèle « étudiant » des données réelles : type de chaque champ, valeurs min/max et valeurs autorisées (ex. `sexe ∈ {F, M}`).
- **Agent testeur** : utilise de vrais étudiants du dataset comme données de test et vérifie que l'API accepte l'import des 649 lignes.
