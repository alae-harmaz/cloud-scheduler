"""Module Programmation Dynamique : Weighted Interval Scheduling.

1. Trier par heure de fin f1 <= f2 <= ... <= fn          O(n log n)
2. p(i) = plus grand j < i tel que f_j <= s_i            O(log n) chacun
3. dp[i] = max(dp[i-1], revenue[i] + dp[p(i)])           O(n)
4. Backtracking pour retrouver les réservations           O(n)
Total : O(n log n).  Avec une recherche linéaire de p(i) : O(n^2).
"""
from itertools import combinations


def last_compatible(finishes, start, hi):
    """Recherche binaire écrite à la main.  O(log n).

    finishes est trié.  Renvoie combien de réservations, parmi les hi premières,
    finissent <= start : c'est exactement l'indice p(i) (0 si aucune).
    """
    lo = 0
    while lo < hi:
        mid = (lo + hi) // 2
        if finishes[mid] <= start:
            lo = mid + 1                    # mid est compatible : chercher à droite
        else:
            hi = mid                        # mid finit trop tard : chercher à gauche
    return lo


def compute_p(jobs, use_binary=True):
    finishes = [j[2] for j in jobs]
    n = len(jobs)
    p = [0] * (n + 1)                       # indices 1..n, 0 = "aucun"
    for i in range(1, n + 1):
        s = jobs[i - 1][1]
        if use_binary:
            p[i] = last_compatible(finishes, s, i - 1)
        else:
            best = 0
            for j in range(1, i):            # balayage complet : O(n) par job
                if finishes[j - 1] <= s:
                    best = j
            p[i] = best
    return p


def weighted_interval(bookings, use_binary=True):
    jobs = sorted(bookings, key=lambda b: b[2])
    n = len(jobs)
    p = compute_p(jobs, use_binary)

    dp = [0.0] * (n + 1)
    for i in range(1, n + 1):
        dp[i] = max(dp[i - 1], jobs[i - 1][3] + dp[p[i]])

    selected = []
    i = n
    while i > 0:
        if jobs[i - 1][3] + dp[p[i]] >= dp[i - 1]:
            selected.append(jobs[i - 1])     # on prend le job i
            i = p[i]
        else:
            i -= 1                           # on le saute
    selected.reverse()
    return {"revenue": dp[n], "selected": selected, "count": len(selected),
            "dp": dp, "p": p, "jobs_sorted": jobs}


def brute_force(bookings):
    """Vérificateur exhaustif O(2^n · n) pour les petits tests (n <= 15)."""
    best = 0.0
    for k in range(len(bookings) + 1):
        for subset in combinations(bookings, k):
            s = sorted(subset, key=lambda b: b[2])
            if all(s[i][1] >= s[i - 1][2] for i in range(1, len(s))):
                best = max(best, sum(b[3] for b in s))
    return best
