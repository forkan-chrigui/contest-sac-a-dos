"""Programmation dynamique de contrôle (équipe 1).

Calcule l'optimum exact d'une instance du sac à dos 0-1, sans PyKP.
Elle sert à vérifier le fichier data/optimums.csv.

Idée : on construit un tableau dp de taille c + 1.
    dp[j] = meilleur profit possible avec un poids total <= j.
On ajoute les objets un par un. Pour chaque capacité j, deux choix :
    - ne pas prendre l'objet : on garde dp[j] ;
    - le prendre : on gagne son profit p, mais il reste j - w de place,
      donc on obtient dp[j - w] + p.
On garde le meilleur des deux. À la fin, dp[c] est l'optimum.
"""
import numpy as np


def dp_optimum(inst):
    c = inst.c
    dp = np.zeros(c + 1, dtype=np.int64)       # au départ : aucun objet, profit 0

    for i in range(inst.n):
        p = int(inst.p[i])
        w = int(inst.w[i])
        if w > c:
            continue                           # trop lourd : jamais pris

        ancien = dp.copy()                     # l'état avant cet objet
        # pour toute capacité j >= w : max(sans l'objet, avec l'objet)
        dp[w:] = np.maximum(ancien[w:], ancien[:c + 1 - w] + p)

    return int(dp[c])