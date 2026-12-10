"""Experiences et export Excel de la recherche tabou (equipe 2).

Ce script fait TOUT, dans l'ordre du protocole (PROTOCOLE.md, section 5) :

  1. ETUDE DE PARAMETRES sur les instances de reglage (s000 et s001 de chaque famille/taille,
     soit 8 instances) : taille de la liste tabou L = fraction de n, budget 100 n et 1000 n.
  2. On FIGE la meilleure valeur de L (budget 100 n, celui du protocole).
  3. CAMPAGNE FINALE sur les 20 instances, avec la valeur figee de L :
        - tabou depuis 10 departs aleatoires (les 5 premiers = departs communs du protocole) ;
        - tabou depuis le meilleur glouton, 10 graines ;
        - pour comparer avec la recherche locale : MEMES departs, MEME budget (100 n) :
          recherche locale (flip), recherche locale (flip puis echange), depuis les 10 departs
          aleatoires et depuis le meilleur glouton.
  4. Export : un classeur Excel + un CSV au format commun (INTERFACE.md, section 7).

Usage (depuis la racine du depot) :
    python -m src.export_tabou
    python -m src.export_tabou --out results/equipe2_tabou.xlsx --csv results/equipe2_tabou.csv
"""
import argparse
import csv
import json
import statistics
import time
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.export_excel import BORDURE, COLONNES_CSV, ENTETE, FONT, GRIS, charger_optimums, entete
from src.greedy import meilleur_glouton
from src.knapsack import is_feasible, read_instance, starting_solutions
from src.recherche_locale import recherche_locale
from src.recherche_tabou import recherche_tabou

NB_DEPARTS = 10                 # departs aleatoires (starting_solutions(inst, 10, 0))
FRACTIONS_L = [0.02, 0.05, 0.1, 0.2, 0.5, 0.9]      # L = fraction de n
BUDGETS = [100, 1000]           # multiples de n ; 100 n = budget du protocole
BUDGET_PROTOCOLE = 100
INSTANCES_REGLAGE = ("s000", "s001")
ALGOS = [("recherche_locale_flip", "Recherche locale (flip)"),
         ("recherche_locale_flip_echange", "Recherche locale (flip + échange)"),
         ("tabou", "Recherche tabou")]
DEPARTS = [("aleatoire", "départ aléatoire"), ("glouton", "départ glouton")]
VERT = PatternFill("solid", start_color="E2EFDA")


def valeur_L(n, fraction):
    return max(2, int(round(fraction * n)))


def ecart(optimum, g):
    return 100 * (optimum - g) / optimum


# ------------------------------------------------------------------ calculs
def lister_instances(data):
    res = []
    for chemin in sorted(Path(data).rglob("*.kp")):
        res.append((chemin, read_instance(chemin)))
    return res


def une_execution(algo, inst, x0, seed, budget, L=None):
    """Lance un algorithme et retourne son dictionnaire resultat (verifie l'admissibilite)."""
    if algo == "tabou":
        r = recherche_tabou(inst, x0, seed, budget, L=L)
    else:
        r = recherche_locale(inst, x0, seed, budget, echange=(algo == "recherche_locale_flip_echange"))
    assert is_feasible(inst, r["best_x"]), "solution inadmissible !"
    return r


def etude_parametres(instances, optimums):
    """Grille (budget, fraction de L) sur les instances de reglage.

    Retourne une liste de lignes : une par (instance, budget, fraction, depart, run).
    """
    lignes = []
    reglage = [(c, i) for c, i in instances if c.stem in INSTANCES_REGLAGE]
    for k, (chemin, inst) in enumerate(reglage, 1):
        o = optimums[inst.name]
        aleatoires = starting_solutions(inst, 5, 0)          # les 5 departs communs
        glouton = meilleur_glouton(inst)["x"]
        for mult in BUDGETS:
            for f in FRACTIONS_L:
                L = valeur_L(inst.n, f)
                for dep, x0s in (("aleatoire", aleatoires), ("glouton", [glouton] * 5)):
                    for run, x0 in enumerate(x0s):
                        r = recherche_tabou(inst, x0, run, mult * inst.n, L=L)
                        lignes.append({"instance": inst.name, "famille": inst.name.split("_")[0],
                                       "n": inst.n, "budget": mult, "fraction": f, "L": L,
                                       "depart": dep, "run": run, "gain": r["best_gain"],
                                       "ecart": ecart(o, r["best_gain"]),
                                       "temps_ms": r["time_total_s"] * 1000})
        print(f"  reglage [{k}/{len(reglage)}] {inst.name}")
    return lignes


