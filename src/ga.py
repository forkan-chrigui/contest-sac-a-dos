"""
=======================================================================
 ALGORITHME GÉNÉTIQUE – PROBLÈME DU SAC À DOS 0-1 (ÉQUIPE 3)
=======================================================================

Code officiel de l'équipe 3 (src/ga.py), écrit dans un style Python
volontairement simple :
  - des listes Python (pas de calcul avec des tableaux NumPy) ;
  - des boucles "for" et "while" simples (pas de lambda, pas de compréhension) ;
  - une fonction = une petite tâche ;
  - des commentaires partout.

1. PROBLÈME TRAITÉ
  - n objets : l'objet i a une valeur p[i] et un poids w[i] ;
  - un sac de capacité c ;
  - une SOLUTION est une liste de 0 et de 1 : x[i] = 1 si l'objet i est pris ;
  - une solution est ADMISSIBLE si son poids total est <= c ;
  - le but : la plus grande valeur totale possible.

2. PRINCIPE DE L'ALGORITHME GÉNÉTIQUE (inspiré de la sélection naturelle)
  1. On crée une POPULATION de solutions de départ.
  2. On répète :
       a. on choisit 2 PARENTS (les bonnes solutions ont plus de chances) ;
       b. on fabrique 2 ENFANTS en mélangeant les parents (CROISEMENT) ;
       c. on change un objet au hasard (MUTATION) ;
       d. si le sac est trop lourd, on enlève des objets (RÉPARATION) ;
       e. on garde les meilleures solutions (parents + enfants).
  3. On s'arrête quand le budget d'évaluations est épuisé.

3. RÈGLES DU PROJET (INTERFACE.md / PROTOCOLE.md)
  - la fonction principale s'appelle run(inst, x0, seed, max_evals, **params) ;
  - le hasard vient d'un générateur rng = np.random.default_rng(seed)
    (on n'utilise pas le module "random") -> les résultats sont reproductibles ;
  - budget : au plus max_evals évaluations ; la population de départ compte,
    la réparation ne compte pas.

4. INTÉGRATION
Ce fichier est dans le dossier src/ du dépôt du groupe 1.
Il utilise le travail des autres équipes (on ne le réécrit pas) :
  - équipe 1 : random_solution (solution au hasard qui est admissible) ;
  - équipe 2 : greedy_ratio, greedy_profit, greedy_weight (gloutons) et
               mutate (mutation = inverser un objet).
"""

import time                                   # pour mesurer le temps

import numpy as np                            # seulement pour le générateur au hasard
                                              # et pour rendre la solution finale

from src.greedy import greedy_profit, greedy_ratio, greedy_weight   # équipe 2
from src.knapsack import random_solution                            # équipe 1
from src.neighborhood import mutate                                 # équipe 2


# =====================================================================
# 1. FONCTIONS UTILITAIRES
# =====================================================================

def tirer_un_entier(rng, n):
    """Tire un nombre ENTIER au hasard entre 0 et n-1."""
    return int(rng.integers(n))


def tirer_un_decimal(rng):
    """Tire un nombre DÉCIMAL au hasard entre 0 et 1 (1 exclu)."""
    return float(rng.random())


def calculer_gain(p, x):
    """Valeur totale d'une solution : on additionne p[i] des objets pris."""
    gain = 0
    for i in range(len(x)):
        if x[i] == 1:                 # l'objet i est dans le sac
            gain = gain + p[i]
    return gain


def calculer_poids(w, x):
    """Poids total d'une solution : on additionne w[i] des objets pris."""
    poids = 0
    for i in range(len(x)):
        if x[i] == 1:                 # l'objet i est dans le sac
            poids = poids + w[i]
    return poids


def ordre_du_pire_au_meilleur(p, w):
    """Classe les objets du MOINS rentable au PLUS rentable.
    Rentabilité = ratio valeur / poids.
    Renvoie la liste des numéros d'objets dans cet ordre.
    Exemple : ratios 5, 2, 9  ->  [1, 0, 2]  (l'objet 1 est le moins rentable)."""
    liste = []
    for i in range(len(p)):
        poids = w[i]
        if poids < 1:                 # sécurité : on ne divise jamais par 0
            poids = 1
        ratio = p[i] / poids
        liste.append((ratio, i))      # on garde le numéro i avec le ratio
    liste.sort()                      # tri du plus petit ratio au plus grand
    ordre = []
    for ratio, i in liste:
        ordre.append(i)               # on ne garde que les numéros
    return ordre


