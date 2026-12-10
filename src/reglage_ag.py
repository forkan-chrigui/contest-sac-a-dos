"""Reglage des parametres de l'algorithme genetique (equipe 3, Bacem).

Contenu :
  - run(...)              : AG provisoire (tournoi + croisement 2 points + flip),
                            meme interface que tabu.py. A remplacer par l'AG
                            de l'equipe quand il sera dans main.
  - optimum_dp(inst)      : optimum exact par programmation dynamique
  - regler_parametres(..) : teste plusieurs reglages et garde le meilleur
  - tracer_courbes(..)    : courbes meilleur gain / gain moyen par generation

Lancer depuis la racine du depot :
    python -m src.reglage_ag rapide   (n=100 seulement, 2 repetitions : ~1 min)
    python -m src.reglage_ag n100     (n=100 seulement, 10 repetitions : ~6 min)
    python -m src.reglage_ag          (toutes les instances, 10 repetitions : ~1 h)
"""
import sys
import time
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.knapsack import read_instance, random_solution, repair


# ---------------------------------------------------------------
# 1. AG PROVISOIRE (meme interface que tabu.py)
# ---------------------------------------------------------------

def run(inst, x0, seed, max_evals, taille_pop=50, p_cx=0.9, p_mut=0.01, k_tournoi=3):
    """AG simple.

    Budget : chaque individu evalue compte pour 1 evaluation (la population
    de depart aussi, la reparation non). On s'arrete a max_evals.
    Le nombre de generations n'est donc pas un parametre : il vient du budget.
    x0 est ignore (l'AG n'a pas de depart impose).
    """
    debut = time.perf_counter()
    rng = np.random.default_rng(seed)
    n = inst.n

    # ---- population de depart
    taille = min(taille_pop, max_evals)
    pop = np.array([random_solution(inst, rng) for _ in range(taille)])
    gains = pop @ inst.p
    evaluations = taille

    best_gain = int(gains.max())
    best_x = pop[gains.argmax()].copy()
    temps_best = time.perf_counter() - debut
    history = [(evaluations, best_gain)]           # (evaluations, meilleur gain)
    history_mean = [(evaluations, float(gains.mean()))]

    # ---- generations
    while evaluations < max_evals:
        nb_enfants = min(taille_pop, max_evals - evaluations)
        enfants = []
        for _ in range(nb_enfants):
            # tournoi : on tire k individus, le meilleur devient parent (x2)
            c1 = rng.integers(0, len(pop), size=k_tournoi)
            c2 = rng.integers(0, len(pop), size=k_tournoi)
            parent1 = pop[c1[gains[c1].argmax()]]
            parent2 = pop[c2[gains[c2].argmax()]]

            enfant = parent1.copy()
            if rng.random() < p_cx:                # croisement 2 points
                a, b = sorted(rng.choice(n, size=2, replace=False))
                enfant[a:b] = parent2[a:b]
            flip = rng.random(n) < p_mut           # mutation flip
            enfant[flip] = 1 - enfant[flip]
            enfants.append(repair(inst, enfant))   # reparation (equipe 1)

        nouvelle_pop = np.array(enfants)
        nouveaux_gains = nouvelle_pop @ inst.p
        evaluations += nb_enfants

        # elitisme : le meilleur de l'ancienne generation remplace le pire enfant
        if nb_enfants == taille_pop:
            pire = nouveaux_gains.argmin()
            if gains.max() > nouveaux_gains[pire]:
                nouvelle_pop[pire] = pop[gains.argmax()]
                nouveaux_gains[pire] = gains.max()

        pop, gains = nouvelle_pop, nouveaux_gains
        if gains.max() > best_gain:
            best_gain = int(gains.max())
            best_x = pop[gains.argmax()].copy()
            temps_best = time.perf_counter() - debut
            history.append((evaluations, best_gain))
        history_mean.append((evaluations, float(gains.mean())))

    return {
        "best_x": best_x,
        "best_gain": best_gain,
        "time_to_best_s": temps_best,
        "time_total_s": time.perf_counter() - debut,
        "evaluations": int(evaluations),
        "history": history,
        "history_mean": history_mean,              # en plus : pour les courbes
    }


# ---------------------------------------------------------------
# 2. OPTIMUM EXACT (programmation dynamique)
# ---------------------------------------------------------------

def optimum_dp(inst):
    """dp[j] = meilleur gain avec un poids total <= j (objet par objet)."""
    dp = np.zeros(inst.c + 1, dtype=np.int64)
    for p, w in zip(inst.p, inst.w):
        w = int(w)
        if w <= inst.c:
            dp[w:] = np.maximum(dp[w:], dp[:inst.c + 1 - w] + p)
    return int(dp[inst.c])


# ---------------------------------------------------------------
# 3. LE TRAVAIL DE BACEM
# ---------------------------------------------------------------

def regler_parametres(instances, optimums, algo=run, nb_repetitions=10):
    """Essaie plusieurs reglages et renvoie le meilleur (dictionnaire).

    Regles de l'equipe 1 : budget 100 x n evaluations, 10 repetitions,
    seed = run_id (0 a 9). Qualite d'un reglage = ecart moyen a l'optimum (%).
    """
    tailles_pop = [20, 50, 100]
    probas_croisement = [0.7, 0.9]
    probas_mutation = [0.01, 0.02]

    meilleur_reglage = None
    meilleur_ecart = float("inf")

    for taille in tailles_pop:
        for p_cx in probas_croisement:
            for p_mut in probas_mutation:
                ecarts = []
                for inst, opt in zip(instances, optimums):
                    for run_id in range(nb_repetitions):
                        res = algo(inst, None, run_id, 100 * inst.n,
                                   taille_pop=taille, p_cx=p_cx, p_mut=p_mut)
                        ecarts.append(100 * (opt - res["best_gain"]) / opt)
                ecart_moyen = sum(ecarts) / len(ecarts)
                print(f"pop={taille} p_cx={p_cx} p_mut={p_mut} "
                      f"-> ecart moyen {ecart_moyen:.3f} %", flush=True)
                if ecart_moyen < meilleur_ecart:
                    meilleur_ecart = ecart_moyen
                    meilleur_reglage = {"taille_pop": taille, "p_cx": p_cx,
                                        "p_mut": p_mut}

    print("\nMeilleur reglage :", meilleur_reglage,
          f"(ecart moyen {meilleur_ecart:.3f} %)")
    print("Pour le CSV :", " ".join(f"--param {k}={v}"
                                   for k, v in meilleur_reglage.items()))
    return meilleur_reglage


def tracer_courbes(inst, reglage, optimum, algo=run,
                   fichier="results/courbes_ag.png"):
    """Dessine le meilleur gain et le gain moyen au fil des evaluations."""
    res = algo(inst, None, 0, 100 * inst.n, **reglage)
    ev_b, g_b = zip(*res["history"])
    ev_m, g_m = zip(*res["history_mean"])

    plt.figure(figsize=(8, 5))
    plt.step(ev_b, g_b, where="post", label="Meilleur gain")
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


# ---------------------------------------------------------------
# 4. LANCEMENT
# ---------------------------------------------------------------
if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "complet"

    # toutes les instances de data/ (on ignore les .csv, .md et .gitkeep)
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
    meilleur = regler_parametres(instances, optimums,
                                 nb_repetitions=2 if mode == "rapide" else 10)
    tracer_courbes(instances[0], meilleur, optimums[0])
