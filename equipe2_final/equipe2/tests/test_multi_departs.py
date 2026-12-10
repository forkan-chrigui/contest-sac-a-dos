"""Tests des ajouts : meilleur glouton, temps, recherche locale a departs multiples."""
import numpy as np

from src.greedy import glouton_poids, glouton_profit, glouton_ratio, meilleur_glouton
from src.knapsack import Instance, gain, total_weight
from src.recherche_locale import recherche_locale_multi_departs
from src.neighborhood import profit, voisinage_avec_temps, voisinage_flip


def petite_instance(n, seed):
    rng = np.random.default_rng(seed)
    w = rng.integers(1, 101, size=n).astype(np.int64)
    return Instance("test", n, int(w.sum() // 2), w + 10, w)


def test_meilleur_glouton_est_le_max_des_trois():
    inst = petite_instance(40, 0)
    p = inst.p.tolist()
    gains = [profit(f(inst), p) for f in (glouton_ratio, glouton_profit, glouton_poids)]
    g = meilleur_glouton(inst)
    assert g["gain"] == max(gains)
    assert len(g["details"]) == 3 and all(d[2] >= 0 for d in g["details"])


def test_voisinage_avec_temps_meme_resultat():
    inst = petite_instance(30, 1)
    x = glouton_ratio(inst)
    V, t = voisinage_avec_temps(inst, x)
    assert V == voisinage_flip(inst, x) and t >= 0


def test_multi_departs_11_departs_et_temps():
    inst = petite_instance(40, 2)
    r = recherche_locale_multi_departs(inst, seed=0)
    assert len(r["departs"]) == 11                       # 1 glouton + 10 aleatoires
    assert r["departs"][0]["depart"].startswith("glouton")
    for cle in ("temps_glouton_ms", "temps_voisinage_ms", "temps_recherche_locale_ms", "temps_total_ms"):
        assert r[cle] >= 0


def test_multi_departs_solution_admissible_et_au_moins_le_glouton():
    inst = petite_instance(50, 3)
    r = recherche_locale_multi_departs(inst, seed=1)
    assert total_weight(inst, r["best_x"]) <= inst.c
    assert r["best_gain"] >= meilleur_glouton(inst)["gain"]
    assert r["best_gain"] == max(l["gain"] for l in r["departs"])


def test_budget_global_respecte_et_temps_to_best():
    inst = petite_instance(40, 4)
    r = recherche_locale_multi_departs(inst, seed=0, max_evals=2000)
    assert r["evaluations"] <= 2000
    assert 0 <= r["time_to_best_s"] <= r["time_total_s"]
    assert gain(inst, r["best_x"]) == r["best_gain"]
