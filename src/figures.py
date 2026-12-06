from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : on enregistre seulement les images
import matplotlib.pyplot as plt  # noqa: E402


def etiquette(algorithme, variante):
    return f"{algorithme}\n{variante}" if variante else algorithme


def figure_boxplot(df, out):
    groupes = list(df.groupby(["family", "n"]))
    fig, axes = plt.subplots(
        1, len(groupes), figsize=(4 * len(groupes), 4), squeeze=False
    )
    for ax, ((famille, n), sous) in zip(axes[0], groupes):
        cles = sorted(sous.groupby(["algorithm", "variant"]).groups)
        donnees = [
            sous[(sous["algorithm"] == a) & (sous["variant"] == v)]["gap_pct"]
            for a, v in cles
        ]
        ax.boxplot(donnees, tick_labels=[etiquette(a, v) for a, v in cles])
        ax.set_title(f"{famille}, n = {n}")
        ax.set_ylabel("Écart à l'optimum (%)")
    fig.tight_layout()
    fig.savefig(Path(out) / "boxplot_ecart.png", dpi=150)
    plt.close(fig)


def figure_optimums(df, out):
    groupes = list(df.groupby(["family", "n"]))
    fig, axes = plt.subplots(
        1, len(groupes), figsize=(4 * len(groupes), 4), squeeze=False, sharey=True
    )
    for ax, ((famille, n), sous) in zip(axes[0], groupes):
        taux = sous.groupby(["algorithm", "variant"])["is_optimal"].mean() * 100
        ax.bar([etiquette(a, v) for a, v in taux.index], taux.values)
        ax.set_title(f"{famille}, n = {n}")
        ax.set_ylabel("Exécutions optimales (%)")
        ax.set_ylim(0, 100)
    fig.tight_layout()
    fig.savefig(Path(out) / "optimums.png", dpi=150)
    plt.close(fig)


def ecrire_figures(df, out):
    Path(out).mkdir(parents=True, exist_ok=True)
    figure_boxplot(df, out)
    figure_optimums(df, out)
    