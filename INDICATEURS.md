# INDICATEURS.md : définitions des indicateurs

## 1. Données

Colonnes utilisées du CSV de résultats : `algorithm`, `variant`, `family`, `n`, `instance`, `best_gain`, `optimum`, `gap_pct`, `is_optimal`, `feasible`, `time_to_best_s`, `time_total_s`, `evaluations`, `max_evals`.

## 2. Indicateurs par instance

Pour un algorithme, une variante et une instance, sur toutes ses exécutions :

| Indicateur | Formule | Colonne |
|---|---|---|
| Écart moyen à l'optimum (%) | moyenne des `gap_pct` | `gap_pct` |
| Écart-type (%) | écart-type de l'échantillon (division par N − 1) | `gap_pct` |
| Meilleur résultat | maximum de `best_gain` | `best_gain` |
| Nombre d'optimums | somme de `is_optimal` | `is_optimal` |
| Taux d'optimums | nombre d'optimums / nombre d'exécutions | `is_optimal` |
| Temps jusqu'à la meilleure solution (s) | moyenne de `time_to_best_s` | `time_to_best_s` |
| Temps total (s) | moyenne de `time_total_s` | `time_total_s` |
| Admissibilité | moyenne de `feasible` (doit valoir 1) | `feasible` |

## 3. Passage aux familles

- On regroupe les instances d'une même famille et d'une même taille (par exemple StronglyCorrelated, n = 100).
- Pour l'écart, le temps et le meilleur résultat : moyenne par instance d'abord, puis moyenne de ces moyennes (chaque instance pèse autant).
- Pour le nombre d'optimums : somme sur les instances.

## 4. Classement

- Critère principal : écart moyen à l'optimum, du plus petit au plus grand.
- Départage : plus grand nombre d'optimums, puis plus petit temps jusqu'à la meilleure solution.
- Vue complémentaire, le rang moyen : pour chaque instance, on classe les algorithmes par écart moyen (rang 1 = le meilleur), puis on fait la moyenne des rangs sur toutes les instances.

## 5. Courbes de convergence

- Grille commune d'évaluations de 1 à `max_evals` (par exemple 200 points régulièrement espacés).
- Pour chaque exécution, le meilleur gain connu à chaque point de la grille est la dernière valeur de `history` dont le nombre d'évaluations est inférieur ou égal au point. Avant le premier point de `history`, la valeur est vide.
- Conversion en écart à l'optimum : `100 * (optimum - gain) / optimum`.
- Moyenne sur les exécutions, avec une bande entre moyenne − écart-type et moyenne + écart-type.
- Une figure par famille et par taille, une courbe par algorithme.

## 6. Hypothèses à confirmer

- Le critère de classement et le choix des instances du test aveugle sont à confirmer avec l'enseignante.
- Format JSON de l'historique à convenir avec Forkan.