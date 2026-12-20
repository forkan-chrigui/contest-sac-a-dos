"""Recuit simule pour le sac a dos 0-1 (equipe 2).

Methode du cours (metaheuristique a solution unique, critere de Metropolis) :

    S := solution de depart ; T := T0
    tant qu'il reste du budget
        tirer au hasard un voisin V dans V(S)
        delta := valeur(V) - valeur(S)
        si delta >= 0 : on accepte V
        sinon         : on accepte V avec la probabilite exp(delta / T)
        T := nouvelle temperature (refroidissement : de T0 vers Tf)
    retourner la meilleure solution rencontree

Au debut T est grande : on accepte presque tout (exploration). A la fin T est petite :
on n'accepte plus que les voisins meilleurs (intensification).

Deux voisinages (mouvement flip du cours, voir src/neighborhood.py) :
    "flip"        : on inverse UN objet ; si le sac deborde, le voisin est refuse (le "X" du cours) ;
    "remplissage" : on inverse un objet, puis
                      1) si le sac deborde, on retire des objets au hasard (reparation) ;
                      2) on ajoute au hasard des objets qui tiennent encore (completion).
Le voisin "remplissage" est toujours admissible et garde le sac bien rempli : sur les
instances StronglyCorrelated il est 10 a 20 fois meilleur que le flip seul (voir results/).

Parametres fixes de l'equipe 2 (PARAMETRES.md) :
    taux = 0.1 : T0 est choisie pour qu'une perte egale au profit moyen soit acceptee
                 avec la probabilite 0.1 (voir temperature_initiale) ;
    Tf = 1 ; schema = "geometrique" ; voisinage = "remplissage".

Structures utilisees : une solution S est une liste de 0 et de 1 ; p et w sont des listes ;
l'historique est une liste de tuples (evaluations, meilleur gain) ; le resultat est un
dictionnaire. La solution est convertie en vecteur NumPy (int8) a la fin, pour le
benchmark de l'equipe 1. Les listes ne sont jamais modifiees en place (flip renvoie une copie).

Interface commune (INTERFACE.md, section 6) :
    run(inst, x0, seed, max_evals, **params) -> dict
Alias de nom (section 7) : annealing.

Budget (PROTOCOLE.md, section 5) : x0 compte pour une evaluation ; ensuite chaque voisin
tire compte pour UNE evaluation, meme s'il est refuse. On utilise exactement max_evals
evaluations. Seul le generateur np.random.default_rng(seed) est utilise : meme seed,
meme resultat.

Avec trace=True, chaque iteration est affichee comme dans les corriges du cours :
    Iteration 1 : T=21.70, S=0101 (7)
        voisin V=0111 (10), delta=+3 : accepte
(a utiliser sur de petites instances).
"""
import math
import time

import numpy as np

from src.knapsack import random_solution
from src.neighborhood import flip, poids, profit


# ---------- Outils : temperature et critere de Metropolis ----------
def tirer(rng, m):
    """Entier au hasard entre 0 et m - 1."""
    return int(rng.random() * m)


def temperature_initiale(p, taux=0.1):
    """T0 telle qu'une perte egale au profit moyen est acceptee avec la probabilite 'taux'.

    exp(-moyenne / T0) = taux  donne  T0 = -moyenne / ln(taux).
    """
    if not 0 < taux < 1:
        raise ValueError("taux doit etre strictement entre 0 et 1")
    moyenne = sum(p) / len(p)
    return -moyenne / math.log(taux)


def temperature(k, T0, Tf, iterations, schema="geometrique"):
    """Temperature a l'iteration k (de 0 a iterations - 1) : T0 au debut, Tf a la fin.

    "geometrique" : T est multipliee par le meme coefficient a chaque iteration ;
    "lineaire"    : T diminue de la meme valeur a chaque iteration.
    """
    avancement = k / iterations                      # entre 0 et 1
    if schema == "geometrique":
        return T0 * (Tf / T0) ** avancement
    if schema == "lineaire":
        return T0 - (T0 - Tf) * avancement
    raise ValueError("schema doit etre 'geometrique' ou 'lineaire'")


def probabilite(delta, T):
    """Probabilite d'accepter un voisin : 1 s'il est meilleur, exp(delta / T) sinon."""
    if delta >= 0:
        return 1.0
    return math.exp(delta / T)


def accepter(rng, delta, T):
    """Critere de Metropolis : True si on accepte le voisin."""
    return rng.random() < probabilite(delta, T)


# ---------- Voisin ----------
def reparer(p, w, c, V, delta, charge_V, garder, rng):
    """Tant que le sac deborde, retire au hasard un objet de V (sauf 'garder').

    delta et charge_V sont la variation de profit et le poids de V avant la reparation.
    V est modifie. Retourne (delta, charge_V) apres reparation.
    """
    if charge_V <= c:
        return delta, charge_V
    dans_le_sac = [i for i in range(len(V)) if V[i] == 1 and i != garder]
    while charge_V > c:
        i = dans_le_sac.pop(tirer(rng, len(dans_le_sac)))
        V[i] = 0
        delta -= p[i]
        charge_V -= w[i]
    return delta, charge_V


def completer(p, w, c, S, V, delta, charge_V, rng):
    """Ajoute dans V, au hasard, des objets qui tiennent encore dans le sac.

    On ne reprend pas les objets de S (ceux qui sont a 1 dans S ont ete retires a dessein).
    V est modifie. Retourne (delta, charge_V) apres completion.
    """
    place = c - charge_V
    candidats = [i for i in range(len(V)) if S[i] == 0 and V[i] == 0 and w[i] <= place]
    while len(candidats) > 0:
        i = candidats.pop(tirer(rng, len(candidats)))
        V[i] = 1
        delta += p[i]
        place -= w[i]
        candidats = [k for k in candidats if w[k] <= place]      # ceux qui tiennent encore
    return delta, c - place


