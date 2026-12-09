# Agent multi-agents de développement logiciel

Plusieurs agents spécialisés collaborent, supervisés par un **orchestrateur**, pour produire un projet logiciel complet à partir d'une simple phrase.

```
python main.py "Créer une API de gestion des étudiants"
```

Aucune dépendance : Python 3.10+ suffit. Le projet généré se trouve dans `output/<demande>/` et le rapport dans `output/<demande>/rapport.html`.

## Architecture

```
                   ┌──────────────── Orchestrateur ────────────────┐
 Demande ──► Analyste ─► Architecte ─► Développeur ─► Testeur ─► Sécurité ─► DevOps ──► Livrable + score
                                           ▲             │           │
                                           └── REWORK ───┴───────────┘
                         Mémoire partagée (blackboard) : besoins, architecture, rapports, messages
```

| Agent | Rôle | Produit |
|---|---|---|
| Analyste | Identifie l'entité, les champs, les user stories et les exigences non fonctionnelles | `requirements` |
| Architecte | Architecture en couches, endpoints REST, liste des fichiers | `architecture` |
| Développeur | Écrit `app.py` de façon incrémentale (MVP puis enrichi selon les retours) | `app.py` |
| Testeur | Génère les tests depuis les user stories et **les exécute réellement** | `tests/`, `test_report` |
| Sécurité | Audit statique (injection SQL, eval, secrets, DoS, validation) | `security_report` |
| DevOps | Dockerfile non-root + healthcheck, docker-compose, CI GitHub Actions | fichiers de déploiement |

## Points clés

- **Rôles clairs** : chaque agent hérite de `Agent` et implémente `run(memory, feedback)` (`multiagent/agents.py`).
- **Protocole de communication** : messages typés `TASK / RESULT / REWORK` (`Message`, `AgentResult` dans `multiagent/core.py`).
- **Mémoire partagée** : `SharedMemory` (blackboard), sauvegardée dans `memory.json`.
- **Retours en arrière** : un agent peut renvoyer le travail à un agent précédent avec la liste des problèmes ; l'orchestrateur reprend le pipeline à partir de cet agent.
- **Évaluation de la qualité** : score /100 (tests, sécurité, couverture des besoins, déploiement, efficacité).

## Dataset

[UCI Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance) (Cortez & Silva, 2008, CC BY 4.0) : 649 étudiants réels, dans `data/` (voir `data/README.md`).

- L'**Analyste** déduit le modèle des données : types, bornes (`age` 15..22, `note_finale` 0..19…) et valeurs autorisées (`sexe ∈ {F, M}`).
- Le **Testeur** utilise de vrais étudiants comme données de test et vérifie l'import des 649 lignes.
- Sans dataset pour une entité, l'Analyste revient à sa connaissance métier intégrée.

## Exemple d'exécution

1. Développeur v1 (MVP CRUD) → **Testeur : 8/10**, renvoi au Développeur (validation manquante)
2. Développeur v2 (+ validation) → Testeur 10/10 → **Sécurité : pas de limite de taille des requêtes**, renvoi
3. Développeur v3 (+ limite) → Testeur 10/10 → Sécurité OK → DevOps → **score 96/100**

## Suite prévue

- Remplacer la logique à base de règles de chaque agent par un appel à un LLM (même interface `run`).
- Exécution parallèle (Sécurité et Testeur en même temps).
- Plus de types de projets (front-end, CLI…).
