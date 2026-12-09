# Dataset : Student Performance (UCI)

- **Source** : UCI Machine Learning Repository — https://archive.ics.uci.edu/dataset/320/student+performance
- **Auteurs** : P. Cortez et A. Silva, *Using Data Mining to Predict Secondary School Student Performance*, 2008
- **Licence** : CC BY 4.0
- **Contenu** : 649 étudiants de deux lycées portugais (cours de portugais), 33 colonnes : profil, contexte familial, temps d'étude, absences, notes G1/G2/G3 sur 20.

Fichiers :
- `student-por.csv` : données originales (séparateur `;`)
- `student-description.txt` : description officielle des colonnes
- `etudiants.json` : colonnes retenues et leur nom en français

## Utilisation dans le système multi-agents

- **Agent analyste** : déduit le modèle « étudiant » des données réelles : type de chaque champ, valeurs min/max et valeurs autorisées (ex. `sexe ∈ {F, M}`).
- **Agent testeur** : utilise de vrais étudiants du dataset comme données de test et vérifie que l'API accepte l'import des 649 lignes.
