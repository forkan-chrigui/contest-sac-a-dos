"""SOCLE COMMUN (equipe 1) - version de remplacement pour pouvoir executer le code de l'equipe 2.

!! Ce fichier reproduit l'interface de INTERFACE.md (Instance, read_instance, gain, ...).
!! Si le depot Git contient deja le vrai src/knapsack.py de l'equipe 1, GARDEZ LE VRAI
!! et ne commitez pas celui-ci.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Instance:
    name: str
    n: int
    c: int
    p: np.ndarray
    w: np.ndarray


def read_instance(chemin):
    """Lit un fichier kplib : n, c, puis n lignes 'p w'. Nom : Famille_nXXXXX_RXXXXX_sXXX."""
    chemin = Path(chemin)
    jetons = chemin.read_text().split()
    n, c = int(jetons[0]), int(jetons[1])
    donnees = np.array(jetons[2:2 + 2 * n], dtype=np.int64).reshape(n, 2)
    fam = chemin.parts[-4]
    return Instance(f"{fam}_{chemin.parts[-3]}_{chemin.parts[-2]}_{chemin.stem}", n, c,
                    donnees[:, 0].copy(), donnees[:, 1].copy())


def gain(inst, x):
    return int(np.dot(inst.p, np.asarray(x)))


def total_weight(inst, x):
    return int(np.dot(inst.w, np.asarray(x)))


def is_feasible(inst, x):
    return total_weight(inst, x) <= inst.c


def random_solution(inst, rng):
    """Solution aleatoire admissible : objets pris dans un ordre aleatoire tant qu'ils tiennent."""
    x = np.zeros(inst.n, dtype=np.int8)
    charge = 0
    for i in rng.permutation(inst.n):
        if charge + inst.w[i] <= inst.c:
            x[i] = 1
            charge += int(inst.w[i])
    return x


def starting_solutions(inst, k, seed=0):
    """k solutions de depart aleatoires admissibles, reproductibles (les 5 premieres = departs communs)."""
    rng = np.random.default_rng(seed)
    return [random_solution(inst, rng) for _ in range(k)]


def repair(inst, x):
    """Rend x admissible : retire les objets de plus mauvais ratio p/w tant que le sac deborde."""
    x = np.array(x, dtype=np.int8)
    charge = total_weight(inst, x)
    if charge <= inst.c:
        return x
    dedans = [i for i in range(inst.n) if x[i] == 1]
    dedans.sort(key=lambda i: inst.p[i] / inst.w[i])
    for i in dedans:
        if charge <= inst.c:
            break
        x[i] = 0
        charge -= int(inst.w[i])
    return x
