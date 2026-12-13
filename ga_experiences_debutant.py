"""
=======================================================================
 ÉQUIPE 3 – RÉGLAGE DES PARAMÈTRES, COURBES, BENCHMARK ET INDICATEURS
 Responsables : Bacem (réglage, courbes) et Houdheifa (benchmark, indicateurs)
=======================================================================

Ce fichier utilise l'algorithme génétique de src/ga_debutant.py (fonction run)
et les outils du groupe 1 (lecture des instances, optimums).
Il se place dans le dossier src/ du dépôt du groupe 1.

UTILISATION (depuis la racine du dépôt) :
    python -m src.ga_experiences_debutant reglage      -> recherche des meilleurs paramètres
    python -m src.ga_experiences_debutant courbes      -> tracé des courbes de convergence
    python -m src.ga_experiences_debutant benchmark    -> 800 lancements, indicateurs et export CSV

Même code que src/ga_experiences.py, mais avec des boucles "for" simples.
"""

import csv                                    # pour écrire les fichiers CSV
import json                                   # pour écrire les paramètres dans le CSV
import sys                                    # pour lire ce qu'on tape dans la console
from pathlib import Path                      # pour créer le dossier "results"

from src.benchmark import charger_optimums, lister_instances   # outils du groupe 1
from src.ga_debutant import run                                 # notre algorithme génétique
from src.knapsack import gain, is_feasible, read_instance       # outils du groupe 1

VARIANTES = ["AG-1", "AG-2", "AG-3", "AG-4"]
DOSSIER_DATA = "data"                         # les 20 instances (fichiers .kp)
FICHIER_OPTIMUMS = "data/optimums.csv"        # les optimums exacts (groupe 1)

# Paramètres retenus après la recherche par grille (utilisés pour les résultats)
REGLAGES = {"pop_size": 50, "p_cross": 0.9, "p_mut": 1.0}


# =====================================================================
# 1. FONCTIONS UTILITAIRES
# =====================================================================

def charger_tout():
    """Lit les 20 instances et leurs optimums.
    Renvoie une liste de couples (instance, optimum)."""
    optimums = charger_optimums(FICHIER_OPTIMUMS)       # {nom d'instance : optimum}
    donnees = []
    for chemin in lister_instances(DOSSIER_DATA):
        inst = read_instance(chemin)                    # on lit le fichier
        donnees.append((inst, optimums[inst.name]))     # on ajoute (instance, optimum)
    return donnees


def ecart(optimum, valeur):
    """Écart à l'optimum en % : 0 % = on a trouvé l'optimum.
    Exemple : optimum 2 298, trouvé 2 296 -> 2 ÷ 2 298 × 100 = 0,087 %."""
    return 100 * (optimum - valeur) / optimum


def moyenne(liste):
    """Moyenne d'une liste de nombres."""
    total = 0
    for x in liste:
        total = total + x
    return total / len(liste)


def ecart_type(liste):
    """Écart-type : à quel point les nombres sont dispersés autour de la moyenne."""
    m = moyenne(liste)
    somme = 0
    for x in liste:
        somme = somme + (x - m) * (x - m)       # carré de la distance à la moyenne
    return (somme / len(liste)) ** 0.5          # racine carrée de la moyenne des carrés


# =====================================================================
# 2. RÉGLAGE DES PARAMÈTRES (RECHERCHE PAR GRILLE)
# Responsable : Bacem
# =====================================================================

