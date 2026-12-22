# Paramètres fixés des algorithmes

Valeurs utilisées pour tous les résultats officiels (reproductibilité).
Protocole commun : max_evals = 100 x n, 10 répétitions (seed = run_id), 5 départs.
Exceptions : les gloutons, déterministes et sans paramètre, sont exécutés une seule fois par instance ; la recherche locale simple est déterministe (1 exécution par départ) ; l'algorithme génétique n'a pas de départ imposé (start_id vide).

Les valeurs ci-dessous sont les valeurs par défaut du code (choix des équipes), sauf indication contraire dans la colonne Justification. Le recuit simulé, le tabou (version équipe 2) et la recherche probabiliste (version équipe 2) ont été réglés sur les instances de réglage. Aucune valeur n'est ajustée sur le test aveugle.

| Algorithme | Équipe | Paramètres | Justification |
|---|---|---|---|
| greedy_ratio | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| greedy_profit | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| greedy_weight | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| local_search | 2 | echange=True | Déterministe : 5 départs, 1 exécution par départ (100 lignes = 20 instances × 5) |
| tabu | 2 | tenure=10, n_swaps=5, n_flips=20 | Valeurs par défaut du code (choix de l'équipe 2) |
| prob_local_search | 2 | prob=0.02, p_swap=0.0 | Valeurs par défaut du code (choix de l'équipe 2) |
| annealing (recuit simulé) | 2 | taux=0.1, Tf=1, schema=geometrique, voisinage=remplissage | Choisis par une étude de réglage sur les instances de réglage, voir `PARAMETRES_RECUIT.md` |
| tabu_equipe2 (`src/recherche_tabou.py`) | 2 | L = 0,9 × n (flip) | Réglage de L sur les instances de réglage (équipe 2) ; `results/tabu_equipe2.csv` (départ aléatoire), `results/tabu_equipe2_glouton.csv` (départ glouton) |
| prob_equipe2 (`src/recherche_probabiliste.py`) | 2 | prob=0.02 (départ aléatoire) ; prob=0.2 (départ glouton) | Étude de variation de prob (équipe 2) ; `results/prob_equipe2.csv` et `results/prob_equipe2_glouton.csv` |
| ga (AG-1 à AG-5) | 3 | pop_size=50, p_cross=0.9, p_mut=1.0 ; variante = initialisation, sélection, croisement (AG-3, AG-4 et AG-5 partent de solutions gloutonnes) | Valeurs par défaut du nouveau code src/ga.py (choix de l'équipe 3) ; les 5 variantes sont comparées entre elles ; budget de 100×n évaluations |

Une étude de réglage complémentaire de l'AG (src/reglage_ag.py, src.ga:run, variante AG-3, 10 instances de 100 objets, 10 répétitions par instance) donne pop_size=100, p_cross=0.8, p_mut=1.0 (écart moyen à l'optimum inférieur à 0,001 %), contre 0,003 % avec l'ancien réglage par défaut (pop_size=20). L'écart est très faible : sur ces instances, les deux réglages atteignent presque toujours l'optimum. Ces valeurs n'ont pas servi aux résultats officiels, qui utilisent les valeurs par défaut du tableau ci-dessus. La PR #41 (AG « debutant » de l'équipe 3) a été fermée sans fusion et ne produit aucun résultat officiel.

## Statut des algorithmes

Tous les algorithmes ci-dessus sont intégrés dans main (tag gel-code-v2) et leurs résultats sont dans results/.
Les versions `tabu` et `prob_local_search` ci-dessus restent dans le dépôt, avec leurs résultats. Les versions de l'équipe 2 (`tabu_equipe2`, `prob_equipe2`) sont ajoutées à côté, avec leurs propres fichiers de résultats. Le tabou « remplissage » annoncé dans la présentation de l'équipe 2 n'a pas été fourni : il n'est pas dans le dépôt.
