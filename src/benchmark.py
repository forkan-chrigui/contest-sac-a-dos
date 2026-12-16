"""Script de benchmark de l'équipe 1.

Lance un algorithme (équipe 2 ou 3) sur les instances du dossier data/, avec
les répétitions du protocole (PROTOCOLE.md), puis écrit :
  - un fichier CSV au format de la section 7 de INTERFACE.md ;
  - un fichier JSON d'historique de convergence par instance, dans
    results/history/.

Exemple (depuis la racine du dépôt) :
    python -m src.benchmark --algo src.tabu:run --name tabu --team 2 \
        --mode single --param tenure=10 --out results/tabu.csv

Modes :
    single : métaheuristique à solution unique (5 départs x 10 répétitions)
    det    : algorithme déterministe avec départ (une ligne par départ)
    ga     : algorithme génétique (x0 = None, 10 répétitions)
    greedy : glouton (x0 = None, une seule ligne par instance)

Option --depart glouton : les modes single et det partent de la solution du
glouton par ratio (un seul départ) au lieu de 5 solutions aléatoires. Cela permet
de comparer à départ égal avec AG-3 et AG-4. Exemple :
    python -m src.benchmark --algo src.tabu:run --name tabu_glouton --team 2 \
        --mode single --depart glouton --out results/tabu_glouton.csv
"""
import argparse
import csv
import importlib
import json
import time
from pathlib import Path

from src.greedy import glouton_ratio
from src.knapsack import gain, is_feasible, read_instance, starting_solutions

COLONNES = [
    "team", "algorithm", "variant", "family", "instance", "n", "run_id",
    "seed", "start_id", "params", "best_gain", "optimum", "gap_pct",
    "is_optimal", "feasible", "time_to_best_s", "time_total_s",
    "evaluations", "max_evals",
]


def charger_optimums(chemin):
    """Lit data/optimums.csv (colonnes : instance, optimum)."""
    optimums = {}
    with open(chemin, newline="", encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            optimums[ligne["instance"].strip()] = int(float(ligne["optimum"]))
    return optimums


def lister_instances(dossier, filtre=""):
    """Liste triée des fichiers .kp (l'ordre est toujours le même)."""
    chemins = sorted(Path(dossier).rglob("*.kp"))
    return [c for c in chemins if filtre in c.as_posix()]


def charger_fonction(spec):
    """'src.tabu:run' -> la fonction run du module src.tabu."""
    module, _, nom = spec.partition(":")
    return getattr(importlib.import_module(module), nom or "run")


def famille(inst):
    """Famille de l'instance : premier morceau du nom."""
    return inst.name.split("_")[0]


def plan_executions(mode, starts, runs):
    """Liste des (start_id, run_id, seed) à lancer pour une instance."""
    if mode == "single":
        return [(s, r, r) for s in range(starts) for r in range(runs)]
    if mode == "det":
        return [(s, 0, 0) for s in range(starts)]
    if mode == "ga":
        return [(None, r, r) for r in range(runs)]
    if mode == "greedy":
        return [(None, 0, 0)]
    raise ValueError(f"mode inconnu : {mode}")


def executer_une(fonction, inst, x0, seed, max_evals, params):
    """Lance une exécution et contrôle ce que l'algorithme renvoie."""
    debut = time.perf_counter()
    res = fonction(inst, x0, seed, max_evals, **params)
    duree = time.perf_counter() - debut

    x = res["best_x"]
    admissible = bool(is_feasible(inst, x))
    gain_reel = int(gain(inst, x))          # on ne fait pas confiance au résultat
    avertissements = []
    if gain_reel != int(res["best_gain"]):
        avertissements.append(
            f"best_gain annoncé {res['best_gain']} mais recalculé {gain_reel}")
    evaluations = int(res["evaluations"])
    if evaluations > max_evals:
        avertissements.append(
            f"budget dépassé : {evaluations} évaluations pour {max_evals}")
    if not admissible:
        avertissements.append("solution inadmissible renvoyée")
    return {
        "gain": gain_reel,
        "feasible": admissible,
        "time_to_best_s": float(res.get("time_to_best_s", 0.0)),
        "time_total_s": float(res.get("time_total_s", duree)),
        "evaluations": evaluations,
        "history": [[int(e), int(g)] for e, g in res.get("history", [])],
    }, avertissements


def benchmark(fonction, chemins, optimums, *, team, algorithm, out_csv,
              variant="", mode="single", params=None, runs=10, starts=5,
              budget_factor=100, max_evals=None, start_seed=0,
              out_history=None, depart="aleatoire"):
    """Lance l'algorithme sur toutes les instances. Renvoie (nb_lignes, avertissements)."""
    params = params or {}
    instances = [read_instance(c) for c in chemins]

    manquants = [i.name for i in instances if i.name not in optimums]
    if manquants:
        raise ValueError("optimum manquant dans optimums.csv pour : "
                         + ", ".join(manquants))

    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    if out_history:
        Path(out_history).mkdir(parents=True, exist_ok=True)

    tous_avertissements = []
    nb_lignes = 0
    params_json = json.dumps(params, sort_keys=True, separators=(",", ":"))

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=COLONNES)
        ecrivain.writeheader()

        for numero, inst in enumerate(instances, start=1):
            optimum = optimums[inst.name]
            budget = max_evals if max_evals else budget_factor * inst.n
            departs = []
            if mode in ("single", "det"):
                if depart == "glouton":
                    # un seul départ : la solution du glouton par ratio
                    # (le même départ que AG-3 et AG-4)
                    departs = [glouton_ratio(inst)]
                else:
                    departs = starting_solutions(inst, starts, start_seed)

            historiques = []
            nb_departs = 1 if depart == "glouton" else starts
            for start_id, run_id, seed in plan_executions(mode, nb_departs, runs):
                x0 = None if start_id is None else departs[start_id].copy()
                resultat, avert = executer_une(fonction, inst, x0, seed,
                                               budget, params)
                for a in avert:
                    tous_avertissements.append(
                        f"{inst.name} (start {start_id}, run {run_id}) : {a}")

                if resultat["gain"] > optimum:
                    tous_avertissements.append(
                        f"{inst.name} (start {start_id}, run {run_id}) : "
                        f"gain {resultat['gain']} > optimum {optimum} "
                        "(erreur dans l'algorithme ou dans optimums.csv)")
                gap = 100.0 * (optimum - resultat["gain"]) / optimum
                ecrivain.writerow({
                    "team": team, "algorithm": algorithm, "variant": variant,
                    "family": famille(inst), "instance": inst.name,
                    "n": inst.n, "run_id": run_id, "seed": seed,
                    "start_id": "" if start_id is None else start_id,
                    "params": params_json,
                    "best_gain": resultat["gain"], "optimum": optimum,
                    "gap_pct": round(gap, 6),
                    "is_optimal": int(resultat["gain"] == optimum),
                    "feasible": int(resultat["feasible"]),
                    "time_to_best_s": round(resultat["time_to_best_s"], 6),
                    "time_total_s": round(resultat["time_total_s"], 6),
                    "evaluations": resultat["evaluations"],
                    "max_evals": budget,
                })
                nb_lignes += 1
                historiques.append({
                    "start_id": start_id, "run_id": run_id,
                    "history": resultat["history"],
                })
            f.flush()

            if out_history:
                nom = (f"{algorithm}__{variant}__{inst.name}.json" if variant
                       else f"{algorithm}__{inst.name}.json")
                contenu = {"algorithm": algorithm, "variant": variant,
                           "instance": inst.name, "max_evals": budget,
                           "runs": historiques}
                with open(Path(out_history) / nom, "w", encoding="utf-8") as h:
                    json.dump(contenu, h)
            print(f"[{numero}/{len(instances)}] {inst.name} : terminé")

    return nb_lignes, tous_avertissements


