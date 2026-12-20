"""Recherche locale (hill-climbing) pour le sac a dos 0-1 (equipe 2).

Methode du cours (Chap. 2, "Approches heuristiques par voisinage") :
    - partir d'une solution realisable S ;
    - construire le voisinage V(S) ;
    - choisir la meilleure solution de V(S), si elle ameliore S (s'il y en a une !) ;
    - sinon : ARRET, S est un optimum local.

Voisinage : le flip (une inversion a la fois). Si aucun flip n'ameliore S et que
echange=True, on change de voisinage : on construit alors V(S) avec les echanges
(retirer un objet, en ajouter un autre). Un flip seul ne peut qu'ajouter un objet
(retirer fait toujours baisser le gain) : l'echange permet de continuer.

Structures utilisees : S est une liste de 0 et de 1 ; V(S) est une liste de tuples
(mouvement, valeur) ; l'historique est une liste de tuples (evaluations, gain) ; le
resultat est un dictionnaire. La solution est convertie en vecteur NumPy (int8) a la
fin, pour le benchmark de l'equipe 1.

Algorithme deterministe (la graine ne sert que si x0 est None).

Interface commune (INTERFACE.md, section 6) :
    run(inst, x0, seed, max_evals, **params) -> dict

Budget (PROTOCOLE.md, section 5) : x0 compte pour une evaluation ; chaque voisin
admissible de V(S) compte pour UNE evaluation (calcul incremental). On s'arrete des que
evaluations >= max_evals, jamais au-dela : si V(S) depasse le budget restant, on ne
garde que ses premiers voisins.

Avec trace=True, chaque iteration est affichee comme dans les corriges du cours :
    Iteration 1 : S=0101 (7)
        V(S)={1101(X) ; 0001(3) ; 0111(10) ; 0100(4)}
        Meilleure solution de V(S) : 0111 (10)
(a utiliser sur de petites instances).
"""
import time

import numpy as np

from src.knapsack import random_solution
from src.neighborhood import appliquer, poids, profit, voisinage_echange, voisinage_flip


def meilleur_voisin(V):
    """Meilleure solution de V(S) : le tuple (mouvement, valeur) de plus grande valeur.

    En cas d'egalite on garde le premier rencontre. Retourne None si V est vide.
    """
    meilleur = None
    for voisin in V:
        if meilleur is None or voisin[1] > meilleur[1]:
            meilleur = voisin
    return meilleur


def en_texte(x):
    """Solution sous forme de texte (ex. 0101), comme dans le cours."""
    return "".join(str(int(v)) for v in x)


def afficher_iteration(inst, S, valeur_S, k, V, BestV):
    """Affiche une iteration au format des corriges du cours."""
    valeurs = {mouvement[1]: valeur for mouvement, valeur in V}      # {objet: valeur du voisin}
    morceaux = []
    for i in range(inst.n):
        voisin = en_texte(appliquer(S, ("flip", i)))
        if i in valeurs:
            morceaux.append(f"{voisin}({valeurs[i]})")
        else:
            morceaux.append(f"{voisin}(X)")
    print(f"Iteration {k} : S={en_texte(S)} ({valeur_S})")
    print("    V(S)={" + " ; ".join(morceaux) + "}")
    if BestV is None:
        print("    V(S) est vide")
    else:
        print(f"    Meilleure solution de V(S) : {en_texte(appliquer(S, BestV[0]))} ({BestV[1]})")


