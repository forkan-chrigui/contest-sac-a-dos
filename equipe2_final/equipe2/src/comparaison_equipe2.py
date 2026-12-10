"""Comparaison finale des algorithmes de l'equipe 2, depuis les MEMES points de depart.

Protocole (consigne : "comparer a partir des memes points de depart") :
    - 20 instances ; 5 departs communs (starting_solutions(inst, 5, 0)) ;
    - 10 executions par depart pour les algorithmes stochastiques (seed = numero de l'execution) ;
    - budget 100 x n evaluations par execution ;
    - parametres figes : tabou L = 0.9 n ; recuit taux=0.1, Tf=1, geometrique, remplissage ;
      recherche probabiliste prob = 0.02.

Algorithmes : glouton (meilleur des 3, 1 exec), recherche locale flip, recherche locale
flip+echange, tabou, recuit simule, recherche locale probabiliste.

Usage :  python -m src.comparaison_equipe2            (~6 min, 2 coeurs)
         -> results/equipe2_comparaison.xlsx et results/equipe2_comparaison.csv
"""
import argparse
import csv
import statistics
import time
from multiprocessing import Pool
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from src.export_excel import BORDURE, COLONNES_CSV, ENTETE, FONT, GRIS, charger_optimums, entete
from src.export_tabou import VERT, cellule, ecart, valeur_L
from src.greedy import meilleur_glouton
from src.knapsack import is_feasible, read_instance, starting_solutions
from src.recherche_locale import recherche_locale
from src.recherche_probabiliste import recherche_probabiliste
from src.recherche_tabou import recherche_tabou
from src.recuit_simule import recuit_simule

NB_DEPARTS, NB_EXEC = 5, 10
FRACTION_L, PROB = 0.9, 0.02
ALGOS = [("glouton", "Meilleur glouton"), ("rl_flip", "Recherche locale (flip)"),
         ("rl_echange", "Recherche locale (flip + échange)"), ("tabou", "Recherche tabou"),
         ("recuit", "Recuit simulé"), ("probabiliste", "Recherche locale probabiliste")]
COURT = {"glouton": "Glouton", "rl_flip": "RL flip", "rl_echange": "RL flip+échange",
         "tabou": "Tabou", "recuit": "Recuit", "probabiliste": "RL probabiliste"}


def une_instance(args):
    chemin, optimum = args
    inst = read_instance(chemin)
    budget = 100 * inst.n
    L = valeur_L(inst.n, FRACTION_L)
    lignes = []

    def ajouter(algo, start_id, run, r):
        assert is_feasible(inst, r["best_x"])
        lignes.append({"instance": inst.name, "n": inst.n, "famille": inst.name.split("_")[0],
                       "algo": algo, "start_id": start_id, "run": run, "gain": r["best_gain"],
                       "optimum": optimum, "evaluations": r["evaluations"], "budget": budget,
                       "t_best": r["time_to_best_s"], "t_total": r["time_total_s"]})

    t0 = time.perf_counter()
    g = meilleur_glouton(inst)
    ajouter("glouton", "", 0, {"best_x": g["x"], "best_gain": g["gain"], "evaluations": 1,
                               "time_to_best_s": g["temps_ms"] / 1000, "time_total_s": g["temps_total_ms"] / 1000})
    for s, x0 in enumerate(starting_solutions(inst, NB_DEPARTS, 0)):
        ajouter("rl_flip", s, 0, recherche_locale(inst, x0, 0, budget, echange=False))
        ajouter("rl_echange", s, 0, recherche_locale(inst, x0, 0, budget, echange=True))
        for k in range(NB_EXEC):
            ajouter("tabou", s, k, recherche_tabou(inst, x0, k, budget, L=L))
            ajouter("recuit", s, k, recuit_simule(inst, x0, k, budget, taux=0.1, Tf=1,
                                                   schema="geometrique", voisinage="remplissage"))
            ajouter("probabiliste", s, k, recherche_probabiliste(inst, x0, k, budget, prob=PROB))
    print(f"  {inst.name} : {time.perf_counter() - t0:.0f} s", flush=True)
    return lignes