def choisir_L(lignes):
    """Fraction de L retenue : plus petit ecart moyen (departs aleatoires + glouton), budget 100 n."""
    moyennes = {}
    for f in FRACTIONS_L:
        e = [l["ecart"] for l in lignes if l["budget"] == BUDGET_PROTOCOLE and l["fraction"] == f]
        moyennes[f] = statistics.mean(e)
    return min(FRACTIONS_L, key=lambda f: (round(moyennes[f], 9), f)), moyennes


def campagne(instances, optimums, fraction):
    """Campagne finale : toutes les instances, tous les algorithmes, memes departs, meme budget."""
    execs = []
    for k, (chemin, inst) in enumerate(instances, 1):
        o = optimums[inst.name]
        budget = BUDGET_PROTOCOLE * inst.n
        L = valeur_L(inst.n, fraction)
        g = meilleur_glouton(inst)
        departs = {"aleatoire": starting_solutions(inst, NB_DEPARTS, 0),
                   "glouton": [g["x"]] * NB_DEPARTS}
        for algo, _ in ALGOS:
            for dep, x0s in departs.items():
                # la recherche locale est deterministe : une seule execution par depart distinct
                for run, x0 in enumerate(x0s):
                    if algo != "tabou" and dep == "glouton" and run > 0:
                        continue
                    r = une_execution(algo, inst, x0, run, budget, L)
                    execs.append({"inst": inst, "algo": algo, "depart": dep, "run": run,
                                  "start_id": run if dep == "aleatoire" else "",
                                  "L": L if algo == "tabou" else "", "budget": budget,
                                  "gain": r["best_gain"], "optimum": o,
                                  "evaluations": r["evaluations"],
                                  "t_best": r["time_to_best_s"], "t_total": r["time_total_s"],
                                  "history": r["history"],
                                  "role": "réglage" if chemin.stem in INSTANCES_REGLAGE else "test"})
        print(f"  campagne [{k}/{len(instances)}] {inst.name} (L={L})")
    return execs


def courbe(history, budget, points):
    """Meilleur gain connu a chaque point de la grille d'evaluations (fonction en escalier)."""
    sortie, j, courant = [], 0, history[0][1]
    for e in points:
        while j < len(history) and history[j][0] <= e:
            courant = history[j][1]
            j += 1
        sortie.append(courant)
    return sortie


# ------------------------------------------------------------------ agregats
def stats(valeurs):
    return (statistics.mean(valeurs), min(valeurs),
            statistics.stdev(valeurs) if len(valeurs) > 1 else 0.0)


def agregat_instance(execs, nom, algo, dep):
    sel = [e for e in execs if e["inst"].name == nom and e["algo"] == algo and e["depart"] == dep]
    gaps = [ecart(e["optimum"], e["gain"]) for e in sel]
    m, mn, sd = stats(gaps)
    return {"nb": len(sel), "moy": m, "min": mn, "std": sd,
            "opt": sum(1 for e in sel if e["gain"] == e["optimum"]),
            "t_ms": statistics.mean(e["t_total"] for e in sel) * 1000,
            "tb_ms": statistics.mean(e["t_best"] for e in sel) * 1000}


# ------------------------------------------------------------------ Excel
def cellule(ws, i, j, v, couleur="000000", fmt=None, gras=False):
    c = ws.cell(row=i, column=j, value=v)
    c.font = Font(name=FONT, size=10, color=couleur, bold=gras)
    c.border = BORDURE
    if fmt:
        c.number_format = fmt
    return c


