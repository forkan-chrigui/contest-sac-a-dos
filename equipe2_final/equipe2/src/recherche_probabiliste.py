"""Recherche locale probabiliste pour le sac a dos 0-1 (equipe 2).

Algorithme (celui ecrit sur la feuille) :

    1. Creation de la solution initiale (heuristique : le glouton)
         - test d'admissibilite
         - correction (on corrige la solution initiale si elle n'est pas admissible)
         - calcul du gain
    2. Mouvement : le flip (inverser un objet j)
         - verification d'admissibilite (on elimine le voisin s'il n'est pas admissible)
         - optionnel : construire le voisinage d'une solution, appliquer le mouvement
           sur toutes les solutions
    3. Probabiliste : avec la probabilite `prob`, on fait une recherche ALEATOIRE
    4. Plusieurs repliques (variation de la probabilite)

    S_best := S
    pour i de 1 a N                              (N = nombre d'iterations)
        Alea := Random(1..m)                     (m = taille du probleme = n objets)
        pour j de 1 a m
            S' := mouvement sur j (flip de l'objet j)
            verifier l'admissibilite de S'       (sinon : X, on passe au j suivant)
            comparer avec S_best                 (on teste au fur et a mesure)
            si j == Alea alors Resultat := S'    (le voisin tire au hasard)
        S := Resultat avec la probabilite prob (recherche aleatoire),
             sinon S := meilleur voisin de S si il ameliore S

Choix d'interpretation (la feuille ne dit pas tout) :
    - le voisin "Alea" est pris seulement avec la probabilite `prob`, meme s'il fait baisser
      le gain : c'est ce qui permet de sortir d'un optimum local ;
    - sinon on prend le meilleur voisin du parcours, s'il ameliore strictement S ;
    - si le voisin j == Alea n'est pas admissible, on prend le premier voisin admissible
      apres lui (j > Alea) ;
    - S_best garde la meilleure solution rencontree pendant tout le parcours.

Structures utilisees : S est une liste de 0 et de 1 ; l'historique est une liste de tuples
(evaluations, gain) ; le resultat est un dictionnaire. La solution est convertie en vecteur
NumPy (int8) a la fin, pour le benchmark de l'equipe 1.

Interface commune (INTERFACE.md, section 6) :
    run(inst, x0, seed, max_evals, **params) -> dict

Budget (PROTOCOLE.md, section 5) : x0 compte pour une evaluation ; chaque voisin admissible
dont on calcule le gain compte pour UNE evaluation (calcul incremental). Un voisin non
admissible est ecarte sans calcul de gain : il ne compte pas. On s'arrete des que
evaluations == max_evals, jamais au-dela.
"""
import time

import numpy as np

from src.knapsack import repair


# ---------- Valeur et poids d'une solution ----------
def profit(x, p):
    """Gain total de la solution x."""
    return sum(p[i] for i in range(len(x)) if x[i] == 1)


def poids(x, w):
    """Poids total de la solution x."""
    return sum(w[i] for i in range(len(x)) if x[i] == 1)


# ---------- Solution initiale : glouton, test d'admissibilite, correction ----------
def remplir(w, c, ordre):
    """Glouton du cours : parcourt les objets dans 'ordre' et prend ceux qui tiennent encore."""
    x, w_conso = [0] * len(w), 0
    for i in ordre:
        if w[i] + w_conso <= c:
            x[i] = 1
            w_conso += w[i]
    return x


def meilleur_glouton(inst):
    """Meilleure solution des 3 gloutons (ratio p/w, profit, poids). Retourne une liste de 0/1."""
    p, w, c, n = inst.p.tolist(), inst.w.tolist(), inst.c, inst.n
    ordres = [sorted(range(n), key=lambda i: p[i] / w[i], reverse=True),     # ratio decroissant
              sorted(range(n), key=lambda i: p[i], reverse=True),            # profit decroissant
              sorted(range(n), key=lambda i: w[i])]                          # poids croissant
    solutions = [remplir(w, c, ordre) for ordre in ordres]
    return max(solutions, key=lambda x: profit(x, p))


def est_admissible(S, w, c):
    """Test d'admissibilite : le poids de S ne depasse pas la capacite c."""
    return poids(S, w) <= c


