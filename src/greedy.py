"""Heuristiques gloutonnes pour le sac a dos 0-1 (equipe 2).

Methode du cours (Chap. 2, "Approche heuristique gloutonne : une methode constructive") :

    trier les objets par ordre decroissant d'efficacite
    w_conso := 0
    pour i de 1 a n
        si w[i] + w_conso <= W alors
            x[i] := 1
            w_conso := w_conso + w[i]
        sinon x[i] := 0

Seul le critere de tri change d'un glouton a l'autre :
    glouton_ratio  : ratio profit/poids decroissant (efficacite)
    glouton_profit : profit decroissant (tri utilise dans l'exercice 3 du cours)
    glouton_poids  : poids croissant

Structures utilisees : listes (p, w, x, ordre) et dictionnaires (critere de tri).
Une solution x est une liste de 0 et de 1 ; les fonctions glouton_* la renvoient sous
forme de vecteur NumPy (int8), le format du socle commun (INTERFACE.md).

Alias pour INTERFACE.md (section 5) : greedy_ratio, greedy_profit, greedy_weight.

Pour le script de benchmark (mode "greedy"), les fonctions `lancer_*` respectent la
signature commune run(inst, x0, seed, max_evals, **params) -> dict.
Un glouton evalue une seule solution : evaluations = 1.
"""
import time

import numpy as np


# ---------- Algorithme glouton du cours ----------
def remplir(inst, ordre):
    """Parcourt les objets dans 'ordre' (objets deja tries) et prend ceux qui tiennent encore.

    Retourne la solution x sous forme de liste de 0 et de 1.
    """
    W = inst.c
    w = inst.w.tolist()
    x = [0] * inst.n
    w_conso = 0
    for i in ordre:
        if w[i] + w_conso <= W:
            x[i] = 1
            w_conso = w_conso + w[i]
        else:
            x[i] = 0
    return x


def trier(critere, decroissant):
    """Trie les objets selon un dictionnaire {objet: valeur du critere}.

    Retourne la liste des objets dans l'ordre. En cas d'egalite, on garde l'ordre des indices.
    """
    return sorted(critere, key=critere.get, reverse=decroissant)


# ---------- Les gloutons : trier, puis remplir ----------
def glouton_ratio(inst):
    """Tri par efficacite : ratio profit/poids decroissant."""
    p, w = inst.p.tolist(), inst.w.tolist()
    efficacite = {i: p[i] / w[i] for i in range(inst.n)}
    x = remplir(inst, trier(efficacite, True))
    return np.array(x, dtype=np.int8)


def glouton_profit(inst):
    """Tri par profit decroissant."""
    p = inst.p.tolist()
    profits = {i: p[i] for i in range(inst.n)}
    x = remplir(inst, trier(profits, True))
    return np.array(x, dtype=np.int8)


def glouton_poids(inst):
    """Tri par poids croissant."""
    w = inst.w.tolist()
    poids = {i: w[i] for i in range(inst.n)}
    x = remplir(inst, trier(poids, False))
    return np.array(x, dtype=np.int8)


# ---------- Adaptateurs pour benchmark.py (mode "greedy") ----------
def _lancer_glouton(fonction, inst):
    debut = time.perf_counter()
    x = fonction(inst)
    p = inst.p.tolist()
    valeur = sum(p[i] for i in range(inst.n) if x[i] == 1)
    duree = time.perf_counter() - debut
    return {
        "best_x": x,
        "best_gain": valeur,
        "time_to_best_s": duree,
        "time_total_s": duree,
        "evaluations": 1,
        "history": [(1, valeur)],
    }


def lancer_ratio(inst, x0=None, seed=0, max_evals=None, **params):
    return _lancer_glouton(glouton_ratio, inst)


def lancer_profit(inst, x0=None, seed=0, max_evals=None, **params):
    return _lancer_glouton(glouton_profit, inst)


def lancer_poids(inst, x0=None, seed=0, max_evals=None, **params):
    return _lancer_glouton(glouton_poids, inst)


# Alias avec les noms de INTERFACE.md (utilises par l'equipe 3)
greedy_ratio = glouton_ratio
greedy_profit = glouton_profit
greedy_weight = glouton_poids


# ======================================================================
# AJOUT : temps d'execution des gloutons + choix du meilleur glouton
# (le code ci-dessus n'est pas modifie)
# ======================================================================
def glouton_avec_temps(fonction, inst):
    """Execute un glouton et mesure son temps d'execution.

    Retourne (x, valeur, temps_ms).
    """
    debut = time.perf_counter()
    x = fonction(inst)
    temps_ms = (time.perf_counter() - debut) * 1000
    p = inst.p.tolist()
    valeur = sum(p[i] for i in range(inst.n) if x[i] == 1)
    return x, valeur, temps_ms


def meilleur_glouton(inst):
    """Execute les 3 gloutons (ratio, profit, poids), mesure le temps de chacun et
    retourne le meilleur (celui de plus grand gain ; en cas d'egalite, le premier).

    Retourne un dictionnaire :
        nom, x, gain          : le meilleur glouton et sa solution
        temps_ms              : temps du meilleur glouton
        temps_total_ms        : temps cumule des 3 gloutons
        details               : liste de (nom, gain, temps_ms) pour les 3 gloutons
    """
    gloutons = [("glouton_ratio", glouton_ratio),
                ("glouton_profit", glouton_profit),
                ("glouton_poids", glouton_poids)]
    details, meilleur = [], None
    for nom, fonction in gloutons:
        x, valeur, temps_ms = glouton_avec_temps(fonction, inst)
        details.append((nom, valeur, temps_ms))
        if meilleur is None or valeur > meilleur["gain"]:
            meilleur = {"nom": nom, "x": x, "gain": valeur, "temps_ms": temps_ms}
    meilleur["temps_total_ms"] = sum(d[2] for d in details)
    meilleur["details"] = details
    return meilleur
