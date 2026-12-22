"""Suite de benchmarks : temps mesuré vs complexité théorique.

Lancer :  python main.py bench          (complet, ~1-2 min)
          python main.py bench --quick  (rapide)
Sorties : bench/results/*.png  +  bench/results/results.md
(--quick écrit dans bench/results_quick/ pour ne pas écraser les vraies mesures)
"""
import gc
import math
import os
import time
import tracemalloc

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scheduler import dag_ops, greedy, dp_interval, dc_burst, telemetry, generator

OUT = os.path.join(os.path.dirname(__file__), "results")


def measure(fn, *args, repeat=3):
    best = float("inf")
    gc.collect()
    gc.disable()                      # le ramasse-miettes fausse les mesures
    try:
        for _ in range(repeat):
            t0 = time.perf_counter()
            fn(*args)
            best = min(best, time.perf_counter() - t0)
    finally:
        gc.enable()
    return best * 1000                                   # ms


def peak_memory(fn, *args):
    tracemalloc.start()
    fn(*args)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1e6                                    # MB


def fit(xs, ys, f):
    """Constante c qui minimise sum (y - c f(x))^2  -> courbe théorique c·f(n)."""
    fx = [f(x) for x in xs]
    c = sum(y * v for y, v in zip(ys, fx)) / sum(v * v for v in fx)
    return [c * v for v in fx]


