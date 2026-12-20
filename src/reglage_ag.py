"""Reglage des parametres de l'algorithme genetique de l'equipe (src/ga.py).

Contenu :
  - optimum_dp(inst)      : optimum exact par programmation dynamique
  - regler_parametres(..) : teste plusieurs reglages et garde le meilleur
  - tracer_courbes(..)    : courbes d'evolution (meilleur gain, gain moyen si fourni)

Lancer depuis la racine du depot :
    python -m src.reglage_ag rapide   (n=100 seulement, 2 repetitions)
    python -m src.reglage_ag n100     (n=100 seulement, 10 repetitions)
    python -m src.reglage_ag          (toutes les instances, 10 repetitions)
Ajouter la variante en dernier argument (defaut AG-3) :
    python -m src.reglage_ag n100 AG-4
"""
import inspect
import itertools
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.knapsack import read_instance
from src.ga import run as run_ga            # AG de l'equipe

# Valeurs a essayer. Les NOMS sont ceux des parametres de src.ga.run.
# Les valeurs par defaut du code (20, 0.8, 1.0) sont dans la grille pour
# pouvoir comparer le reglage trouve aux valeurs par defaut.
GRILLE = {
    "pop_size": [20, 50, 100],
    "p_cross": [0.6, 0.8, 0.95],
    "p_mut": [0.1, 0.5, 1.0],
}
DEFAUTS = {"pop_size": 20, "p_cross": 0.8, "p_mut": 1.0}


def optimum_dp(inst):
    """dp[j] = meilleur gain avec un poids total <= j (objet par objet)."""
    dp = np.zeros(inst.c + 1, dtype=np.int64)
    for p, w in zip(inst.p, inst.w):
        w = int(w)
        if w <= inst.c:
            dp[w:] = np.maximum(dp[w:], dp[:inst.c + 1 - w] + p)
    return int(dp[inst.c])


def verifier_grille(algo, grille):
    """Arrete le programme si un nom de la grille n'est pas un parametre de l'AG."""
    params = inspect.signature(algo).parameters
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
        return
    acceptes = [nom for nom in params if nom not in ("inst", "x0", "seed", "max_evals")]
    inconnus = [nom for nom in grille if nom not in params]
    if inconnus:
        sys.exit(f"Parametres inconnus dans GRILLE : {inconnus}\n"
                 f"Parametres acceptes par l'AG : {acceptes}\n"
                 "Corrige les noms dans GRILLE (en haut de src/reglage_ag.py).")


def regler_parametres(instances, optimums, algo=run_ga, grille=GRILLE,
                      fixes=None, nb_repetitions=10):
    """Teste toutes les combinaisons de la grille et renvoie la meilleure.

    fixes : parametres qu'on ne fait pas varier, par exemple {"variant": "AG-3"}.
    Regles de l'equipe 1 : budget 100 x n evaluations, 10 repetitions,
    seed = run_id (0 a 9). Qualite = ecart moyen a l'optimum (%).
    """
    fixes = fixes or {}
    verifier_grille(algo, {**grille, **fixes})
    noms = list(grille)
    meilleur_reglage = None
    meilleur_ecart = float("inf")
    ecart_defauts = None

    for valeurs in itertools.product(*grille.values()):
        reglage = dict(zip(noms, valeurs))
        ecarts = []
        for inst, opt in zip(instances, optimums):
            for run_id in range(nb_repetitions):
                res = algo(inst, None, run_id, 100 * inst.n, **fixes, **reglage)
                ecarts.append(100 * (opt - res["best_gain"]) / opt)
        ecart_moyen = sum(ecarts) / len(ecarts)
        print(reglage, f"-> ecart moyen {ecart_moyen:.3f} %", flush=True)
        if reglage == DEFAUTS:
            ecart_defauts = ecart_moyen
        if ecart_moyen < meilleur_ecart:
            meilleur_ecart = ecart_moyen
            meilleur_reglage = reglage

    print("\nMeilleur reglage :", meilleur_reglage,
          f"(ecart moyen {meilleur_ecart:.3f} %)")
    if ecart_defauts is not None:
        print(f"Valeurs par defaut {DEFAUTS} : ecart moyen {ecart_defauts:.3f} %")
    print("Pour le CSV :", " ".join(f"--param {k}={v}"
                                   for k, v in {**fixes, **meilleur_reglage}.items()))
    return meilleur_reglage


def tracer_courbes(inst, reglage, optimum, algo=run_ga, fixes=None,
                   fichier="results/courbes_ag.png"):
    """Courbe du meilleur gain (et du gain moyen si l'AG le fournit)."""
    res = algo(inst, None, 0, 100 * inst.n, **(fixes or {}), **reglage)
    plt.figure(figsize=(8, 5))
    ev, g = zip(*res["history"])
    plt.step(ev, g, where="post", label="Meilleur gain")
    if res.get("history_mean"):
        ev_m, g_m = zip(*res["history_mean"])
        plt.plot(ev_m, g_m, label="Gain moyen")
    plt.axhline(optimum, color="gray", linestyle="--", label="Optimum")
    plt.xlabel("Evaluations")
    plt.ylabel("Gain")
    plt.title(f"Evolution de l'AG ({inst.name})")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    Path(fichier).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(fichier, dpi=150)
    plt.close()
    print("Courbes enregistrees dans", fichier)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "complet"
    variante = sys.argv[2] if len(sys.argv) > 2 else "AG-3"
    fixes = {"variant": variante}
    print("Variante de l'AG :", variante)

    chemins = sorted(p for p in Path("data").rglob("*")
                     if p.is_file() and p.suffix not in (".csv", ".md")
                     and p.name != ".gitkeep")
    instances = [read_instance(c) for c in chemins]
    if mode in ("rapide", "n100"):
        instances = [i for i in instances if i.n == 100]
    print(len(instances), "instances lues")
    if not instances:
        sys.exit("Aucune instance trouvee : lance la commande depuis la racine "
                 "du depot (le dossier qui contient data/ et src/).")

    optimums = [optimum_dp(i) for i in instances]
    meilleur = regler_parametres(instances, optimums, fixes=fixes,
                                 nb_repetitions=2 if mode == "rapide" else 10)
    tracer_courbes(instances[0], meilleur, optimums[0], fixes=fixes)
