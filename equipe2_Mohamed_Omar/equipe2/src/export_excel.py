"""Export Excel des resultats de l'equipe 2 (gloutons + recherche locale).

Lance, sur les 20 instances de data/ :
    - les 3 gloutons (ratio, profit, poids) ;
    - la recherche locale : depart = meilleur glouton, puis 10 departs aleatoires ;
et ecrit un classeur Excel avec l'optimum, l'ecart a l'optimum et les temps d'execution
de chaque algorithme, plus un CSV au format commun de INTERFACE.md (section 7) pour
comparer avec les autres equipes.

Usage (depuis la racine du depot) :
    python -m src.export_excel
    python -m src.export_excel --out results/equipe2_resultats.xlsx --csv results/equipe2.csv
"""
import argparse
import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.greedy import meilleur_glouton
from src.knapsack import gain, is_feasible, read_instance
from src.recherche_locale import recherche_locale_multi_departs

FONT = "Arial"
ENTETE = PatternFill("solid", start_color="1F3864")
GRIS = PatternFill("solid", start_color="F2F2F2")
FIN = Side(style="thin", color="BFBFBF")
BORDURE = Border(left=FIN, right=FIN, top=FIN, bottom=FIN)

NOMS = {"glouton_ratio": "greedy_ratio", "glouton_profit": "greedy_profit",
        "glouton_poids": "greedy_weight"}
COLONNES_CSV = ["team", "algorithm", "variant", "family", "instance", "n", "run_id", "seed",
                "start_id", "params", "best_gain", "optimum", "gap_pct", "is_optimal",
                "feasible", "time_to_best_s", "time_total_s", "evaluations", "max_evals"]


# ---------------------------------------------------------------- calculs
def charger_optimums(chemin):
    with open(chemin, encoding="utf-8", newline="") as f:
        return {l["instance"]: int(l["optimum"]) for l in csv.DictReader(f)}


def calculer(data="data", optimums="data/optimums.csv", filtre=None):
    """Execute les algorithmes sur toutes les instances. Retourne une liste de dictionnaires."""
    opt = charger_optimums(optimums)
    resultats = []
    chemins = sorted(Path(data).rglob("*.kp"))
    for k, chemin in enumerate(chemins, 1):
        if filtre and filtre not in str(chemin):
            continue
        inst = read_instance(chemin)
        r = recherche_locale_multi_departs(inst, seed=0)
        assert is_feasible(inst, r["best_x"])
        details = {nom: (g, t) for nom, g, t in r["details_gloutons"]}
        resultats.append({
            "inst": inst, "famille": inst.name.split("_")[0], "optimum": opt[inst.name],
            "r": r, "gloutons": details, "max_evals": 100 * inst.n,
        })
        print(f"[{k}/{len(chemins)}] {inst.name} : optimum {opt[inst.name]}, "
              f"recherche locale {r['best_gain']}")
    return resultats


# ---------------------------------------------------------------- mise en forme
def entete(ws, ligne, titres, largeurs=None):
    for j, t in enumerate(titres, 1):
        c = ws.cell(row=ligne, column=j, value=t)
        c.font = Font(name=FONT, bold=True, color="FFFFFF")
        c.fill = ENTETE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDURE
        ws.column_dimensions[get_column_letter(j)].width = (largeurs or {}).get(j, 16)
    ws.row_dimensions[ligne].height = 32
    ws.freeze_panes = ws.cell(row=ligne + 1, column=2)


def style_corps(ws, premiere, derniere, ncols, formats):
    for i in range(premiere, derniere + 1):
        for j in range(1, ncols + 1):
            c = ws.cell(row=i, column=j)
            c.font = Font(name=FONT, size=10, color=c.font.color.rgb if c.font and c.font.color
                          and isinstance(c.font.color.rgb, str) else "000000")
            c.border = BORDURE
            if j in formats:
                c.number_format = formats[j]


def bleu(c):
    c.font = Font(name=FONT, size=10, color="0000FF")


