"""Recherche tabou pour le sac a dos 0-1 (equipe 2).

Methode du cours (Chap. 2, "Approches heuristiques par voisinage") :
    - partir d'une solution realisable S ;
    - construire le voisinage V(S) (mouvement flip, comme la recherche locale) ;
    - se deplacer vers la MEILLEURE solution de V(S) dont le mouvement n'est pas tabou,
      MEME si elle est moins bonne que S (c'est ce qui permet de sortir d'un optimum local) ;
    - memoriser le mouvement dans la liste tabou (taille L, file FIFO : le plus ancien sort) ;
    - critere d'aspiration : un mouvement tabou est quand meme accepte s'il donne une
      solution meilleure que la meilleure solution trouvee jusque la ;
    - garder la meilleure solution rencontree S_best ; arret quand le budget est epuise.

Difference avec la recherche locale : celle-ci s'arrete au premier optimum local, la
recherche tabou continue en interdisant de defaire tout de suite le dernier mouvement.

Mouvement tabou : l'objet i qui vient d'etre inverse ne peut pas etre re-inverse pendant
L iterations.

Structures utilisees : S est une liste de 0 et de 1 ; la liste tabou est une liste d'indices
d'objets (au plus L) ; V(S) est une liste de tuples (mouvement, valeur) comme dans
neighborhood.py ; l'historique est une liste de tuples (evaluations, meilleur gain) ; le
resultat est un dictionnaire (cles de INTERFACE.md section 6).

Budget (PROTOCOLE.md, section 5) : x0 compte pour une evaluation ; chaque voisin admissible
de V(S) compte pour UNE evaluation. On s'arrete des que evaluations >= max_evals, jamais
au-dela (V(S) est tronque si besoin).

Stochastique : en cas d'egalite entre plusieurs voisins non tabous, on tire au hasard
(rng(seed)). Deux graines differentes donnent donc deux trajectoires differentes.

Avec trace=True chaque iteration est affichee comme dans les corriges du cours.
"""
import time

import numpy as np

from src.knapsack import random_solution
from src.neighborhood import appliquer, poids, profit, voisinage_flip

L_FRACTION = 0.9      # valeur retenue (reglage) : L = 0,9 x n, au moins 2 (voir export_tabou.py)


def valeur_L_defaut(n):
    """Taille de la liste tabou par defaut : 0,9 x n (90 pour n = 100, 450 pour n = 500)."""
    return max(2, int(round(L_FRACTION * n)))


def choisir_mouvement(V, tabou, valeur_best, rng):
    """Choisit le voisin de V(S) a visiter.

    1. candidats = voisins dont l'objet n'est pas tabou, ou qui battent S_best (aspiration) ;
    2. parmi eux, plus grande valeur ; egalite -> tirage au hasard ;
    3. si tous les voisins sont tabous : on prend celui dont l'objet est tabou depuis le plus
       longtemps (le plus proche de la sortie de la liste).

    Retourne (mouvement, valeur, aspiration) ou None si V est vide.
    """
    if len(V) == 0:
        return None
    candidats = []
    for mouvement, valeur in V:
        interdit = mouvement[1] in tabou
        if not interdit or valeur > valeur_best:
            candidats.append((mouvement, valeur, interdit))
    if len(candidats) == 0:
        plus_ancien = min(V, key=lambda v: tabou.index(v[0][1]))
        return plus_ancien[0], plus_ancien[1], False
    meilleure = max(c[1] for c in candidats)
    egaux = [c for c in candidats if c[1] == meilleure]
    mouvement, valeur, interdit = egaux[int(rng.integers(len(egaux)))]
    return mouvement, valeur, interdit


def en_texte(x):
    """Solution sous forme de texte (ex. 0101), comme dans le cours."""
    return "".join(str(int(v)) for v in x)


