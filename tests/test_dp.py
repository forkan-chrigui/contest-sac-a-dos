import csv
import itertools
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src.dp_check import dp_optimum
from src.knapsack import read_instance

DATA = Path(__file__).resolve().parent.parent / "data"


def instance(profits, poids, capacite):
    """Petite instance faite à la main (dp_optimum lit seulement n, c, p, w)."""
    return SimpleNamespace(n=len(profits), c=capacite,
                           p=np.array(profits), w=np.array(poids))


def force_brute(inst):
    """Essaie toutes les solutions possibles (seulement pour n petit)."""
    meilleur = 0
    for bits in itertools.product([0, 1], repeat=inst.n):
        x = np.array(bits)
        if np.dot(inst.w, x) <= inst.c:
            meilleur = max(meilleur, int(np.dot(inst.p, x)))
    return meilleur


def test_exemple_a_14():
    # profits 10, 7, 4, 3, 1 ; poids 5, 4, 3, 2, 1 ; capacité 8
    assert dp_optimum(instance([10, 7, 4, 3, 1], [5, 4, 3, 2, 1], 8)) == 14


@pytest.mark.parametrize("graine", range(20))
def test_egal_a_la_force_brute(graine):
    rng = np.random.default_rng(graine)
    n = int(rng.integers(1, 11))
    profits = rng.integers(1, 50, size=n).tolist()
    poids = rng.integers(1, 30, size=n).tolist()
    capacite = int(rng.integers(0, sum(poids) + 1))
    inst = instance(profits, poids, capacite)
    assert dp_optimum(inst) == force_brute(inst)


def test_capacite_nulle():
    assert dp_optimum(instance([5, 6], [1, 2], 0)) == 0


def test_aucun_objet_ne_rentre():
    assert dp_optimum(instance([5, 6, 7], [10, 20, 30], 9)) == 0


def test_tout_rentre():
    assert dp_optimum(instance([5, 6, 7], [1, 2, 3], 100)) == 18


def test_un_objet_n_est_pris_qu_une_fois():
    assert dp_optimum(instance([5], [1], 10)) == 5


def test_poids_exactement_egal_a_la_capacite():
    assert dp_optimum(instance([10, 6, 6], [10, 5, 5], 10)) == 12


@pytest.mark.skipif(not (DATA / "optimums.csv").exists(),
                    reason="data/optimums.csv absent")
def test_optimums_des_instances_de_reglage():
    """dp_optimum retrouve chaque optimum de data/optimums.csv."""
    with open(DATA / "optimums.csv", newline="", encoding="utf-8") as f:
        attendus = {l["instance"].strip(): int(float(l["optimum"]))
                    for l in csv.DictReader(f)}
    for chemin in sorted(DATA.rglob("*.kp")):
        famille, taille, plage = chemin.parts[-4:-1]
        nom = f"{famille}_{taille}_{plage}_{chemin.stem}"
        assert dp_optimum(read_instance(chemin)) == attendus[nom], nom