"""Générateur de jeux de données synthétiques.

- DAG acyclique garanti : on n'ajoute que des arcs u -> v avec u < v.
- Option inject_cycle : ajoute volontairement un cycle pour les tests.
"""
import csv
import os
import random


def gen_dag(V, avg_deps=3, inject_cycle=False, seed=None):
    rng = random.Random(seed)
    names = [f"T{i:05d}" for i in range(V)]
    deps = {i: set() for i in range(V)}
    for v in range(1, V):
        k = min(v, rng.randint(0, 2 * avg_deps))
        lo = max(0, v - 50)                 # dépendances "proches" -> DAG profond
        for u in rng.sample(range(lo, v), min(k, v - lo)):
            deps[v].add(u)
    if inject_cycle and V >= 3:
        a, b, c = sorted(rng.sample(range(V), 3))
        deps[b].add(a)
        deps[c].add(b)
        deps[a].add(c)                      # arc arrière c -> a : cycle a->b->c->a
    return {names[v]: {"duration": rng.randint(10, 500),
                       "deps": [names[u] for u in sorted(deps[v])]}
            for v in range(V)}


def gen_bookings(n, seed=None):
    rng = random.Random(seed)
    horizon = max(100, n * 4)
    out = []
    for i in range(n):
        s = rng.randint(0, horizon)
        e = s + rng.randint(1, 40)
        out.append((f"J{i:05d}", s, e, rng.randint(10, 1000)))
    return out


def gen_batch(n, seed=None):
    rng = random.Random(seed)
    return [(f"B{i:05d}", rng.randint(5, 2000)) for i in range(n)]


def gen_deltas(T, seed=None):
    """Bruit aléatoire + un pic de charge 'caché' pour que le résultat ait du sens."""
    rng = random.Random(seed)
    a = [rng.randint(-60, 50) for _ in range(T)]
    if T >= 20:
        length = max(5, T // 20)
        start = rng.randint(0, T - length)
        for i in range(start, start + length):
            a[i] += rng.randint(20, 80)
    return a


def gen_telemetry(n, servers=None, seed=None):
    """n logs (timestamp, serveur, charge CPU en %) venant de plusieurs serveurs."""
    rng = random.Random(seed)
    servers = servers or max(5, n // 50)
    base = [rng.randint(10, 80) for _ in range(servers)]    # charge habituelle
    out = []
    for t in range(n):
        s = rng.randrange(servers)
        out.append((t, f"srv-{s:04d}", min(100, max(0, base[s] + rng.randint(-10, 20)))))
    return out


# --------------------------------------------------------------- écriture CSV
def write_dag(tasks, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "duration_ms", "dependencies"])
        for t, info in tasks.items():
            w.writerow([t, info["duration"], ";".join(info["deps"])])


def write_rows(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow(r if isinstance(r, (list, tuple)) else [r])


def generate_all(out_dir="data", seed=42):
    os.makedirs(out_dir, exist_ok=True)
    sizes = {"small": 100, "medium": 1000, "large": 10000, "xlarge": 50000}
    for label, n in sizes.items():
        write_dag(gen_dag(n, seed=seed), os.path.join(out_dir, f"dag_{label}.csv"))
        write_rows(os.path.join(out_dir, f"bookings_{label}.csv"),
                   ["job_id", "start_time", "end_time", "revenue_usd"],
                   gen_bookings(n, seed=seed))
        write_rows(os.path.join(out_dir, f"batch_{label}.csv"),
                   ["job_id", "duration_ms"], gen_batch(n, seed=seed))
        write_rows(os.path.join(out_dir, f"cpu_deltas_{label}.csv"),
                   ["delta"], gen_deltas(n * 10, seed=seed))
        write_rows(os.path.join(out_dir, f"telemetry_{label}.csv"),
                   ["timestamp", "server_id", "cpu_load"], gen_telemetry(n, seed=seed))
    write_dag(gen_dag(30, inject_cycle=True, seed=seed),
              os.path.join(out_dir, "dag_cyclic.csv"))
    return sorted(os.listdir(out_dir))


def generate_cyclic(V, out_dir="data", seed=42):
    """Un seul DAG de V tâches avec un cycle injecté exprès (option --cycle)."""
    if V < 3:
        raise ValueError("--cycle demande au moins 3 tâches")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"dag_cycle_{V}.csv")
    write_dag(gen_dag(V, inject_cycle=True, seed=seed), path)
    return path
