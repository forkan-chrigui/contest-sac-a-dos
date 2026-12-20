"""Mouvements et voisinage pour le sac a dos 0-1 (equipe 2).

Definitions du cours (Chap. 2) :
  - Mouvement : operation elementaire qui permet de passer d'une solution a une
    solution voisine (modification de la valeur d'une variable, ou echange des
    valeurs de deux variables).
  - Voisinage V(S) : ensemble des solutions voisines de S, c'est-a-dire
    accessibles par UN seul mouvement.
Pour le sac a dos on utilise deux types de mouvements :
  - Type 1, le flip : inverser un objet (1 -> 0 ou 0 -> 1), une inversion a la fois ;
  - Type 2, l'echange : retirer un objet du sac et en ajouter un autre.
Un voisin qui depasse la capacite n'est pas admissible : il est ecarte (le "X" du cours).

Structures utilisees :
  - une solution x est une liste de 0 et de 1 (un vecteur NumPy marche aussi) ;
  - un mouvement est un tuple : ("flip", i) ou ("echange", i, j) ;
  - un voisin est un tuple (mouvement, valeur_du_voisin) ;
  - V(S) est une liste de voisins. La valeur d'un voisin est calculee a partir de celle
    de S (calcul incremental), sans reconstruire la solution.

Fonctions principales :
    flip(x, i)                  -> copie de x avec le bit i inverse
    voisins(inst, x)            -> liste des solutions voisines ADMISSIBLES (par flip)
    mutation(inst, x, rng, k=1) -> mutation de k flips (pour l'equipe 3)
Alias pour INTERFACE.md (section 5) : neighbors, mutate.

Aucune fonction ne modifie x en place.
"""


# ---------- Valeur et poids d'une solution ----------
def profit(x, p):
    """Gain total de la solution x."""
    total = 0
    for i in range(len(x)):
        if x[i] == 1:
            total += p[i]
    return total


def poids(x, w):
    """Poids total de la solution x."""
    total = 0
    for i in range(len(x)):
        if x[i] == 1:
            total += w[i]
    return total


# ---------- Mouvements ----------
def flip(x, i):
    """Retourne une COPIE de x avec l'objet i change (0->1 ou 1->0)."""
    y = x.copy()
    y[i] = 1 - y[i]
    return y


def echange(x, i, j):
    """Retourne une COPIE de x ou l'objet i (dans le sac) est retire et l'objet j (hors du sac) ajoute."""
    y = x.copy()
    y[i] = 0
    y[j] = 1
    return y


def appliquer(x, mouvement):
    """Applique un mouvement ("flip", i) ou ("echange", i, j) et retourne la solution voisine."""
    if mouvement[0] == "flip":
        return flip(x, mouvement[1])
    return echange(x, mouvement[1], mouvement[2])


# ---------- Construction du voisinage V(S) ----------
def voisinage_flip(inst, x):
    """V(S) avec le mouvement flip : une inversion a la fois.

    Retourne la liste des voisins admissibles sous la forme (mouvement, valeur_du_voisin),
    dans l'ordre des objets.
    """
    p, w, c = inst.p.tolist(), inst.w.tolist(), inst.c
    valeur = profit(x, p)
    charge = poids(x, w)
    V = []
    for i in range(inst.n):
        if x[i] == 0:
            nouvelle_charge = charge + w[i]
            nouvelle_valeur = valeur + p[i]
        else:
            nouvelle_charge = charge - w[i]
            nouvelle_valeur = valeur - p[i]
        if nouvelle_charge <= c:                       # sinon : X, voisin non admissible
            V.append((("flip", i), nouvelle_valeur))
    return V


def voisinage_echange(inst, x):
    """V(S) avec le mouvement echange : retirer i (dans le sac), ajouter j (hors du sac).

    Meme forme de resultat que voisinage_flip, dans l'ordre (i, j).
    """
    p, w, c = inst.p.tolist(), inst.w.tolist(), inst.c
    valeur = profit(x, p)
    charge = poids(x, w)
    V = []
    for i in range(inst.n):
        if x[i] == 1:
            for j in range(inst.n):
                if x[j] == 0 and charge - w[i] + w[j] <= c:
                    V.append((("echange", i, j), valeur - p[i] + p[j]))
    return V


def voisins(inst, x):
    """Liste de toutes les solutions voisines admissibles de x (une solution par flip)."""
    return [appliquer(x, mouvement) for mouvement, valeur in voisinage_flip(inst, x)]


def voisin_aleatoire(inst, x, rng):
    """Un voisin admissible au hasard. Retourne None s'il n'y en a aucun."""
    V = voisinage_flip(inst, x)
    if len(V) == 0:
        return None
    mouvement, valeur = V[int(rng.integers(len(V)))]
    return appliquer(x, mouvement)


def mutation(inst, x, rng, k=1):
    """Inverse k objets distincts tires au hasard.

    Le resultat peut depasser la capacite : l'equipe 3 appelle ensuite
    repair(inst, y) du socle commun si besoin.
    """
    k = max(0, min(k, inst.n))
    y = x.copy()
    if k > 0:
        for i in rng.choice(inst.n, size=k, replace=False):
            y[i] = 1 - y[i]
    return y


# Alias avec les noms de INTERFACE.md (utilises par l'equipe 3)
neighbors = voisins
mutate = mutation


# ======================================================================
# AJOUT : temps d'execution de la construction du voisinage V(S)
# (le code ci-dessus n'est pas modifie)
# ======================================================================
import time as _time


def voisinage_avec_temps(inst, x, type_mouvement="flip"):
    """Construit V(S) et mesure le temps d'execution de la construction.

    type_mouvement : "flip" ou "echange".
    Retourne (V, temps_ms).
    """
    construire = voisinage_flip if type_mouvement == "flip" else voisinage_echange
    debut = _time.perf_counter()
    V = construire(inst, x)
    return V, (_time.perf_counter() - debut) * 1000
