"""Tests de l'algorithme genetique (equipe 3)."""
import numpy as np
import pytest

from src.ga import VARIANTES, reparer, run
from src.knapsack import Instance, gain, is_feasible


def petite_instance():
    p = np.array([44, 48, 35, 6, 38, 28, 3, 2, 6, 14], dtype=np.int64)
    w = np.array([21, 4, 1, 24, 9, 8, 8, 5, 24, 4], dtype=np.int64)
    return Instance(name="test", n=10, c=54, p=p, w=w)


@pytest.mark.parametrize("variante", list(VARIANTES))
def test_run_respecte_l_interface(variante):
    inst = petite_instance()
    res = run(inst, None, 0, 1000, variant=variante)
    assert is_feasible(inst, res["best_x"])
    assert res["best_gain"] == gain(inst, res["best_x"])
    assert res["evaluations"] <= 1000
    assert res["best_x"].dtype == np.int8
    assert res["history"][-1][1] == res["best_gain"]


@pytest.mark.parametrize("variante", list(VARIANTES))
def test_run_reproductible(variante):
    inst = petite_instance()
    r1 = run(inst, None, 7, 500, variant=variante)
    r2 = run(inst, None, 7, 500, variant=variante)
    assert r1["best_gain"] == r2["best_gain"]
    assert r1["evaluations"] == r2["evaluations"]


def test_run_trouve_l_optimum_sur_la_petite_instance():
    inst = petite_instance()
    assert run(inst, None, 0, 1000, variant="AG-3")["best_gain"] == 209


def test_reparer_enleve_sur_les_cotes():
    inst = petite_instance()
    ordre_mauvais = np.argsort(inst.p / inst.w, kind="stable")
    x = np.array([1, 1, 1, 1, 0, 1, 1, 0, 0, 1], dtype=np.int8)   # poids 70
    r = reparer(inst, x, ordre_mauvais, 3, 7)                     # centre = cases 4 a 7
    assert is_feasible(inst, r)
    assert r.tolist() == [0, 1, 1, 1, 0, 1, 1, 0, 0, 1]           # objet 1 enleve
    assert x.tolist() == [1, 1, 1, 1, 0, 1, 1, 0, 0, 1]           # x non modifie