def moyenne_ecart(lignes, algo, **filtre):
    v = [ecart(l["optimum"], l["gain"]) for l in lignes if l["algo"] == algo
         and all(l[k] == x for k, x in filtre.items())]
    return statistics.mean(v)


def ecrire_excel(lignes, chemin):
    wb = Workbook()
    noms = sorted({l["instance"] for l in lignes})
    opt = {l["instance"]: l["optimum"] for l in lignes}
    fam = lambda nom: nom.split("_")[0]
    taille = {l["instance"]: l["n"] for l in lignes}
    glou = {l["instance"]: l["gain"] for l in lignes if l["algo"] == "glouton"}
    algos = [a for a, _ in ALGOS]

    # ---- Vue d'ensemble
    vo = wb.active
    vo.title = "Vue d'ensemble"
    vo["A1"] = "Équipe 2 – Écart moyen à l'optimum (%) : plus c'est petit, mieux c'est (0 = optimum)"
    vo["A1"].font = Font(name=FONT, size=13, bold=True)
    vo["A2"] = ("Mêmes 5 départs, 10 exécutions par départ, budget 100 × n évaluations. "
                "Vert = meilleur de la ligne.")
    vo["A2"].font = Font(name=FONT, size=10, italic=True)

    def tete(ligne, titres):
        for j, tt in enumerate(titres, 1):
            c = vo.cell(row=ligne, column=j, value=tt)
            c.font = Font(name=FONT, bold=True, color="FFFFFF")
            c.fill = ENTETE
            c.border = BORDURE
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        vo.row_dimensions[ligne].height = 36

    def valeurs(ligne, vals, gris=False):
        mini = min(vals)
        for k, v in enumerate(vals):
            c = cellule(vo, ligne, 5 + k, v, "000000", "0.000")
            c.alignment = Alignment(horizontal="center")
            if abs(v - mini) < 1e-12:
                c.fill, c.font = VERT, Font(name=FONT, size=10, bold=True)
            elif gris:
                c.fill = GRIS

    tete(4, ["Instance", "Famille", "n", "Optimum"] + [COURT[a] for a in algos])
    for i, nom in enumerate(noms, 5):
        for j, v in enumerate([nom, fam(nom), taille[nom], opt[nom]], 1):
            cellule(vo, i, j, v, "000000", "#,##0" if j == 4 else None)
        valeurs(i, [moyenne_ecart(lignes, a, instance=nom) for a in algos])
    fin = 4 + len(noms)

    groupes = [("StronglyCorrelated", 100), ("StronglyCorrelated", 500), ("SubsetSum", 100),
               ("SubsetSum", 500), ("Toutes les instances", None)]
    sel = lambda a, f, n: [l for l in lignes if l["algo"] == a and (f.startswith("Toutes") or
                                                                    (l["famille"] == f and l["n"] == n))]
    b = fin + 3
    vo.cell(row=b - 1, column=1, value="Par famille et taille").font = Font(name=FONT, size=12, bold=True)
    tete(b, ["Groupe", "", "n", ""] + [COURT[a] for a in algos])
    for r_, (f, n) in enumerate(groupes, b + 1):
        cellule(vo, r_, 1, f, "000000", None, f.startswith("Toutes"))
        cellule(vo, r_, 2, ""); cellule(vo, r_, 3, n or ""); cellule(vo, r_, 4, "")
        valeurs(r_, [statistics.mean(ecart(l["optimum"], l["gain"]) for l in sel(a, f, n)) for a in algos],
                f.startswith("Toutes"))
    b2 = b + len(groupes) + 3
    vo.cell(row=b2 - 1, column=1, value="Optimums trouvés (sur le nombre d'exécutions)").font = Font(name=FONT, size=12, bold=True)
    tete(b2, ["Groupe", "", "n", ""] + [COURT[a] for a in algos])
    for r_, (f, n) in enumerate(groupes, b2 + 1):
        cellule(vo, r_, 1, f, "000000", None, f.startswith("Toutes"))
        cellule(vo, r_, 2, ""); cellule(vo, r_, 3, n or ""); cellule(vo, r_, 4, "")
        for k, a in enumerate(algos):
            s_ = sel(a, f, n)
            c = cellule(vo, r_, 5 + k, f'{sum(1 for l in s_ if l["gain"] == l["optimum"])} / {len(s_)}')
            c.alignment = Alignment(horizontal="center")
    b3 = b2 + len(groupes) + 3
    vo.cell(row=b3 - 1, column=1, value="Temps moyen par exécution (ms) – dépend de la machine").font = Font(name=FONT, size=12, bold=True)
    tete(b3, ["Groupe", "", "n", ""] + [COURT[a] for a in algos])
    for r_, (f, n) in enumerate(groupes, b3 + 1):
        cellule(vo, r_, 1, f, "000000", None, f.startswith("Toutes"))
        cellule(vo, r_, 2, ""); cellule(vo, r_, 3, n or ""); cellule(vo, r_, 4, "")
        for k, a in enumerate(algos):
            c = cellule(vo, r_, 5 + k, statistics.mean(l["t_total"] for l in sel(a, f, n)) * 1000, "000000", "0.00")
            c.alignment = Alignment(horizontal="center")
    for j, w_ in enumerate([40, 20, 6, 11] + [16] * 6, 1):
        vo.column_dimensions[chr(64 + j)].width = w_
    vo.freeze_panes = "B5"

    # ---- Détail : une ligne par (instance, algo)
    dt = wb.create_sheet("Détail par instance")
    tt = ["Instance", "Algorithme", "Exécutions", "Écart moyen (%)", "Meilleur écart (%)", "Pire écart (%)",
          "Écart-type (%)", "Optimums trouvés", "Temps moyen (ms)", "Temps moyen jusqu'au meilleur (ms)"]
    entete(dt, 1, tt, {1: 40, 2: 32, 3: 11, 4: 14, 5: 14, 6: 14, 7: 14, 8: 12, 9: 14, 10: 18})
    dt.row_dimensions[1].height = 46
    i = 2
    for nom in noms:
        for a, lib in ALGOS:
            s_ = [l for l in lignes if l["instance"] == nom and l["algo"] == a]
            e = [ecart(l["optimum"], l["gain"]) for l in s_]
            vals = [nom, lib, len(s_), statistics.mean(e), min(e), max(e),
                    statistics.stdev(e) if len(e) > 1 else 0.0, sum(1 for l in s_ if l["gain"] == l["optimum"]),
                    statistics.mean(l["t_total"] for l in s_) * 1000,
                    statistics.mean(l["t_best"] for l in s_) * 1000]
            for j, (v, ft) in enumerate(zip(vals, [None, None, None, "0.0000", "0.0000", "0.0000", "0.0000",
                                                   None, "0.000", "0.000"]), 1):
                cellule(dt, i, j, v, "0000FF" if j >= 4 else "000000", ft)
            i += 1
    dt.auto_filter.ref = f"A1:J{i - 1}"
    dt.freeze_panes = "C2"

    # ---- Exécutions brutes
    ex = wb.create_sheet("Exécutions")
    entete(ex, 1, ["Instance", "Algorithme", "Départ n°", "Exécution", "Gain", "Optimum", "Écart (%)",
                   "Optimum atteint", "Évaluations", "Budget", "Temps jusqu'au meilleur (ms)", "Temps total (ms)"],
           {1: 40, 2: 32, 3: 10, 4: 10, 5: 12, 6: 12, 7: 12, 8: 10, 9: 12, 10: 12, 11: 16, 12: 14})
    ex.row_dimensions[1].height = 40
    for i, l in enumerate(lignes, 2):
        vals = [l["instance"], dict(ALGOS)[l["algo"]], l["start_id"], l["run"], l["gain"], l["optimum"],
                f"=100*(F{i}-E{i})/F{i}", f"=IF(E{i}=F{i},1,0)", l["evaluations"], l["budget"],
                l["t_best"] * 1000, l["t_total"] * 1000]
        for j, (v, ft) in enumerate(zip(vals, [None] * 4 + ["#,##0", "#,##0", "0.0000", "0", "#,##0", "#,##0",
                                                            "0.000", "0.000"]), 1):
            cellule(ex, i, j, v, "0000FF" if j in (5, 6, 9, 10, 11, 12) else "000000", ft)
    ex.auto_filter.ref = f"A1:L{len(lignes) + 1}"

    # ---- Lisez-moi
    lm = wb.create_sheet("Lisez-moi", 0)
    lm.column_dimensions["A"].width = 130
    texte = [("Équipe 2 – Comparaison de tous les algorithmes depuis les mêmes départs", True), ("", False),
             ("20 instances (StronglyCorrelated et SubsetSum, n = 100 et 500). Optimums : data/optimums.csv.", False),
             ("5 départs communs (starting_solutions(inst, 5, 0)) × 10 exécutions (graine = numéro d'exécution) pour les "
              "algorithmes stochastiques. Glouton et recherche locale sont déterministes : 1 exécution (par départ pour RL).", False),
             ("Budget : 100 × n évaluations par exécution.", False),
             (f"Paramètres figés : tabou L = {int(FRACTION_L * 100)} % de n ; recuit taux = 0,1, Tf = 1, refroidissement "
              f"géométrique, voisinage « remplissage » ; recherche probabiliste prob = {PROB}.", False),
             ("Le glouton ne dépend pas du départ : c'est une ligne de référence (1 exécution).", False),
             ("Écart (%) = 100 × (optimum − gain) / optimum. Bleu = mesuré, noir = texte/formule.", False),
             ("Les temps dépendent de la machine ; les gains sont reproductibles.", False)]
    for i, (t_, gras) in enumerate(texte, 1):
        c = lm.cell(row=i, column=1, value=t_)
        c.font = Font(name=FONT, size=12 if gras else 10, bold=gras)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(chemin)