# =====================================================================
# 2. RÉPARATION DES SOLUTIONS
# Responsable : Farah
# Si le sac est trop lourd, on retire des objets jusqu'à ce qu'il passe.
# Règle de l'équipe 3 : on retire d'abord sur les CÔTÉS, pas dans le
# CENTRE (le centre = le segment échangé par le croisement à deux points).
# =====================================================================

def reparer(w, c, x, ordre_mauvais, a=0, b=0):
    """w : poids   c : capacité   x : solution à réparer
    ordre_mauvais : objets du moins rentable au plus rentable
    a, b : le centre = cases a, a+1, ..., b-1   (a = b = 0 -> pas de centre)
    Renvoie une solution admissible (l'original x n'est pas modifié)."""
    poids = calculer_poids(w, x)
    if poids <= c:                    # le sac passe déjà : rien à faire
        return x

    x = list(x)                       # on travaille sur une COPIE

    # 1er passage : on enlève les objets les moins rentables, sauf dans le centre
    for i in ordre_mauvais:
        if poids <= c:                # le sac passe maintenant : on arrête
            break
        if x[i] == 1:                 # l'objet est dans le sac...
            dans_le_centre = (i >= a and i < b)
            if not dans_le_centre:    # ...et il n'est pas dans le centre
                x[i] = 0              # on l'enlève
                poids = poids - w[i]

    # 2e passage (seulement si c'est encore trop lourd) : on enlève partout
    for i in ordre_mauvais:
        if poids <= c:
            break
        if x[i] == 1:
            x[i] = 0
            poids = poids - w[i]

    return x


# =====================================================================
# 3. INITIALISATION DE LA POPULATION
# Responsable : Chada
# =====================================================================

def init_aleatoire(inst, taille, rng):
    """Crée 'taille' solutions au hasard.
    random_solution (groupe 1) met les objets dans un ordre au hasard et
    les ajoute tant qu'ils rentrent -> chaque solution est admissible."""
    population = []
    for k in range(taille):
        x = random_solution(inst, rng)        # tableau NumPy
        population.append(x.tolist())         # on le transforme en liste
    return population


def init_hybride(inst, taille, rng):
    """Les 3 gloutons de l'équipe 2 + le reste de la population au hasard.
    Avec une population de 50 : 3 solutions gloutonnes + 47 au hasard."""
    gloutons = [
        greedy_ratio(inst),           # tri par valeur / poids décroissant
        greedy_profit(inst),          # tri par valeur décroissante
        greedy_weight(inst),          # tri par poids croissant
    ]
    population = []
    for g in gloutons:
        if len(population) < taille:  # sécurité si la population est très petite
            population.append(g.tolist())
    # on complète avec des solutions au hasard
    reste = taille - len(population)
    population = population + init_aleatoire(inst, reste, rng)
    return population


def creer_population(depart, inst, taille, rng):
    """depart = "aleatoire" ou "hybride"."""
    if depart == "hybride":
        return init_hybride(inst, taille, rng)
    return init_aleatoire(inst, taille, rng)


# =====================================================================
# 4. SÉLECTION DES PARENTS
# Responsable : Fadoua
# Chaque fonction renvoie l'INDEX d'un parent dans la population.
# vals = la liste des valeurs (gains) de la population.
# =====================================================================

def choisir_roulette(vals, rng):
    """Roulette : plus une solution est bonne, plus elle a de chances.
    Exemple : valeurs 7, 4, 3 -> total 14.
    On tire un nombre entre 0 et 14 :
      de 0 à 7 -> solution 0 (50 %), de 7 à 11 -> solution 1, de 11 à 14 -> solution 2."""
    # 1) on calcule le total des valeurs
    total = 0
    for v in vals:
        total = total + v
    # cas rare : tout vaut 0 -> on choisit au hasard
    if total <= 0:
        return tirer_un_entier(rng, len(vals))
    # 2) on tire un point au hasard entre 0 et total
    point = tirer_un_decimal(rng) * total
    # 3) on avance dans la liste en additionnant, jusqu'à dépasser le point
    cumul = 0
    for i in range(len(vals)):
        cumul = cumul + vals[i]
        if cumul > point:
            return i
    return len(vals) - 1              # sécurité (ne devrait pas arriver)


