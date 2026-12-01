"""Recherche tabou pour le sac a dos 0-1 (equipe 2).

Interface commune (INTERFACE.md, section 6) :
    run(inst, x0, seed, max_evals, **params) -> dict

Principe :
  - a chaque iteration on regarde des voisins admissibles de la solution
    courante et on se deplace vers le MEILLEUR, meme s'il est moins bon
    que la solution actuelle (c'est ce qui permet de sortir d'un optimum local) ;
  - les objets modifies deviennent "tabous" pendant `tenure` iterations :
    on ne peut pas les modifier tout de suite (ca evite de tourner en rond) ;
  - aspiration : un mouvement tabou est permis s'il donne un gain meilleur
    que le meilleur gain trouve jusqu'ici.

Voisinage :
  - flip : on ajoute ou on retire un objet (on en regarde au plus `n_flips`,
    tires au hasard parmi les flips admissibles) ;
  - echange : on retire un objet i et on en ajoute un autre j. Il y en a trop
    pour tous les regarder (budget), donc on en tire `n_swaps` au hasard.

Budget : chaque voisin dont on calcule le gain compte pour UNE evaluation
(calcul incremental : gain courant +/- profit). La solution de depart compte
aussi (PROTOCOLE.md, section 5). On s'arrete des que evaluations == max_evals.
"""
import time

import numpy as np

from src.knapsack import gain, random_solution


def run(inst, x0, seed, max_evals, tenure=10, n_swaps=5, n_flips=20):
    """Recherche tabou.

    inst      : Instance (p, w, c, n)
    x0        : solution de depart admissible (si None : solution aleatoire)
    seed      : graine du generateur aleatoire
    max_evals : budget d'evaluations
    tenure    : duree tabou (en iterations)
    n_swaps   : nombre d'echanges tires au hasard par iteration (0 = flips seulement)
    n_flips   : nombre maximal de flips evalues par iteration, tires au hasard
                parmi les flips admissibles (None = tous)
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

    # tabou_jusqua[i] = premiere iteration ou l'objet i n'est plus tabou
    tabou_jusqua = np.zeros(inst.n, dtype=np.int64)
    iteration = 0

    while evaluations < max_evals:
        iteration += 1

        # ---- 1. voisins admissibles par flip : tableaux (variation de gain, i, j)
        signe = 1 - 2 * x.astype(np.int64)          # +1 si on ajoute, -1 si on retire
        d_poids = signe * w
        indices = np.flatnonzero(poids_x + d_poids <= c)
        if n_flips is not None and len(indices) > n_flips:
            indices = rng.choice(indices, size=n_flips, replace=False)
        d_gain = (signe * p)[indices]
        i_liste = indices
        j_liste = np.full(len(indices), -1)

        # ---- 2. echanges tires au hasard (retirer i, ajouter j)
        if n_swaps > 0:
            dedans = np.flatnonzero(x == 1)
            dehors = np.flatnonzero(x == 0)
            if len(dedans) > 0 and len(dehors) > 0:
                i_s = rng.choice(dedans, size=n_swaps)
                j_s = rng.choice(dehors, size=n_swaps)
                ok = poids_x - w[i_s] + w[j_s] <= c
                i_s, j_s = i_s[ok], j_s[ok]
                d_gain = np.concatenate([d_gain, p[j_s] - p[i_s]])
                i_liste = np.concatenate([i_liste, i_s])
                j_liste = np.concatenate([j_liste, j_s])

        nb = len(d_gain)
        if nb == 0:
            break                                    # aucun mouvement possible

        # ---- 3. budget : on ne depasse jamais max_evals
        restant = max_evals - evaluations
        if nb > restant:
            garde = rng.choice(nb, size=restant, replace=False)
            d_gain, i_liste, j_liste = d_gain[garde], i_liste[garde], j_liste[garde]
            nb = restant
        evaluations_avant = evaluations
        evaluations += nb

        # ---- 4. mouvements autorises : non tabous, ou aspiration
        est_tabou = tabou_jusqua[i_liste] > iteration
        avec_j = j_liste >= 0
        est_tabou |= avec_j & (tabou_jusqua[np.maximum(j_liste, 0)] > iteration)
        aspiration = gain_x + d_gain > best_gain
        autorise = ~est_tabou | aspiration
        if not autorise.any():
            autorise[:] = True                       # tout est tabou : on autorise tout

        # ---- 5. choisir le meilleur mouvement (au hasard s'il y a egalite)
        scores = np.where(autorise, d_gain, np.iinfo(np.int64).min)
        meilleurs = np.flatnonzero(scores == scores.max())
        m = int(rng.choice(meilleurs))
        i, j = int(i_liste[m]), int(j_liste[m])

        # ---- 6. appliquer le mouvement
        x[i] = 1 - x[i]
        poids_x += int(w[i]) if x[i] == 1 else -int(w[i])
        tabou_jusqua[i] = iteration + tenure + 1
        if j >= 0:
            x[j] = 1 - x[j]
            poids_x += int(w[j]) if x[j] == 1 else -int(w[j])
            tabou_jusqua[j] = iteration + tenure + 1
        gain_x += int(d_gain[m])

        # ---- 7. retenir le meilleur
        if gain_x > best_gain:
            best_gain = gain_x
            best_x = x.copy()
            temps_best = time.perf_counter() - debut
            history.append((evaluations_avant + m + 1, best_gain))

    return {
        "best_x": best_x,
        "best_gain": int(best_gain),
        "time_to_best_s": temps_best,
        "time_total_s": time.perf_counter() - debut,
        "evaluations": int(evaluations),
        "history": history,
    }
