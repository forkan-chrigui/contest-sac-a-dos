"""Tests de la recherche locale probabiliste (src/prob_local_search.py). Lancer : pytest"""
import itertools
from pathlib import Path

import numpy as np
import pytest

from src.knapsack import (Instance, gain, is_feasible, read_instance,
                          starting_solutions, total_weight)
from src.prob_local_search import run

DATA = Path(__file__).resolve().parent.parent / "data"
FICHIER = DATA / "StronglyCorrelated" / "n00100" / "R01000" / "s000.kp"


def petite_instance(n, seed):
    """Instance fortement correlee : profit = poids + 100, capacite = moitie du poids total."""
    rng = np.random.default_rng(seed)
    w = rng.integers(1, 101, size=n).astype(np.int64)
    p = w + 100
    return Instance("test", n, int(w.sum() // 2), p, w)


def optimum_force_brute(inst):
    meilleur = 0
    for combo in itertools.product([0, 1], repeat=inst.n):
        x = np.array(combo, dtype=np.int8)
        if is_feasible(inst, x):
            meilleur = max(meilleur, gain(inst, x))
    return meilleur


def depart(inst, seed=0):
    return starting_solutions(inst, 1, seed)[0]


# ---------------------------------------------------------------- format
def test_format_du_resultat():
    inst = petite_instance(30, 0)
    r = run(inst, depart(inst), seed=0, max_evals=1000)
    assert set(r) == {"best_x", "best_gain", "time_to_best_s",
                      "time_total_s", "evaluations", "history"}
    assert r["best_x"].dtype == np.int8
    assert r["best_x"].shape == (inst.n,)
    assert isinstance(r["best_gain"], int)
    assert isinstance(r["evaluations"], int)
    assert 0 <= r["time_to_best_s"] <= r["time_total_s"]


def test_solution_admissible_et_gain_coherent():
    for seed in range(5):
        inst = petite_instance(40, seed)
        r = run(inst, depart(inst, seed), seed=seed, max_evals=2000)
        assert is_feasible(inst, r["best_x"])
        assert total_weight(inst, r["best_x"]) <= inst.c
        assert r["best_gain"] == gain(inst, r["best_x"])


# ---------------------------------------------------------------- budget
@pytest.mark.parametrize("max_evals", [1, 2, 5, 50, 777, 4000])
def test_budget_jamais_depasse(max_evals):
    inst = petite_instance(30, 1)
    r = run(inst, depart(inst), seed=0, max_evals=max_evals)
    assert r["evaluations"] <= max_evals


def test_budget_utilise_en_entier():
    inst = petite_instance(30, 1)
    r = run(inst, depart(inst), seed=0, max_evals=2000)
    assert r["evaluations"] == 2000


def test_budget_avec_echanges():
    inst = petite_instance(30, 2)
    r = run(inst, depart(inst), seed=0, max_evals=500, p_swap=0.5)
    assert r["evaluations"] <= 500
    assert is_feasible(inst, r["best_x"])


# ---------------------------------------------------------------- depart
def test_x0_non_modifie():
    inst = petite_instance(30, 3)
    x0 = depart(inst)
    copie = x0.copy()
    run(inst, x0, seed=0, max_evals=500)
    assert np.array_equal(x0, copie)


def test_x0_none_accepte():
    inst = petite_instance(30, 3)
    r = run(inst, None, seed=0, max_evals=500)
    assert is_feasible(inst, r["best_x"])


def test_x0_non_admissible_refuse():
    inst = petite_instance(10, 0)
    with pytest.raises(ValueError):
        run(inst, np.ones(10, dtype=np.int8), seed=0, max_evals=100)


def test_pas_pire_que_le_depart():
    inst = petite_instance(50, 4)
    x0 = depart(inst)
    r = run(inst, x0, seed=0, max_evals=1500)
    assert r["best_gain"] >= gain(inst, x0)


# ---------------------------------------------------------------- reproductibilite
def test_meme_graine_meme_resultat():
    inst = petite_instance(50, 5)
    x0 = depart(inst)
    r1 = run(inst, x0, seed=7, max_evals=2000)
    r2 = run(inst, x0, seed=7, max_evals=2000)
    assert r1["best_gain"] == r2["best_gain"]
    assert r1["evaluations"] == r2["evaluations"]
    assert r1["history"] == r2["history"]
    assert np.array_equal(r1["best_x"], r2["best_x"])


def test_graines_differentes_pas_toutes_identiques():
    inst = petite_instance(60, 6)
    x0 = depart(inst)
    historiques = [run(inst, x0, seed=s, max_evals=1500)["history"] for s in range(6)]
    assert any(h != historiques[0] for h in historiques[1:])


# ---------------------------------------------------------------- history
def test_history():
    inst = petite_instance(50, 7)
    x0 = depart(inst)
    r = run(inst, x0, seed=0, max_evals=2000)
    h = r["history"]
    assert h[0] == (1, gain(inst, x0))               # le depart compte pour 1 evaluation
    assert h[-1][1] == r["best_gain"]
    for (e1, g1), (e2, g2) in zip(h, h[1:]):
        assert e2 >= e1
        assert g2 > g1                               # on n'enregistre que les ameliorations
    assert all(e <= r["evaluations"] for e, _ in h)


# ---------------------------------------------------------------- qualite
def test_prob_zero_reste_admissible():
    inst = petite_instance(40, 8)
    r = run(inst, depart(inst), seed=0, max_evals=1000, prob=0)
    assert is_feasible(inst, r["best_x"])


def test_prob_grande_reste_admissible():
    # meme en acceptant souvent des mouvements qui baissent le gain
    inst = petite_instance(40, 9)
    r = run(inst, depart(inst), seed=0, max_evals=1000, prob=0.9)
    assert is_feasible(inst, r["best_x"])
    assert r["best_gain"] == gain(inst, r["best_x"])


def test_objets_trop_lourds():
    # aucun objet ne tient dans le sac : on s'arrete sans erreur
    inst = Instance("lourd", 3, 5, np.array([10, 20, 30], dtype=np.int64),
                    np.array([50, 60, 70], dtype=np.int64))
    r = run(inst, np.zeros(3, dtype=np.int8), seed=0, max_evals=100)
    assert r["best_gain"] == 0
    assert r["evaluations"] <= 100


def test_trouve_loptimum_petite_instance():
    inst = petite_instance(12, 3)
    optimum = optimum_force_brute(inst)
    meilleur = max(run(inst, depart(inst, s), seed=s, max_evals=3000)["best_gain"]
                   for s in range(5))
    assert meilleur == optimum


def test_ameliore_le_depart_sur_instance_fortement_correlee():
    inst = petite_instance(100, 0)
    x0 = depart(inst)
    r = run(inst, x0, seed=0, max_evals=100 * inst.n)
    assert r["best_gain"] > gain(inst, x0)


@pytest.mark.skipif(not FICHIER.exists(), reason="instance kplib absente")
def test_vraie_instance_kplib():
    inst = read_instance(FICHIER)
    budget = 100 * inst.n
    for x0 in starting_solutions(inst, 3, 0):
        r = run(inst, x0, seed=0, max_evals=budget)
        assert is_feasible(inst, r["best_x"])
        assert r["evaluations"] <= budget
        assert r["best_gain"] >= gain(inst, x0)
