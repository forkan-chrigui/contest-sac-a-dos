"""Tests de la recherche locale probabiliste (equipe 2)."""
import itertools

import numpy as np

from src.knapsack import Instance, gain, is_feasible, starting_solutions, total_weight
from src.recherche_probabiliste import (lancer_probabiliste, lancer_repliques,
                                        meilleur_glouton,
                                        profit, recherche_probabiliste,
                                        recherche_probabiliste_repliques, run,
                                        solution_initiale)


def inst_aleatoire(n=40, seed=0):
    rng = np.random.default_rng(seed)
    w = rng.integers(1, 100, n)
    return Instance("r", n, int(w.sum() // 2), w + 10, w)


def optimum_force_brute(inst):
    meilleur = 0
    for combo in itertools.product([0, 1], repeat=inst.n):
        x = np.array(combo, dtype=np.int8)
        if is_feasible(inst, x):
            meilleur = max(meilleur, gain(inst, x))
    return meilleur


# ---------------------------------------------------------------- format et validite
def test_format_et_solution_admissible_gain_exact():
    for seed in range(5):
        inst = inst_aleatoire(seed=seed)
        x0 = starting_solutions(inst, 1, seed)[0]
        r = run(inst, x0, seed, 2000)
        assert set(r) >= {"best_x", "best_gain", "time_to_best_s", "time_total_s",
                          "evaluations", "history"}
        assert r["best_x"].dtype == np.int8 and r["best_x"].shape == (inst.n,)
        assert isinstance(r["best_gain"], int) and isinstance(r["evaluations"], int)
        assert is_feasible(inst, r["best_x"]) and gain(inst, r["best_x"]) == r["best_gain"]
        assert 0 <= r["time_to_best_s"] <= r["time_total_s"]


# ---------------------------------------------------------------- budget
def test_budget_jamais_depasse():
    inst = inst_aleatoire(n=60, seed=2)
    for budget in (1, 2, 5, 50, 777, 4000):
        for prob in (0, 0.05, 0.9):
            r = run(inst, None, 0, budget, prob=prob)
            assert r["evaluations"] <= budget


def test_budget_utilise_en_entier_quand_prob_positive():
    inst = inst_aleatoire(seed=1)
    r = run(inst, None, 0, 2000, prob=0.05)
    assert r["evaluations"] == 2000


# ---------------------------------------------------------------- solution initiale
def test_x0_non_modifie_et_jamais_pire_que_le_depart():
    inst = inst_aleatoire(seed=3)
    x0 = starting_solutions(inst, 1, 0)[0]
    copie = x0.copy()
    r = recherche_probabiliste(inst, x0, 0, 3000)
    assert x0.tolist() == copie.tolist()
    assert r["best_gain"] >= gain(inst, x0)


def test_x0_none_part_du_meilleur_glouton():
    inst = inst_aleatoire(seed=4)
    r = run(inst, None, 0, 3000)
    assert r["best_gain"] >= profit(meilleur_glouton(inst), inst.p.tolist())
    assert r["history"][0] == (1, profit(meilleur_glouton(inst), inst.p.tolist()))


def test_x0_non_admissible_est_corrigee():
    inst = inst_aleatoire(n=30, seed=5)
    tout = np.ones(inst.n, dtype=np.int8)               # trop lourd
    S = solution_initiale(inst, tout)
    assert total_weight(inst, np.array(S)) <= inst.c
    assert solution_initiale(inst, np.array(S, dtype=np.int8)) == S      # deja admissible
    r = run(inst, tout, 0, 1000)
    assert is_feasible(inst, r["best_x"])
    assert tout.tolist() == [1] * inst.n                # x0 non modifie


# ---------------------------------------------------------------- reproductibilite et historique
def test_meme_graine_meme_resultat_et_historique_croissant():
    inst = inst_aleatoire(seed=6)
    x0 = starting_solutions(inst, 1, 0)[0]
    a, b = run(inst, x0, 7, 3000, prob=0.05), run(inst, x0, 7, 3000, prob=0.05)
    assert a["best_gain"] == b["best_gain"] and a["history"] == b["history"]
    assert a["best_x"].tolist() == b["best_x"].tolist()
    gains = [g for _, g in a["history"]]
    assert all(g2 > g1 for g1, g2 in zip(gains, gains[1:]))
    assert gains[-1] == a["best_gain"]
    assert all(e <= a["evaluations"] for e, _ in a["history"])


def test_graines_differentes_donnent_des_parcours_differents():
    inst = inst_aleatoire(n=60, seed=7)
    x0 = starting_solutions(inst, 1, 0)[0]
    historiques = [run(inst, x0, s, 3000, prob=0.2)["history"] for s in range(6)]
    assert any(h != historiques[0] for h in historiques[1:])


# ---------------------------------------------------------------- probabilite et iterations
def test_prob_zero_s_arrete_a_l_optimum_local():
    inst = inst_aleatoire(seed=8)
    r = run(inst, None, 0, 100000, prob=0)
    assert r["evaluations"] < 100000                    # arret : plus rien ne s'ameliore
    assert is_feasible(inst, r["best_x"])


def test_prob_grande_reste_admissible():
    inst = inst_aleatoire(seed=9)
    r = run(inst, None, 0, 1000, prob=0.9)
    assert is_feasible(inst, r["best_x"]) and r["best_gain"] == gain(inst, r["best_x"])


def test_n_iter_limite_les_iterations():
    inst = inst_aleatoire(seed=10)
    r = recherche_probabiliste(inst, None, 0, 100000, prob=0.05, n_iter=3)
    assert r["evaluations"] <= 1 + 3 * inst.n


def test_objets_trop_lourds():
    inst = Instance("lourd", 3, 5, np.array([10, 20, 30]), np.array([50, 60, 70]))
    r = run(inst, np.zeros(3, dtype=np.int8), 0, 100, prob=0.1)
    assert r["best_gain"] == 0 and r["evaluations"] <= 100


def test_trouve_l_optimum_sur_petite_instance():
    inst = inst_aleatoire(n=12, seed=3)
    optimum = optimum_force_brute(inst)
    meilleur = max(run(inst, None, s, 3000, prob=0.1)["best_gain"] for s in range(5))
    assert meilleur == optimum


# ---------------------------------------------------------------- repliques
def test_repliques_budget_global_et_meilleure_solution():
    inst = inst_aleatoire(n=50, seed=11)
    r = recherche_probabiliste_repliques(inst, seed=0, max_evals=2000)
    assert len(r["repliques"]) == 5
    assert r["evaluations"] <= 2000
    assert is_feasible(inst, r["best_x"]) and gain(inst, r["best_x"]) == r["best_gain"]
    assert r["best_gain"] == max(l["gain"] for l in r["repliques"])
    assert r["best_gain"] >= profit(meilleur_glouton(inst), inst.p.tolist())
    assert 0 <= r["time_to_best_s"] <= r["time_total_s"]


def test_adaptateurs_benchmark():
    inst = inst_aleatoire(seed=12)
    a = lancer_probabiliste(inst, None, 0, 1500, prob=0.05)
    b = lancer_repliques(inst, None, 0, 1500, probas=(0, 0.1))
    for r in (a, b):
        assert is_feasible(inst, r["best_x"]) and r["evaluations"] <= 1500


# ---------------------------------------------------------------- vraie instance kplib
def test_vraie_instance_kplib():
    from pathlib import Path
    import pytest
    from src.knapsack import read_instance
    fichier = (Path(__file__).resolve().parent.parent / "data" / "StronglyCorrelated"
               / "n00100" / "R01000" / "s000.kp")
    if not fichier.exists():
        pytest.skip("instance kplib absente")
    inst = read_instance(fichier)
    budget = 100 * inst.n
    for x0 in starting_solutions(inst, 3, 0):
        r = run(inst, x0, 0, budget)
        assert is_feasible(inst, r["best_x"])
        assert r["evaluations"] <= budget and r["best_gain"] >= gain(inst, x0)
