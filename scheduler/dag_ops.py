"""Module Graphes : tri topologique de Kahn, détection de cycle,
méthode du chemin critique (CPM).  Complexité totale : O(V + E).
"""
from collections import deque


class CycleError(Exception):
    """Levée quand le graphe de dépendances contient un cycle (deadlock)."""

    def __init__(self, cycle):
        self.cycle = cycle
        super().__init__("Cycle de dépendances détecté : " + " -> ".join(cycle))


def build_graph(tasks):
    """Liste d'adjacence u -> [v] + tableau des degrés entrants."""
    adj = {t: [] for t in tasks}
    indeg = {t: 0 for t in tasks}
    for v, info in tasks.items():
        for u in info["deps"]:
            if u not in tasks:
                raise ValueError(f"La tâche '{v}' dépend de '{u}' qui n'existe pas")
            adj[u].append(v)
            indeg[v] += 1
    return adj, indeg


def find_cycle(tasks, remaining):
    """Retrouve un cycle exact parmi les tâches que Kahn n'a pas pu traiter.

    Chaque tâche restante a au moins un prédécesseur lui aussi restant.
    En remontant les prédécesseurs, on finit forcément par revenir sur
    une tâche déjà vue : c'est le cycle.  O(V).
    """
    remaining = set(remaining)
    start = next(iter(sorted(remaining)))
    seen_at = {}
    path = []
    node = start
    while node not in seen_at:
        seen_at[node] = len(path)
        path.append(node)
        node = next(u for u in tasks[node]["deps"] if u in remaining)
    cycle = path[seen_at[node]:]
    cycle.reverse()                 # remettre dans le sens u -> v
    return cycle + [cycle[0]]


def topological_sort(tasks):
    """Algorithme de Kahn (BFS sur les degrés entrants).  O(V + E)."""
    adj, indeg = build_graph(tasks)
    queue = deque(sorted(t for t, d in indeg.items() if d == 0))
    order = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    if len(order) < len(tasks):
        remaining = [t for t in tasks if indeg[t] > 0]
        raise CycleError(find_cycle(tasks, remaining))
    return order, adj


def critical_path(tasks):
    """Calcule EST, makespan, chemin critique et marge (slack) de chaque tâche.

    EST[v] = max(EST[u] + duration[u]) sur les arcs (u, v)
    makespan = max(EST[v] + duration[v])
    """
    order, adj = topological_sort(tasks)
    dur = {t: tasks[t]["duration"] for t in tasks}

    est = {t: 0 for t in tasks}
    pred = {t: None for t in tasks}
    for u in order:
        for v in adj[u]:
            # "pred[v] is None" : garde aussi les prédécesseurs de durée 0
            if pred[v] is None or est[u] + dur[u] > est[v]:
                est[v] = est[u] + dur[u]
                pred[v] = u

    eft = {t: est[t] + dur[t] for t in tasks}
    last = max(reversed(order), key=lambda t: eft[t])    # à égalité : la plus en aval
    makespan = eft[last]

    path = []
    node = last
    while node is not None:
        path.append(node)
        node = pred[node]
    path.reverse()

    # Passe arrière : date de fin au plus tard -> marge de chaque tâche
    lft = {t: makespan for t in tasks}
    for u in reversed(order):
        for v in adj[u]:
            lft[u] = min(lft[u], lft[v] - dur[v])
    slack = {t: lft[t] - eft[t] for t in tasks}

    return {
        "order": order,
        "est": est,
        "eft": eft,
        "slack": slack,
        "makespan": makespan,
        "critical_path": path,
        "edges": sum(len(v) for v in adj.values()),
    }
