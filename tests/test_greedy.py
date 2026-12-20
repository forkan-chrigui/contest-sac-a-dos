"""Tests des gloutons (equipe 2)."""
import numpy as np

from src.greedy import (glouton_poids, glouton_profit, glouton_ratio, greedy_profit,
                        greedy_ratio, greedy_weight, remplir)
from src.knapsack import Instance, gain, is_feasible


def inst_main():
    # objets : (p, w) = (10,5) (40,4) (30,6) (50,3) ; capacite 10
    return Instance("t", 4, 10, np.array([10, 40, 30, 50]), np.array([5, 4, 6, 3]))


def test_glouton_ratio_a_la_main():
    # ratios : 2, 10, 5, 16.7 -> ordre 3,1,2,0 : prend 3 (w=3), 1 (w=7), 2 impossible, 0 (w=12) impossible
    x = glouton_ratio(inst_main())
    assert x.tolist() == [0, 1, 0, 1] and x.dtype == np.int8


def test_glouton_profit_a_la_main():
    # profits decroissants : 3 (50), 1 (40), 2 (30), 0 (10) -> 3, 1 puis 2 (w=13) non, 0 (w=12) non
    assert glouton_profit(inst_main()).tolist() == [0, 1, 0, 1]


def test_glouton_poids_a_la_main():
    # poids croissants : 3 (3), 1 (4), 0 (5) -> 3, 1 (7), 0 (12) non, 2 (13) non
    assert glouton_poids(inst_main()).tolist() == [0, 1, 0, 1]


def test_gloutons_admissibles_sur_instance_aleatoire():
    rng = np.random.default_rng(0)
    w = rng.integers(1, 100, 60)
    inst = Instance("r", 60, int(w.sum() // 3), w + 5, w)
    for f in (glouton_ratio, glouton_profit, glouton_poids):
        x = f(inst)
        assert is_feasible(inst, x) and gain(inst, x) > 0


def test_alias_interface():
    assert greedy_ratio is glouton_ratio and greedy_profit is glouton_profit
    assert greedy_weight is glouton_poids


def test_remplir_ne_depasse_jamais_la_capacite():
    inst = inst_main()
    assert sum(w for w, v in zip(inst.w, remplir(inst, [0, 1, 2, 3])) if v) <= inst.c