def choisir_tournoi(vals, rng, k=3):
    """Tournoi : on tire k solutions au hasard, la MEILLEURE gagne."""
    meilleur = tirer_un_entier(rng, len(vals))        # 1er candidat
    for essai in range(k - 1):                        # k-1 autres candidats
        candidat = tirer_un_entier(rng, len(vals))
        if vals[candidat] > vals[meilleur]:           # le candidat est meilleur
            meilleur = candidat
    return meilleur


def preparer_restes(vals, rng):
    """Sélection par RESTES (utilisée dans la variante AG-5).
    On construit un "panier" de numéros de solutions.
    Exemple : valeurs 7, 4, 3 -> moyenne 4,67
      solution 0 : 7 / 4,67 = 1,5 -> 1 place sûre dans le panier + reste 0,5
      solution 1 : 4 / 4,67 = 0,86 -> 0 place sûre + reste 0,86
      solution 2 : 3 / 4,67 = 0,64 -> 0 place sûre + reste 0,64
    Les places qui manquent sont tirées avec une roulette sur les restes."""
    # 1) la moyenne des valeurs
    total = 0
    for v in vals:
        total = total + v
    moyenne = total / len(vals)

    panier = []
    # cas rare : tout vaut 0 -> chaque solution a une place
    if moyenne <= 0:
        for i in range(len(vals)):
            panier.append(i)
        return panier

    # 2) places sûres (partie entière) et restes (partie après la virgule)
    restes = []
    for i in range(len(vals)):
        nb = vals[i] / moyenne
        partie_entiere = int(nb)
        for k in range(partie_entiere):
            panier.append(i)                  # une place sûre
        restes.append(nb - partie_entiere)    # le reste

    # 3) on complète le panier avec une roulette sur les restes
    while len(panier) < len(vals):
        panier.append(choisir_roulette(restes, rng))
    return panier


def choisir_parent(methode, vals, panier, rng):
    """Choisit le numéro d'un parent. methode = "roulette", "tournoi" ou "restes"."""
    if methode == "roulette":
        return choisir_roulette(vals, rng)
    if methode == "tournoi":
        return choisir_tournoi(vals, rng, 3)
    # "restes" : on tire une place au hasard dans le panier
    return panier[tirer_un_entier(rng, len(panier))]


# =====================================================================
# 5. CROISEMENT ET MUTATION
# Responsable : Farah
# =====================================================================

def croisement_deux_points(parent1, parent2, rng):
    """On coupe les parents en 2 endroits (a et b) et on ÉCHANGE le milieu.
    Exemple : parent1 = 1 1 1 1 1 ; parent2 = 0 0 0 0 0 ; a = 1 ; b = 3
              enfant1 = 1 0 0 1 1 ; enfant2 = 0 1 1 0 0
    Renvoie aussi a et b : le centre (cases a à b-1) sera protégé à la réparation."""
    n = len(parent1)
    # on tire 2 positions différentes
    a = tirer_un_entier(rng, n)
    b = tirer_un_entier(rng, n)
    while b == a:
        b = tirer_un_entier(rng, n)
    # on met la plus petite en premier
    if a > b:
        a, b = b, a
    # on construit les enfants case par case
    enfant1 = []
    enfant2 = []
    for i in range(n):
        if i >= a and i < b:                  # milieu : on échange
            enfant1.append(parent2[i])
            enfant2.append(parent1[i])
        else:                                 # côtés : on garde
            enfant1.append(parent1[i])
            enfant2.append(parent2[i])
    return enfant1, enfant2, a, b