def recherche_locale(inst, x0, seed, max_evals, echange=False, trace=False):
    """Recherche locale (hill-climbing).

    inst      : Instance
    x0        : solution de depart admissible (si None : solution aleatoire)
    seed      : graine (utilisee seulement si x0 est None)
    max_evals : budget d'evaluations
    echange   : True pour changer de voisinage (echanges) quand plus aucun flip n'ameliore
    trace     : True pour afficher chaque iteration comme dans le cours
    """
    debut = time.perf_counter()
    p, w, c = inst.p.tolist(), inst.w.tolist(), inst.c

    # ---- solution de depart S (elle compte pour une evaluation)
    if x0 is None:
        x0 = random_solution(inst, np.random.default_rng(seed))
    S = [int(v) for v in x0]                        # copie : x0 n'est jamais modifie
    if poids(S, w) > c:
        raise ValueError("La solution de depart doit etre admissible")
    valeur_S = profit(S, p)
    evaluations = 1
    temps_best = time.perf_counter() - debut
    historique = [(evaluations, valeur_S)]

    k = 0
    while evaluations < max_evals:
        k += 1

        # ---- construire V(S) avec le flip, dans la limite du budget restant
        V = voisinage_flip(inst, S)[:max_evals - evaluations]
        evaluations += len(V)
        BestV = meilleur_voisin(V)
        if trace:
            afficher_iteration(inst, S, valeur_S, k, V, BestV)

        # ---- aucun flip n'ameliore : changement de voisinage (echanges)
        if (BestV is None or BestV[1] <= valeur_S) and echange and evaluations < max_evals:
            V = voisinage_echange(inst, S)[:max_evals - evaluations]
            evaluations += len(V)
            BestV = meilleur_voisin(V)
            if trace:
                if BestV is None:
                    print(f"    Plus de flip qui ameliore : voisinage echange, {len(V)} voisins")
                else:
                    print(f"    Plus de flip qui ameliore : voisinage echange, "
                          f"{len(V)} voisins, meilleure valeur : {BestV[1]}")

        # ---- la meilleure solution de V(S) ameliore-t-elle S ?
        if BestV is not None and BestV[1] > valeur_S:
            S = appliquer(S, BestV[0])
            valeur_S = BestV[1]
            historique.append((evaluations, valeur_S))
            temps_best = time.perf_counter() - debut
        else:
            if trace:
                print("    La meilleure solution de V(S) n'ameliore pas S : ARRET (optimum local)")
            break

    if trace:
        print(f"Conclusion : S={en_texte(S)} ({valeur_S})")

    # la descente est monotone : la meilleure solution est la solution courante
    return {
        "best_x": np.array(S, dtype=np.int8),
        "best_gain": int(valeur_S),
        "time_to_best_s": temps_best,
        "time_total_s": time.perf_counter() - debut,
        "evaluations": int(evaluations),
        "history": historique,
    }


# Nom impose par INTERFACE.md (section 6) pour la signature commune
run = recherche_locale


# ======================================================================
# Recherche locale a departs multiples (consigne de l'equipe 2)
#
#   1. 1er depart  : la MEILLEURE solution des gloutons (ratio, profit, poids) ;
#   2. puis        : nb_aleatoires (10) departs aleatoires ;
#   3. on garde la meilleure solution trouvee parmi les 11 departs.
#
# Les 10 departs aleatoires sont starting_solutions(inst, 10, 0) du socle commun :
# les 5 premiers sont exactement les 5 departs communs du protocole (start_id 0 a 4).
#
# Budget (PROTOCOLE.md) : max_evals est le budget GLOBAL (100 * n par defaut). Il est
# partage a parts egales entre les 11 departs, donc evaluations <= max_evals.
# Les temps d'execution (glouton, voisinage, recherche locale, total) sont mesures.
# ======================================================================
from src.greedy import meilleur_glouton
from src.knapsack import starting_solutions
from src.neighborhood import voisinage_avec_temps


