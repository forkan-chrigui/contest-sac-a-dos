import csv
import itertools
import json

import numpy as np
import pytest

from src.benchmark import (COLONNES, benchmark, charger_optimums,
                           lire_params, lister_instances)
from src.knapsack import gain, random_solution, read_instance

# Deux petites instances au format kplib (ligne vide au début, comme les vrais fichiers)
INSTANCES = {
    "StronglyCorrelated/n00006/R01000/s000.kp":
        "\n6\n15\n\n15 5\n13 4\n9 3\n8 3\n6 2\n4 1\n",
    "SubsetSum/n00006/R01000/s000.kp":
        "\n6\n17\n\n5 5\n7 7\n3 3\n9 9\n4 4\n6 6\n",
}


def optimum_exact(inst):
    """Force brute, suffisante pour n = 6."""
    meilleur = 0
    for bits in itertools.product([0, 1], repeat=inst.n):
        x = np.array(bits, dtype=np.int8)
        if np.dot(inst.w, x) <= inst.c:
            meilleur = max(meilleur, int(np.dot(inst.p, x)))
    return meilleur


@pytest.fixture
def projet(tmp_path):
    chemins = []
    for rel, texte in INSTANCES.items():
        f = tmp_path / "data" / rel
        f.parent.mkdir(parents=True)
        f.write_text(texte)
        chemins.append(f)
    optimums = {read_instance(c).name: optimum_exact(read_instance(c))
                for c in chemins}
    chemin_opt = tmp_path / "data" / "optimums.csv"
    with open(chemin_opt, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["instance", "optimum"])
        for nom, opt in optimums.items():
            w.writerow([nom, opt])
    return tmp_path, sorted(chemins), optimums


def algo_aleatoire(inst, x0, seed, max_evals):
    """Algorithme factice : tire des solutions au hasard jusqu'au budget."""
    rng = np.random.default_rng(seed)
    meilleur_x = x0 if x0 is not None else random_solution(inst, rng)
    meilleur = gain(inst, meilleur_x)
    evaluations = 1
    history = [(1, meilleur)]
    while evaluations < max_evals:
        x = random_solution(inst, rng)
        g = gain(inst, x)
        evaluations += 1
        if g > meilleur:
            meilleur, meilleur_x = g, x
            history.append((evaluations, g))
    return {"best_x": meilleur_x, "best_gain": meilleur,
            "time_to_best_s": 0.0, "time_total_s": 0.0,
            "evaluations": evaluations, "history": history}


def algo_inadmissible(inst, x0, seed, max_evals):
    x = np.ones(inst.n, dtype=np.int8)
    return {"best_x": x, "best_gain": int(np.dot(inst.p, x)),
            "evaluations": 1, "history": [(1, int(np.dot(inst.p, x)))]}


def lancer(projet, fonction, tmp_nom="a", **kw):
    racine, chemins, optimums = projet
    sortie = racine / f"{tmp_nom}.csv"
    nb, avert = benchmark(fonction, chemins, optimums, team=2,
                          algorithm="factice", out_csv=sortie,
                          out_history=racine / f"hist_{tmp_nom}", **kw)
    with open(sortie, newline="", encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    return nb, avert, lignes


def test_nombre_de_lignes_single_et_colonnes(projet):
    nb, avert, lignes = lancer(projet, algo_aleatoire, mode="single",
                               runs=3, starts=2)
    assert nb == 2 * 2 * 3 == len(lignes)
    assert list(lignes[0].keys()) == COLONNES
    assert {int(l["max_evals"]) for l in lignes} == {600}   # 100 x n


def test_solutions_admissibles_et_ecart_positif(projet):
    _, avert, lignes = lancer(projet, algo_aleatoire, mode="single",
                              runs=3, starts=2)
    assert all(l["feasible"] == "1" for l in lignes)
    assert all(float(l["gap_pct"]) >= 0 for l in lignes)
    assert all(int(l["evaluations"]) <= int(l["max_evals"]) for l in lignes)
    assert avert == []


def test_deux_lancements_identiques_aux_temps_pres(projet):
    colonnes_stables = [c for c in COLONNES if not c.startswith("time_")]
    _, _, l1 = lancer(projet, algo_aleatoire, tmp_nom="a", mode="single",
                      runs=3, starts=2)
    _, _, l2 = lancer(projet, algo_aleatoire, tmp_nom="b", mode="single",
                      runs=3, starts=2)
    stable = lambda lignes: [[l[c] for c in colonnes_stables] for l in lignes]
    assert stable(l1) == stable(l2)


def test_mode_ga_start_id_vide(projet):
    nb, _, lignes = lancer(projet, algo_aleatoire, mode="ga", runs=4)
    assert nb == 2 * 4
    assert all(l["start_id"] == "" for l in lignes)
    assert [l["seed"] for l in lignes[:4]] == ["0", "1", "2", "3"]


def test_mode_greedy_une_ligne_par_instance(projet):
    nb, _, lignes = lancer(projet, algo_aleatoire, mode="greedy")
    assert nb == 2
    assert all(l["start_id"] == "" and l["run_id"] == "0" and l["seed"] == "0"
               for l in lignes)


def test_historique_ecrit(projet):
    racine, _, _ = projet
    lancer(projet, algo_aleatoire, mode="single", runs=3, starts=2)
    fichiers = sorted((racine / "hist_a").glob("*.json"))
    assert len(fichiers) == 2
    contenu = json.loads(fichiers[0].read_text())
    assert len(contenu["runs"]) == 2 * 3
    assert contenu["runs"][0]["history"][0][0] == 1   # première évaluation


def test_solution_inadmissible_detectee(projet):
    _, avert, lignes = lancer(projet, algo_inadmissible, mode="ga", runs=1)
    assert all(l["feasible"] == "0" for l in lignes)
    assert any("inadmissible" in a for a in avert)


def test_optimum_manquant(projet):
    racine, chemins, optimums = projet
    incomplet = dict(list(optimums.items())[:1])
    with pytest.raises(ValueError):
        benchmark(algo_aleatoire, chemins, incomplet, team=2,
                  algorithm="factice", out_csv=racine / "x.csv")


def test_lire_params_et_charger_optimums(projet):
    assert lire_params(["tenure=10", "prob=0.02", "nom=abc"]) == {
        "tenure": 10, "prob": 0.02, "nom": "abc"}
    racine, chemins, optimums = projet
    assert charger_optimums(racine / "data" / "optimums.csv") == optimums
    assert len(lister_instances(racine / "data")) == 2


def test_gain_superieur_a_l_optimum_signale(projet):
    racine, chemins, optimums = projet
    faux = {nom: 1 for nom in optimums}          # optimums volontairement faux
    sortie = racine / "faux.csv"
    _, avert = benchmark(algo_aleatoire, chemins, faux, team=2,
                         algorithm="factice", out_csv=sortie, mode="greedy")
    assert any("optimum" in a for a in avert)


def test_depart_glouton_un_seul_depart(projet):
    """Avec --depart glouton : 1 départ par instance (le glouton par ratio)."""
    nb, avert, lignes = lancer(projet, algo_aleatoire, mode="single",
                               runs=3, starts=5, depart="glouton")
    assert nb == 2 * 1 * 3 == len(lignes)          # 2 instances, 1 départ, 3 répétitions
    assert {l["start_id"] for l in lignes} == {"0"}
    assert avert == []