def croisement_uniforme(parent1, parent2, rng):
    """Pour chaque objet : pile ou face (50 %).
    Pile  : enfant1 copie parent1 et enfant2 copie parent2.
    Face  : enfant1 copie parent2 et enfant2 copie parent1.
    Pas de centre à protéger -> on renvoie a = 0 et b = 0."""
    enfant1 = []
    enfant2 = []
    for i in range(len(parent1)):
        if tirer_un_decimal(rng) < 0.5:       # pile
            enfant1.append(parent1[i])
            enfant2.append(parent2[i])
        else:                                 # face
            enfant1.append(parent2[i])
            enfant2.append(parent1[i])
    return enfant1, enfant2, 0, 0


def croiser(methode, parent1, parent2, rng):
    """methode = "deux_points" ou "uniforme"."""
    if methode == "deux_points":
        return croisement_deux_points(parent1, parent2, rng)
    return croisement_uniforme(parent1, parent2, rng)


def muter(inst, x, rng):
    """Mutation : on INVERSE un objet au hasard (pris -> pas pris, ou le contraire).
    On utilise mutate() de l'équipe 2, qui travaille avec des tableaux NumPy :
    on transforme la liste, on mute, puis on revient à une liste."""
    tableau = np.array(x, dtype=np.int8)
    tableau = mutate(inst, tableau, rng, 1)   # 1 objet inversé
    return tableau.tolist()


# =====================================================================
# 6. SÉLECTION DES SURVIVANTS
# On conserve les meilleures solutions (parents et enfants).
# =====================================================================

def garder_les_meilleurs(solutions, valeurs, taille):
    """Parmi toutes les solutions, on garde les 'taille' meilleures.
    Renvoie (nouvelles solutions, nouvelles valeurs)."""
    # on fabrique des paires (-valeur, numéro).
    # Le signe moins sert à classer de la PLUS GRANDE valeur à la plus petite.
    paires = []
    for i in range(len(solutions)):
        paires.append((-valeurs[i], i))
    paires.sort()
    # on garde les 'taille' premières
    nouvelles_solutions = []
    nouvelles_valeurs = []
    for k in range(taille):
        i = paires[k][1]                      # le numéro de la solution
        nouvelles_solutions.append(solutions[i])
        nouvelles_valeurs.append(valeurs[i])
    return nouvelles_solutions, nouvelles_valeurs


# =====================================================================
# 7. ÉVALUATION ET SUIVI DU BUDGET
# Suivi du budget d'évaluations et de la meilleure solution trouvée.
# =====================================================================

def evaluer(etat, p, x, debut):
    """Calcule la valeur de x et compte UNE évaluation.
    'etat' est un petit dictionnaire qui retient :
      - le nombre d'évaluations déjà faites ;
      - la meilleure solution trouvée, sa valeur, et le temps pour la trouver ;
      - l'historique des améliorations (pour les courbes)."""
    valeur = calculer_gain(p, x)
    etat["evaluations"] = etat["evaluations"] + 1
    if valeur > etat["meilleur_gain"]:                    # nouveau record
        etat["meilleur_x"] = list(x)
        etat["meilleur_gain"] = valeur
        etat["temps_meilleur"] = time.perf_counter() - debut
        etat["historique"].append((etat["evaluations"], valeur))
    return valeur


# =====================================================================
# 8. VARIANTES DE L'ALGORITHME
# Responsable : Mohamed
# Chaque variante = (initialisation, sélection des parents, croisement).
# Les 3 méthodes de sélection (roulette, tournoi, restes) sont toutes utilisées.
# =====================================================================

VARIANTES = {
    "AG-1": ("aleatoire", "roulette", "deux_points"),
    "AG-2": ("aleatoire", "tournoi", "uniforme"),
    "AG-3": ("hybride", "roulette", "deux_points"),
    "AG-4": ("hybride", "tournoi", "uniforme"),
    # AG-5 : seule la sélection change par rapport à AG-1 (roulette -> restes),
    # ce qui permet de comparer proprement la sélection par restes.
    "AG-5": ("aleatoire", "restes", "deux_points"),
}


# =====================================================================
# 9. FONCTION PRINCIPALE
# Responsable : Mohamed
# =====================================================================