def recherche_tabou(inst, x0, seed, max_evals, L=None, trace=False):
    """Recherche tabou (voisinage flip, liste tabou FIFO de taille L, aspiration).

    inst      : Instance
    x0        : solution de depart admissible (si None : solution aleatoire)
    seed      : graine (departage des egalites, et depart si x0 est None)
    max_evals : budget d'evaluations
    L         : taille de la liste tabou (None : 0,9 x n)
    trace     : True pour afficher chaque iteration (petites instances)
    """
    debut = time.perf_counter()
    rng = np.random.default_rng(seed)
    p, w, c = inst.p.tolist(), inst.w.tolist(), inst.c
    L = valeur_L_defaut(inst.n) if L is None else max(0, int(L))

    # ---- solution de depart S (elle compte pour une evaluation)
    if x0 is None:
        x0 = random_solution(inst, rng)
    S = [int(v) for v in x0]                        # copie : x0 n'est jamais modifie
    if poids(S, w) > c:
        raise ValueError("La solution de depart doit etre admissible")
    valeur_S = profit(S, p)
    evaluations = 1
    best_S, valeur_best = S[:], valeur_S
    temps_best = time.perf_counter() - debut
    historique = [(evaluations, valeur_best)]
    tabou = []                                      # objets interdits, du plus ancien au plus recent

    k = 0
    while evaluations < max_evals:
        k += 1
        V = voisinage_flip(inst, S)[:max_evals - evaluations]
        evaluations += len(V)
        choix = choisir_mouvement(V, tabou, valeur_best, rng)
        if choix is None:                           # aucun voisin admissible
            if trace:
                print(f"Iteration {k} : S={en_texte(S)} ({valeur_S})  V(S) est vide : ARRET")
            break
        mouvement, valeur, aspiration = choix
        if trace:
            print(f"Iteration {k} : S={en_texte(S)} ({valeur_S})  tabou={[i + 1 for i in tabou]}")
            print(f"    Mouvement choisi : flip objet {mouvement[1] + 1} -> "
                  f"{en_texte(appliquer(S, mouvement))} ({valeur})"
                  + ("   [aspiration]" if aspiration else ""))

        # ---- on se deplace, meme si la valeur baisse
        S = appliquer(S, mouvement)
        valeur_S = valeur
        if L > 0:
            tabou.append(mouvement[1])
            if len(tabou) > L:
                tabou.pop(0)                        # FIFO : le plus ancien redevient permis

        if valeur_S > valeur_best:
            best_S, valeur_best = S[:], valeur_S
            historique.append((evaluations, valeur_best))
            temps_best = time.perf_counter() - debut

    if trace:
        print(f"Conclusion : S_best={en_texte(best_S)} ({valeur_best})")

    return {
        "best_x": np.array(best_S, dtype=np.int8),
        "best_gain": int(valeur_best),
        "time_to_best_s": temps_best,
        "time_total_s": time.perf_counter() - debut,
        "evaluations": int(evaluations),
        "history": historique,
        "iterations": k,
    }


# Nom impose par INTERFACE.md (section 6) pour la signature commune
def run(inst, x0, seed, max_evals, **params):
    """Adaptateur pour benchmark.py : run(inst, x0, seed, max_evals, **params) -> dict."""
    L = params.get("L")
    return recherche_tabou(inst, x0, seed, max_evals, L=None if L is None else int(L))


if __name__ == "__main__":
    import sys
    from src.knapsack import read_instance, starting_solutions
    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/SubsetSum/n00100/R01000/s000.kp"
    inst = read_instance(chemin)
    x0 = starting_solutions(inst, 1, 0)[0]
    r = recherche_tabou(inst, x0, 0, 100 * inst.n)
    print(f"{inst.name} : gain de depart {profit(x0.tolist(), inst.p.tolist())}, "
          f"meilleur gain {r['best_gain']} ({r['evaluations']} evaluations, "
          f"{r['iterations']} iterations, {r['time_total_s'] * 1000:.1f} ms)")