def ecrire_classeur(instances, optimums, etude, fraction, moyennes, execs, courbes, chemin):
    wb = Workbook()
    noms = [i.name for _, i in instances]
    famille = lambda nom: nom.split("_")[0]
    taille = {i.name: i.n for _, i in instances}
    role = {e["inst"].name: e["role"] for e in execs}

    # ============ Résumé : une ligne par instance, une colonne par couple (algo, départ)
    ws = wb.active
    ws.title = "Résumé"
    combos = [(a, d) for a, _ in ALGOS for d, _ in DEPARTS]
    etiq = dict(ALGOS)
    etiqd = dict(DEPARTS)
    entetes = ["Instance", "Famille", "n", "Rôle", "Optimum"]
    for a, d in combos:
        entetes += [f"{etiq[a]} – {etiqd[d]}\nécart moyen (%)",
                    f"{etiq[a]} – {etiqd[d]}\nmeilleur écart (%)",
                    f"{etiq[a]} – {etiqd[d]}\nécart-type (%)",
                    f"{etiq[a]} – {etiqd[d]}\noptimums trouvés / exécutions",
                    f"{etiq[a]} – {etiqd[d]}\ntemps moyen (ms)"]
    entete(ws, 1, entetes, {1: 40, 2: 20, 3: 6, 4: 9, 5: 11})
    ws.row_dimensions[1].height = 62
    for j in range(6, len(entetes) + 1):
        ws.column_dimensions[get_column_letter(j)].width = 17
    for i, nom in enumerate(noms, 2):
        cellule(ws, i, 1, nom)
        cellule(ws, i, 2, famille(nom))
        cellule(ws, i, 3, taille[nom], "0000FF")
        cellule(ws, i, 4, role[nom])
        cellule(ws, i, 5, optimums[nom], "0000FF", "#,##0")
        col = 6
        for a, d in combos:
            g = agregat_instance(execs, nom, a, d)
            cellule(ws, i, col, g["moy"], "0000FF", "0.0000")
            cellule(ws, i, col + 1, g["min"], "0000FF", "0.0000")
            cellule(ws, i, col + 2, g["std"], "0000FF", "0.0000")
            cellule(ws, i, col + 3, f'{g["opt"]} / {g["nb"]}', "0000FF")
            cellule(ws, i, col + 4, g["t_ms"], "0000FF", "0.000")
            col += 5
    ws.auto_filter.ref = f"A1:{get_column_letter(len(entetes))}{len(noms) + 1}"


    # ============ Vue d'ensemble : la feuille à regarder en premier (compacte et lisible)
    vo = wb.create_sheet("Vue d'ensemble", 1)
    court = {"recherche_locale_flip": "RL flip", "recherche_locale_flip_echange": "RL flip + échange",
             "tabou": "Tabou"}
    vo["A1"] = "Écart moyen à l'optimum (%) – plus c'est petit, mieux c'est (0 = optimum trouvé)"
    vo["A1"].font = Font(name=FONT, size=13, bold=True)
    vo["A2"] = "RL = recherche locale. Mêmes départs et même budget (100 × n) pour tous les algorithmes. Vert = meilleur de la ligne."
    vo["A2"].font = Font(name=FONT, size=10, italic=True)

    def tete(ligne, titres):
        for j, tt in enumerate(titres, 1):
            c = vo.cell(row=ligne, column=j, value=tt)
            c.font = Font(name=FONT, bold=True, color="FFFFFF")
            c.fill = ENTETE
            c.border = BORDURE
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        vo.row_dimensions[ligne].height = 48

    cols = [("aleatoire", a) for a, _ in ALGOS] + [("glouton", a) for a, _ in ALGOS]
    titres_cols = [f"{court[a]}\n({'départ aléatoire' if d == 'aleatoire' else 'départ glouton'})" for d, a in cols]

    def ligne_valeurs(ligne, vals_ecarts, fond=None):
        mini = min(vals_ecarts)
        for k, v in enumerate(vals_ecarts):
            c = cellule(vo, ligne, 7 + k, v, "000000", "0.000")
            c.alignment = Alignment(horizontal="center")
            if abs(v - mini) < 1e-12:
                c.fill = VERT
                c.font = Font(name=FONT, size=10, bold=True)
            elif fond:
                c.fill = fond

    tete(4, ["Instance", "Famille", "n", "Rôle", "Optimum", "Gain du meilleur glouton"] + titres_cols)
    for i, nom in enumerate(noms, 5):
        sel = [e for e in execs if e["inst"].name == nom]
        glou = [e for e in sel if e["depart"] == "glouton"][0]["history"][0][1]
        cellule(vo, i, 1, nom)
        cellule(vo, i, 2, famille(nom))
        cellule(vo, i, 3, taille[nom])
        cellule(vo, i, 4, role[nom])
        cellule(vo, i, 5, optimums[nom], "000000", "#,##0")
        cellule(vo, i, 6, glou, "000000", "#,##0")
        ligne_valeurs(i, [agregat_instance(execs, nom, a, d)["moy"] for d, a in cols])
    fin = 4 + len(noms)

    bas2 = fin + 3
    vo.cell(row=bas2 - 1, column=1, value="Par famille et taille (moyenne des instances)").font = Font(name=FONT, size=12, bold=True)
    tete(bas2, ["Groupe", "", "n", "Instances", "", ""] + titres_cols)
    groupes2 = [("StronglyCorrelated", 100), ("StronglyCorrelated", 500), ("SubsetSum", 100),
                ("SubsetSum", 500), ("Toutes les instances", None)]
    for r_, (f, n) in enumerate(groupes2, bas2 + 1):
        vals = []
        for d, a in cols:
            g = [ecart(e["optimum"], e["gain"]) for e in execs if e["algo"] == a and e["depart"] == d
                 and (f == "Toutes les instances" or (famille(e["inst"].name) == f and e["inst"].n == n))]
            vals.append(statistics.mean(g))
        cellule(vo, r_, 1, f, "000000", None, f == "Toutes les instances")
        cellule(vo, r_, 2, "")
        cellule(vo, r_, 3, n if n else "")
        cellule(vo, r_, 4, 5 if n else 20)
        cellule(vo, r_, 5, "")
        cellule(vo, r_, 6, "")
        ligne_valeurs(r_, vals, GRIS if f == "Toutes les instances" else None)

    bas3 = bas2 + len(groupes2) + 3
    vo.cell(row=bas3 - 1, column=1, value="Nombre d'optimums trouvés (sur le nombre d'exécutions)").font = Font(name=FONT, size=12, bold=True)
    tete(bas3, ["Groupe", "", "n", "", "", ""] + titres_cols)
    for r_, (f, n) in enumerate(groupes2, bas3 + 1):
        cellule(vo, r_, 1, f, "000000", None, f == "Toutes les instances")
        for j in (2, 4, 5, 6):
            cellule(vo, r_, j, "")
        cellule(vo, r_, 3, n if n else "")
        for k, (d, a) in enumerate(cols):
            sel = [e for e in execs if e["algo"] == a and e["depart"] == d
                   and (f == "Toutes les instances" or (famille(e["inst"].name) == f and e["inst"].n == n))]
            c = cellule(vo, r_, 7 + k, f'{sum(1 for e in sel if e["gain"] == e["optimum"])} / {len(sel)}')
            c.alignment = Alignment(horizontal="center")
    for j, w_ in enumerate([40, 20, 6, 10, 11, 14] + [19] * 6, 1):
        vo.column_dimensions[get_column_letter(j)].width = w_
    vo.freeze_panes = "B5"

    # ============ Synthèse : par famille et taille, + total, + test seulement
    sy = wb.create_sheet("Synthèse")
    sy_t = ["Famille", "n", "Instances", "Algorithme", "Départ", "Écart moyen (%)",
            "Meilleur écart (%)", "Écart-type des exécutions (%)", "Optimums trouvés",
            "Exécutions", "Temps moyen (ms)", "Temps moyen jusqu'au meilleur (ms)"]
    entete(sy, 1, sy_t, {1: 22, 2: 8, 3: 10, 4: 30, 5: 18, 6: 16, 7: 16, 8: 18, 9: 14,
                         10: 12, 11: 14, 12: 18})
    sy.row_dimensions[1].height = 46
    groupes = [(f, n, None) for f in ("StronglyCorrelated", "SubsetSum") for n in (100, 500)]
    groupes += [("Toutes", None, None), ("Toutes (instances de test seulement)", None, "test")]
    i = 2
    for f, n, r_ in groupes:
        for a, d in combos:
            sel = [e for e in execs if e["algo"] == a and e["depart"] == d
                   and (not f.startswith("Toutes") and famille(e["inst"].name) == f
                        and e["inst"].n == n or f == "Toutes"
                        or (r_ == "test" and e["role"] == "test"))]
            gaps = [ecart(e["optimum"], e["gain"]) for e in sel]
            m, mn, sd = stats(gaps)
            nb_inst = len({e["inst"].name for e in sel})
            vals = [f, n if n else "", nb_inst, etiq[a], etiqd[d], m, mn, sd,
                    sum(1 for e in sel if e["gain"] == e["optimum"]), len(sel),
                    statistics.mean(e["t_total"] for e in sel) * 1000,
                    statistics.mean(e["t_best"] for e in sel) * 1000]
            fmts = [None, None, None, None, None, "0.0000", "0.0000", "0.0000", None, None,
                    "0.000", "0.000"]
            for j, (v, ft) in enumerate(zip(vals, fmts), 1):
                c = cellule(sy, i, j, v, "0000FF" if j >= 6 else "000000", ft)
                if f.startswith("Toutes"):
                    c.fill = GRIS
            i += 1
    sy.freeze_panes = "A2"
    sy.auto_filter.ref = f"A1:L{i - 1}"

    # ============ Étude de paramètres
    ep = wb.create_sheet("Étude paramètres")
    ep["A1"] = "Étude de la taille de la liste tabou L (instances de réglage : s000 et s001 de chaque famille et taille)"
    ep["A1"].font = Font(name=FONT, size=12, bold=True)
    ep["A2"] = ("Chaque ligne : moyenne sur les 8 instances de réglage, 5 exécutions par instance (5 départs aléatoires "
                "communs, puis 5 graines depuis le glouton). L = fraction × n (n = 100 ou 500), minimum 2.")
    ep["A2"].font = Font(name=FONT, size=10, italic=True)
    t = ["Budget (× n)", "L / n", "L si n = 100", "L si n = 500", "Écart moyen départs aléatoires (%)",
         "Écart moyen départ glouton (%)", "Écart moyen global (%)", "Optimums trouvés", "Exécutions",
         "Temps moyen (ms)", "Retenu"]
    for j, tt in enumerate(t, 1):
        c = ep.cell(row=4, column=j, value=tt)
        c.font = Font(name=FONT, bold=True, color="FFFFFF")
        c.fill = ENTETE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDURE
        ep.column_dimensions[get_column_letter(j)].width = 17
    ep.row_dimensions[4].height = 48
    i = 5
    premiere_100 = i
    for mult in BUDGETS:
        for f in FRACTIONS_L:
            sel = [l for l in etude if l["budget"] == mult and l["fraction"] == f]
            ea = statistics.mean(l["ecart"] for l in sel if l["depart"] == "aleatoire")
            eg = statistics.mean(l["ecart"] for l in sel if l["depart"] == "glouton")
            retenu = "✔ retenu" if (mult == BUDGET_PROTOCOLE and f == fraction) else ""
            vals = [mult, f, valeur_L(100, f), valeur_L(500, f), ea, eg,
                    statistics.mean(l["ecart"] for l in sel),
                    sum(1 for l in sel if l["ecart"] == 0), len(sel),
                    statistics.mean(l["temps_ms"] for l in sel), retenu]
            fm = [None, "0%", None, None, "0.0000", "0.0000", "0.0000", None, None, "0.000", None]
            for j, (v, ft) in enumerate(zip(vals, fm), 1):
                c = cellule(ep, i, j, v, "0000FF" if j in (5, 6, 7, 8, 9, 10) else "000000", ft)
                if retenu:
                    c.fill = VERT
            i += 1
        if mult == BUDGETS[0]:
            fin_100 = i - 1
    ep.cell(row=i + 1, column=1,
            value=("Le budget du protocole est 100 × n évaluations : c'est lui qui sert à choisir L. "
                   "Les lignes à 1000 × n montrent seulement ce que donnerait un budget 10 fois plus grand.")
            ).font = Font(name=FONT, size=10, italic=True)

    # détail par famille/taille (budget 100 n), départs aléatoires
    bas = i + 3
    ep.cell(row=bas - 1, column=1, value="Écart moyen (%) par famille et taille, départs aléatoires, budget 100 × n"
            ).font = Font(name=FONT, size=11, bold=True)
    gr = [(f, n) for f in ("StronglyCorrelated", "SubsetSum") for n in (100, 500)]
    for j, tt in enumerate(["L / n"] + [f"{f} n={n}" for f, n in gr], 1):
        c = ep.cell(row=bas, column=j, value=tt)
        c.font = Font(name=FONT, bold=True, color="FFFFFF")
        c.fill = ENTETE
        c.border = BORDURE
        c.alignment = Alignment(horizontal="center", wrap_text=True)
    for r_, f in enumerate(FRACTIONS_L, bas + 1):
        cellule(ep, r_, 1, f, "000000", "0%")
        for j, (fam, n) in enumerate(gr, 2):
            v = statistics.mean(l["ecart"] for l in etude if l["budget"] == BUDGET_PROTOCOLE
                                and l["fraction"] == f and l["famille"] == fam and l["n"] == n
                                and l["depart"] == "aleatoire")
            cellule(ep, r_, j, v, "0000FF", "0.0000")

    gr1 = BarChart()
    gr1.title = "Écart moyen à l'optimum selon L (budget 100 × n)"
    gr1.y_axis.title = "Écart (%)"
    gr1.x_axis.title = "L / n"
    gr1.add_data(Reference(ep, min_col=5, max_col=6, min_row=4, max_row=fin_100), titles_from_data=True)
    gr1.set_categories(Reference(ep, min_col=2, min_row=premiere_100, max_row=fin_100))
    gr1.height, gr1.width = 8, 16
    ep.add_chart(gr1, "M4")

    # ============ Convergence
    cv = wb.create_sheet("Convergence")
    cv["A1"] = ("Convergence : écart moyen à l'optimum (%) du meilleur gain connu, en fonction du nombre "
                "d'évaluations (moyenne sur les 10 départs aléatoires ; glouton : 1 départ)")
    cv["A1"].font = Font(name=FONT, size=11, bold=True)
    ligne = 3
    for nom_inst, (points, series) in courbes.items():
        cv.cell(row=ligne, column=1, value=nom_inst).font = Font(name=FONT, bold=True)
        tete = ["Évaluations"] + [s for s in series]
        for j, tt in enumerate(tete, 1):
            c = cv.cell(row=ligne + 1, column=j, value=tt)
            c.font = Font(name=FONT, bold=True, color="FFFFFF")
            c.fill = ENTETE
            c.border = BORDURE
            c.alignment = Alignment(horizontal="center", wrap_text=True)
            cv.column_dimensions[get_column_letter(j)].width = 26
        for r_, e in enumerate(points):
            cellule(cv, ligne + 2 + r_, 1, e, "000000", "#,##0")
            for j, s in enumerate(series, 2):
                cellule(cv, ligne + 2 + r_, j, series[s][r_], "0000FF", "0.0000")
        lc = LineChart()
        lc.title = f"Convergence – {nom_inst}"
        lc.y_axis.title = "Écart à l'optimum (%)"
        lc.x_axis.title = "Évaluations"
        lc.add_data(Reference(cv, min_col=2, max_col=1 + len(series), min_row=ligne + 1,
                              max_row=ligne + 1 + len(points)), titles_from_data=True)
        lc.set_categories(Reference(cv, min_col=1, min_row=ligne + 2, max_row=ligne + 1 + len(points)))
        lc.height, lc.width = 8.5, 17
        cv.add_chart(lc, f"H{ligne}")
        ligne += len(points) + 8

    # ============ Exécutions (données brutes, écart en formule)
    ex = wb.create_sheet("Exécutions")
    th = ["Instance", "Rôle", "Algorithme", "Départ", "Exécution", "Graine", "Départ n°", "L",
          "Budget (évaluations)", "Évaluations utilisées", "Gain obtenu", "Optimum",
          "Écart à l'optimum (%)", "Optimum atteint", "Temps jusqu'au meilleur (ms)",
          "Temps total (ms)"]
    entete(ex, 1, th, {1: 40, 2: 9, 3: 32, 4: 17, 5: 10, 6: 8, 7: 10, 8: 6, 9: 14, 10: 14, 11: 12,
                       12: 12, 13: 14, 14: 10, 15: 16, 16: 14})
    ex.row_dimensions[1].height = 46
    for i, e in enumerate(execs, 2):
        vals = [e["inst"].name, e["role"], etiq[e["algo"]], etiqd[e["depart"]], e["run"], e["run"],
                e["start_id"], e["L"], e["budget"], e["evaluations"], e["gain"], e["optimum"],
                f"=100*(L{i}-K{i})/L{i}", f"=IF(K{i}=L{i},1,0)", e["t_best"] * 1000, e["t_total"] * 1000]
        fm = [None] * 8 + ["#,##0", "#,##0", "#,##0", "#,##0", "0.0000", "0", "0.000", "0.000"]
        for j, (v, ft) in enumerate(zip(vals, fm), 1):
            col = "0000FF" if j in (9, 10, 11, 12, 15, 16) else "000000"
            cellule(ex, i, j, v, col, ft)
    ex.auto_filter.ref = f"A1:P{len(execs) + 1}"

    # ============ Format commun
    fc = wb.create_sheet("Format commun")
    entete(fc, 1, COLONNES_CSV, {5: 40, 2: 26, 3: 22, 10: 24})
    lignes = lignes_format_commun(execs)
    for i, l in enumerate(lignes, 2):
        for j, nom in enumerate(COLONNES_CSV, 1):
            v = l[nom]
            if nom == "gap_pct":
                v = f"=100*(L{i}-K{i})/L{i}"
            elif nom == "is_optimal":
                v = f"=IF(K{i}=L{i},1,0)"
            cellule(fc, i, j, v)
    fc.auto_filter.ref = f"A1:{get_column_letter(len(COLONNES_CSV))}{len(lignes) + 1}"

    # ============ Lisez-moi
    lm = wb.create_sheet("Lisez-moi", 0)
    lm.column_dimensions["A"].width = 130
    texte = [
        ("Équipe 2 – Recherche tabou pour le sac à dos 0-1 : résultats", True),
        ("", False),
        ("Instances : 20 (StronglyCorrelated et SubsetSum, n = 100 et 500, 5 instances par taille). "
         "Optimums : data/optimums.csv.", False),
        (f"Instances de RÉGLAGE : s000 et s001 de chaque famille/taille (8 instances). Instances de TEST : les 12 autres. "
         f"La taille de la liste tabou a été choisie sur les 8 instances de réglage puis figée : L = {int(fraction * 100)} % de n "
         f"(L = {valeur_L(100, fraction)} pour n = 100, L = {valeur_L(500, fraction)} pour n = 500).", False),
        ("Budget : 100 × n évaluations par exécution (chaque voisin admissible compte pour une évaluation, "
         "la solution de départ aussi).", False),
        ("Recherche tabou : voisinage flip, on va toujours vers le meilleur voisin non tabou même s'il est moins bon ; "
         "liste tabou FIFO de taille L (objet inversé = interdit L itérations) ; aspiration : un mouvement tabou "
         "est accepté s'il bat la meilleure solution trouvée.", False),
        ("Départs : 10 départs aléatoires admissibles (starting_solutions(inst, 10, 0), les 5 premiers sont les départs "
         "communs) et le meilleur des 3 gloutons. Graine de l'exécution k = k.", False),
        ("Comparaison : la recherche locale (flip, puis flip + échange) est lancée depuis EXACTEMENT les mêmes départs "
         "et avec le même budget. La recherche locale est déterministe : une seule exécution depuis le glouton.", False),
        ("Écart à l'optimum (%) = 100 × (optimum − gain) / optimum ; 0 = optimum trouvé.", False),
        ("", False),
        ("Feuilles : Vue d'ensemble (À LIRE EN PREMIER : tableau compact) · Résumé (une ligne par instance) · Synthèse (par famille et taille, avec les moyennes, écarts-types, "
         "nombre d'optimums, temps) · Étude paramètres (choix de L) · Convergence (courbes) · Exécutions (toutes les "
         "exécutions, données brutes) · Format commun (colonnes de INTERFACE.md pour l'équipe 1).", False),
        ("Code couleur : bleu = résultat mesuré, noir = texte ou formule.", False),
        ("Les temps varient d'une exécution à l'autre et d'une machine à l'autre ; les gains sont reproductibles "
         "(graines fixées).", False),
    ]
    for i, (t_, gras) in enumerate(texte, 1):
        c = lm.cell(row=i, column=1, value=t_)
        c.font = Font(name=FONT, size=12 if gras else 10, bold=gras)
        c.alignment = Alignment(wrap_text=True, vertical="top")

    wb.save(chemin)