# ---------------------------------------------------------------- classeur
def ecrire_classeur(res, chemin):
    wb = Workbook()
    nb = len(res)

    # ---- Resume : une ligne par instance
    ws = wb.active
    ws.title = "Résumé"
    titres = ["Instance", "Famille", "n", "Optimum",
              "Gain glouton ratio", "Gain glouton profit", "Gain glouton poids",
              "Gain meilleur glouton", "Gain recherche locale", "Départ gagnant",
              "Écart glouton ratio (%)", "Écart glouton profit (%)", "Écart glouton poids (%)",
              "Écart meilleur glouton (%)", "Écart rech. locale (%)",
              "Optimum atteint (glouton)", "Optimum atteint (rech. locale)",
              "Temps glouton ratio (ms)", "Temps glouton profit (ms)",
              "Temps glouton poids (ms)", "Temps construction voisinage (ms)",
              "Temps recherche locale (ms)", "Temps total rech. locale (ms)",
              "Évaluations rech. locale", "Budget max_evals"]
    entete(ws, 1, titres, {1: 40, 10: 16})
    for i, e in enumerate(res, 2):
        r, g = e["r"], e["gloutons"]
        ligne = [e["inst"].name, e["famille"], e["inst"].n, e["optimum"],
                 g["glouton_ratio"][0], g["glouton_profit"][0], g["glouton_poids"][0],
                 f"=MAX(E{i}:G{i})", r["best_gain"], r["depart_gagnant"],
                 f"=100*($D{i}-E{i})/$D{i}", f"=100*($D{i}-F{i})/$D{i}",
                 f"=100*($D{i}-G{i})/$D{i}", f"=100*($D{i}-H{i})/$D{i}",
                 f"=100*($D{i}-I{i})/$D{i}",
                 f"=IF(H{i}=D{i},1,0)", f"=IF(I{i}=D{i},1,0)",
                 g["glouton_ratio"][1], g["glouton_profit"][1], g["glouton_poids"][1],
                 r["temps_voisinage_ms"], r["temps_recherche_locale_ms"], r["temps_total_ms"],
                 r["evaluations"], e["max_evals"]]
        for j, v in enumerate(ligne, 1):
            c = ws.cell(row=i, column=j, value=v)
            if j in (4, 5, 6, 7, 9, 18, 19, 20, 21, 22, 23, 24, 25) or j == 3:
                bleu(c)
    fmt = {j: "0.0000" for j in range(11, 16)}
    fmt.update({j: "0.000" for j in range(18, 24)})
    fmt.update({4: "#,##0", 5: "#,##0", 6: "#,##0", 7: "#,##0", 8: "#,##0", 9: "#,##0",
                24: "#,##0", 25: "#,##0"})
    style_corps(ws, 2, nb + 1, len(titres), fmt)
    for i in range(2, nb + 2):                       # formules en noir, entrees en bleu
        for j in (8, 11, 12, 13, 14, 15, 16, 17):
            ws.cell(row=i, column=j).font = Font(name=FONT, size=10, color="000000")
        for j in (4, 5, 6, 7, 9, 18, 19, 20, 21, 22, 23, 24, 25, 3):
            ws.cell(row=i, column=j).font = Font(name=FONT, size=10, color="0000FF")
    ws.auto_filter.ref = f"A1:{get_column_letter(len(titres))}{nb + 1}"
    dernier = nb + 1

    # ---- Synthese par famille et par taille
    sy = wb.create_sheet("Synthèse")
    entete(sy, 1, ["Famille", "n", "Nb instances",
                   "Écart moyen glouton ratio (%)", "Écart moyen glouton profit (%)",
                   "Écart moyen glouton poids (%)", "Écart moyen meilleur glouton (%)",
                   "Écart moyen rech. locale (%)", "Optimums trouvés (meilleur glouton)",
                   "Optimums trouvés (rech. locale)", "Temps moyen glouton ratio (ms)",
                   "Temps moyen rech. locale (ms)"], {1: 22})
    R = lambda col: f"'Résumé'!${col}$2:${col}${dernier}"
    groupes = [(f, n) for f in ("StronglyCorrelated", "SubsetSum") for n in (100, 500)]
    for i, (f, n) in enumerate(groupes, 2):
        crit = f'{R("B")},$A{i},{R("C")},$B{i}'
        ligne = [f, n, f"=COUNTIFS({crit})"]
        for col in ("K", "L", "M", "N", "O"):
            ligne.append(f"=AVERAGEIFS({R(col)},{crit})")
        ligne += [f"=SUMIFS({R('P')},{crit})", f"=SUMIFS({R('Q')},{crit})",
                  f"=AVERAGEIFS({R('R')},{crit})", f"=AVERAGEIFS({R('W')},{crit})"]
        for j, v in enumerate(ligne, 1):
            sy.cell(row=i, column=j, value=v)
    t = len(groupes) + 2
    ligne = ["Toutes", "", f"=COUNTA({R('A')})"]
    for col in ("K", "L", "M", "N", "O"):
        ligne.append(f"=AVERAGE({R(col)})")
    ligne += [f"=SUM({R('P')})", f"=SUM({R('Q')})", f"=AVERAGE({R('R')})",
              f"=AVERAGE({R('W')})"]
    for j, v in enumerate(ligne, 1):
        c = sy.cell(row=t, column=j, value=v)
        c.fill = GRIS
    fm = {j: "0.0000" for j in range(4, 9)}
    fm.update({11: "0.000", 12: "0.000"})
    style_corps(sy, 2, t, 12, fm)
    for j in range(1, 13):
        sy.cell(row=t, column=j).font = Font(name=FONT, size=10, bold=True)

    # ---- Gloutons : une ligne par glouton et par instance
    gl = wb.create_sheet("Gloutons")
    entete(gl, 1, ["Instance", "Glouton", "Gain", "Optimum", "Écart à l'optimum (%)",
                   "Optimum atteint", "Temps d'exécution (ms)"], {1: 40, 2: 18})
    i = 2
    for k, e in enumerate(res, 2):
        for nom in ("glouton_ratio", "glouton_profit", "glouton_poids"):
            gain_g, temps = e["gloutons"][nom]
            gl.cell(row=i, column=1, value=e["inst"].name)
            gl.cell(row=i, column=2, value=nom)
            gl.cell(row=i, column=3, value=gain_g)
            gl.cell(row=i, column=4, value=f"='Résumé'!D{k}")
            gl.cell(row=i, column=5, value=f"=100*(D{i}-C{i})/D{i}")
            gl.cell(row=i, column=6, value=f"=IF(C{i}=D{i},1,0)")
            gl.cell(row=i, column=7, value=temps)
            i += 1
    style_corps(gl, 2, i - 1, 7, {3: "#,##0", 4: "#,##0", 5: "0.0000", 7: "0.0000"})
    for r_ in range(2, i):
        for j in (3, 7):
            gl.cell(row=r_, column=j).font = Font(name=FONT, size=10, color="0000FF")
        gl.cell(row=r_, column=4).font = Font(name=FONT, size=10, color="008000")
    gl.auto_filter.ref = f"A1:G{i - 1}"

    # ---- Recherche locale : une ligne par depart
    rl = wb.create_sheet("Recherche locale")
    entete(rl, 1, ["Instance", "Départ", "Gain de départ", "Gain final", "Optimum",
                   "Écart à l'optimum (%)", "Optimum atteint", "Évaluations",
                   "Temps d'exécution (ms)"], {1: 40, 2: 16})
    i = 2
    for k, e in enumerate(res, 2):
        for d in e["r"]["departs"]:
            rl.cell(row=i, column=1, value=e["inst"].name)
            rl.cell(row=i, column=2, value=d["depart"])
            rl.cell(row=i, column=3, value=d["gain_depart"])
            rl.cell(row=i, column=4, value=d["gain"])
            rl.cell(row=i, column=5, value=f"='Résumé'!D{k}")
            rl.cell(row=i, column=6, value=f"=100*(E{i}-D{i})/E{i}")
            rl.cell(row=i, column=7, value=f"=IF(D{i}=E{i},1,0)")
            rl.cell(row=i, column=8, value=d["evaluations"])
            rl.cell(row=i, column=9, value=d["temps_ms"])
            i += 1
    style_corps(rl, 2, i - 1, 9, {3: "#,##0", 4: "#,##0", 5: "#,##0", 6: "0.0000",
                                  8: "#,##0", 9: "0.000"})
    for r_ in range(2, i):
        for j in (3, 4, 8, 9):
            rl.cell(row=r_, column=j).font = Font(name=FONT, size=10, color="0000FF")
        rl.cell(row=r_, column=5).font = Font(name=FONT, size=10, color="008000")
    rl.auto_filter.ref = f"A1:I{i - 1}"

    # ---- Format commun (INTERFACE.md section 7)
    fc = wb.create_sheet("Format commun")
    entete(fc, 1, COLONNES_CSV, {5: 40, 9: 10, 10: 28, 2: 20})
    lignes = lignes_format_commun(res)
    for i, l in enumerate(lignes, 2):
        for j, nom in enumerate(COLONNES_CSV, 1):
            v = l[nom]
            if nom == "gap_pct":
                v = f"=100*(L{i}-K{i})/L{i}"
            elif nom == "is_optimal":
                v = f"=IF(K{i}=L{i},1,0)"
            fc.cell(row=i, column=j, value=v)
    style_corps(fc, 2, len(lignes) + 1, len(COLONNES_CSV),
                {11: "#,##0", 12: "#,##0", 13: "0.0000", 16: "0.000000", 17: "0.000000"})
    fc.auto_filter.ref = f"A1:{get_column_letter(len(COLONNES_CSV))}{len(lignes) + 1}"

    # ---- Lisez-moi
    lm = wb.create_sheet("Lisez-moi", 0)
    lm.column_dimensions["A"].width = 120
    texte = [
        ("Résultats de l'équipe 2 : gloutons et recherche locale (sac à dos 0-1)", True),
        ("", False),
        ("Instances : 20 instances de réglage (StronglyCorrelated et SubsetSum, n = 100 et 500, R01000).", False),
        ("Optimums : data/optimums.csv (calculés par l'équipe 1 avec PyKP).", False),
        ("Gloutons : ratio profit/poids décroissant, profit décroissant, poids croissant.", False),
        ("Recherche locale : 1er départ = meilleur des 3 gloutons, puis 10 départs aléatoires "
         "(starting_solutions(inst, 10, 0)) ; on garde la meilleure solution.", False),
        ("Budget : max_evals = 100 x n au total, partagé à parts égales entre les 11 départs.", False),
        ("Voisinage : flip, puis échange (retirer un objet, en ajouter un autre) si aucun flip n'améliore.", False),
        ("Temps : mesurés avec time.perf_counter(), en millisecondes, sur une seule machine, sans parallélisme.", False),
        ("Écart à l'optimum (%) = 100 x (optimum - gain) / optimum : 0 signifie que l'optimum est trouvé.", False),
        ("", False),
        ("Feuilles : Résumé (une ligne par instance) · Synthèse (moyennes par famille et taille) · "
         "Gloutons · Recherche locale (un départ par ligne) · Format commun (colonnes de INTERFACE.md, "
         "à fusionner avec les résultats des autres équipes).", False),
        ("Code couleur : bleu = résultat mesuré (donnée), noir = formule, vert = lien vers une autre feuille.", False),
        ("Les temps varient légèrement d'une exécution à l'autre ; les gains sont reproductibles (algorithme déterministe).", False),
    ]
    for i, (t_, gras) in enumerate(texte, 1):
        c = lm.cell(row=i, column=1, value=t_)
        c.font = Font(name=FONT, size=12 if gras else 10, bold=gras)
        c.alignment = Alignment(wrap_text=True, vertical="top")

    wb.save(chemin)


