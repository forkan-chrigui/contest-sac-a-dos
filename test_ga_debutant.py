"""Tests unitaires de l'algorithme génétique (équipe 3).
Exécution :  python -m pytest tests/test_ga_debutant.py
"""
import numpy as np
import pytest

from src.ga_debutant import (
    VARIANTES, calculer_gain, calculer_poids, choisir_roulette, choisir_tournoi,
    croisement_deux_points, croisement_uniforme, garder_les_meilleurs,
    ordre_du_pire_au_meilleur, preparer_restes, reparer, run,
)
from src.knapsack import Instance, gain, is_feasible


def petite_instance():
    """Une petite instance de 10 objets dont l'optimum est 209."""
    p = np.array([44, 48, 35, 6, 38, 28, 3, 2, 6, 14], dtype=np.int64)
    w = np.array([21, 4, 1, 24, 9, 8, 8, 5, 24, 4], dtype=np.int64)
    return Instance(name="test", n=10, c=54, p=p, w=w)


# --- Tests de l'algorithme complet ---

@pytest.mark.parametrize("variante", list(VARIANTES))
def test_run_respecte_l_interface(variante):
    inst = petite_instance()
    res = run(inst, None, 0, 1000, variant=variante)
    assert is_feasible(inst, res["best_x"])               # solution admissible
    assert res["best_gain"] == gain(inst, res["best_x"])  # gain cohérent
    assert res["evaluations"] <= 1000                     # budget respecté
    assert res["best_x"].dtype == np.int8                 # bon format
    assert res["history"][-1][1] == res["best_gain"]      # historique cohérent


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


def test_run_avec_la_selection_par_restes():
    # la sélection "restes" n'est dans aucune variante officielle : on l'ajoute pour le test
    VARIANTES["AG-TEST"] = ("hybride", "restes", "uniforme")
    try:
        inst = petite_instance()
        res = run(inst, None, 0, 1000, variant="AG-TEST")
        assert is_feasible(inst, res["best_x"])
        assert res["evaluations"] <= 1000
    finally:
        del VARIANTES["AG-TEST"]


# --- Tests des fonctions élémentaires ---

def test_gain_et_poids():
    inst = petite_instance()
    x = [1, 0, 1, 0, 0, 0, 0, 0, 0, 0]
    assert calculer_gain(inst.p.tolist(), x) == 44 + 35
    assert calculer_poids(inst.w.tolist(), x) == 21 + 1


def test_ordre_du_pire_au_meilleur():
    # ratios : 5, 2, 9  ->  l'objet 1 est le moins rentable, puis 0, puis 2
    assert ordre_du_pire_au_meilleur([10, 4, 9], [2, 2, 1]) == [1, 0, 2]


def test_reparer_enleve_sur_les_cotes():
    inst = petite_instance()
    p, w = inst.p.tolist(), inst.w.tolist()
    ordre = ordre_du_pire_au_meilleur(p, w)
    x = [1, 1, 1, 1, 0, 1, 1, 0, 0, 1]                      # poids 70 > 54
    r = reparer(w, inst.c, x, ordre, 3, 7)                  # centre = cases 3 à 6
    assert calculer_poids(w, r) <= inst.c                   # admissible
    assert r == [0, 1, 1, 1, 0, 1, 1, 0, 0, 1]              # l'objet 0 est enlevé
    assert x == [1, 1, 1, 1, 0, 1, 1, 0, 0, 1]              # x n'a pas changé


def test_reparer_touche_le_centre_si_les_cotes_ne_suffisent_pas():
    w = [10, 10, 10, 10]
    ordre = [0, 1, 2, 3]
    x = [1, 1, 1, 1]                                        # poids 40, capacité 15
    r = reparer(w, 15, x, ordre, 0, 4)                      # tout est "centre"
    assert calculer_poids(w, r) <= 15


def test_roulette_et_tournoi_renvoient_un_numero_valide():
    rng = np.random.default_rng(0)
    vals = [7, 4, 3, 0, 10]
    for essai in range(200):
        assert 0 <= choisir_roulette(vals, rng) < len(vals)
        assert 0 <= choisir_tournoi(vals, rng, 3) < len(vals)


def test_roulette_ne_choisit_jamais_une_valeur_nulle():
    rng = np.random.default_rng(1)
    for essai in range(200):
        assert choisir_roulette([0, 5, 0, 5], rng) in (1, 3)


def test_restes_panier_de_la_bonne_taille():
    rng = np.random.default_rng(0)
    panier = preparer_restes([7, 4, 3], rng)
    assert len(panier) == 3
    assert 0 in panier                                      # 7/4,67 = 1,5 -> 1 place sûre


def test_croisements_gardent_la_taille_et_les_genes():
    rng = np.random.default_rng(0)
    p1 = [1, 1, 1, 1, 1, 1]
    p2 = [0, 0, 0, 0, 0, 0]
    e1, e2, a, b = croisement_deux_points(p1, p2, rng)
    assert len(e1) == len(e2) == 6
    assert 0 <= a < b <= 5
    for i in range(6):
        assert e1[i] + e2[i] == 1                           # un gène de chaque parent
        assert e1[i] == (0 if a <= i < b else 1)            # le milieu est échangé
    e1, e2, a, b = croisement_uniforme(p1, p2, rng)
    assert (a, b) == (0, 0)
    for i in range(6):
        assert e1[i] + e2[i] == 1


def test_garder_les_meilleurs():
    solutions = [[1], [2], [3], [4]]
    valeurs = [10, 40, 30, 20]
    s, v = garder_les_meilleurs(solutions, valeurs, 2)
    assert v == [40, 30]
    assert s == [[2], [3]]