def solution_initiale(inst, x0):
    """Solution de depart : x0 si on la donne, sinon le meilleur glouton.

    Test d'admissibilite, puis correction avec le repair du socle commun (PROTOCOLE.md,
    section 6) si elle n'est pas admissible. Retourne une liste de 0 et de 1 ;
    x0 n'est jamais modifie.
    """
    S = meilleur_glouton(inst) if x0 is None else [int(v) for v in x0]
    if not est_admissible(S, inst.w.tolist(), inst.c):
        S = [int(v) for v in repair(inst, np.array(S, dtype=np.int8))]
    return S


# ---------- Affichage (trace) ----------
def en_texte(x):
    """Solution sous forme de texte (ex. 0101), comme dans le cours."""
    return "".join(str(int(v)) for v in x)


# ---------- Recherche locale probabiliste ----------
def recherche_probabiliste(inst, x0, seed, max_evals, prob=0.02, n_iter=None, trace=False):
    """Recherche locale probabiliste (flip).

    inst      : Instance
    x0        : solution de depart (si None : meilleur glouton ; si non admissible : corrigee)
    seed      : graine du generateur aleatoire (tirage de Alea et de la probabilite)
    max_evals : budget d'evaluations
    prob      : probabilite de recherche aleatoire (0 = descente pure, jamais de voisin
                aleatoire)
    n_iter    : nombre d'iterations N (None = on itere jusqu'a la fin du budget)
    trace     : True pour afficher chaque iteration
    """
    debut = time.perf_counter()
    rng = np.random.default_rng(seed)
    p, w, c = inst.p.tolist(), inst.w.tolist(), inst.c
    m = inst.n                                       # taille du probleme

    # ---- 1. solution initiale (admissible apres correction) ; elle compte pour 1 evaluation
    S = solution_initiale(inst, x0)
    valeur_S = profit(S, p)
    charge_S = poids(S, w)
    evaluations = 1

    S_best, valeur_best = list(S), valeur_S
    temps_best = time.perf_counter() - debut
    historique = [(evaluations, valeur_best)]

    # ---- 2. iterations
    i = 0
    while evaluations < max_evals and (n_iter is None or i < n_iter):
        i += 1
        alea = int(rng.integers(m))                  # Alea = Random(1..m)  (indice 0..m-1)
        voisin_alea = None                           # (j, valeur, charge) du voisin Alea
        meilleur = None                              # (j, valeur, charge) du meilleur voisin

        for j in range(m):
            if evaluations >= max_evals:
                break
            # mouvement sur j : S' = flip de l'objet j (valeur et charge en incremental)
            if S[j] == 0:
                charge_v, valeur_v = charge_S + w[j], valeur_S + p[j]
            else:
                charge_v, valeur_v = charge_S - w[j], valeur_S - p[j]
            # verification de l'admissibilite : sinon X, on elimine S' (0 evaluation)
            if charge_v > c:
                continue
            evaluations += 1

            # comparer avec S_best (au fur et a mesure)
            if valeur_v > valeur_best:
                valeur_best = valeur_v
                S_best = list(S)
                S_best[j] = 1 - S_best[j]
                temps_best = time.perf_counter() - debut
                historique.append((evaluations, valeur_best))

            # meilleur voisin du parcours (premier rencontre en cas d'egalite)
            if meilleur is None or valeur_v > meilleur[1]:
                meilleur = (j, valeur_v, charge_v)
            # si j == Alea alors Resultat = S' (premier voisin admissible a partir de Alea)
            if j >= alea and voisin_alea is None:
                voisin_alea = (j, valeur_v, charge_v)

        # ---- 3. choix du prochain S : recherche aleatoire avec la probabilite prob
        if meilleur is None:
            if trace:
                print(f"Iteration {i} : S={en_texte(S)} ({valeur_S}) aucun voisin admissible : ARRET")
            break                                    # V(S) vide (ou budget epuise)
        choix, raison = None, ""
        if voisin_alea is not None and rng.random() < prob:
            choix, raison = voisin_alea, "aleatoire"
        elif meilleur[1] > valeur_S:
            choix, raison = meilleur, "meilleur voisin"
        if trace:
            texte = f"{raison} j={choix[0]} ({choix[1]})" if choix else "on reste sur S"
            print(f"Iteration {i} : S={en_texte(S)} ({valeur_S})  Alea={alea}  -> {texte}")
        if choix is None:
            if prob == 0:
                break                                # optimum local, et rien d'aleatoire : ARRET
            continue
        j, valeur_S, charge_S = choix
        S[j] = 1 - S[j]

    if trace:
        print(f"Conclusion : S_best={en_texte(S_best)} ({valeur_best})")

    return {
        "best_x": np.array(S_best, dtype=np.int8),
        "best_gain": int(valeur_best),
        "time_to_best_s": temps_best,
        "time_total_s": time.perf_counter() - debut,
        "evaluations": int(evaluations),
        "history": historique,
    }