def voisin(p, w, c, S, charge, rng, voisinage="remplissage"):
    """Tire un voisin V de S. S est une liste de 0 et de 1 et charge est son poids.

    Retourne (V, delta, charge_V) : le voisin, sa valeur moins celle de S, son poids.
    Retourne None si le voisin est refuse (le "X" du cours).
    """
    j = tirer(rng, len(S))
    if S[j] == 0 and w[j] > c:                       # cet objet ne rentrera jamais
        return None
    V = flip(S, j)                                   # mouvement flip : copie de S
    if S[j] == 0:
        delta, charge_V = p[j], charge + w[j]
    else:
        delta, charge_V = -p[j], charge - w[j]

    if voisinage == "flip":
        if charge_V > c:
            return None
        return V, delta, charge_V

    delta, charge_V = reparer(p, w, c, V, delta, charge_V, j, rng)
    delta, charge_V = completer(p, w, c, S, V, delta, charge_V, rng)
    return V, delta, charge_V


# ---------- Affichage (trace) ----------
def en_texte(x):
    """Solution sous forme de texte (ex. 0101), comme dans le cours."""
    return "".join(str(int(v)) for v in x)


def afficher_iteration(k, T, S, valeur, resultat, accepte, proba):
    """Affiche une iteration au format des corriges du cours."""
    print(f"Iteration {k} : T={T:.2f}, S={en_texte(S)} ({valeur})")
    if resultat is None:
        print("    voisin refuse (X) : depasse la capacite")
        return
    V, delta, _ = resultat
    ligne = f"    voisin V={en_texte(V)} ({valeur + delta}), delta={delta:+d}"
    if delta < 0:
        ligne += f", exp(delta/T)={proba:.3f}"
    print(ligne + (" : accepte" if accepte else " : refuse"))


# ---------- Recuit simule ----------
def recuit_simule(inst, x0, seed=0, max_evals=None, taux=0.1, Tf=1,
                  schema="geometrique", voisinage="remplissage", trace=False):
    """Recuit simule.

    inst      : Instance
    x0        : solution de depart admissible (si None : solution aleatoire)
    seed      : graine du generateur aleatoire
    max_evals : budget d'evaluations (defaut : 100 * n)
    taux      : fixe la temperature initiale T0 (voir temperature_initiale)
    Tf        : temperature finale
    schema    : "geometrique" ou "lineaire"
    voisinage : "flip" ou "remplissage"
    trace     : True pour afficher chaque iteration comme dans le cours
    """
    debut = time.perf_counter()
    rng = np.random.default_rng(seed)
    p, w, c = inst.p.tolist(), inst.w.tolist(), inst.c
    if max_evals is None:
        max_evals = 100 * inst.n

    # ---- solution de depart S (elle compte pour une evaluation)
    if x0 is None:
        x0 = random_solution(inst, rng)
    S = [int(v) for v in x0]                         # copie : x0 n'est jamais modifie
    charge = poids(S, w)
    if charge > c:
        raise ValueError("La solution de depart doit etre admissible")
    valeur = profit(S, p)
    evaluations = 1
    meilleur, meilleure_valeur = S, valeur           # S n'est jamais modifiee en place
    temps_best = time.perf_counter() - debut
    historique = [(evaluations, valeur)]

    # ---- boucle du recuit
    T0 = temperature_initiale(p, taux)
    iterations = max_evals - evaluations
    for k in range(iterations):
        T = temperature(k, T0, Tf, iterations, schema)
        resultat = voisin(p, w, c, S, charge, rng, voisinage)
        evaluations += 1
        accepte, proba = False, 0.0
        if resultat is not None:
            V, delta, charge_V = resultat
            proba = probabilite(delta, T)
            accepte = rng.random() < proba
        if trace:
            afficher_iteration(k + 1, T, S, valeur, resultat, accepte, proba)
        if accepte:
            S, charge = V, charge_V
            valeur += delta
            if valeur > meilleure_valeur:
                meilleur, meilleure_valeur = S, valeur
                temps_best = time.perf_counter() - debut
                historique.append((evaluations, valeur))

    if trace:
        print(f"Conclusion : meilleure solution {en_texte(meilleur)} ({meilleure_valeur})")

    return {
        "best_x": np.array(meilleur, dtype=np.int8),
        "best_gain": int(meilleure_valeur),
        "time_to_best_s": temps_best,
        "time_total_s": time.perf_counter() - debut,
        "evaluations": int(evaluations),
        "history": historique,
    }


# Nom impose par INTERFACE.md (section 6) pour la signature commune, et nom d'algorithme (section 7)
run = recuit_simule
annealing = recuit_simule


if __name__ == "__main__":
    import sys
    from src.knapsack import read_instance, starting_solutions
    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/SubsetSum/n00100/R01000/s000.kp"
    inst = read_instance(chemin)
    x0 = starting_solutions(inst, 1, 0)[0]
    r = recuit_simule(inst, x0, seed=0)
    print(f"Instance : {inst.name}  (n = {inst.n}, capacite = {inst.c})")
    print(f"Gain de depart : {profit(x0.tolist(), inst.p.tolist())}")
    print(f"Meilleur gain  : {r['best_gain']}  ({r['evaluations']} evaluations, "
          f"{r['time_total_s'] * 1000:.1f} ms)")
