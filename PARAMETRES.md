# Paramètres fixés des algorithmes

Valeurs utilisées pour tous les résultats officiels (reproductibilité).
Protocole commun : max_evals = 100 x n, 10 répétitions (seed = run_id), 5 départs.

Les valeurs ci-dessous ont été réglées uniquement sur les 20 instances de réglage. Elles ne sont pas ajustées sur le test aveugle.
Les noms des paramètres sont ceux passés au script avec --param NOM=VALEUR ; ils apparaissent dans la colonne params du CSV.

| Algorithme | Équipe | Paramètres | Justification |
|---|---|---|---|
| greedy_ratio | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| greedy_profit | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| tabu | 2 | tenure=10, n_swaps=5, n_flips=20 | À compléter par l'équipe 2 |
| prob_local_search | 2 | prob=0.02, p_swap=0.0 | À compléter par l'équipe 2 |

À compléter : recherche locale simple, recuit simulé (équipe 2), algorithme génétique (équipe 3).