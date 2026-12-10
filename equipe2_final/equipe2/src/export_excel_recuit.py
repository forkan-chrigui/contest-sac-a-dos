"""Export Excel des resultats du recuit simule (equipe 2).

Meme demarche que src/export_excel.py (gloutons + recherche locale) :
    - un classeur Excel avec l'optimum, l'ecart a l'optimum et les temps d'execution ;
    - un classeur par algorithme dans results/par_algorithme/ ;
    - les lignes au format commun de INTERFACE.md (section 7).

Protocole (PROTOCOLE.md) : sur les 20 instances de data/, 5 departs communs
(starting_solutions(inst, 5, 0)) x 10 executions (seed = run_id), budget 100 x n evaluations,
soit 50 executions par instance et 1000 lignes. Le CSV est produit par src/benchmark.py
(le script de l'equipe 1) avec les parametres fixes de l'equipe 2 ; s'il existe deja,
il est simplement relu.

Usage (depuis la racine du depot) :
    python -m src.export_excel_recuit
    python -m src.export_excel_recuit --csv results/annealing.csv --out results/equipe2_recuit_resultats.xlsx
"""
import argparse
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from src.benchmark import benchmark, charger_optimums, lister_instances
from src.export_excel import BORDURE, COLONNES_CSV, FONT, GRIS, bleu, entete, style_corps
from src.greedy import meilleur_glouton
from src.knapsack import read_instance
from src.recuit_simule import run

PARAMETRES = {"taux": 0.1, "Tf": 1, "schema": "geometrique", "voisinage": "remplissage"}
NOM = "annealing"


# ---------------------------------------------------------------- calculs
def lancer_benchmark(chemin_csv, data="data", optimums="data/optimums.csv"):
    """Lance src/benchmark.py (mode single) avec les parametres fixes de l'equipe 2."""
    benchmark(run, lister_instances(data), charger_optimums(optimums),
              team=2, algorithm=NOM, mode="single", params=PARAMETRES,
              out_csv=chemin_csv, out_history=None)


def lire_csv(chemin):
    """Lit le CSV du benchmark. Retourne la liste des lignes (dictionnaires, nombres convertis)."""
    entiers = ("team", "n", "run_id", "seed", "start_id", "best_gain", "optimum",
               "is_optimal", "feasible", "evaluations", "max_evals")
    flottants = ("gap_pct", "time_to_best_s", "time_total_s")
    lignes = []
    with open(chemin, encoding="utf-8", newline="") as f:
        for l in csv.DictReader(f):
            for cle in entiers:
                l[cle] = int(l[cle]) if l[cle] != "" else ""
            for cle in flottants:
                l[cle] = float(l[cle])
            lignes.append(l)
    return lignes


def gloutons(data="data"):
    """Gain du meilleur des 3 gloutons (src/greedy.py) pour chaque instance : {nom: gain}."""
    resultat = {}
    for chemin in sorted(Path(data).rglob("*.kp")):
        inst = read_instance(chemin)
        resultat[inst.name] = meilleur_glouton(inst)["gain"]
    return resultat