def regler_parametres(donnees, graine=100):
    """Essaie 2 × 2 × 2 = 8 combinaisons de réglages :
         taille de population : 20 ou 50
         probabilité de croisement : 0,8 ou 0,9
         probabilité de mutation : 0,5 ou 1
    Chaque combinaison est lancée 1 fois sur les 20 instances et les 4 variantes.
    On garde celle qui a le plus petit écart moyen à l'optimum."""
    meilleur_ecart = None
    meilleurs_reglages = None

    for pop_size in [20, 50]:
        for p_cross in [0.8, 0.9]:
            for p_mut in [0.5, 1.0]:

                # on teste cette combinaison sur toutes les instances et toutes les variantes
                ecarts = []
                for inst, optimum in donnees:
                    for variante in VARIANTES:
                        r = run(inst, None, graine, 100 * inst.n, variant=variante,
                                pop_size=pop_size, p_cross=p_cross, p_mut=p_mut)
                        ecarts.append(ecart(optimum, r["best_gain"]))
                ecart_moyen = moyenne(ecarts)
                print("  population", pop_size, ", croisement", p_cross,
                      ", mutation", p_mut, " -> écart moyen", round(ecart_moyen, 4), "%")

                # est-ce la meilleure combinaison jusqu'ici ?
                if meilleur_ecart is None or ecart_moyen < meilleur_ecart:
                    meilleur_ecart = ecart_moyen
                    meilleurs_reglages = {"pop_size": pop_size, "p_cross": p_cross,
                                          "p_mut": p_mut}

    return meilleurs_reglages, meilleur_ecart


# =====================================================================
# 3. COURBES DE CONVERGENCE
# Responsable : Bacem
# =====================================================================

def tracer_courbes(inst, optimum, reglages, fichier="courbes.png"):
    """Dessine, pour chaque variante, le meilleur gain trouvé en fonction du
    nombre d'évaluations (grâce à 'history' renvoyé par run)."""
    import matplotlib                          # importé ici : utile seulement pour dessiner
    matplotlib.use("Agg")                      # pas besoin d'écran : on enregistre une image
    import matplotlib.pyplot as plt

    budget = 100 * inst.n
    plt.figure(figsize=(9, 6))

    for variante in VARIANTES:
        r = run(inst, None, 0, budget, variant=variante, **reglages)

        # history = [(nombre d'évaluations, meilleur gain), ...]
        # on sépare les deux colonnes : abscisses (x) et ordonnées (y)
        x = []
        y = []
        for evaluations, meilleur_gain in r["history"]:
            x.append(evaluations)
            y.append(meilleur_gain)
        # on prolonge la courbe jusqu'à la fin du budget
        x.append(budget)
        y.append(y[-1])

        plt.step(x, y, where="post", label=variante, linewidth=2)

    plt.axhline(optimum, color="black", linestyle=":", label="optimum")
    plt.xlabel("Évaluations")
    plt.ylabel("Meilleur gain")
    plt.title("Courbes de convergence – " + inst.name)
    plt.ylim(optimum * 0.98, optimum * 1.002)  # zoom sur le haut de la courbe
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(fichier)
    plt.close()


# =====================================================================
# 4. BENCHMARK ET INDICATEURS DE PERFORMANCE
# Responsable : Houdheifa
# =====================================================================

def lancer_benchmark(donnees, reglages, nb_runs=10):
    """Lance chaque variante nb_runs fois (graines 0 à 9) sur chaque instance :
    20 instances × 4 variantes × 10 lancements = 800 lancements.
    On ne fait pas confiance au résultat annoncé par run : on recalcule la
    valeur et on vérifie que la solution est admissible."""
    lignes = []
    for inst, optimum in donnees:
        budget = 100 * inst.n                       # budget = 100 × n évaluations
        for variante in VARIANTES:
            for run_id in range(nb_runs):
                r = run(inst, None, run_id, budget, variant=variante, **reglages)
                x = r["best_x"]
                valeur = int(gain(inst, x))         # valeur recalculée
                lignes.append({
                    "team": 3,
                    "algorithm": "ga",
                    "variant": variante,
                    "instance": inst.name,
                    "n": inst.n,
                    "run_id": run_id,
                    "seed": run_id,                 # règle du projet : seed = run_id
                    "params": json.dumps({"variant": variante, **reglages}),
                    "best_gain": valeur,
                    "optimum": optimum,
                    "gap_pct": round(ecart(optimum, valeur), 6),
                    "is_optimal": int(valeur == optimum),
                    "feasible": int(is_feasible(inst, x)),
                    "time_to_best_s": round(r["time_to_best_s"], 6),
                    "time_total_s": round(r["time_total_s"], 6),
                    "evaluations": r["evaluations"],
                    "max_evals": budget,
                })
        print("  " + inst.name + " : fait")
    return lignes