def lignes_format_commun(execs):
    """Lignes au format de INTERFACE.md section 7."""
    nom_algo = {"recherche_locale_flip": "local_search", "recherche_locale_flip_echange": "local_search",
                "tabou": "tabu_search"}
    variante = {("recherche_locale_flip", "aleatoire"): "flip_depart_aleatoire",
                ("recherche_locale_flip", "glouton"): "flip_depart_glouton",
                ("recherche_locale_flip_echange", "aleatoire"): "flip_echange_depart_aleatoire",
                ("recherche_locale_flip_echange", "glouton"): "flip_echange_depart_glouton",
                ("tabou", "aleatoire"): "depart_aleatoire", ("tabou", "glouton"): "depart_glouton"}
    lignes = []
    for e in execs:
        inst = e["inst"]
        params = {"L": e["L"]} if e["algo"] == "tabou" else {"echange": e["algo"].endswith("echange")}
        lignes.append({"team": 2, "algorithm": nom_algo[e["algo"]],
                       "variant": variante[(e["algo"], e["depart"])],
                       "family": inst.name.split("_")[0], "instance": inst.name, "n": inst.n,
                       "run_id": e["run"], "seed": e["run"], "start_id": e["start_id"],
                       "params": json.dumps(params), "best_gain": e["gain"], "optimum": e["optimum"],
                       "gap_pct": ecart(e["optimum"], e["gain"]), "is_optimal": int(e["gain"] == e["optimum"]),
                       "feasible": 1, "time_to_best_s": round(e["t_best"], 6),
                       "time_total_s": round(e["t_total"], 6), "evaluations": e["evaluations"],
                       "max_evals": e["budget"]})
    return lignes


