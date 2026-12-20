"""Tests de la recherche tabou (equipe 2)."""
import numpy as np

from src.knapsack import Instance, gain, is_feasible, starting_solutions
from src.recherche_locale import recherche_locale
from src.recherche_tabou import choisir_mouvement, recherche_tabou, run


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


def test_budget_jamais_depasse():
    inst = inst_aleatoire(seed=2)
    x0 = starting_solutions(inst, 1, 0)[0]
    for budget in (1, 2, 17, 500, 4000):
        assert recherche_tabou(inst, x0, 0, budget)["evaluations"] <= budget


def test_x0_non_modifie_et_jamais_pire_que_le_depart():
    inst = inst_aleatoire(seed=1)
    x0 = starting_solutions(inst, 1, 0)[0]
    copie = x0.copy()
    r = recherche_tabou(inst, x0, 0, 4000)
    assert x0.tolist() == copie.tolist() and r["best_gain"] >= gain(inst, x0)


def test_reproductible_avec_la_meme_graine():
    inst = inst_aleatoire(seed=3)
    x0 = starting_solutions(inst, 1, 0)[0]
    a = recherche_tabou(inst, x0, 5, 3000)
    b = recherche_tabou(inst, x0, 5, 3000)
    assert a["best_x"].tolist() == b["best_x"].tolist() and a["history"] == b["history"]


def test_historique_croissant():
    inst = inst_aleatoire(seed=4)
    h = recherche_tabou(inst, starting_solutions(inst, 1, 0)[0], 0, 4000)["history"]
    assert all(h[i][1] < h[i + 1][1] for i in range(len(h) - 1))
    assert all(h[i][0] < h[i + 1][0] for i in range(len(h) - 1))


def test_au_moins_aussi_bon_que_la_recherche_locale_sans_echange():
    """Avec un budget confortable, la tabou depasse l'optimum local du flip seul."""
    for s in range(5):
        inst = inst_aleatoire(seed=s)
        x0 = starting_solutions(inst, 1, 0)[0]
        rl = recherche_locale(inst, x0, 0, 20000, echange=False)
        rt = recherche_tabou(inst, x0, 0, 20000, L=7)
        assert rt["best_gain"] >= rl["best_gain"]


def test_objet_tabou_est_ecarte():
    # deux voisins : flip 0 (valeur 10, tabou) et flip 1 (valeur 5, permis)
    V = [(("flip", 0), 10), (("flip", 1), 5)]
    rng = np.random.default_rng(0)
    mouvement, valeur, _ = choisir_mouvement(V, [0], 20, rng)
    assert mouvement == ("flip", 1) and valeur == 5


def test_aspiration_accepte_un_mouvement_tabou_qui_bat_le_meilleur():
    V = [(("flip", 0), 30), (("flip", 1), 5)]
    rng = np.random.default_rng(0)
    mouvement, valeur, aspiration = choisir_mouvement(V, [0], 20, rng)
    assert mouvement == ("flip", 0) and aspiration


def test_tous_tabous_on_prend_le_plus_ancien():
    V = [(("flip", 0), 1), (("flip", 1), 9)]
    mouvement, _, _ = choisir_mouvement(V, [1, 0], 100, np.random.default_rng(0))
    assert mouvement == ("flip", 1)        # tabou[0] = le plus ancien


def test_exemple_a_la_main():
    # p = (10,40,30,50), w = (5,4,6,3), c = 10 ; optimum = {1,3} -> 90 (poids 7)
    inst = Instance("t", 4, 10, np.array([10, 40, 30, 50]), np.array([5, 4, 6, 3]))
    r = recherche_tabou(inst, np.zeros(4, dtype=np.int8), 0, 200, L=2)
    assert r["best_gain"] == 90 and r["best_x"].tolist() == [0, 1, 0, 1]


def test_liste_tabou_vide_ne_plante_pas():
    inst = inst_aleatoire(seed=5)
    r = recherche_tabou(inst, starting_solutions(inst, 1, 0)[0], 0, 1000, L=0)
    assert is_feasible(inst, r["best_x"])
