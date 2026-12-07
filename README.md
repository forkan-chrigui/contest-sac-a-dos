# contest-sac-a-dos
Projet Contest sac à dos 0-1 - 3GM PROD
# Contest sac à dos 0-1

Projet d'optimisation combinatoire et métaheuristiques, 3GM PROD. Trois équipes comparent des algorithmes sur le problème du sac à dos 0-1. L'équipe 1 fournit le socle commun, calcule les optimums exacts, définit le protocole et évalue les résultats.

## Structure du dépôt

| Dossier ou fichier | Contenu |
|---|---|
| `data/` | Instances kplib (StronglyCorrelated, SubsetSum, n = 100 et 500) et `optimums.csv` |
| `src/knapsack.py` | Socle commun : lecture des instances, gain, admissibilité, réparation, solutions de départ |
| `src/benchmark.py` | Script qui lance un algorithme selon le protocole et écrit le CSV |
| `src/exact_solver.py` | Calcul des optimums (PyKP sous limite de temps, programmation dynamique) |
| `src/tabu.py`, `src/prob_local_search.py` | Algorithmes de l'équipe 2 |
| `tests/` | Tests unitaires (pytest) |
| `results/` | Résultats bruts (CSV) et historiques de convergence |
| `INTERFACE.md` | Signature des algorithmes et format des résultats |
| `PROTOCOLE.md` | Protocole expérimental |
| `PARAMETRES.md` | Paramètres fixés de chaque algorithme |

## Installation

Python 3.12 est requis.

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Sous Linux ou macOS, l'activation se fait avec `source .venv/bin/activate`.

## Lancer les tests

```
pytest
```

## Lancer un benchmark

```
python -m src.benchmark --algo src.tabu:run --name tabu --team 2 --mode single --out results/tabu.csv
```

Modes disponibles : `single`, `det`, `ga`, `greedy`. Toutes les options sont décrites par `python -m src.benchmark --help`.

## Protocole expérimental

- Budget : `max_evals = 100 × n` évaluations. Le point de départ compte dans le budget, la réparation ne compte pas.
- 10 répétitions par instance (`run_id` de 0 à 9, `seed = run_id`).
- 5 points de départ communs (`start_id` de 0 à 4).
- Les algorithmes gloutons donnent une ligne par instance. L'algorithme génétique n'utilise pas `start_id`.
- Colonnes du CSV : team, algorithm, variant, family, instance, n, run_id, seed, start_id, params, best_gain, optimum, gap_pct, is_optimal, feasible, time_to_best_s, time_total_s, evaluations, max_evals.
- Les historiques de convergence sont dans `results/history/`.

Le détail est dans `PROTOCOLE.md` et `INTERFACE.md`. Les paramètres retenus sont dans `PARAMETRES.md`.

## Optimums exacts

Les optimums sont dans `data/optimums.csv`. Le branch and bound de PyKP dépasse la limite de temps sur ces instances : les optimums viennent d'une programmation dynamique en O(n·c). Deux implémentations écrites séparément (`src/exact_solver.py` et `src/dp_check.py`) donnent les mêmes valeurs, et elles sont validées par des tests de force brute sur de petites instances.

## Test aveugle

Le test aveugle utilise des instances qui ne sont pas dans le dépôt, avec le code gelé (tag `gel-code-v1`). Il est conduit par l'équipe 1.

## Équipe 1

| Membre | Rôle |
|---|---|
| Forkan Chrigui | Coordination, Git, programmation dynamique de contrôle, script de benchmark |
| Arbia Toumi | Données et solutions de départ |
| Sarra Ben Aribia | Évaluation et tests du socle |
| Siwar Chaouachi | Solveur exact et optimums |
| Fatma Trabelsi | Protocole, interface, test aveugle |
| Nesrine Nefzi | Analyse, classement et synthèse |

## Déclaration d'usage de l'IA

Un assistant d'IA (Claude, d'Anthropic) a été utilisé par Forkan Chrigui pour : expliquer et dépanner les commandes Git et GitHub, relire et corriger du code Python (script de benchmark, programmation dynamique de contrôle, tests), rédiger de la documentation et des messages d'équipe, et vérifier la cohérence entre fichiers. Tout le code a été relu, exécuté et testé par les membres avant fusion. Chaque membre complète ci-dessous son propre usage.

- Forkan : voir ci-dessus.
- Arbia : à compléter.
- Sarra : à compléter.
- Siwar : à compléter (usage de l'IA déjà déclaré dans la PR n° 16).
- Fatma : à compléter.
- Nesrine : à compléter.