# ---------------------------------------------------------------- classeur
def ecrire_classeur(lignes, glouton, chemin):
    wb = Workbook()
    nb = len(lignes)
    dernier = nb + 1                                           # derniere ligne de 'Format commun'
    instances = list(dict.fromkeys(l["instance"] for l in lignes))   # ordre du CSV, sans doublon
    info = {l["instance"]: l for l in lignes}
    FC = lambda col: f"'Format commun'!${col}$2:${col}${dernier}"    # une colonne de 'Format commun'

    # ---- Resume : une ligne par instance
    ws = wb.active
    ws.title = "Résumé"
    titres = ["Instance", "Famille", "n", "Optimum", "Gain meilleur glouton",
              "Écart meilleur glouton (%)", "Nb exécutions", "Meilleur gain recuit",
              "Gain moyen recuit", "Écart du meilleur (%)", "Écart moyen (%)",
              "Écart-type de l'écart (%)", "Optimums atteints", "Moyenne ≥ meilleur glouton",
              "Évaluations par exécution", "Temps moyen par exécution (s)",
              "Temps moyen jusqu'à la meilleure (s)", "Temps par évaluation (µs)"]
    entete(ws, 1, titres, {1: 40})
    ws.row_dimensions[1].height = 48                           # titres sur 3 lignes
    for i, nom in enumerate(instances, 2):
        l = info[nom]
        ligne = [nom, l["family"], l["n"], l["optimum"], glouton[nom],
                 f"=100*(D{i}-E{i})/D{i}",
                 f"=COUNTIFS({FC('E')},$A{i})",
                 f"=_xlfn.MAXIFS({FC('K')},{FC('E')},$A{i})",
                 f"=AVERAGEIFS({FC('K')},{FC('E')},$A{i})",
                 f"=100*(D{i}-H{i})/D{i}",
                 f"=100*(D{i}-I{i})/D{i}",
                 f"=100*SQRT(MAX(0,(SUMPRODUCT(({FC('E')}=$A{i})*({FC('K')}^2))-G{i}*I{i}^2)"
                 f"/(G{i}-1)))/D{i}",
                 f"=SUMIFS({FC('N')},{FC('E')},$A{i})",
                 f"=IF(I{i}>=E{i},1,0)",
                 f"=AVERAGEIFS({FC('R')},{FC('E')},$A{i})",
                 f"=AVERAGEIFS({FC('Q')},{FC('E')},$A{i})",
                 f"=AVERAGEIFS({FC('P')},{FC('E')},$A{i})",
                 f"=1000000*P{i}/O{i}"]
        for j, v in enumerate(ligne, 1):
            ws.cell(row=i, column=j, value=v)
    nb_inst = len(instances)
    fmt = {4: "#,##0", 5: "#,##0", 6: "0.0000", 8: "#,##0", 9: "#,##0.0", 10: "0.0000",
           11: "0.0000", 12: "0.0000", 15: "#,##0", 16: "0.000", 17: "0.000", 18: "0.00"}
    style_corps(ws, 2, nb_inst + 1, len(titres), fmt)
    for i in range(2, nb_inst + 2):                            # donnees en bleu, formules en noir
        for j in range(1, len(titres) + 1):
            donnee = j in (1, 2, 3, 4, 5)
            ws.cell(row=i, column=j).font = Font(name=FONT, size=10,
                                                 color="0000FF" if donnee else "000000")
    ws.auto_filter.ref = f"A1:{get_column_letter(len(titres))}{nb_inst + 1}"
    R = lambda col: f"'Résumé'!${col}$2:${col}${nb_inst + 1}"

    # ---- Synthese par famille et par taille
    sy = wb.create_sheet("Synthèse")
    entete(sy, 1, ["Famille", "n", "Nb instances", "Écart moyen meilleur glouton (%)",
                   "Écart moyen du meilleur recuit (%)", "Écart moyen recuit (%)",
                   "Écart-type moyen (%)", "Optimums atteints", "Nb exécutions",
                   "Temps moyen par exécution (s)", "Temps moyen jusqu'à la meilleure (s)"],
           {1: 22})
    sy.row_dimensions[1].height = 48
    groupes = [(f, n) for f in ("StronglyCorrelated", "SubsetSum") for n in (100, 500)]
    for i, (f, n) in enumerate(groupes, 2):
        crit = f'{R("B")},$A{i},{R("C")},$B{i}'
        ligne = [f, n, f"=COUNTIFS({crit})"]
        for col in ("F", "J", "K", "L"):
            ligne.append(f"=AVERAGEIFS({R(col)},{crit})")
        ligne += [f"=SUMIFS({R('M')},{crit})", f"=SUMIFS({R('G')},{crit})",
                  f"=AVERAGEIFS({R('P')},{crit})", f"=AVERAGEIFS({R('Q')},{crit})"]
        for j, v in enumerate(ligne, 1):
            sy.cell(row=i, column=j, value=v)
    t = len(groupes) + 2
    ligne = ["Toutes", "", f"=COUNTA({R('A')})"]
    for col in ("F", "J", "K", "L"):
        ligne.append(f"=AVERAGE({R(col)})")
    ligne += [f"=SUM({R('M')})", f"=SUM({R('G')})", f"=AVERAGE({R('P')})", f"=AVERAGE({R('Q')})"]
    for j, v in enumerate(ligne, 1):
        sy.cell(row=t, column=j, value=v).fill = GRIS
    style_corps(sy, 2, t, 11, {4: "0.0000", 5: "0.0000", 6: "0.0000", 7: "0.0000",
                               10: "0.000", 11: "0.000"})
    for j in range(1, 12):
        sy.cell(row=t, column=j).font = Font(name=FONT, size=10, bold=True)

    # ---- Format commun (INTERFACE.md section 7) : une ligne par execution
    fc = wb.create_sheet("Format commun")
    entete(fc, 1, COLONNES_CSV, {5: 40, 9: 10, 10: 60, 2: 14})
    for i, l in enumerate(lignes, 2):
        for j, nom in enumerate(COLONNES_CSV, 1):
            v = l[nom]
            if nom == "gap_pct":
                v = f"=100*(L{i}-K{i})/L{i}"
            elif nom == "is_optimal":
                v = f"=IF(K{i}=L{i},1,0)"
            fc.cell(row=i, column=j, value=v)
    style_corps(fc, 2, dernier, len(COLONNES_CSV),
                {11: "#,##0", 12: "#,##0", 13: "0.0000", 16: "0.000000", 17: "0.000000"})
    fc.auto_filter.ref = f"A1:{get_column_letter(len(COLONNES_CSV))}{dernier}"

    # ---- Lisez-moi
    lm = wb.create_sheet("Lisez-moi", 0)
    lm.column_dimensions["A"].width = 120
    texte = [
        ("Résultats de l'équipe 2 : recuit simulé (sac à dos 0-1)", True),
        ("", False),
        ("Instances : 20 instances de réglage (StronglyCorrelated et SubsetSum, n = 100 et 500, R01000).", False),
        ("Optimums : data/optimums.csv (calculés par l'équipe 1 avec PyKP).", False),
        ("Algorithme : src/recuit_simule.py, run(inst, x0, seed, max_evals, **params) ; nom : annealing.", False),
        ("Paramètres fixes : " + ", ".join(f"{k} = {v}" for k, v in PARAMETRES.items()) + ".", False),
        ("Voisinage « remplissage » : on inverse un objet, puis on retire des objets au hasard si le sac "
         "déborde (réparation), puis on ajoute au hasard des objets qui tiennent encore (complétion).", False),
        ("Protocole : 5 départs communs (starting_solutions(inst, 5, 0)) x 10 exécutions (seed = run_id), "
         "soit 50 exécutions par instance.", False),
        ("Budget : max_evals = 100 x n. x0 compte pour une évaluation, puis chaque voisin tiré compte pour une "
         "évaluation, même refusé : le budget est utilisé en entier.", False),
        ("Gain meilleur glouton : meilleur des 3 gloutons de src/greedy.py (ratio, profit, poids), pour comparaison.", False),
        ("Temps : mesurés avec time.perf_counter(), en secondes ; ils dépendent de la machine et de sa charge. "
         "Temps par évaluation = temps moyen / évaluations (µs).", False),
        ("Écart à l'optimum (%) = 100 x (optimum - gain) / optimum : 0 signifie que l'optimum est trouvé.", False),
        ("", False),
        ("Feuilles : Résumé (une ligne par instance) · Synthèse (moyennes par famille et taille) · "
         "Format commun (une ligne par exécution, colonnes de INTERFACE.md, à fusionner avec les autres équipes).", False),
        ("Les statistiques du Résumé sont calculées par formules sur la feuille Format commun.", False),
        ("Code couleur : bleu = donnée mesurée, noir = formule. Les gains sont reproductibles "
         "(mêmes graines) ; les temps, non.", False),
    ]
    for i, (t_, gras) in enumerate(texte, 1):
        c = lm.cell(row=i, column=1, value=t_)
        c.font = Font(name=FONT, size=12 if gras else 10, bold=gras)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(chemin)


