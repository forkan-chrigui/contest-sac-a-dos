"""Algorithme genetique - Equipe 3 (sac a dos 0-1).

Chada, Fadoua, Farah, Mohamed, Bacem, Houdheifa.

Respecte INTERFACE.md et PROTOCOLE.md :
  - signature run(inst, x0, seed, max_evals, **params) -> dict
  - generateur np.random.default_rng(seed) (pas de random global)
  - budget max_evals : la population de depart compte, la reparation non
  - solutions = vecteurs np.int8 de 0 et 1

Exemple :
    python -m src.benchmark --algo src.ga:run --name ga --team 3 --mode ga \
        --variant AG-3 --param variant=\"AG-3\" --out results/ga__AG-3.csv
"""
import time

import numpy as np

from src.knapsack import random_solution


# =====================================================================
# Reparation (regle de l'equipe 3 : on enleve d'abord sur les COTES)
# =====================================================================

def reparer(inst, x, ordre_mauvais, a=0, b=0):
    """Si le sac est trop lourd, on enleve les objets du plus mauvais ratio p/w
    au meilleur, mais seulement sur les cotes : les cases a..b-1 (le centre
    echange par le croisement deux points) sont protegees.
    Si les cotes ne suffisent pas, on enleve aussi dans le centre."""
    poids = int(inst.w @ x)
    if poids <= inst.c:
        return x
    x = x.copy()
    for proteger_centre in (True, False):
        pris = ordre_mauvais[x[ordre_mauvais] == 1]
        if proteger_centre and b > a:
            pris = pris[(pris < a) | (pris >= b)]
        cumul = np.cumsum(inst.w[pris])
        k = int(np.searchsorted(cumul, poids - inst.c))   # nb d'objets a enlever - 1
        enlever = pris[:k + 1]
        x[enlever] = 0
        poids -= int(inst.w[enlever].sum())
        if poids <= inst.c:
            break
    return x


# =====================================================================
# Chada : population de depart
# =====================================================================

def glouton(inst, ordre_bon):
    """Glouton par ratio p/w decroissant (comme greedy_ratio de l'equipe 2)."""
    x = np.zeros(inst.n, dtype=np.int8)
    charge = 0
    for i in ordre_bon:
        if charge + inst.w[i] <= inst.c:
            x[i] = 1
            charge += int(inst.w[i])
    return x


def init_aleatoire(inst, taille, rng, ordre_bon):
    return [random_solution(inst, rng) for _ in range(taille)]


def init_hybride(inst, taille, rng, ordre_bon):
    return [glouton(inst, ordre_bon)] + init_aleatoire(inst, taille - 1, rng, ordre_bon)


# =====================================================================
# Fadoua : choix des parents
# (chaque fonction prepare la selection une fois par generation et
#  renvoie une fonction qui donne l'indice d'un parent)
# =====================================================================

def selection_roulette(vals, rng):
    cumul = np.cumsum(vals.astype(float))
    total = cumul[-1]
    if total <= 0:
        return lambda: int(rng.integers(len(vals)))
    return lambda: int(np.searchsorted(cumul, rng.random() * total, side="right"))


def selection_tournoi(vals, rng, k=3):
    def choisir():
        candidats = rng.integers(len(vals), size=k)
        return int(candidats[np.argmax(vals[candidats])])
    return choisir


def selection_restes(vals, rng):
    moyenne = vals.mean()
    if moyenne <= 0:
        return lambda: int(rng.integers(len(vals)))
    nb = vals / moyenne
    sures = np.floor(nb).astype(int)
    panier = list(np.repeat(np.arange(len(vals)), sures))   # places sures
    restes = nb - sures
    roulette = selection_roulette(restes, rng)
    while len(panier) < len(vals):                            # on complete
        panier.append(roulette())
    panier = np.array(panier)
    return lambda: int(panier[rng.integers(len(panier))])


# =====================================================================
# Farah : enfants
# =====================================================================

