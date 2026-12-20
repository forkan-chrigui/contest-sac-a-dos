"""Tests des mouvements et du voisinage (equipe 2)."""
import numpy as np

from src.knapsack import Instance, gain, is_feasible
from src.neighborhood import (appliquer, echange, flip, mutate, mutation, neighbors,
                              voisinage_echange, voisinage_flip, voisins)


def inst_main():
    return Instance("t", 4, 10, np.array([10, 40, 30, 50]), np.array([5, 4, 6, 3]))


def test_flip_copie_et_inverse():
    x = np.array([0, 1, 0, 1], dtype=np.int8)
    y = flip(x, 0)
    assert y.tolist() == [1, 1, 0, 1] and x.tolist() == [0, 1, 0, 1]   # x non modifie
    assert flip(y, 0).tolist() == x.tolist()


def test_echange_copie():
    x = np.array([1, 0, 0, 0], dtype=np.int8)
    assert echange(x, 0, 3).tolist() == [0, 0, 0, 1] and x.tolist() == [1, 0, 0, 0]


def test_voisinage_flip_valeurs_et_admissibilite():
    inst = inst_main()
    x = np.array([0, 1, 0, 1], dtype=np.int8)       # poids 7, gain 90
    V = dict((m[1], v) for m, v in voisinage_flip(inst, x))
    # ajouter 0 -> poids 12 (X) ; 2 -> 13 (X) ; retirer 1 -> 50 ; retirer 3 -> 40
    assert V == {1: 50, 3: 40}


def test_valeur_incrementale_egale_valeur_reelle():
    rng = np.random.default_rng(1)
    w = rng.integers(1, 50, 30)
    inst = Instance("r", 30, int(w.sum() // 2), w + 7, w)
    x = np.zeros(30, dtype=np.int8)
    x[:5] = 1
    for V in (voisinage_flip(inst, x), voisinage_echange(inst, x)):
        for mouvement, valeur in V:
            y = appliquer(x, mouvement)
            assert valeur == gain(inst, y) and is_feasible(inst, y)


def test_voisins_et_alias_neighbors():
    inst = inst_main()
    x = np.array([0, 1, 0, 1], dtype=np.int8)
    assert neighbors is voisins and len(voisins(inst, x)) == 2


def test_mutation_k_flips_distincts_et_reproductible():
    inst = inst_main()
    x = np.array([0, 1, 0, 1], dtype=np.int8)
    y = mutation(inst, x, np.random.default_rng(0), k=2)
    assert int((x != y).sum()) == 2 and mutate is mutation
    z = mutation(inst, x, np.random.default_rng(0), k=2)
    assert y.tolist() == z.tolist()
