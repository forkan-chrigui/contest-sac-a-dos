# Recherche locale probabiliste (equipe 2)

Contenu :
- `src/recherche_probabiliste.py` : l'algorithme (flip, probabilite `prob` de recherche aleatoire,
  repliques avec variation de `prob`). Ne depend que de `src/knapsack.py` (socle commun).
- `tests/test_recherche_probabiliste.py` : 16 tests pytest.
- `results/prob_local_search.csv` : resultats officiels (prob = 0.02), format INTERFACE.md section 7.
- `results/history/` : historiques de convergence (un JSON par instance).
- `results/variation_prob/` : CSV pour prob = 0, 0.01, 0.05, 0.1, 0.2.
- `results/excel/prob_local_search_resultats.xlsx` : resume par instance, par famille, detail.
- `results/excel/prob_local_search_variation_prob.xlsx` : comparaison des valeurs de prob.

Installation : copier `src/recherche_probabiliste.py` dans `src/` et le test dans `tests/` du depot contest.

    pytest tests/test_recherche_probabiliste.py
    python -m src.benchmark --algo src.recherche_probabiliste:run --name prob_local_search \
        --team 2 --mode single --param prob=0.02 --out results/prob_local_search.csv

Protocole : 5 departs x 10 repetitions, budget 100 x n, seed = run_id (PROTOCOLE.md).