def lignes_format_commun(res):
    """Lignes au format de INTERFACE.md section 7 (gloutons + recherche locale)."""
    lignes = []
    for e in res:
        inst, r = e["inst"], e["r"]
        base = {"team": 2, "family": e["famille"], "instance": inst.name, "n": inst.n,
                "run_id": 0, "seed": 0, "start_id": "", "params": "{}",
                "optimum": e["optimum"], "feasible": 1, "max_evals": e["max_evals"]}
        for nom, (g, t) in e["gloutons"].items():
            lignes.append({**base, "algorithm": NOMS[nom], "variant": "", "best_gain": g,
                           "gap_pct": 100 * (e["optimum"] - g) / e["optimum"],
                           "is_optimal": int(g == e["optimum"]),
                           "time_to_best_s": t / 1000, "time_total_s": t / 1000,
                           "evaluations": 1})
        g = r["best_gain"]
        lignes.append({**base, "algorithm": "local_search", "variant": "glouton+10_aleatoires",
                       "params": json.dumps({"nb_aleatoires": 10, "echange": True}),
                       "best_gain": g, "gap_pct": 100 * (e["optimum"] - g) / e["optimum"],
                       "is_optimal": int(g == e["optimum"]),
                       "time_to_best_s": round(r["time_to_best_s"], 6),
                       "time_total_s": round(r["time_total_s"], 6),
                       "evaluations": r["evaluations"]})
    return lignes


def ecrire_csv(res, chemin):
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES_CSV)
        w.writeheader()
        for l in lignes_format_commun(res):
            l = dict(l)
            l["gap_pct"] = round(l["gap_pct"], 6)
            w.writerow(l)


def main():
    p = argparse.ArgumentParser(description="Export Excel des résultats de l'équipe 2")
    p.add_argument("--data", default="data")
    p.add_argument("--optimums", default="data/optimums.csv")
    p.add_argument("--filter", default=None, help="ne garde que les chemins contenant ce texte")
    p.add_argument("--out", default="results/equipe2_resultats.xlsx")
    p.add_argument("--csv", default="results/equipe2_resultats.csv")
    a = p.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    res = calculer(a.data, a.optimums, a.filter)
    ecrire_classeur(res, a.out)
    ecrire_csv(res, a.csv)
    print(f"Excel : {a.out}\nCSV   : {a.csv}")


if __name__ == "__main__":
    main()
