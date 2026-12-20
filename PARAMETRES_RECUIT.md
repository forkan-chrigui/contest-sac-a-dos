# Recuit simulé (équipe 2) : paramètres et étude de réglage

Ce document complète `PARAMETRES.md`. Il décrit comment les paramètres du recuit simulé (`src/recuit_simule.py`) ont été choisis et les résultats obtenus. Les résultats officiels sont dans `results/annealing.csv`.

## Paramètres fixés

| Algorithme | Équipe | Paramètres | Justification |
|---|---|---|---|
| annealing | 2 | taux=0.1, Tf=1, schema=geometrique, voisinage=remplissage | Étude sur les instances de réglage (tableau ci-dessous) |

- `taux` fixe la température initiale T0 : une perte égale au profit moyen est acceptée avec la probabilité `taux`.
- `Tf` est la température finale.
- `schema` est le refroidissement.
- `voisinage` : `flip` (un objet inversé, refusé si le sac déborde) ou `remplissage` (flip, puis réparation par retraits au hasard, puis complétion par ajouts au hasard).

## Étude de réglage

Écart moyen à l'optimum, 10 instances StronglyCorrelated des instances de réglage, budget 100 × n, 5 départs × 3 exécutions. SubsetSum est résolu dans tous les cas : le choix repose donc sur StronglyCorrelated.

L'étude a été faite avec la première version du même algorithme. Le code a ensuite été réécrit sans changer l'algorithme, et les résultats sont équivalents (0,251 % / 0,308 % contre 0,248 % / 0,314 % au réglage retenu).

| Réglage du recuit | n = 100 | n = 500 |
|---|---|---|
| base (taux 0,1 ; Tf 0,1 ; géométrique ; remplissage) | 0,262 % | 0,334 % |
| taux 0,01 | 0,261 % | 0,337 % |
| taux 0,5 | 0,291 % | 0,339 % |
| Tf 1 (retenu) | 0,247 % | 0,310 % |
| Tf 10 | 0,254 % | 0,314 % |
| refroidissement linéaire | 0,296 % | 0,412 % |
| voisinage flip simple | 4,196 % | 5,049 % |

À retenir : le voisinage `remplissage` et le refroidissement géométrique comptent beaucoup. Les valeurs de `taux` et de `Tf` ont peu d'effet (moins de 0,05 point).

## Résultats officiels

Protocole : 20 instances, 5 départs communs × 10 exécutions, 100 × n évaluations.

| Famille, n | Écart moyen du recuit | Écart du meilleur des 50 | Optimums atteints | Écart du meilleur glouton | Temps moyen par exécution |
|---|---|---|---|---|---|
| StronglyCorrelated, 100 | 0,251 % | 0,116 % | 45 / 250 | 1,131 % | 0,06 s |
| StronglyCorrelated, 500 | 0,308 % | 0,199 % | 0 / 250 | 0,275 % | 1,2 s |
| SubsetSum, 100 | 0 % | 0 % | 250 / 250 | 0,009 % | 0,07 s |
| SubsetSum, 500 | 0 % | 0 % | 250 / 250 | 0,000 % | 1,3 s |

Sur StronglyCorrelated n = 500, le recuit moyen n'est pas meilleur que le meilleur des 3 gloutons (4 instances sur 5). Il l'est sur n = 100 (5 instances sur 5). Les temps sont mesurés sur une machine de calcul, avec 2 exécutions du benchmark en parallèle : ils sont indicatifs.

## Conventions de comptage (PROTOCOLE.md)

- x0 compte pour 1 évaluation. Chaque voisin tiré compte pour 1 évaluation, même refusé : le recuit utilise exactement `max_evals` évaluations.
- `history` : points (évaluations, meilleur gain), à chaque nouveau meilleur gain, en commençant par `(1, gain de x0)`.
- Algorithme stochastique : mode `single` du benchmark, `seed = run_id`.

## Commande

```bash
python -m src.benchmark --algo src.recuit_simule:run --name annealing --team 2 --mode single --param taux=0.1 --param Tf=1 --param schema=geometrique --param voisinage=remplissage
```