def recherche_locale_multi_departs(inst, seed=0, max_evals=None, nb_aleatoires=10,
                                   echange=True):
    """Recherche locale depuis le meilleur glouton, puis depuis nb_aleatoires departs aleatoires.

    inst          : Instance
    seed          : graine des departs aleatoires (0 = departs communs du protocole)
    max_evals     : budget GLOBAL d'evaluations (defaut : 100 * n)
    nb_aleatoires : nombre de departs aleatoires (10)
    echange       : True pour utiliser aussi le voisinage echange

    Retourne un dictionnaire (cles de INTERFACE.md, plus les temps) :
        best_x, best_gain, evaluations, time_to_best_s, time_total_s, history
        depart_gagnant            : "glouton_xxx" ou "aleatoire k"
        temps_glouton_ms          : temps cumule des 3 gloutons
        temps_voisinage_ms        : temps de construction de V(S) (flip) autour du glouton
        temps_recherche_locale_ms : temps cumule des 11 recherches locales
        temps_total_ms            : temps total (gloutons + voisinage + recherches locales)
        departs                   : une ligne par depart
    """
    debut = time.perf_counter()
    if max_evals is None:
        max_evals = 100 * inst.n
    budget_depart = max(1, max_evals // (nb_aleatoires + 1))

    # ---- 1. glouton : meilleure solution des 3 gloutons
    g = meilleur_glouton(inst)

    # ---- 2. temps de construction du voisinage V(S) autour de la solution du glouton
    _, temps_voisinage = voisinage_avec_temps(inst, g["x"], "flip")

    # ---- 3. departs : d'abord le glouton, puis les aleatoires
    departs = [(g["nom"], g["x"])]
    for k, x in enumerate(starting_solutions(inst, nb_aleatoires, seed)):
        departs.append((f"aleatoire {k}", x))

    p = inst.p.tolist()
    meilleur, lignes, evaluations, temps_rl = None, [], 0, 0.0
    historique, temps_best = [], 0.0
    for nom, x0 in departs:
        t0 = time.perf_counter()
        r = recherche_locale(inst, x0, seed, budget_depart, echange=echange)
        duree = time.perf_counter() - t0
        temps_rl += duree * 1000
        lignes.append({"depart": nom, "gain_depart": int(profit(x0, p)),
                       "gain": int(r["best_gain"]), "evaluations": int(r["evaluations"]),
                       "temps_ms": duree * 1000})
        if meilleur is None or r["best_gain"] > meilleur["gain"]:
            meilleur = {"x": r["best_x"], "gain": r["best_gain"], "depart": nom}
            temps_best = time.perf_counter() - debut
            historique.append((evaluations + r["evaluations"], int(r["best_gain"])))
        evaluations += r["evaluations"]

    return {
        "best_x": meilleur["x"],
        "best_gain": int(meilleur["gain"]),
        "evaluations": int(evaluations),
        "time_to_best_s": temps_best,
        "time_total_s": time.perf_counter() - debut,
        "history": historique,
        "depart_gagnant": meilleur["depart"],
        "temps_glouton_ms": g["temps_total_ms"],
        "details_gloutons": g["details"],           # (nom, gain, temps_ms) des 3 gloutons
        "temps_voisinage_ms": temps_voisinage,
        "temps_recherche_locale_ms": temps_rl,
        "temps_total_ms": (time.perf_counter() - debut) * 1000,
        "departs": lignes,
    }


def lancer_multi_departs(inst, x0=None, seed=0, max_evals=None, **params):
    """Adaptateur pour benchmark.py : run(inst, x0, seed, max_evals, **params) -> dict."""
    return recherche_locale_multi_departs(
        inst, seed, max_evals,
        nb_aleatoires=int(params.get("nb_aleatoires", 10)),
        echange=bool(params.get("echange", True)))


def afficher_multi_departs(inst, r, optimum=None):
    """Affiche le resultat de recherche_locale_multi_departs avec les temps."""
    print(f"Instance : {inst.name}  (n = {inst.n}, capacite = {inst.c}, optimum = {optimum})")
    print(f"   {'depart':<16}{'gain depart':>12}{'gain final':>12}{'evals':>8}{'temps (ms)':>12}")
    for l in r["departs"]:
        print(f"   {l['depart']:<16}{l['gain_depart']:>12}{l['gain']:>12}"
              f"{l['evaluations']:>8}{l['temps_ms']:>12.3f}")
    print(f"Meilleure solution : {r['best_gain']}  (depart : {r['depart_gagnant']})")
    print(f"Temps glouton (3 gloutons)      : {r['temps_glouton_ms']:.4f} ms")
    print(f"Temps voisinage (construction)  : {r['temps_voisinage_ms']:.4f} ms")
    print(f"Temps recherche locale (cumule) : {r['temps_recherche_locale_ms']:.3f} ms")
    print(f"Temps total                     : {r['temps_total_ms']:.3f} ms")


if __name__ == "__main__":
    import sys
    from src.knapsack import read_instance
    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/SubsetSum/n00100/R01000/s000.kp"
    inst = read_instance(chemin)
    afficher_multi_departs(inst, recherche_locale_multi_departs(inst))
