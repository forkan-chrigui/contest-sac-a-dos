"""Socle commun - fonctions d'évaluation (Équipe 1, tâche M3 : Sarra Ben Aribia).

Conventions communes :
    p : np.ndarray (n,)  profits
    w : np.ndarray (n,)  poids
    c : capacité (scalaire)
    x : np.ndarray (n,)  vecteur binaire (0/1), x[i] = 1 si l'objet i est choisi
"""
import numpy as np


def _as_solution(x, n=None):
    """Convertit x en vecteur numpy 1D et vérifie qu'il est binaire."""
    x = np.asarray(x)
    if x.ndim != 1:
        raise ValueError("x doit être un vecteur 1D")
    if n is not None and x.shape[0] != n:
        raise ValueError(f"x doit avoir {n} éléments, reçu {x.shape[0]}")
    if not np.all((x == 0) | (x == 1)):
        raise ValueError("x doit être binaire (0/1)")
    return x.astype(np.int64)


def total_weight(x, w):
    """Poids total des objets sélectionnés : sum(w_i * x_i)."""
    w = np.asarray(w)
    x = _as_solution(x, w.shape[0])
    return int(np.dot(x, w))


def gain(x, p):
    """Profit total des objets sélectionnés : sum(p_i * x_i)."""
    p = np.asarray(p)
    x = _as_solution(x, p.shape[0])
    return int(np.dot(x, p))


def is_feasible(x, w, c):
    """True si le poids total ne dépasse pas la capacité c."""
    return total_weight(x, w) <= c


def repair(x, p, w, c, refill=False):
    """Rend x admissible. Retourne une NOUVELLE solution (x n'est pas modifié).

    Phase 1 (suppression) : tant que le poids > c, on retire l'objet
    sélectionné de plus faible ratio p/w (le moins rentable).
    Phase 2 (optionnelle, refill=True) : on ajoute, par ratio décroissant,
    les objets qui rentrent encore.
    Une solution déjà admissible est renvoyée inchangée si refill=False.
    """
    p = np.asarray(p)
    w = np.asarray(w)
    y = _as_solution(x, w.shape[0]).copy()

    # ratio p/w ; les objets de poids 0 ont un ratio infini (jamais retirés utilement)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(w > 0, p / np.where(w > 0, w, 1), np.inf)

    load = int(np.dot(y, w))
    if load > c:
        selected = np.flatnonzero(y)
        # du moins rentable au plus rentable (tri stable => résultat déterministe)
        for i in selected[np.argsort(ratio[selected], kind="stable")]:
            if load <= c:
                break
            if w[i] > 0:
                y[i] = 0
                load -= int(w[i])

    if refill:
        free = np.flatnonzero(y == 0)
        for i in free[np.argsort(-ratio[free], kind="stable")]:
            if load + int(w[i]) <= c:
                y[i] = 1
                load += int(w[i])
    return y