def ecrire_csv(execs, chemin):
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES_CSV)
        w.writeheader()
        for l in lignes_format_commun(execs):
            l["gap_pct"] = round(l["gap_pct"], 6)
            w.writerow(l)


def ecrire_csv_excel_fr(execs, chemin):
    """CSV pour Excel français : séparateur ';', virgule décimale, UTF-8 avec BOM (double-clic = colonnes)."""
    with open(chemin, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES_CSV, delimiter=";")
        w.writeheader()
        for l in lignes_format_commun(execs):
            l = {k: (str(round(v, 6)).replace(".", ",") if isinstance(v, float) else v) for k, v in l.items()}
            w.writerow(l)


def construire_courbes(execs, noms_courbes, nb_points=20):
    """Courbes de convergence moyennes (ecart %) pour quelques instances."""
    sortie = {}
    for nom in noms_courbes:
        sel = [e for e in execs if e["inst"].name == nom]
        if not sel:
            continue
        budget = sel[0]["budget"]
        points = [max(1, round(budget * k / nb_points)) for k in range(nb_points + 1)]
        series = {}
        for a, d in ((a, d) for a, _ in ALGOS for d, _ in DEPARTS):
            runs = [e for e in sel if e["algo"] == a and e["depart"] == d]
            courbes = [courbe(e["history"], budget, points) for e in runs]
            o = runs[0]["optimum"]
            series[f"{dict(ALGOS)[a]} – {dict(DEPARTS)[d]}"] = [
                ecart(o, statistics.mean(c[k] for c in courbes)) for k in range(len(points))]
        sortie[nom] = (points, series)
    return sortie


