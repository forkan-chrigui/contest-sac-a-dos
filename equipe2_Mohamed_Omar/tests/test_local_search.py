"""Tests de la recherche locale (equipe 2)."""
import numpy as np

from src.greedy import glouton_ratio
from src.knapsack import Instance, gain, is_feasible, starting_solutions
from src.recherche_locale import recherche_locale, run


def inst_aleatoire(n=40, seed=0):
    rng = np.random.default_rng(seed)
    w = rng.integers(1, 100, n)
    return Instance("r", n, int(w.sum() // 2), w + 10, w)


def test_resultat_admissible_et_gain_exact():
    inst = inst_aleatoire()
    x0 = starting_solutions(inst, 1, 0)[0]
    r = run(inst, x0, 0, 4000)
    assert is_feasible(inst, r["best_x"]) and gain(inst, r["best_x"]) == r["best_gain"]
    assert set(r) >= {"best_x", "best_gain", "time_to_best_s", "time_total_s",
                      "evaluations", "history"}


def test_jamais_pire_que_le_depart_et_x0_non_modifie():
    inst = inst_aleatoire(seed=1)
    x0 = starting_solutions(inst, 1, 0)[0]
    copie = x0.copy()
    r = recherche_locale(inst, x0, 0, 4000, echange=True)
    assert r["best_gain"] >= gain(inst, x0) and x0.tolist() == copie.tolist()


def test_budget_jamais_depasse():
    inst = inst_aleatoire(n=60, seed=2)
    for budget in (1, 5, 50, 500):
        r = run(inst, glouton_ratio(inst), 0, budget, echange=True)
        assert r["evaluations"] <= budget


def test_reproductible():
    inst = inst_aleatoire(seed=3)
    x0 = starting_solutions(inst, 1, 0)[0]
    a, b = run(inst, x0, 0, 3000, echange=True), run(inst, x0, 0, 3000, echange=True)
    assert a["best_gain"] == b["best_gain"] and a["evaluations"] == b["evaluations"]


def test_historique_croissant():
    inst = inst_aleatoire(seed=4)
    h = run(inst, starting_solutions(inst, 1, 0)[0], 0, 4000, echange=True)["history"]
    gains = [g for _, g in h]
    assert gains == sorted(gains)


def test_echange_ameliore_ou_egale_flip_seul():
    inst = inst_aleatoire(seed=5)
    x0 = glouton_ratio(inst)
    assert (run(inst, x0, 0, 20000, echange=True)["best_gain"]
            >= run(inst, x0, 0, 20000, echange=False)["best_gain"])
