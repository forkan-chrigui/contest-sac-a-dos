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
| `src/exact_solver.py`, `src/dp_check.py` | Calcul des optimums (PyKP sous limite de temps, programmation dynamique) et programme de contrôle |
| `src/analyse.py`, `src/figures.py` | Analyse des résultats, tableaux et figures |
| `src/greedy.py`, `src/recherche_locale.py`, `src/neighborhood.py` | Gloutons, recherche locale et voisinages |
| `src/recuit_simule.py` | Recuit simulé |
| `src/ga.py`, `src/ga_experiences.py`, `src/reglage_ag.py` | Algorithme génétique, expériences et réglage |
| `src/tabu.py`, `src/prob_local_search.py` | Algorithmes de l'équipe 2 |
| `src/recherche_tabou.py`, `src/recherche_probabiliste.py` | Versions de l'équipe 2 ajoutées à côté (résultats `tabu_equipe2`, `prob_equipe2`) |
| `tests/` | Tests unitaires (pytest) |
| `results/` | Résultats bruts (CSV) et historiques de convergence |
| `INTERFACE.md` | Signature des algorithmes et format des résultats |
| `PROTOCOLE.md` | Protocole expérimental |
| `PARAMETRES.md` | Paramètres fixés de chaque algorithme |
| `PARAMETRES_RECUIT.md` | Réglage du recuit simulé |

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

Option `--depart glouton` : les modes `single` et `det` partent de la solution du glouton par ratio (un seul départ) au lieu de 5 solutions aléatoires. Cela permet de comparer à départ égal avec AG-3 et AG-4, qui partent déjà des gloutons.
```
python -m src.benchmark --algo src.tabu:run --name tabu_glouton --team 2 --mode single --depart glouton --out results/tabu_glouton.csv
```
Les résultats à départ glouton sont dans `results/*_glouton.csv`.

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

Le test aveugle utilise des instances qui ne sont pas dans le dépôt, avec le code gelé (tag gel-code-v1). Il est conduit par l'équipe 1. Il n'a pas été refait avec la version finale du code : les résultats des algorithmes génétiques ont ensuite été régénérés avec le code gelé au tag gel-code-v3.

## Versions gelées

Le code est gelé par des tags Git : gel-code-v1, gel-code-v2 et gel-code-v3. La version finale est gel-code-v3 : elle contient les résultats de l'algorithme génétique (AG-1 à AG-5) avec le nouveau code.

## Équipe 1

| Membre | Rôle |
|---|---|
| Forkan Chrigui | Coordination, Git, programmation dynamique de contrôle, script de benchmark |
| Arbia Toumi | Données et solutions de départ |
| Sarra Ben Aribia | Évaluation et tests du socle |
| Siwar Chaouachi | Solveur exact et optimums |
| Fatma Trabelsi | Protocole, interface, test aveugle |
| Nesrine Nefzi | Analyse, classement et synthèse |
