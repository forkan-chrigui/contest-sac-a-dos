# Équipe 2 – gloutons et métaheuristiques à solution unique (sac à dos 0-1)

## Contenu
| Algorithme | Code | Tests | Résultats |
|---|---|---|---|
| Gloutons (ratio, profit, poids) | `src/greedy.py` | `tests/test_greedy.py` | `results/equipe2_resultats.xlsx` |
| Mouvements, voisinage (flip, échange, mutation) | `src/neighborhood.py` | `tests/test_neighborhood.py` | – |
| Recherche locale | `src/recherche_locale.py` | `tests/test_local_search.py`, `test_multi_departs.py` | `results/equipe2_resultats.xlsx` |
| Recherche tabou | `src/recherche_tabou.py`, `src/export_tabou.py` | `tests/test_tabou.py` | `results/equipe2_tabou.xlsx` |
| Recuit simulé | `src/recuit_simule.py`, `src/export_excel_recuit.py` | `tests/test_recuit_simule.py` | `results/recuit_simule/` |
| Recherche locale probabiliste | `src/recherche_probabiliste.py` | `tests/test_recherche_probabiliste.py` | `results/recherche_probabiliste/` |
| **Comparaison finale (mêmes départs)** | `src/comparaison_equipe2.py` | – | `results/equipe2_comparaison.xlsx` (**à lire en premier**) |

## Reproduire
```
pip install numpy openpyxl pytest
python -m pytest -q                      # 73 tests
python -m src.export_tabou               # réglage + résultats tabou (~2 min)
python -m src.comparaison_equipe2        # comparaison finale des 6 algorithmes (~6 min, 2 coeurs)
```
`src/knapsack.py` est un **remplacement** du socle de l'équipe 1 (Instance, read_instance, gain,
is_feasible, random_solution, starting_solutions, repair). S'il existe déjà dans le dépôt Git,
garder celui de l'équipe 1. `src/benchmark.py` (équipe 1) n'est pas fourni ici.

## Paramètres figés
- Tabou : liste tabou L = 0,9 × n (choisi sur les instances de réglage s000/s001).
- Recuit : taux = 0,1 (T0), Tf = 1, refroidissement géométrique, voisinage « remplissage ».
- Recherche probabiliste : prob = 0,02.
- Budget : 100 × n évaluations, 5 départs communs × 10 exécutions.