def run(inst, x0, seed, max_evals, variant="AG-3", pop_size=50,
        p_cross=0.9, p_mut=1.0):
    """Algorithme génétique.
    inst      : l'instance (inst.n, inst.c, inst.p, inst.w)
    x0        : inutile pour un AG (on passe None)
    seed      : graine du hasard (même graine -> même résultat)
    max_evals : budget = nombre maximum d'évaluations
    variant   : "AG-1", "AG-2", "AG-3", "AG-4" ou "AG-5"
    pop_size  : taille de la population (50 par défaut = réglage retenu)
    p_cross   : probabilité de croiser les 2 parents (0,9 par défaut)
    p_mut     : probabilité de muter un enfant (1.0 = toujours un objet inversé)"""
    debut = time.perf_counter()
    rng = np.random.default_rng(seed)
    depart, selection, croisement = VARIANTES[variant]

    # On transforme les tableaux NumPy en listes Python (plus simples)
    p = inst.p.tolist()               # valeurs
    w = inst.w.tolist()               # poids
    c = int(inst.c)                   # capacité

    # Les objets du moins rentable au plus rentable (sert à la réparation)
    ordre_mauvais = ordre_du_pire_au_meilleur(p, w)

    # Le "carnet de bord" de l'algorithme
    etat = {
        "evaluations": 0,
        "meilleur_x": None,
        "meilleur_gain": -1,
        "temps_meilleur": 0.0,
        "historique": [],
    }

    # --- Étape 1 : population initiale (chaque solution compte pour 1 évaluation)
    taille = max(2, min(pop_size, max_evals))
    population = creer_population(depart, inst, taille, rng)
    valeurs = []
    for x in population:
        valeurs.append(evaluer(etat, p, x, debut))

    # --- Étape 2 : boucle évolutive (1 tour de boucle = 1 génération)
    while etat["evaluations"] < max_evals:

        # Pour la sélection par "restes", on prépare le panier une fois par génération
        panier = []
        if selection == "restes":
            panier = preparer_restes(valeurs, rng)

        enfants = []                  # les enfants de cette génération
        valeurs_enfants = []

        # On fabrique des enfants jusqu'à en avoir 'taille' (ou jusqu'à la fin du budget)
        while len(enfants) < taille and etat["evaluations"] < max_evals:

            # a) choisir 2 parents
            numero1 = choisir_parent(selection, valeurs, panier, rng)
            numero2 = choisir_parent(selection, valeurs, panier, rng)
            parent1 = population[numero1]
            parent2 = population[numero2]

            # b) croisement (avec la probabilité p_cross), sinon simples copies
            if tirer_un_decimal(rng) < p_cross:
                enfant1, enfant2, a, b = croiser(croisement, parent1, parent2, rng)
            else:
                enfant1 = list(parent1)
                enfant2 = list(parent2)
                a = 0
                b = 0

            # c) pour chacun des 2 enfants : mutation, réparation, évaluation
            for enfant in [enfant1, enfant2]:
                if etat["evaluations"] >= max_evals:     # budget épuisé
                    break
                # mutation (avec la probabilité p_mut)
                if tirer_un_decimal(rng) < p_mut:
                    enfant = muter(inst, enfant, rng)
                # réparation (ne compte pas dans le budget)
                enfant = reparer(w, c, enfant, ordre_mauvais, a, b)
                # évaluation (compte pour 1)
                valeur = evaluer(etat, p, enfant, debut)
                enfants.append(enfant)
                valeurs_enfants.append(valeur)

        # Si on n'a fait aucun enfant (budget épuisé), on arrête
        if len(enfants) == 0:
            break

        # d) on garde les meilleurs parmi les parents ET les enfants
        toutes = population + enfants
        toutes_valeurs = valeurs + valeurs_enfants
        population, valeurs = garder_les_meilleurs(toutes, toutes_valeurs, taille)

    # --- Étape 3 : résultat (format défini dans INTERFACE.md)
    fin = time.perf_counter()
    return {
        "best_x": np.array(etat["meilleur_x"], dtype=np.int8),
        "best_gain": int(etat["meilleur_gain"]),
        "time_to_best_s": etat["temps_meilleur"],
        "time_total_s": fin - debut,
        "evaluations": etat["evaluations"],
        "history": etat["historique"],
    }
