"""Module Diviser pour Régner (2) : agrégation et classement de la télémétrie.

1. Agréger les logs par serveur                          O(N)
2. Classer les S serveurs par tri fusion (Merge Sort)    O(S log S)
Le tri fusion est écrit à la main, sans sorted().
"""

CRITERIA = ("total", "avg", "peak")


def _merge(left, right, key):
    """Fusionne deux listes déjà triées (ordre décroissant) en O(n)."""
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) >= key(right[j]):    # >= : à égalité, la gauche passe -> tri stable
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])                     # une des deux listes est vide :
    out.extend(right[j:])                    # on recopie le reste de l'autre
    return out


def merge_sort(items, key=lambda x: x):
    """Tri fusion décroissant : T(n) = 2T(n/2) + O(n) = O(n log n)."""
    if len(items) <= 1:                      # cas de base : déjà trié
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key)      # trier la moitié gauche
    right = merge_sort(items[mid:], key)     # trier la moitié droite
    return _merge(left, right, key)          # fusionner


def aggregate(logs):
    """logs = [(timestamp, server_id, cpu_load)] -> une ligne par serveur.  O(N)."""
    stats = {}
    for _, server, load in logs:
        if server not in stats:
            stats[server] = {"server": server, "count": 0, "total": 0, "peak": load}
        s = stats[server]
        s["count"] += 1
        s["total"] += load
        s["peak"] = max(s["peak"], load)
    for s in stats.values():
        s["avg"] = s["total"] / s["count"]
    return list(stats.values())


def rank_servers(logs, by="total"):
    """Classe les serveurs du plus chargé au moins chargé."""
    if by not in CRITERIA:
        raise ValueError(f"Critère inconnu : {by}")
    return merge_sort(aggregate(logs), key=lambda s: s[by])
