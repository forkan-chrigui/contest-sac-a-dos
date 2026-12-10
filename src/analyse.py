import argparse
from pathlib import Path

import pandas as pd

from src.figures import ecrire_figures

COLONNES = [
    "team", "algorithm", "variant", "family", "instance", "n",
    "run_id", "seed", "start_id", "params", "best_gain", "optimum",
    "gap_pct", "is_optimal", "feasible", "time_to_best_s",
    "time_total_s", "evaluations", "max_evals",
]

ATTENDU = {"tabu": 50, "annealing": 50, "prob_local_search": 50, "ga": 10}

ARRONDI = {"gap_moyen": 2, "gap_std": 2, "temps_best": 3, "rang_moyen": 2}


def charger_resultats(dossier):
    fichiers = sorted(Path(dossier).glob("*.csv"))
    if not fichiers:
        raise SystemExit(f"Aucun fichier CSV trouvé dans {dossier}")
    df = pd.concat(
        [pd.read_csv(f, dtype={"variant": str}) for f in fichiers],
        ignore_index=True,
    )
    manquantes = [c for c in COLONNES if c not in df.columns]
    if manquantes:
        raise SystemExit("Colonnes manquantes : " + ", ".join(manquantes))
    df["variant"] = df["variant"].fillna("")
    return df


def controler(df):
    anomalies = []
    cles = ["algorithm", "variant", "instance"]

    def signaler(masque, message):
        for (alg, var, inst), sous in df[masque].groupby(cles):
            anomalies.append(f"{message} : {alg} {var} {inst} ({len(sous)} lignes)")

    signaler(df["feasible"] == 0, "Solution inadmissible (feasible = 0)")
    signaler(df["gap_pct"] < 0, "gap_pct négatif")
    signaler(df["evaluations"] > df["max_evals"], "Budget dépassé (evaluations > max_evals)")

    doublons = df.duplicated(
        subset=["algorithm", "variant", "instance", "start_id", "run_id"], keep=False
    )
    signaler(doublons, "Ligne en double")

    for (alg, var, inst), taille in df.groupby(cles).size().items():
        attendu = ATTENDU.get(alg)
        if attendu is not None and taille != attendu:
            anomalies.append(
                f"Nombre de lignes : {alg} {var} {inst} ({taille} au lieu de {attendu})"
            )
    return anomalies


def par_instance(df):
    cles = ["team", "algorithm", "variant", "family", "n", "instance"]
    return (
        df.groupby(cles)
        .agg(
            gap_moyen=("gap_pct", "mean"),
            gap_std=("gap_pct", "std"),
            meilleur_gain=("best_gain", "max"),
            nb_optimums=("is_optimal", "sum"),
            nb_executions=("is_optimal", "size"),
            temps_best=("time_to_best_s", "mean"),
        )
        .reset_index()
    )


def par_famille(df_inst):
    cles_f = ["team", "algorithm", "variant", "family", "n"]
    return (
        df_inst.groupby(cles_f)
        .agg(
            gap_moyen=("gap_moyen", "mean"),
            nb_optimums=("nb_optimums", "sum"),
            temps_best=("temps_best", "mean"),
        )
        .reset_index()
    )


def classement(df_inst):
    df_inst = df_inst.copy()
    # rang moyen : on classe les algorithmes instance par instance
    df_inst["rang"] = df_inst.groupby("instance")["gap_moyen"].rank(method="min")
    general = (
        df_inst.groupby(["algorithm", "variant"])
        .agg(
            gap_moyen=("gap_moyen", "mean"),
            nb_optimums=("nb_optimums", "sum"),
            temps_best=("temps_best", "mean"),
            rang_moyen=("rang", "mean"),
        )
        .reset_index()
    )
    general = general.sort_values(
        ["gap_moyen", "nb_optimums", "temps_best"],
        ascending=[True, False, True],
    ).reset_index(drop=True)
    general.index = general.index + 1  # le classement commence à 1
    return general


def en_markdown(df):
    entete = "| " + " | ".join(str(c) for c in df.columns) + " |"
    sep = "|" + "---|" * len(df.columns)
    lignes = [
        "| " + " | ".join(str(v) for v in ligne) + " |"
        for ligne in df.itertuples(index=False)
    ]
    return "\n".join([entete, sep] + lignes)


def ecrire_tableaux(res, fam, clas, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "par_instance.csv", index=False)
    fam.to_csv(out / "par_famille.csv", index=False)
    clas.to_csv(out / "classement.csv", index_label="rang")

    parties = ["# Résultats de l'analyse\n"]
    for (famille, n), sous in fam.groupby(["family", "n"]):
        tableau = (
            sous.drop(columns=["team", "family", "n"])
            .sort_values(
                ["gap_moyen", "nb_optimums", "temps_best"],
                ascending=[True, False, True],
            )
            .round(ARRONDI)
        )
        parties.append(f"## {famille}, n = {n}\n")
        parties.append(en_markdown(tableau) + "\n")
    parties.append("## Classement général\n")
    general = clas.reset_index().rename(columns={"index": "rang"}).round(ARRONDI)
    parties.append(en_markdown(general) + "\n")
    (out / "tableaux.md").write_text("\n".join(parties), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default="results")
    parser.add_argument("--out", default="results/analyse")
    args = parser.parse_args()

    df = charger_resultats(args.results)
    print(f"{len(df)} lignes lues")

    anomalies = controler(df)
    if anomalies:
        print(f"ATTENTION : {len(anomalies)} anomalie(s) détectée(s)")
        for a in anomalies:
            print("  -", a)
    else:
        print("Aucune anomalie détectée")

    res = par_instance(df)
    fam = par_famille(res)
    clas = classement(res)
    ecrire_tableaux(res, fam, clas, args.out)
    ecrire_figures(df, args.out)

    print("\n== Par instance ==")
    print(res.round(ARRONDI).to_string(index=False))
    print("\n== Par famille et par taille ==")
    print(fam.round(ARRONDI).to_string(index=False))
    print("\n== Classement général ==")
    print(clas.round(ARRONDI).to_string())
    print(f"\nTableaux et figures écrits dans {args.out}")


if __name__ == "__main__":
    main()