def croisement_deux_points(p1, p2, rng):
    a, b = np.sort(rng.choice(len(p1), size=2, replace=False))
    e1, e2 = p1.copy(), p2.copy()
    e1[a:b], e2[a:b] = p2[a:b], p1[a:b]
    return e1, e2, int(a), int(b)                 # centre = cases a..b-1


def croisement_uniforme(p1, p2, rng):
    piece = rng.random(len(p1)) < 0.5
    e1 = np.where(piece, p1, p2).astype(np.int8)
    e2 = np.where(piece, p2, p1).astype(np.int8)
    return e1, e2, 0, 0                           # pas de centre


def mutation_flip(x, rng):
    """On change UN objet au hasard (pris <-> pas pris)."""
    x = x.copy()
    i = rng.integers(len(x))
    x[i] = 1 - x[i]
    return x


# =====================================================================
# Mohamed : variantes et boucle principale
# =====================================================================

VARIANTES = {
    "AG-1": (init_aleatoire, selection_roulette, croisement_deux_points),
    "AG-2": (init_aleatoire, selection_tournoi, croisement_uniforme),
    "AG-3": (init_hybride, selection_roulette, croisement_deux_points),
    "AG-4": (init_hybride, selection_tournoi, croisement_uniforme),
}


def construire_variante(nom):
    return VARIANTES[nom]


def run(inst, x0, seed, max_evals, variant="AG-3", pop_size=20,
        p_cross=0.8, p_mut=1.0):
    """Choisir les parents, faire les enfants, muter, reparer, garder les
    meilleurs ; on s'arrete quand le budget max_evals est utilise."""
    debut = time.perf_counter()
    rng = np.random.default_rng(seed)
    init, selection, croisement = construire_variante(variant)

    ratio = inst.p / np.maximum(inst.w, 1)
    ordre_mauvais = np.argsort(ratio, kind="stable")     # pour reparer
    ordre_bon = np.argsort(-ratio, kind="stable")        # pour le glouton

    evaluations = 0
    meilleur_x, meilleur_gain, t_meilleur = None, -1, 0.0
    history = []

    def evaluer(x):
        nonlocal evaluations, meilleur_x, meilleur_gain, t_meilleur
        g = int(inst.p @ x)
        evaluations += 1
        if g > meilleur_gain:
            meilleur_x, meilleur_gain = x.copy(), g
            t_meilleur = time.perf_counter() - debut
            history.append((evaluations, g))
        return g

    # 1) population de depart (chaque individu compte)
    taille = max(2, min(pop_size, max_evals))
    pop = init(inst, taille, rng, ordre_bon)
    vals = np.array([evaluer(x) for x in pop])
    pop = np.array(pop, dtype=np.int8)

    while evaluations < max_evals:
        choisir = selection(vals, rng)
        enfants, vals_enfants = [], []

        while len(enfants) < taille and evaluations < max_evals:
            # 2) parents
            p1, p2 = pop[choisir()], pop[choisir()]
            # 3) croisement
            if rng.random() < p_cross:
                e1, e2, a, b = croisement(p1, p2, rng)
            else:
                e1, e2, a, b = p1.copy(), p2.copy(), 0, 0
            for e in (e1, e2):
                if evaluations >= max_evals:
                    break
                # 4) mutation  5) reparation (ne compte pas)
                if rng.random() < p_mut:
                    e = mutation_flip(e, rng)
                e = reparer(inst, e, ordre_mauvais, a, b)
                enfants.append(e)
                vals_enfants.append(evaluer(e))

        if not enfants:
            break
        # 6) garder les meilleurs (parents + enfants)
        tous = np.vstack([pop, np.array(enfants, dtype=np.int8)])
        tous_vals = np.concatenate([vals, np.array(vals_enfants)])
        garder = np.argsort(-tous_vals, kind="stable")[:taille]
        pop, vals = tous[garder], tous_vals[garder]

    return {
        "best_x": meilleur_x.astype(np.int8),
        "best_gain": int(meilleur_gain),
        "time_to_best_s": t_meilleur,
        "time_total_s": time.perf_counter() - debut,
        "evaluations": evaluations,
        "history": history,
    }
