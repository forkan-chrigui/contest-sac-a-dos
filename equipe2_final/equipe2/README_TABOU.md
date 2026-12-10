# Équipe 2 – Recherche tabou (sac à dos 0-1)

## Ce qui a été ajouté
| Fichier | Rôle |
|---|---|
| `src/recherche_tabou.py` | La recherche tabou (voisinage flip, liste tabou FIFO de taille L, aspiration, budget en évaluations) |
| `tests/test_tabou.py` | 11 tests unitaires (admissibilité, budget, reproductibilité, tabou, aspiration, exemple à la main…) |
| `src/export_tabou.py` | Étude de paramètres + campagne finale + export Excel/CSV |
| `results/equipe2_tabou.xlsx` | Résultats (feuilles : Lisez-moi, Résumé, Synthèse, Étude paramètres, Convergence, Exécutions, Format commun) |
| `results/equipe2_tabou.csv` | Même résultats au format commun de INTERFACE.md (pour l'équipe 1) |

## Reproduire
```
pip install numpy openpyxl pytest
python -m pytest -q                 # 34 tests
python -m src.recherche_tabou data/StronglyCorrelated/n00100/R01000/s000.kp   # petit exemple
python -m src.export_tabou          # ~2 min, régénère results/equipe2_tabou.xlsx et .csv
```
`src/knapsack.py` ici est une **version de remplacement** du socle de l'équipe 1 : s'il existe déjà
dans le dépôt Git, garder celui de l'équipe 1 et relancer `python -m src.export_tabou`.

## L'algorithme en 6 lignes
```
S := départ ; S_best := S ; liste_tabou := vide
tant que budget non épuisé :
    V := voisins admissibles de S par flip
    parmi les voisins dont l'objet n'est pas tabou (ou qui battent S_best : aspiration),
        prendre le meilleur (égalité : tirage au hasard)
    S := ce voisin        (même s'il est moins bon que S)
    ajouter l'objet inversé à la liste tabou ; si > L, retirer le plus ancien
    si S meilleure que S_best : S_best := S
renvoyer S_best
```
