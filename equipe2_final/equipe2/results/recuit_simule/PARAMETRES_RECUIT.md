# Recuit simule (equipe 2) : fichiers, parametres fixes, resultats

## Fichiers

| Fichier | Contenu |
|---|---|
| `src/recuit_simule.py` | `recuit_simule(...)`, alias `run` et `annealing` (INTERFACE.md) ; mode `trace=True` pour afficher les iterations |
| `tests/test_recuit_simule.py` | 23 tests (`python -m pytest tests/test_recuit_simule.py -q`) |
| `src/export_excel_recuit.py` | cree l'Excel des resultats et l'Excel par algorithme a partir du CSV du benchmark |
| `results/annealing.csv` | 1000 lignes au format commun (20 instances x 5 departs x 10 executions), produit par `src/benchmark.py` |
| `results/equipe2_recuit_resultats.xlsx` | Lisez-moi, Resume (par instance), Synthese (par famille et taille), Format commun |
| `results/par_algorithme/equipe2_annealing.xlsx` | les 1000 lignes du CSV, sur une feuille |

Le recuit utilise `src/neighborhood.py` (`flip`, `profit`, `poids`) et `src/knapsack.py`.
L'Excel utilise aussi `src/export_excel.py` (mise en forme) et `src/greedy.py` (meilleur glouton).

## Parametres fixes

Ce sont les valeurs par defaut de `run` ; elles sont aussi passees explicitement au benchmark pour apparaitre dans la colonne `params` du CSV.

| Algorithme | Equipe | Parametres | Justification |
|---|---|---|---|
| annealing | 2 | taux=0.1, Tf=1, schema=geometrique, voisinage=remplissage | Etude sur les 20 instances de reglage (ci-dessous) ; voisinage `remplissage` et refroidissement `geometrique` sont les choix qui comptent |

Signification : `taux` fixe la temperature initiale T0 (une perte egale au profit moyen est acceptee avec la probabilite `taux`) ;
`Tf` est la temperature finale ; `schema` le refroidissement ; `voisinage` : `flip` (un objet inverse, refuse si le sac deborde)
ou `remplissage` (flip, puis reparation par retraits au hasard, puis completion par ajouts au hasard).

## Comment ils ont ete choisis

Ecart moyen a l'optimum, 10 instances StronglyCorrelated, budget 100 x n, 5 departs x 3 executions.
SubsetSum est resolu dans tous les cas : le choix repose sur StronglyCorrelated.
(Etude faite avec la premiere version du meme algorithme ; le code a ete reecrit sans changer l'algorithme,
et les resultats sont equivalents : 0,251 % / 0,308 % contre 0,248 % / 0,314 % au reglage retenu.)

| Reglage du recuit | n = 100 | n = 500 |
|---|---|---|
| base (taux 0,1 ; Tf 0,1 ; geometrique ; remplissage) | 0,262 % | 0,334 % |
| taux 0,01 | 0,261 % | 0,337 % |
| taux 0,5 | 0,291 % | 0,339 % |
| Tf 1 (retenu) | 0,247 % | 0,310 % |
| Tf 10 | 0,254 % | 0,314 % |
| refroidissement lineaire | 0,296 % | 0,412 % |
| voisinage flip simple | 4,196 % | 5,049 % |

## Resultats (protocole : 20 instances, 5 departs communs x 10 executions, 100 x n evaluations)

| Famille, n | Ecart moyen du recuit | Ecart du meilleur des 50 | Optimums atteints | Ecart du meilleur glouton | Temps moyen par execution |
|---|---|---|---|---|---|
| StronglyCorrelated, 100 | 0,251 % | 0,116 % | 45 / 250 | 1,131 % | 0,06 s |
| StronglyCorrelated, 500 | 0,308 % | 0,199 % | 0 / 250 | 0,275 % | 1,2 s |
| SubsetSum, 100 | 0 % | 0 % | 250 / 250 | 0,009 % | 0,07 s |
| SubsetSum, 500 | 0 % | 0 % | 250 / 250 | 0,000 % | 1,3 s |

Sur StronglyCorrelated n = 500, le recuit moyen n'est pas meilleur que le meilleur des 3 gloutons (4 instances sur 5) ;
il l'est sur n = 100 (5 instances sur 5). Les temps ont ete mesures sur une machine de calcul (2 executions du benchmark en parallele) :
a refaire sur votre machine pour le rapport.

## Conventions de comptage (PROTOCOLE.md)

- x0 compte pour 1 evaluation ; chaque voisin tire compte pour 1 evaluation, meme refuse : le recuit utilise exactement `max_evals` evaluations.
- `history` : points (evaluations, meilleur gain), a chaque nouveau meilleur gain, en commencant par `(1, gain de x0)`.
- Algorithme stochastique : mode `single` du benchmark, `seed = run_id`.

## Commandes (depuis la racine du depot)

```bash
python -m src.benchmark --algo src.recuit_simule:run --name annealing --team 2 --mode single --param taux=0.1 --param Tf=1 --param schema=geometrique --param voisinage=remplissage
python -m src.export_excel_recuit
python -m src.recuit_simule data/SubsetSum/n00100/R01000/s000.kp
```
