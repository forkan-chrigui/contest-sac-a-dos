# Paramètres fixés des algorithmes

Valeurs utilisées pour tous les résultats officiels (reproductibilité).
Protocole commun : max_evals = 100 x n, 10 répétitions (seed = run_id), 5 départs.
Exceptions : les gloutons, déterministes et sans paramètre, sont exécutés une seule fois par instance ; l'algorithme génétique n'a pas de départ imposé (start_id vide).

Les valeurs ci-dessous ont été réglées uniquement sur les 20 instances de réglage. Elles ne sont pas ajustées sur le test aveugle.
Les noms des paramètres sont ceux passés au script avec --param NOM=VALEUR ; ils apparaissent dans la colonne params du CSV.

| Algorithme | Équipe | Paramètres | Justification |
|---|---|---|---|
| greedy_ratio | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| greedy_profit | 2 | aucun paramètre | Déterministe : 1 exécution par instance |
| tabu | 2 | tenure=10, n_swaps=5, n_flips=20 | Valeurs par défaut du code, utilisées pour tous les résultats (choix de l'équipe 2) |
| prob_local_search | 2 | prob=0.02, p_swap=0.0 | Valeurs par défaut du code, utilisées pour tous les résultats (choix de l'équipe 2) |
| genetique | 3 | taille_pop=100, p_cx=0.9, p_mut=0.01 | Réglé sur les 10 instances de réglage n=100 (10 répétitions, seed = run_id) : écart moyen à l'optimum 0,020 % |

## Statut des algorithmes manquants

| Algorithme | Équipe | Statut |
|---|---|---|
| recherche locale simple | 2 | non intégré dans main |
| recuit simulé | 2 | non intégré dans main |
| algorithme génétique | 3 | non intégré dans main (seul un fichier de croisement existe, hors dépôt principal) |
