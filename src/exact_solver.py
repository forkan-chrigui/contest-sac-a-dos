"""Solveur exact : calcul de l'optimum de chaque instance.

Deux méthodes exactes, qui se contrôlent mutuellement :
  - PyKP (branch and bound), lancé dans un processus avec une limite de temps :
    sur les familles StronglyCorrelated et SubsetSum, le B&B de PyKP peut
    dépasser plusieurs minutes même pour n = 100 ;
  - programmation dynamique en O(n*c) vectorisée avec NumPy : exacte et rapide
    (quelques secondes pour n = 1000), elle donne l'optimum quand PyKP expire.
PyKP et la DP ne sont utilisés QUE pour calculer les optimums (règle du projet).
Ce module n'est jamais importé par les métaheuristiques des équipes 2 et 3.

Utilisation (depuis la racine du dépôt) :

    python -m src.exact_solver                  # toutes les instances de data/
    python -m src.exact_solver data/SubsetSum   # un sous-dossier seulement

Sorties :
    data/optimums.csv              colonnes : instance, optimum   (format INTERFACE.md)
    results/optimums_detail.csv    instance, n, capacity, optimum, method, pykp_status, pykp_time_s, dp_time_s
"""

from __future__ import annotations

import csv
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np
from pykp.knapsack import Item, Knapsack

from src.knapsack import Instance, read_instance

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OPTIMUMS_CSV = DATA_DIR / "optimums.csv"
DETAIL_CSV = ROOT / "results" / "optimums_detail.csv"

# Limite de temps accordée à PyKP par instance (secondes).
PYKP_TIMEOUT_S = 60


def solve_pykp(inst: Instance) -> int:
    """Optimum par PyKP (branch and bound). Peut être très long."""
    items = [Item(value=int(p), weight=int(w)) for p, w in zip(inst.p, inst.w)]
    knapsack = Knapsack(items=items, capacity=int(inst.c))
    optimal_nodes = knapsack.solve(method="branch_and_bound")
    return int(optimal_nodes[0].value)


def _pykp_worker(inst: Instance, queue) -> None:
    t0 = time.perf_counter()
    value = solve_pykp(inst)
    queue.put((value, time.perf_counter() - t0))


def solve_pykp_timeout(inst: Instance, timeout_s: float):
    """PyKP avec limite de temps. Renvoie (optimum ou None, temps, statut)."""
    queue = mp.Queue()
    proc = mp.Process(target=_pykp_worker, args=(inst, queue))
    t0 = time.perf_counter()
    proc.start()
    proc.join(timeout_s)
    if proc.is_alive():
        proc.terminate()
        proc.join()
        return None, time.perf_counter() - t0, "timeout"
    if queue.empty():
        return None, time.perf_counter() - t0, "error"
    value, elapsed = queue.get()
    return value, elapsed, "ok"


def dp_optimum(inst: Instance) -> int:
    """Optimum par programmation dynamique (exact), O(n*c) en temps, O(c) en mémoire."""
    best = np.zeros(inst.c + 1, dtype=np.int64)
    for p, w in zip(inst.p, inst.w):
        p, w = int(p), int(w)
        if w > inst.c:
            continue
        best[w:] = np.maximum(best[w:], best[: inst.c + 1 - w] + p)
    return int(best[inst.c])


def find_instances(folder: Path) -> list[Path]:
    return sorted(Path(folder).rglob("*.kp"))


def compute_optimums(folder: Path = DATA_DIR, timeout_s: float = PYKP_TIMEOUT_S) -> list[dict]:
    rows = []
    for path in find_instances(folder):
        inst = read_instance(path)

        t0 = time.perf_counter()
        dp = dp_optimum(inst)
        dp_time = time.perf_counter() - t0

        pykp, pykp_time, status = solve_pykp_timeout(inst, timeout_s)

        if status == "ok" and pykp != dp:
            raise RuntimeError(f"{inst.name} : PyKP={pykp} mais DP={dp}")

        rows.append(
            {
                "instance": inst.name,
                "n": inst.n,
                "capacity": inst.c,
                "optimum": dp,
                "method": "pykp+dp" if status == "ok" else "dp",
                "pykp_status": status,
                "pykp_time_s": round(pykp_time, 3),
                "dp_time_s": round(dp_time, 3),
            }
        )
        print(f"{inst.name:50s} optimum={dp:>9d}  dp={dp_time:6.2f}s  pykp={status} ({pykp_time:.1f}s)", flush=True)
    return rows


def write_csvs(rows: list[dict]) -> None:
    OPTIMUMS_CSV.parent.mkdir(parents=True, exist_ok=True)
    DETAIL_CSV.parent.mkdir(parents=True, exist_ok=True)

    with open(OPTIMUMS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["instance", "optimum"])
        for r in rows:
            writer.writerow([r["instance"], r["optimum"]])

    fields = ["instance", "n", "capacity", "optimum", "method", "pykp_status", "pykp_time_s", "dp_time_s"]
    with open(DETAIL_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str]) -> None:
    folder = Path(argv[1]) if len(argv) > 1 else DATA_DIR
    timeout_s = float(argv[2]) if len(argv) > 2 else PYKP_TIMEOUT_S
    rows = compute_optimums(folder, timeout_s)
    if not rows:
        print(f"Aucune instance .kp trouvée dans {folder}")
        return
    if folder.resolve() == DATA_DIR.resolve():
        write_csvs(rows)
        print(f"\n{len(rows)} instances -> {OPTIMUMS_CSV} et {DETAIL_CSV}")
    else:
        print("\n(Dossier partiel : CSV non écrits. Lance sans argument pour tout écrire.)")


if __name__ == "__main__":
    main(sys.argv)