def calculer_indicateurs(lignes):
    """Pour chaque variante : écart moyen, écart-type, meilleur et pire écart,
    nombre d'optimums trouvés, solutions non admissibles, dépassements de
    budget, temps moyen jusqu'à la meilleure solution et temps total moyen."""
    resume = []
    for variante in VARIANTES:

        # 1) on garde seulement les lignes de cette variante
        lignes_v = []
        for ligne in lignes:
            if ligne["variant"] == variante:
                lignes_v.append(ligne)

        # 2) on fait les listes des nombres à étudier, et les compteurs
        ecarts = []
        temps_meilleur = []
        temps_total = []
        optimums_trouves = 0
        non_admissibles = 0
        hors_budget = 0
        for ligne in lignes_v:
            ecarts.append(ligne["gap_pct"])
            temps_meilleur.append(ligne["time_to_best_s"])
            temps_total.append(ligne["time_total_s"])
            if ligne["is_optimal"] == 1:
                optimums_trouves = optimums_trouves + 1
            if ligne["feasible"] != 1:
                non_admissibles = non_admissibles + 1
            if ligne["evaluations"] > ligne["max_evals"]:
                hors_budget = hors_budget + 1

        # 3) on range tout dans une ligne de résumé
        resume.append({
            "variante": variante,
            "lancements": len(lignes_v),
            "ecart_moyen_%": round(moyenne(ecarts), 4),
            "ecart_type_%": round(ecart_type(ecarts), 4),
            "meilleur_ecart_%": round(min(ecarts), 4),
            "ecart_max_%": round(max(ecarts), 4),
            "optimums_trouves": optimums_trouves,
            "non_admissibles": non_admissibles,
            "hors_budget": hors_budget,
            "temps_meilleur_moyen_s": round(moyenne(temps_meilleur), 3),
            "temps_total_moyen_s": round(moyenne(temps_total), 3),
        })
    return resume


def exporter_csv(lignes, fichier):
    """Écrit une liste de dictionnaires dans un fichier CSV (s'ouvre dans Excel)."""
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        # les noms de colonnes sont les clés du premier dictionnaire
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
        ecrivain.writeheader()                  # 1re ligne : les noms de colonnes
        ecrivain.writerows(lignes)              # puis toutes les lignes


# =====================================================================
# 5. POINT D'ENTRÉE DU PROGRAMME
# =====================================================================

if __name__ == "__main__":
    # l'action vient de la console ; par défaut on lance le benchmark
    action = "benchmark"
    if len(sys.argv) > 1:
        action = sys.argv[1]

    donnees = charger_tout()
    Path("results").mkdir(exist_ok=True)        # le dossier où on range les fichiers

    if action == "reglage":
        print("Réglage des paramètres (8 combinaisons) :")
        meilleurs, e = regler_parametres(donnees)
        print("\nMeilleurs paramètres :", meilleurs, "(écart moyen", round(e, 4), "%)")

    elif action == "courbes":
        # on prend une instance de 500 objets
        for inst, optimum in donnees:
            if inst.name == "StronglyCorrelated_n00500_R01000_s000":
                tracer_courbes(inst, optimum, REGLAGES, "results/courbes_equipe3.png")
        print("Courbes enregistrées dans results/courbes_equipe3.png")

    elif action == "benchmark":
        print("Benchmark – 800 lancements :")
        lignes = lancer_benchmark(donnees, REGLAGES, nb_runs=10)
        exporter_csv(lignes, "results/ga_equipe3_tous.csv")
        resume = calculer_indicateurs(lignes)
        exporter_csv(resume, "results/ga_equipe3_indicateurs.csv")
        print()
        for ligne in resume:
            print(ligne)
        print("\nFichiers : results/ga_equipe3_tous.csv et results/ga_equipe3_indicateurs.csv")

    else:
        print("Action inconnue. Actions disponibles : reglage, courbes, benchmark")
