import numpy as np

from src.ga import run
from src.knapsack import Instance, is_feasible
from src.reglage_ag import optimum_dp


def petite_instance():
    # exemple de la fiche : capacite 10, optimum = 12 (objets B + C)
    return Instance(name="test", n=3, c=10,
                    p=np.array([6, 5, 7], dtype=np.int64),
                    w=np.array([5, 4, 6], dtype=np.int64))


def instance_moyenne(n=30, seed=0):
    rng = np.random.default_rng(seed)
    w = rng.integers(10, 100, size=n).astype(np.int64)
    return Instance(name="moy", n=n, c=int(w.sum() // 2), p=w + 10, w=w)


def test_optimum_dp():
    assert optimum_dp(petite_instance()) == 12


def test_budget_respecte():
    res = run(instance_moyenne(), None, 0, 1000)
    assert res["evaluations"] <= 1000


def test_solution_admissible():
    inst = instance_moyenne()
    res = run(inst, None, 1, 500)
    assert is_feasible(inst, res["best_x"])


def test_reproductible():
    inst = instance_moyenne()
    assert run(inst, None, 3, 500)["best_gain"] == run(inst, None, 3, 500)["best_gain"]


def test_ne_depasse_pas_optimum():
    inst = instance_moyenne()
    assert run(inst, None, 2, 1000)["best_gain"] <= optimum_dp(inst)


def test_quatre_variantes():
    inst = instance_moyenne()
    for v in ("AG-1", "AG-2", "AG-3", "AG-4"):
        res = run(inst, None, 0, 400, variant=v)
        assert res["evaluations"] <= 400
        assert is_feasible(inst, res["best_x"])