def ecrire_classeur_algorithme(lignes, chemin):
    """Classeur 'par algorithme' : les lignes du CSV, telles quelles, sur une seule feuille."""
    wb = Workbook()
    ws = wb.active
    ws.title = NOM
    entete(ws, 1, COLONNES_CSV, {5: 40, 9: 10, 10: 60, 2: 14})
    for i, l in enumerate(lignes, 2):
        for j, nom in enumerate(COLONNES_CSV, 1):
            ws.cell(row=i, column=j, value=l[nom] if l[nom] != "" else None)
    style_corps(ws, 2, len(lignes) + 1, len(COLONNES_CSV),
                {11: "#,##0", 12: "#,##0", 13: "0.0000", 16: "0.000000", 17: "0.000000"})
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLONNES_CSV))}{len(lignes) + 1}"
    wb.save(chemin)


def main():
    p = argparse.ArgumentParser(description="Export Excel des résultats du recuit simulé")
    p.add_argument("--data", default="data")
    p.add_argument("--optimums", default="data/optimums.csv")
    p.add_argument("--csv", default="results/annealing.csv",
                   help="CSV du benchmark ; lancé d'abord s'il n'existe pas")
    p.add_argument("--out", default="results/equipe2_recuit_resultats.xlsx")
    p.add_argument("--out-algo", default="results/par_algorithme/equipe2_annealing.xlsx")
    a = p.parse_args()
    if not Path(a.csv).exists():
        print(f"{a.csv} n'existe pas : lancement du benchmark (quelques minutes)")
        lancer_benchmark(a.csv, a.data, a.optimums)
    lignes = lire_csv(a.csv)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out_algo).parent.mkdir(parents=True, exist_ok=True)
    ecrire_classeur(lignes, gloutons(a.data), a.out)
    ecrire_classeur_algorithme(lignes, a.out_algo)
    print(f"{len(lignes)} lignes lues dans {a.csv}\nExcel : {a.out}\nExcel par algorithme : {a.out_algo}")


if __name__ == "__main__":
    main()