def slope(xs, ys):
    """Pente en log-log : ~1 pour O(n), ~1.1 pour O(n log n), ~2 pour O(n^2)."""
    lx = [math.log(x) for x in xs]
    ly = [math.log(max(y, 1e-6)) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print(f"   -> {path}")


def md_table(cols, rows):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def run(quick=False):
    global OUT
    OUT = os.path.join(os.path.dirname(__file__), "results_quick" if quick else "results")
    os.makedirs(OUT, exist_ok=True)
    report = ["# Résultats des benchmarks\n"]

    # ------------------------------------------------------------ 1. DAG O(V+E)
    print("\n[1/6] DAG : Kahn + chemin critique ...")
    Vs = [1000, 5000, 10000] if quick else [1000, 5000, 10000, 25000, 50000, 100000]
    xs, ts, mems, rows = [], [], [], []
    for V in Vs:
        tasks = generator.gen_dag(V, seed=V)
        E = sum(len(t["deps"]) for t in tasks.values())
        t = measure(dag_ops.critical_path, tasks, repeat=3)
        m = peak_memory(dag_ops.critical_path, tasks)
        xs.append(V + E); ts.append(t); mems.append(m)
        rows.append((V, E, V + E, f"{t:.1f}", f"{1e3 * t / (V + E):.3f}", f"{m:.1f}"))
        print(f"   V={V:>7}  E={E:>7}  {t:8.1f} ms")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(xs, ts, "o-", label="mesuré")
    ax.plot(xs, fit(xs, ts, lambda n: n), "--", label="théorique c·(V+E)")
    ax.set_xlabel("V + E"); ax.set_ylabel("temps (ms)")
    ax.set_title(f"DAG : Kahn + CPM  —  pente log-log = {slope(xs, ts):.2f} (≈1 → linéaire)")
    ax.legend(); ax.grid(alpha=.3)
    save(fig, "bench_dag.png")
    report += ["## 1. DAG — Kahn + chemin critique, O(V+E)\n",
               md_table(["V", "E", "V+E", "temps (ms)", "µs par (V+E)", "pic mémoire (MB)"], rows),
               f"\nPente log-log : **{slope(xs, ts):.2f}** (1 = linéaire)\n"]

    # ------------------------------------------- 2. DP binaire vs linéaire
    print("\n[2/6] DP : p(i) par recherche binaire vs balayage linéaire ...")
    nb = [100, 1000, 5000, 10000] if quick else [100, 500, 1000, 2000, 3000, 4000, 5000, 10000, 25000, 50000, 100000]
    nl = [100, 500, 1000, 2000] if quick else [100, 500, 1000, 2000, 3000, 4000]
    tb = [measure(dp_interval.weighted_interval, generator.gen_bookings(n, seed=n), True,
                  repeat=1 if n > 20000 else 3) for n in nb]
    tl = [measure(dp_interval.weighted_interval, generator.gen_bookings(n, seed=n), False,
                  repeat=1) for n in nl]
    for n, t in zip(nb, tb):
        print(f"   binaire  n={n:>7}  {t:9.1f} ms")
    for n, t in zip(nl, tl):
        print(f"   linéaire n={n:>7}  {t:9.1f} ms")
    common = [n for n in nl if n in nb]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.loglog(nb, tb, "o-", label="recherche binaire  O(n log n)")
    ax.loglog(nl, tl, "s-", label="balayage linéaire  O(n²)")
    ax.loglog(nb, fit(nb, tb, lambda n: n * math.log2(n)), "--", alpha=.6, label="c·n log n")
    ax.loglog(nl, fit(nl, tl, lambda n: n * n), ":", alpha=.6, label="c·n²")
    ax.set_xlabel("n (réservations)"); ax.set_ylabel("temps (ms)")
    ax.set_title("Weighted Interval Scheduling : calcul de p(i)")
    ax.legend(); ax.grid(alpha=.3, which="both")
    save(fig, "bench_dp.png")
    rows = []
    for n in sorted(set(nb) | set(nl)):
        b = f"{tb[nb.index(n)]:.1f}" if n in nb else "—"
        l = f"{tl[nl.index(n)]:.1f}" if n in nl else "—"
        sp = f"×{tl[nl.index(n)] / tb[nb.index(n)]:.0f}" if n in common else ""
        rows.append((n, b, l, sp))
    mem = peak_memory(dp_interval.weighted_interval, generator.gen_bookings(nb[-1], seed=1))
    report += ["## 2. DP — recherche binaire O(n log n) vs linéaire O(n²)\n",
               md_table(["n", "binaire (ms)", "linéaire (ms)", "accélération"], rows),
               f"\nPentes log-log : binaire **{slope(nb, tb):.2f}**, linéaire **{slope(nl, tl):.2f}** "
               f"(≈2 → quadratique). Pic mémoire DP à n={nb[-1]} : {mem:.1f} MB\n"]

    # --------------------------------------------- 3. Greedy vs DP (revenu)
    print("\n[3/6] Greedy (activity selection) vs DP : revenu perdu ...")
    rows = []
    for n in ([100, 1000, 10000] if quick else [100, 1000, 10000, 50000]):
        b = generator.gen_bookings(n, seed=n + 1)
        g = greedy.activity_selection(b)
        d = dp_interval.weighted_interval(b)
        loss = 100 * (d["revenue"] - g["revenue"]) / d["revenue"]
        rows.append((n, g["count"], f"{g['revenue']:,.0f}", d["count"],
                     f"{d['revenue']:,.0f}", f"{loss:.1f} %"))
        print(f"   n={n:>6}  greedy ${g['revenue']:>10,.0f}  DP ${d['revenue']:>10,.0f}  perte {loss:.1f}%")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    labels = [str(r[0]) for r in rows]
    gv = [float(r[2].replace(",", "")) for r in rows]
    dv = [float(r[4].replace(",", "")) for r in rows]
    x = range(len(rows))
    ax.bar([i - .2 for i in x], gv, .4, label="Greedy (max nombre)")
    ax.bar([i + .2 for i in x], dv, .4, label="DP (max revenu)")
    for i, r in enumerate(rows):
        ax.text(i, dv[i] * 1.02, f"-{r[5]}", ha="center", fontsize=9, color="#d62728")
    ax.set_xticks(list(x)); ax.set_xticklabels(labels); ax.set_yscale("log")
    ax.set_xlabel("n (réservations)"); ax.set_ylabel("revenu ($, échelle log)")
    ax.set_title("Revenu perdu quand on ignore les prix")
    ax.legend(); ax.grid(alpha=.3, axis="y")
    save(fig, "bench_greedy_vs_dp.png")
    report += ["## 3. Greedy vs DP — revenu perdu\n",
               md_table(["n", "greedy : nb", "greedy : revenu $", "DP : nb", "DP : revenu $",
                         "revenu perdu"], rows), ""]

    # ----------------------------------------------- 4. SJF vs FCFS vs LJF
    print("\n[4/6] SJF vs FCFS vs LJF ...")
    rows = []
    for n in [100, 1000, 10000]:
        jobs = generator.gen_batch(n, seed=n)
        w = {p: greedy.schedule_batch(jobs, p)["avg_wait"] for p in greedy.POLICIES}
        rows.append((n, f"{w['SJF']:,.0f}", f"{w['FCFS']:,.0f}", f"{w['LJF']:,.0f}",
                     f"{100 * (1 - w['SJF'] / w['FCFS']):.0f} %"))
    report += ["## 4. Greedy batch — temps d'attente moyen (ms)\n",
               md_table(["n", "SJF", "FCFS", "LJF", "gain SJF vs FCFS"], rows), ""]
    print("   " + " | ".join(str(c) for c in rows[-1]))

    # ------------------------------------------------- 5. D&C vs Kadane
    print("\n[5/6] Max subarray : D&C vs Kadane ...")
    Ts = [1000, 10000, 50000, 100000] if quick else [1000, 10000, 50000, 100000, 250000, 500000]
    td, tk, rows = [], [], []
    for T in Ts:
        a = generator.gen_deltas(T, seed=T)
        r = 1 if T > 100000 else 3
        d = measure(dc_burst.max_subarray_dc, a, repeat=r)
        k = measure(dc_burst.kadane, a, repeat=r)
        assert dc_burst.max_subarray_dc(a)[2] == dc_burst.kadane(a)[2]
        td.append(d); tk.append(k)
        rows.append((T, f"{d:.1f}", f"{k:.1f}", f"×{d / k:.1f}"))
        print(f"   T={T:>7}  D&C {d:8.1f} ms   Kadane {k:7.1f} ms")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(Ts, td, "o-", label="Diviser pour régner  O(T log T)")
    ax.plot(Ts, tk, "s-", label="Kadane  O(T)")
    ax.plot(Ts, fit(Ts, td, lambda n: n * math.log2(n)), "--", alpha=.6, label="c·T log T")
    ax.plot(Ts, fit(Ts, tk, lambda n: n), ":", alpha=.6, label="c·T")
    ax.set_xlabel("T (mesures CPU)"); ax.set_ylabel("temps (ms)")
    ax.set_title("Pic de charge : D&C vs Kadane")
    ax.legend(); ax.grid(alpha=.3)
    save(fig, "bench_burst.png")
    report += ["## 5. Max subarray — D&C vs Kadane\n",
               md_table(["T", "D&C (ms)", "Kadane (ms)", "Kadane plus rapide de"], rows),
               "\nLes deux algorithmes renvoient la même somme maximale sur toutes les tailles.\n"]

    # ------------------------------------------------- 6. Tri fusion O(n log n)
    print("\n[6/6] Télémétrie : tri fusion ...")
    ns = [1000, 10000, 50000] if quick else [1000, 10000, 50000, 100000, 250000, 500000]
    tm, rows = [], []
    for n in ns:
        loads = generator.gen_deltas(n, seed=n)
        t = measure(telemetry.merge_sort, loads, repeat=1 if n > 100000 else 3)
        assert telemetry.merge_sort(loads) == sorted(loads, reverse=True)
        tm.append(t)
        rows.append((n, f"{t:.1f}", f"{1e6 * t / (n * math.log2(n)):.0f}"))
        print(f"   n={n:>7}  tri fusion {t:8.1f} ms")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(ns, tm, "o-", label="tri fusion mesuré")
    ax.plot(ns, fit(ns, tm, lambda n: n * math.log2(n)), "--", label="théorique c·n log n")
    ax.set_xlabel("n (éléments à classer)"); ax.set_ylabel("temps (ms)")
    ax.set_title("Tri fusion : temps mesuré et courbe théorique")
    ax.legend(); ax.grid(alpha=.3)
    save(fig, "bench_sort.png")
    report += ["## 6. Tri fusion — O(n log n)\n",
               md_table(["n", "temps (ms)", "ns par n·log2(n)"], rows),
               "\nLa dernière colonne reste presque constante : le temps suit bien n log n.\n"]

    path = os.path.join(OUT, "results.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(report))
    print(f"\n   Rapport des mesures : {path}")
