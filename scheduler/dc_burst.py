"""Module Diviser pour Régner : sous-tableau de somme maximale.

Version D&C : O(T log T)   -   Version Kadane (DP) : O(T)
Les deux renvoient (start_idx, end_idx, max_sum).
"""


def _max_crossing(a, lo, mid, hi):
    """Meilleur sous-tableau qui traverse le milieu : scan linéaire O(n)."""
    s, left_best, left_idx = 0.0, float("-inf"), mid
    for i in range(mid, lo - 1, -1):
        s += a[i]
        if s > left_best:
            left_best, left_idx = s, i
    s, right_best, right_idx = 0.0, float("-inf"), mid + 1
    for j in range(mid + 1, hi + 1):
        s += a[j]
        if s > right_best:
            right_best, right_idx = s, j
    return left_idx, right_idx, left_best + right_best


def _dc(a, lo, hi):
    if lo == hi:
        return lo, hi, a[lo]
    mid = (lo + hi) // 2
    left = _dc(a, lo, mid)                   # meilleur à gauche
    right = _dc(a, mid + 1, hi)              # meilleur à droite
    cross = _max_crossing(a, lo, mid, hi)    # meilleur à cheval
    return max(left, right, cross, key=lambda r: r[2])


def max_subarray_dc(a):
    if not a:
        raise ValueError("Tableau de deltas CPU vide")
    return _dc(a, 0, len(a) - 1)


def kadane(a):
    """Version linéaire : on garde la meilleure somme qui se termine en i."""
    if not a:
        raise ValueError("Tableau de deltas CPU vide")
    cur, cur_start = a[0], 0
    best = (0, 0, a[0])
    for i in range(1, len(a)):
        if cur < 0:
            cur, cur_start = a[i], i         # repartir de zéro
        else:
            cur += a[i]
        if cur > best[2]:
            best = (cur_start, i, cur)
    return best


def brute_force(a):
    """Vérificateur O(T^2) pour les tests."""
    best = (0, 0, a[0])
    for i in range(len(a)):
        s = 0.0
        for j in range(i, len(a)):
            s += a[j]
            if s > best[2]:
                best = (i, j, s)
    return best
