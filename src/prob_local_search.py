"""Recherche locale probabiliste pour le sac a dos 0-1 (equipe 2).

Interface commune (INTERFACE.md, section 6) :
    run(inst, x0, seed, max_evals, **params) -> dict

Difference avec la recherche locale classique, qui regarde TOUS les voisins et
s'arrete au premier optimum local : ici, a chaque iteration, on tire UN SEUL
voisin au hasard (un flip ou un echange) puis :
  - si le gain ne baisse pas, on se deplace vers ce voisin ;
  - sinon, on s'y deplace quand meme avec une petite probabilite `prob`
    (ca permet de sortir d'un optimum local) ;
  - on garde en memoire la meilleure solution rencontree.

Budget : chaque voisin admissible tire et dont on calcule le gain compte pour
UNE evaluation (calcul incremental). Un voisin non admissible est ecarte sans
calcul de gain, donc il ne compte pas. La solution de depart compte aussi
(PROTOCOLE.md, section 5). On s'arrete des que evaluations == max_evals.
"""
import time

import numpy as np

from src.knapsack import gain, random_solution


def _tirer_mouvement(x, p, w, c, poids_x, rng, p_swap):
    """Tire un mouvement admissible au hasard.
    Retourne (variation de gain, variation de poids, i, j) ou None.
    j = -1 : flip de l'objet i. Sinon : echange (on retire i, on ajoute j)."""
    n = len(x)
    for essai in range(50):
        if rng.random() < p_swap:
            # echange : un objet dans le sac et un objet hors du sac
            dedans = np.flatnonzero(x == 1)
            dehors = np.flatnonzero(x == 0)
            if len(dedans) > 0 and len(dehors) > 0:
                i = int(dedans[rng.integers(len(dedans))])
                j = int(dehors[rng.integers(len(dehors))])
                if poids_x - w[i] + w[j] <= c:
                    return int(p[j] - p[i]), int(w[j] - w[i]), i, j
        else:
            # flip : on ajoute ou on retire un objet
            i = int(rng.integers(n))
            if x[i] == 0:
                d_gain, d_poids = int(p[i]), int(w[i])
            else:
                d_gain, d_poids = -int(p[i]), -int(w[i])
            if poids_x + d_poids <= c:
                return d_gain, d_poids, i, -1
    # rien d'admissible tire : on retire un objet du sac (toujours admissible)
    dedans = np.flatnonzero(x == 1)
    if len(dedans) == 0:
        return None
    i = int(dedans[rng.integers(len(dedans))])
    return -int(p[i]), -int(w[i]), i, -1


def run(inst, x0, seed, max_evals, prob=0.02, p_swap=0.0):
    """Recherche locale probabiliste.

    inst      : Instance (p, w, c, n)
    x0        : solution de depart admissible (si None : solution aleatoire)
    seed      : graine du generateur aleatoire
    max_evals : budget d'evaluations
    prob      : probabilite d'accepter un voisin qui fait baisser le gain
                (0 = on n'accepte que les voisins qui ne font pas baisser le gain)
    p_swap    : probabilite de tirer un echange plutot qu'un flip (0 = flips seulement)
    """
    debut = time.perf_counter()
    rng = np.random.default_rng(seed)
    p, w, c = inst.p, inst.w, inst.c

    # ---- solution de depart (elle compte pour une evaluation)
    if x0 is None:
        x = random_solution(inst, rng)
    else:
        x = np.array(x0, dtype=np.int8)         # copie : x0 n'est jamais modifie
    gain_x = gain(inst, x)
    poids_x = int(np.dot(w, x))
    if poids_x > c:
        raise ValueError("La solution de depart doit etre admissible")
    evaluations = 1

    best_x = x.copy()
    best_gain = gain_x
    temps_best = time.perf_counter() - debut
    history = [(evaluations, best_gain)]

    while evaluations < max_evals:
        # ---- 1. tirer un voisin admissible au hasard (1 evaluation)
        mouvement = _tirer_mouvement(x, p, w, c, poids_x, rng, p_swap)
        if mouvement is None:
            break                                # aucun mouvement possible
        d_gain, d_poids, i, j = mouvement
        evaluations += 1

        # ---- 2. accepter si le gain ne baisse pas, sinon avec la probabilite prob
        if d_gain >= 0 or rng.random() < prob:
            x[i] = 1 - x[i]
            if j >= 0:
                x[j] = 1 - x[j]
            poids_x += d_poids
            gain_x += d_gain

            # ---- 3. retenir le meilleur
            if gain_x > best_gain:
                best_gain = gain_x
                best_x = x.copy()
                temps_best = time.perf_counter() - debut
                history.append((evaluations, best_gain))

    return {
        "best_x": best_x,
        "best_gain": int(best_gain),
        "time_to_best_s": temps_best,
        "time_total_s": time.perf_counter() - debut,
        "evaluations": int(evaluations),
        "history": history,
    }
