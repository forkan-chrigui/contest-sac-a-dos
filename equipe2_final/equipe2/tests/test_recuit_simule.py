"""Tests du recuit simule (equipe 2)."""
import math
from itertools import product

import numpy as np
import pytest

from src import recuit_simule as rs
from src.knapsack import Instance, gain, is_feasible, random_solution, starting_solutions
from src.neighborhood import poids, profit

CLES = {"best_x", "best_gain", "time_to_best_s", "time_total_s", "evaluations", "history"}


def instance(p, w, c):
    return Instance("t", len(p), c, np.array(p, dtype=np.int64), np.array(w, dtype=np.int64))


def inst_correlee(n=30, seed=0):
    rng = np.random.default_rng(seed)
    w = rng.integers(1, 101, size=n).astype(np.int64)
    return Instance("r", n, int(w.sum() // 2), w + 10, w)           # fortement correlee


def optimum_force_brute(inst):
    meilleur = 0
    for bits in product([0, 1], repeat=inst.n):
        x = np.array(bits, dtype=np.int8)
        if is_feasible(inst, x):
            meilleur = max(meilleur, gain(inst, x))
    return meilleur


def verifier_format(inst, res, max_evals):
    """Controles du format de INTERFACE.md (section 6)."""
    assert set(res) == CLES
    x = res["best_x"]
    assert x.dtype == np.int8 and x.shape == (inst.n,)
    assert is_feasible(inst, x)
    assert type(res["best_gain"]) is int and res["best_gain"] == gain(inst, x)
    assert 1 <= res["evaluations"] <= max_evals
    h = res["history"]
    evals, gains = [a for a, _ in h], [b for _, b in h]
    assert all(a < b for a, b in zip(evals, evals[1:]))             # evaluations strictement croissantes
    assert all(a < b for a, b in zip(gains, gains[1:]))             # un point par nouveau meilleur gain
    assert h[0][0] == 1 and h[-1][1] == res["best_gain"]
    assert 0 <= res["time_to_best_s"] <= res["time_total_s"]


# ---------- Temperature et critere de Metropolis ----------
def test_temperature_initiale():
    T0 = rs.temperature_initiale([10, 20, 30], 0.1)
    assert abs(math.exp(-20 / T0) - 0.1) < 1e-9        # une perte de 20 (= profit moyen) : proba 0.1
    for taux in (0, 1, -0.5, 2):
        with pytest.raises(ValueError):
            rs.temperature_initiale([10, 20, 30], taux)


def test_temperature_decroit_de_T0_a_Tf():
    for schema in ("geometrique", "lineaire"):
        T = [rs.temperature(k, 100, 1, 50, schema) for k in range(51)]
        assert abs(T[0] - 100) < 1e-9 and abs(T[50] - 1) < 1e-9
        assert T == sorted(T, reverse=True)
    assert abs(rs.temperature(25, 100, 1, 50, "lineaire") - 50.5) < 1e-9    # milieu : moyenne
    assert abs(rs.temperature(25, 100, 1, 50, "geometrique") - 10) < 1e-9   # milieu : racine
    with pytest.raises(ValueError):
        rs.temperature(0, 100, 1, 50, "n_importe_quoi")


def test_probabilite_et_accepter():
    assert rs.probabilite(5, 1) == 1.0 and rs.probabilite(0, 1) == 1.0
    assert abs(rs.probabilite(-3, 3) - math.exp(-1)) < 1e-12
    rng = np.random.default_rng(0)
    assert all(rs.accepter(rng, 5, 1) for _ in range(100))                     # amelioration
    assert not any(rs.accepter(rng, -1000, 1) for _ in range(1000))            # T tres basse
    assert sum(rs.accepter(rng, -1, 1000) for _ in range(1000)) > 990          # T tres haute


# ---------- Voisin ----------
def test_reparer_retire_jusqu_a_tenir_et_garde_l_objet():
    # sac trop lourd (poids 12 pour une capacite de 8) : on retire un objet, jamais 'garder'
    p, w, c = [5, 6, 7], [4, 4, 4], 8
    for seed in range(50):
        V = [1, 1, 1]
        delta, charge = rs.reparer(p, w, c, V, 7, 12, 0, np.random.default_rng(seed))
        assert V[0] == 1 and sum(V) == 2                # l'objet garde reste
        assert charge == 8 == poids(V, w)
        assert delta == 7 - p[1] or delta == 7 - p[2]   # un objet retire (7 = delta avant)
    V = [1, 1, 0]                                       # deja admissible : rien ne change
    assert rs.reparer(p, w, c, V, 3, 8, 0, np.random.default_rng(0)) == (3, 8)
    assert V == [1, 1, 0]


def test_completer_ne_reprend_pas_les_objets_de_S():
    # S = [1,0,0,0] : l'objet 0 a ete retire de V, il ne doit pas etre repris
    p, w, c = [1, 2, 3, 4], [2, 2, 2, 5], 5
    S = [1, 0, 0, 0]
    for seed in range(50):
        V = [0, 0, 0, 0]
        delta, charge = rs.completer(p, w, c, S, V, 0, 0, np.random.default_rng(seed))
        assert V[0] == 0
        assert delta == profit(V, p) and charge == poids(V, w) <= c
        for j in (1, 2, 3):                             # plus rien ne tient dans la place restante
            assert V[j] == 1 or w[j] > c - charge
    V = [0, 0, 0, 1]                                    # sac plein (poids 5) : rien a ajouter
    assert rs.completer(p, w, c, S, V, 4, 5, np.random.default_rng(0)) == (4, 5)
    assert V == [0, 0, 0, 1]


def test_voisin_flip_refuse_si_le_sac_deborde():
    p, w, c = [10, 40, 30, 50], [5, 4, 6, 3], 10        # S = {1, 3} : poids 7, valeur 90
    S = [0, 1, 0, 1]
    ok = set()
    for seed in range(200):
        r = rs.voisin(p, w, c, S, 7, np.random.default_rng(seed), "flip")
        if r is not None:
            V, delta, charge_V = r
            ok.add((tuple(V), delta, charge_V))
    # ajouter 0 (poids 12) ou 2 (poids 13) est refuse (X) ; retirer 1 ou 3 est admissible
    assert ok == {((0, 0, 0, 1), -40, 3), ((0, 1, 0, 0), -50, 4)}


def test_voisin_valeurs_exactes_et_S_non_modifiee():
    inst = inst_correlee(30, 1)
    p, w, c = inst.p.tolist(), inst.w.tolist(), inst.c
    for voisinage in ("flip", "remplissage"):
        rng = np.random.default_rng(0)
        S = [int(v) for v in random_solution(inst, rng)]
        for _ in range(300):
            copie = S[:]
            r = rs.voisin(p, w, c, S, poids(S, w), rng, voisinage)
            assert S == copie                                          # S n'est pas modifiee
            if r is not None:
                V, delta, charge_V = r
                assert poids(V, w) == charge_V <= c
                assert profit(V, p) - profit(S, p) == delta
                S = V


def test_voisin_remplissage_sac_bien_rempli():
    # apres la completion, aucun objet qui etait dehors ne tient encore
    inst = inst_correlee(40, 2)
    p, w, c = inst.p.tolist(), inst.w.tolist(), inst.c
    rng = np.random.default_rng(0)
    S = [int(v) for v in random_solution(inst, rng)]
    for _ in range(200):
        r = rs.voisin(p, w, c, S, poids(S, w), rng, "remplissage")
        if r is not None:
            V, delta, charge_V = r
            for j in range(inst.n):
                if S[j] == 0 and V[j] == 0:
                    assert w[j] > c - charge_V
            S = V


def test_remplissage_garde_l_objet_ajoute():
    # sac plein : ajouter l'objet 1 oblige a retirer l'objet 0 (jamais l'objet 1)
    p, w, c = [1, 100], [5, 5], 5
    for seed in range(100):
        r = rs.voisin(p, w, c, [1, 0], 5, np.random.default_rng(seed), "remplissage")
        assert r == ([0, 1], 99, 5)


def test_voisin_flip_accepte_la_capacite_exacte():
    # S = {0} (poids 5) : ajouter l'objet 1 donne un poids de 10 = la capacite : admissible
    p, w, c = [10, 40], [5, 5], 10
    for seed in range(50):
        r = rs.voisin(p, w, c, [1, 0], 5, np.random.default_rng(seed), "flip")
        assert r is None or r[0] in ([1, 1], [0, 0])
        if r is not None and r[0] == [1, 1]:
            assert r[1:] == (40, 10)
            return
    assert False, "l'ajout jusqu'a la capacite exacte n'a jamais ete propose"


def test_objet_trop_lourd_jamais_choisi():
    inst = instance([5, 1000], [3, 20], 5)
    for voisinage in ("flip", "remplissage"):
        res = rs.run(inst, np.zeros(2, dtype=np.int8), 0, 500, voisinage=voisinage)
        assert res["best_x"].tolist() == [1, 0] and res["best_gain"] == 5


# ---------- Recuit simule complet ----------
def test_resultat_coherent_et_budget_utilise_en_entier():
    for seed in range(3):
        inst = inst_correlee(30, seed)
        for voisinage in ("flip", "remplissage"):
            for schema in ("geometrique", "lineaire"):
                x0 = random_solution(inst, np.random.default_rng(seed))
                copie = x0.copy()
                res = rs.run(inst, x0, seed, 3000, schema=schema, voisinage=voisinage)
                verifier_format(inst, res, 3000)
                assert res["evaluations"] == 3000               # tout le budget est utilise
                assert res["best_gain"] >= gain(inst, x0)       # jamais pire que le depart
                assert x0.tolist() == copie.tolist()            # x0 intact


def test_trouve_l_optimum_sur_petites_instances():
    for seed in range(5):
        inst = inst_correlee(12, seed)
        res = rs.run(inst, np.zeros(12, dtype=np.int8), seed, 5000)
        assert res["best_gain"] == optimum_force_brute(inst)


def test_remplissage_meilleur_que_flip_sur_instance_correlee():
    inst = inst_correlee(100, 3)
    x0 = starting_solutions(inst, 1, 0)[0]
    total = {"flip": 0, "remplissage": 0}
    for seed in range(3):
        for voisinage in total:
            total[voisinage] += rs.run(inst, x0, seed, 5000, voisinage=voisinage)["best_gain"]
    assert total["remplissage"] > total["flip"]


def test_reproductible_et_budget_minimal():
    inst = inst_correlee(30, 4)
    x0 = random_solution(inst, np.random.default_rng(0))
    a, b = rs.run(inst, x0, 7, 2000), rs.run(inst, x0, 7, 2000)
    assert a["best_x"].tolist() == b["best_x"].tolist() and a["history"] == b["history"]
    for budget in (1, 2, 5):
        res = rs.run(inst, x0, 7, budget)
        assert res["evaluations"] == budget
    assert rs.run(inst, x0, 7, 1)["best_x"].tolist() == x0.tolist()    # budget 1 : on garde x0


def test_budget_par_defaut_100_fois_n():
    inst = inst_correlee(20, 5)
    res = rs.run(inst, None, 0)                                         # x0 = None : depart aleatoire
    assert res["evaluations"] == 100 * inst.n
    verifier_format(inst, res, 100 * inst.n)


def test_depart_inadmissible_refuse():
    inst = instance([1, 1], [4, 4], 5)
    with pytest.raises(ValueError):
        rs.run(inst, np.ones(2, dtype=np.int8), 0, 100)


def test_historique_evaluations_exactes():
    # un seul objet : le premier voisin (evaluation 2) ajoute l'objet et ameliore tout de suite
    inst = instance([7], [3], 5)
    res = rs.run(inst, np.zeros(1, dtype=np.int8), 0, 6)
    assert res["history"] == [(1, 0), (2, 7)] and res["best_gain"] == 7


def test_depart_aleatoire_quand_x0_est_none():
    inst = inst_correlee(20, 6)
    for seed in range(5):
        res = rs.run(inst, None, seed, 10)
        assert res["history"][0][1] > 0                     # le depart n'est pas le sac vide


def test_temps_jusqu_a_la_meilleure_solution():
    inst = inst_correlee(60, 7)
    res = rs.run(inst, np.zeros(60, dtype=np.int8), 0, 20000)
    derniere = res["history"][-1][0]                        # evaluation de la meilleure solution
    assert derniere > 0.3 * res["evaluations"]              # trouvee dans la derniere partie
    assert res["time_to_best_s"] > 0.1 * res["time_total_s"]


def test_a_tres_basse_temperature_aucune_perte_acceptee(capsys):
    inst = instance([10, 40, 30, 50], [5, 4, 6, 3], 10)
    rs.run(inst, np.array([0, 1, 0, 1], dtype=np.int8), 0, 300, taux=1e-300, Tf=0.01,
           voisinage="flip", trace=True)
    pertes = [l for l in capsys.readouterr().out.splitlines() if "delta=-" in l]
    assert len(pertes) > 10 and all(l.endswith(": refuse") for l in pertes)


def test_trace(capsys):
    inst = instance([10, 40, 30, 50], [5, 4, 6, 3], 10)
    rs.run(inst, np.array([0, 1, 0, 1], dtype=np.int8), 0, 6, trace=True)
    sortie = capsys.readouterr().out
    assert sortie.count("Iteration") == 5                               # 6 evaluations dont x0
    assert "Iteration 1 : T=" in sortie and "S=0101 (90)" in sortie
    assert "Conclusion" in sortie


def test_noms_interface():
    assert rs.run is rs.recuit_simule and rs.annealing is rs.recuit_simule