def lire_params(liste):
    """['tenure=10', 'prob=0.02'] -> {'tenure': 10, 'prob': 0.02}."""
    params = {}
    for element in liste:
        nom, _, valeur = element.partition("=")
        try:
            params[nom] = json.loads(valeur)
        except json.JSONDecodeError:
            params[nom] = valeur
    return params


def main(argv=None):
    p = argparse.ArgumentParser(description="Benchmark de l'équipe 1")
    p.add_argument("--algo", required=True, help="module:fonction, par ex. src.tabu:run")
    p.add_argument("--name", required=True, help="nom de l'algorithme (colonne algorithm)")
    p.add_argument("--team", type=int, required=True, choices=[2, 3])
    p.add_argument("--variant", default="")
    p.add_argument("--mode", choices=["single", "det", "ga", "greedy"], default="single")
    p.add_argument("--param", action="append", default=[], metavar="NOM=VALEUR",
                   help="paramètre de l'algorithme, répétable")
    p.add_argument("--data", default="data")
    p.add_argument("--optimums", default="data/optimums.csv")
    p.add_argument("--filter", default="", help="ne garde que les chemins qui contiennent ce texte")
    p.add_argument("--runs", type=int, default=10)
    p.add_argument("--starts", type=int, default=5)
    p.add_argument("--budget-factor", type=int, default=100)
    p.add_argument("--max-evals", type=int, default=None)
    p.add_argument("--start-seed", type=int, default=0)
    p.add_argument("--out", default=None)
    p.add_argument("--history-dir", default="results/history")
    p.add_argument("--depart", choices=["aleatoire", "glouton"], default="aleatoire",
                   help="point de départ des algorithmes à solution unique "
                        "(glouton : un seul départ, la solution du glouton par ratio)")
    a = p.parse_args(argv)

    sortie = a.out or (f"results/{a.name}__{a.variant}.csv" if a.variant
                       else f"results/{a.name}.csv")
    chemins = lister_instances(a.data, a.filter)
    if not chemins:
        raise SystemExit(f"Aucune instance .kp trouvée dans {a.data}")

    nb, avert = benchmark(
        charger_fonction(a.algo), chemins, charger_optimums(a.optimums),
        team=a.team, algorithm=a.name, variant=a.variant, mode=a.mode,
        params=lire_params(a.param), runs=a.runs, starts=a.starts,
        budget_factor=a.budget_factor, max_evals=a.max_evals,
        start_seed=a.start_seed, out_csv=sortie, out_history=a.history_dir,
        depart=a.depart)

    print(f"{nb} lignes écrites dans {sortie}")
    if avert:
        print(f"{len(avert)} avertissement(s) :")
        for ligne in avert[:20]:
            print("  -", ligne)
    else:
        print("Aucun avertissement.")


if __name__ == "__main__":
    main()
