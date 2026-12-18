# Paramètres fixés des algorithmes

Valeurs utilisées pour tous les résultats officiels (reproductibilité).
Protocole commun : max_evals = 100 x n, 10 répétitions (seed = run_id), 5 départs.
Exceptions : les gloutons, déterministes et sans paramètre, sont exécutés une seule fois par instance ; la recherche locale simple est déterministe (1 exécution par départ) ; l'algorithme génétique n'a pas de départ imposé (start_id vide).

Les valeurs ci-dessous sont les valeurs par défaut du code (choix des équipes). Aucun réglage de paramètres n'est intégré dans les résultats officiels. Aucune valeur n'est ajustée sur le test aveugle.

| Algorithme | Équipe | Paramètres | Justification |
|---|---|---|---|
| greedy_ratio | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| greedy_profit | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| greedy_weight | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| local_search | 2 | echange=True | Déterministe : 5 départs, 1 exécution par départ (100 lignes = 20 instances × 5) |
| tabu | 2 | tenure=10, n_swaps=5, n_flips=20 | Valeurs par défaut du code (choix de l'équipe 2) |
| prob_local_search | 2 | prob=0.02, p_swap=0.0 | Valeurs par défaut du code (choix de l'équipe 2) |
| annealing (recuit simulé) | 2 | taux=0.1, Tf=1, schema=geometrique, voisinage=remplissage | Valeurs par défaut du code (choix de l'équipe 2) |
| ga (AG-1 à AG-4) | 3 | pop_size=20, p_cross=0.8, p_mut=1.0 ; variante = initialisation, sélection, croisement | Valeurs par défaut du code (choix de l'équipe 3) ; les 4 variantes sont comparées entre elles |

Une étude de réglage complémentaire, menée sur un AG provisoire, est disponible dans la PR #38 (non fusionnée, hors résultats officiels). La PR #41 (AG « debutant » de l'équipe 3) n'est pas non plus fusionnée et ne produit aucun résultat officiel.

## Statut des algorithmes

Tous les algorithmes ci-dessus sont intégrés dans main (tag gel-code-v2) et leurs résultats sont dans results/.