def main():
    p = argparse.ArgumentParser(description="Recherche tabou : réglage, campagne, export Excel")
    p.add_argument("--data", default="data")
    p.add_argument("--optimums", default="data/optimums.csv")
    p.add_argument("--out", default="results/equipe2_tabou.xlsx")
    p.add_argument("--csv", default="results/equipe2_tabou.csv")
    a = p.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    debut = time.perf_counter()
    optimums = charger_optimums(a.optimums)
    instances = lister_instances(a.data)
    print("1/3 Étude de paramètres (instances de réglage)")
    etude = etude_parametres(instances, optimums)
    fraction, moyennes = choisir_L(etude)
    print(f"    -> L / n retenu : {fraction}  (écarts moyens : "
          f"{ {f: round(m, 3) for f, m in moyennes.items()} })")
    print("2/3 Campagne finale (paramètres figés)")
    execs = campagne(instances, optimums, fraction)
    courbes = construire_courbes(execs, ["StronglyCorrelated_n00100_R01000_s000",
                                         "StronglyCorrelated_n00500_R01000_s000"])
    print("3/3 Export")
    ecrire_classeur(instances, optimums, etude, fraction, moyennes, execs, courbes, a.out)
    ecrire_csv(execs, a.csv)
    ecrire_csv_excel_fr(execs, str(Path(a.csv).with_name(Path(a.csv).stem + "_excel_fr.csv")))
    print(f"Excel : {a.out}\nCSV   : {a.csv}\nDurée : {time.perf_counter() - debut:.0f} s")


if __name__ == "__main__":
    main()
