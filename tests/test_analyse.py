import pandas as pd
import pytest

from src.analyse import (
    charger_resultats,
    classement,
    controler,
    ecrire_tableaux,
    en_markdown,
    par_famille,
    par_instance,
)


def faux_df(algo, gaps, optimums, temps, instance="i1"):
    n = len(gaps)
    return pd.DataFrame({
        "team": [2] * n,
        "algorithm": [algo] * n,
        "variant": [""] * n,
        "family": ["F"] * n,
        "n": [100] * n,
        "instance": [instance] * n,
        "best_gain": [100 - g for g in gaps],
        "gap_pct": gaps,
        "is_optimal": optimums,
        "time_to_best_s": temps,
    })


def test_indicateurs_exemple():
    df = faux_df("A", [0, 2, 4], [1, 0, 0], [0.1, 0.2, 0.3])
    res = par_instance(df).iloc[0]
    assert res["gap_moyen"] == 2
    assert res["gap_std"] == 2
    assert res["meilleur_gain"] == 100
    assert res["nb_optimums"] == 1
    assert res["nb_executions"] == 3
    assert abs(res["temps_best"] - 0.2) < 1e-9


def test_classement_meilleur_ecart_devant():
    a = faux_df("A", [0, 2, 4], [1, 0, 0], [0.1, 0.2, 0.3])
    b = faux_df("B", [0, 1, 2], [1, 0, 0], [0.1, 0.2, 0.3])
    clas = classement(par_instance(pd.concat([a, b], ignore_index=True)))
    assert clas.iloc[0]["algorithm"] == "B"


def test_classement_egalite_depart_par_optimums():
    a = faux_df("A", [0, 2, 4], [1, 0, 0], [0.1, 0.2, 0.3])
    c = faux_df("C", [2, 2, 2], [0, 0, 0], [0.1, 0.2, 0.3])
    clas = classement(par_instance(pd.concat([a, c], ignore_index=True)))
    assert clas.iloc[0]["algorithm"] == "A"


def test_rang_moyen_instances_opposees():
    df = pd.concat([
        faux_df("A", [1, 1], [0, 0], [0.1, 0.1], instance="i1"),
        faux_df("B", [3, 3], [0, 0], [0.1, 0.1], instance="i1"),
        faux_df("A", [3, 3], [0, 0], [0.1, 0.1], instance="i2"),
        faux_df("B", [1, 1], [0, 0], [0.1, 0.1], instance="i2"),
    ], ignore_index=True)
    clas = classement(par_instance(df))
    assert clas["rang_moyen"].tolist() == [1.5, 1.5]


def df_controle(algo="greedy_ratio", **changes):
    df = pd.DataFrame({
        "algorithm": [algo] * 3,
        "variant": [""] * 3,
        "instance": ["i1"] * 3,
        "start_id": [0, 0, 0],
        "run_id": [0, 1, 2],
        "feasible": [1, 1, 1],
        "gap_pct": [0, 2, 4],
        "evaluations": [10, 10, 10],
        "max_evals": [100, 100, 100],
    })
    for colonne, valeurs in changes.items():
        df[colonne] = valeurs
    return df


def test_aucune_anomalie():
    assert controler(df_controle()) == []


def test_anomalie_inadmissible():
    anomalies = controler(df_controle(feasible=[1, 0, 1]))
    assert len(anomalies) == 1
    assert "inadmissible" in anomalies[0]


def test_anomalie_gap_negatif():
    anomalies = controler(df_controle(gap_pct=[0, -1, 4]))
    assert len(anomalies) == 1
    assert "négatif" in anomalies[0]


def test_anomalie_budget_depasse():
    anomalies = controler(df_controle(evaluations=[10, 200, 10]))
    assert len(anomalies) == 1
    assert "Budget" in anomalies[0]


def test_anomalie_ligne_en_double():
    anomalies = controler(df_controle(run_id=[0, 0, 2]))
    assert any("double" in a for a in anomalies)


def test_anomalie_nombre_de_lignes():
    anomalies = controler(df_controle(algo="tabu"))
    assert any("Nombre de lignes" in a for a in anomalies)


def test_colonnes_manquantes(tmp_path):
    (tmp_path / "x.csv").write_text("team,algorithm\n2,tabu\n", encoding="utf-8")
    with pytest.raises(SystemExit) as erreur:
        charger_resultats(tmp_path)
    assert "Colonnes manquantes" in str(erreur.value)


def test_en_markdown():
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    assert en_markdown(df) == "| a | b |\n|---|---|\n| 1 | x |\n| 2 | y |"


def test_ecrire_tableaux(tmp_path):
    df = pd.concat([
        faux_df("A", [0, 2, 4], [1, 0, 0], [0.1, 0.2, 0.3]),
        faux_df("B", [0, 1, 2], [1, 0, 0], [0.1, 0.2, 0.3]),
    ], ignore_index=True)
    res = par_instance(df)
    ecrire_tableaux(res, par_famille(res), classement(res), tmp_path)
    for nom in ["par_instance.csv", "par_famille.csv", "classement.csv", "tableaux.md"]:
        assert (tmp_path / nom).exists()
    texte = (tmp_path / "tableaux.md").read_text(encoding="utf-8")
    assert "Classement général" in texte