# Réponse – Équipe 3

## Fichiers poussés (sans zip)
- `src/ga.py` : algorithme génétique (fonction `run`, variantes AG-1 à AG-5)
- `src/ga_experiences.py` : réglage, courbes, benchmark, indicateurs
- `tests/test_ga.py` : tests unitaires
- `REPONSE_EQUIPE3.md` : ce fichier (à la racine)

## Précision 1 : population
La bonne version est **population = 20**, avec 3 gloutons (ratio, valeur, poids) + 47 solutions au hasard
pour AG-3 et AG-4. Le benchmark passe déjà `pop_size=20` (réglage retenu : 20 / 0,9 / 1,0).
La valeur 20 n'était que le défaut de `run` : elle est corrigée, `run` utilise maintenant 20, 0,9 et 1,0 par défaut.

## Précision 2 : code officiel
Le code officiel est celui-ci, `src/ga.py` (style simple). Il remplace l'ancien `src/ga.py` :
il n'y a donc plus qu'un seul code d'AG. Les fichiers « debutant » n'existent plus (renommés).
Nous relançons le benchmark complet AG-1 à AG-5 : 20 × 5 × 10 = 1000 lancements.

## Autres points
- Sélection par restes : utilisée par AG-5 (hasard, restes, croisement 2 points).
- Mutation et gloutons : ceux de l'équipe 2 (`mutate`, `greedy_*`), importés.
- Réparation : `reparer` est conservée, car elle protège le centre échangé par le croisement.
- AG-3 et AG-4 partent des gloutons : c'est écrit dans l'analyse et sur une diapo de la présentation.