def ecrire_csv(lignes, chemin):
    nom = {"glouton": "greedy_best", "rl_flip": "local_search", "rl_echange": "local_search",
           "tabou": "tabu_search", "recuit": "annealing", "probabiliste": "prob_local_search"}
    var = {"rl_flip": "flip", "rl_echange": "flip_echange"}
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES_CSV)
        w.writeheader()
        for l in lignes:
            w.writerow({"team": 2, "algorithm": nom[l["algo"]], "variant": var.get(l["algo"], ""),
                        "family": l["famille"], "instance": l["instance"], "n": l["n"], "run_id": l["run"],
                        "seed": l["run"], "start_id": l["start_id"], "params": "{}", "best_gain": l["gain"],
                        "optimum": l["optimum"], "gap_pct": round(ecart(l["optimum"], l["gain"]), 6),
                        "is_optimal": int(l["gain"] == l["optimum"]), "feasible": 1,
                        "time_to_best_s": round(l["t_best"], 6), "time_total_s": round(l["t_total"], 6),
                        "evaluations": l["evaluations"], "max_evals": l["budget"]})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    p.add_argument("--optimums", default="data/optimums.csv")
    p.add_argument("--out", default="results/equipe2_comparaison.xlsx")
    p.add_argument("--csv", default="results/equipe2_comparaison.csv")
    p.add_argument("--procs", type=int, default=2)
    a = p.parse_args()
    opt = charger_optimums(a.optimums)
    taches = []
    for chemin in sorted(Path(a.data).rglob("*.kp")):
        taches.append((chemin, opt[read_instance(chemin).name]))
    taches.sort(key=lambda t: -read_instance(t[0]).n)             # les grosses d'abord
    with Pool(a.procs) as pool:
        resultats = pool.map(une_instance, taches, chunksize=1)
    lignes = sorted((l for r in resultats for l in r), key=lambda l: (l["instance"], l["algo"], l["start_id"] if l["start_id"] != "" else -1, l["run"]))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    ecrire_excel(lignes, a.out)
    ecrire_csv(lignes, a.csv)
    print(f"Excel : {a.out}\nCSV   : {a.csv}")


if __name__ == "__main__":
    main()
