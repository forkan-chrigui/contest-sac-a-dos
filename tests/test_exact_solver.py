import itertools

import numpy as np

from src.exact_solver import dp_optimum, solve_pykp
from src.knapsack import Instance


def make_instance(p, w, c, name="t"):
    return Instance(name=name, n=len(p), c=c, p=np.array(p, dtype=np.int64), w=np.array(w, dtype=np.int64))


def brute_force(inst):
    best = 0
    for bits in itertools.product([0, 1], repeat=inst.n):
        x = np.array(bits)
        if int(inst.w @ x) <= inst.c:
            best = max(best, int(inst.p @ x))
    return best


def test_dp_exemple_simple():
    inst = make_instance([10, 8, 15, 7, 6], [2, 3, 5, 4, 2], 10)
    assert dp_optimum(inst) == brute_force(inst) == 33


def test_dp_objet_trop_lourd():
    inst = make_instance([100, 5], [50, 3], 10)
    assert dp_optimum(inst) == 5


def test_dp_egal_force_brute_sur_instances_aleatoires():
    rng = np.random.default_rng(0)
    for _ in range(20):
        n = 10
        w = rng.integers(1, 30, n)
        p = rng.integers(1, 50, n)
        inst = make_instance(p, w, int(w.sum() // 2))
        assert dp_optimum(inst) == brute_force(inst)


def test_pykp_egal_dp_sur_petites_instances():
    rng = np.random.default_rng(1)
    for _ in range(5):
        n = 12
        w = rng.integers(1, 30, n)
        p = rng.integers(1, 50, n)
        inst = make_instance(p, w, int(w.sum() // 2))
        assert solve_pykp(inst) == dp_optimum(inst)