# Nom impose par INTERFACE.md (section 6) pour la signature commune
run = recherche_probabiliste


# ======================================================================
# Plusieurs repliques (variation de la probabilite)
#
# On relance la recherche avec plusieurs valeurs de `prob`, depuis la meme solution
# de depart (le meilleur glouton), et on garde la meilleure solution trouvee.
#
# Budget (PROTOCOLE.md) : max_evals est le budget GLOBAL (100 * n par defaut). Il est
# partage a parts egales entre les repliques, donc evaluations <= max_evals.
# ======================================================================
PROBAS = (0.0, 0.01, 0.02, 0.05, 0.1)


def recherche_probabiliste_repliques(inst, seed=0, max_evals=None, probas=PROBAS, x0=None):
    """Plusieurs repliques de la recherche probabiliste avec des probabilites differentes.

    inst      : Instance
    seed      : graine ; la replique k utilise la graine seed + k
    max_evals : budget GLOBAL d'evaluations (defaut : 100 * n)
    probas    : les probabilites de recherche aleatoire, une par replique
    x0        : solution de depart commune (None = meilleur glouton)

    Retourne un dictionnaire (cles de INTERFACE.md, plus) :
        prob_gagnante : la probabilite de la replique qui a donne la meilleure solution
        repliques     : une ligne par replique (prob, gain, evaluations, temps_ms)
    """
    debut = time.perf_counter()
    if max_evals is None:
        max_evals = 100 * inst.n
    budget = max(1, max_evals // len(probas))
    depart = solution_initiale(inst, x0)

    meilleur, lignes, evaluations = None, [], 0
    historique, temps_best = [], 0.0
    for k, prob in enumerate(probas):
        t0 = time.perf_counter()
        r = recherche_probabiliste(inst, depart, seed + k, budget, prob=prob)
        duree = time.perf_counter() - t0
        lignes.append({"prob": prob, "gain": int(r["best_gain"]),
                       "evaluations": int(r["evaluations"]), "temps_ms": duree * 1000})
        if meilleur is None or r["best_gain"] > meilleur["gain"]:
            meilleur = {"x": r["best_x"], "gain": r["best_gain"], "prob": prob}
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
        "prob_gagnante": meilleur["prob"],
        "repliques": lignes,
    }


# ---------- Adaptateurs pour benchmark.py : run(inst, x0, seed, max_evals, **params) ----------
def lancer_probabiliste(inst, x0=None, seed=0, max_evals=None, **params):
    """Une seule recherche probabiliste (params : prob, n_iter)."""
    if max_evals is None:
        max_evals = 100 * inst.n
    return recherche_probabiliste(inst, x0, seed, max_evals,
                                  prob=float(params.get("prob", 0.02)),
                                  n_iter=params.get("n_iter"))


def lancer_repliques(inst, x0=None, seed=0, max_evals=None, **params):
    """Plusieurs repliques (params : probas)."""
    return recherche_probabiliste_repliques(inst, seed, max_evals,
                                            probas=tuple(params.get("probas", PROBAS)), x0=x0)


def afficher_repliques(inst, r, optimum=None):
    """Affiche le resultat de recherche_probabiliste_repliques."""
    print(f"Instance : {inst.name}  (n = {inst.n}, capacite = {inst.c}, optimum = {optimum})")
    print(f"   {'prob':<10}{'gain':>12}{'evals':>8}{'temps (ms)':>12}")
    for l in r["repliques"]:
        print(f"   {l['prob']:<10}{l['gain']:>12}{l['evaluations']:>8}{l['temps_ms']:>12.3f}")
    print(f"Meilleure solution : {r['best_gain']}  (prob : {r['prob_gagnante']})")
    print(f"Temps total : {r['time_total_s'] * 1000:.3f} ms")


if __name__ == "__main__":
    import sys
    from src.knapsack import read_instance
    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/SubsetSum/n00100/R01000/s000.kp"
    inst = read_instance(chemin)
    afficher_repliques(inst, recherche_probabiliste_repliques(inst))
