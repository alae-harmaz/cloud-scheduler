"""Benchmarks empiriques : temps mesures vs complexites theoriques.

    python main.py bench          # tailles du sujet (~10 a 40 s selon la machine)
    python main.py bench --quick  # tailles reduites (~2 a 5 s)

Ecrit results/*.csv et results/*.png (si matplotlib est installe).
"""
import gc
import os
import random
import sys
import time

sys.setrecursionlimit(10000)

from scheduler import burst, dag, greedy, weighted_interval as wis
from scheduler import generator as gen
from scheduler.io_utils import write_csv

RES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")

# palette (validee daltonisme) : bleu = methode efficace, orange = methode naive
BLEU, ORANGE, GRIS, ENCRE, ENCRE2 = "#257de0", "#f47230", "#9a9a9a", "#191919", "#666666"


def mesure(f, *args, repet=3):
    """Meilleur temps (ms) sur `repet` executions."""
    best = float("inf")
    gc.collect()
    gc.disable()          # comme timeit : le ramasse-miettes ne fausse pas la mesure
    try:
        for _ in range(repet):
            t0 = time.perf_counter()
            f(*args)
            best = min(best, time.perf_counter() - t0)
    finally:
        gc.enable()
    return best * 1000


def ajuste(xs, ys, g):
    """Coefficient c tel que y ~ c * g(x) (moindres carres sans constante)."""
    num = sum(y * g(x) for x, y in zip(xs, ys))
    den = sum(g(x) ** 2 for x in xs)
    return num / den


def bench_dag(tailles):
    lignes = []
    for n in tailles:
        d, deps = gen.random_dag(n, seed=n)
        e = sum(len(v) for v in deps.values())
        ms = mesure(dag.critical_path, d, deps, repet=3)
        lignes.append([n, e, n + e, round(ms, 3)])
        print(f"  DAG     V = {n:>7}  E = {e:>7}  V+E = {n + e:>8}  {ms:9.2f} ms")
    write_csv(os.path.join(RES, "bench_dag.csv"), ["V", "E", "V_plus_E", "temps_ms"], lignes)
    return lignes


def bench_wis(tailles, max_lineaire):
    lignes = []
    for n in tailles:
        jobs = gen.random_bookings(n, seed=n)
        t_bin = mesure(wis.weighted_interval, jobs, True, repet=3)
        t_lin = mesure(wis.weighted_interval, jobs, False, repet=1) if n <= max_lineaire else None
        lignes.append([n, round(t_bin, 3), "" if t_lin is None else round(t_lin, 3)])
        lin = "        -" if t_lin is None else f"{t_lin:9.2f}"
        print(f"  WIS     n = {n:>7}  binaire {t_bin:9.2f} ms   lineaire {lin} ms")
    write_csv(os.path.join(RES, "bench_wis.csv"), ["n", "binaire_ms", "lineaire_ms"], lignes)
    return lignes


def bench_gap(tailles, seeds=5):
    lignes = []
    for n in tailles:
        pertes, nb_g, nb_dp = [], [], []
        for s in range(seeds):
            jobs = gen.random_bookings(n, seed=1000 * s + n)
            best, choisis = wis.weighted_interval(jobs)
            g, g_rev = greedy.activity_selection(jobs)
            pertes.append(100 * (best - g_rev) / best)
            nb_g.append(len(g))
            nb_dp.append(len(choisis))
        m = sum(pertes) / seeds
        lignes.append([n, round(m, 2), round(min(pertes), 2), round(max(pertes), 2),
                       round(sum(nb_g) / seeds, 1), round(sum(nb_dp) / seeds, 1)])
        print(f"  Ecart   n = {n:>7}  revenu perdu par le glouton : {m:5.1f} %  "
              f"(glouton {sum(nb_g) / seeds:.0f} jobs, PD {sum(nb_dp) / seeds:.0f} jobs)")
    write_csv(os.path.join(RES, "bench_gap.csv"),
              ["n", "perte_moy_pct", "perte_min_pct", "perte_max_pct", "jobs_glouton", "jobs_pd"], lignes)
    return lignes


def bench_sjf(n, seeds=10):
    tot = {"FCFS": 0.0, "SJF": 0.0, "LJF": 0.0}
    for s in range(seeds):
        jobs = gen.random_batch_jobs(n, seed=s, max_arrival=n * 60)
        for nom, f in (("FCFS", greedy.fcfs), ("SJF", greedy.sjf), ("LJF", greedy.ljf)):
            tot[nom] += f(jobs)[1] / seeds
    for nom, v in tot.items():
        print(f"  Batch   {nom:<5} attente moyenne = {v:9.1f} ms  (n = {n}, {seeds} tirages)")
    write_csv(os.path.join(RES, "bench_sjf.csv"), ["politique", "attente_moy_ms"],
              [[k, round(v, 2)] for k, v in tot.items()])
    return tot


def bench_burst(tailles):
    lignes = []
    for t in tailles:
        a = gen.random_cpu_deltas(t, seed=t)
        r = 3 if t <= 100000 else 1
        t_dc = mesure(burst.max_subarray_dc, a, repet=r)
        t_k = mesure(burst.kadane, a, repet=3)
        assert abs(burst.max_subarray_dc(a)[2] - burst.kadane(a)[2]) < 1e-6
        lignes.append([t, round(t_dc, 3), round(t_k, 3)])
        print(f"  Pic     T = {t:>7}  D&C {t_dc:9.2f} ms   Kadane {t_k:8.2f} ms   ratio x{t_dc / t_k:4.1f}")
    write_csv(os.path.join(RES, "bench_burst.csv"), ["T", "dc_ms", "kadane_ms"], lignes)
    return lignes


# ------------------------------------------------------------------ graphiques
def _style(ax, titre, sous_titre, xl, yl):
    ax.set_title(titre, loc="left", fontsize=13, fontweight="bold", color=ENCRE, pad=22)
    ax.text(0, 1.02, sous_titre, transform=ax.transAxes, fontsize=9.5, color=ENCRE2)
    ax.set_xlabel(xl, color=ENCRE2, fontsize=10)
    ax.set_ylabel(yl, color=ENCRE2, fontsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#c8c8c8")
    ax.tick_params(colors=ENCRE2, labelsize=9)
    ax.grid(axis="y", color="#ececec", linewidth=0.8)
    ax.set_axisbelow(True)


def _milliers(ax, axe="x"):
    from matplotlib.ticker import FuncFormatter
    fmt = FuncFormatter(lambda v, _: f"{int(v):,}".replace(",", " "))
    (ax.xaxis if axe == "x" else ax.yaxis).set_major_formatter(fmt)


def graphiques(r_dag, r_wis, r_gap, r_sjf, r_burst):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("  (matplotlib absent : graphiques ignores, CSV ecrits dans results/)")
        return
    plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 150})

    # 1. DAG : temps vs V + E
    xs = [r[2] for r in r_dag]
    ys = [r[3] for r in r_dag]
    c = ajuste(xs, ys, lambda x: x)
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    xx = [0, max(xs) * 1.03]
    ax.plot(xx, [c * x for x in xx], "--", color=GRIS, lw=1.5, label="O(V + E) ajusté")
    ax.plot(xs, ys, "o-", color=BLEU, lw=2, ms=7, mec="white", mew=1.5, label="mesuré")
    ax.annotate(f"{ys[-1]:.0f} ms", (xs[-1], ys[-1]), textcoords="offset points", xytext=(-8, 8),
                ha="right", fontsize=9, color=ENCRE)
    _style(ax, "Le chemin critique croît quasi linéairement avec V + E",
           "Kahn + dates au plus tôt + marges, DAG aléatoires (≈ 3 dépendances par tâche)",
           "taille du graphe V + E", "temps (ms)")
    _milliers(ax)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig_dag_scaling.png"))
    plt.close(fig)

    # 2. WIS : recherche binaire vs lineaire
    ns = [r[0] for r in r_wis]
    tb = [r[1] for r in r_wis]
    nl = [r[0] for r in r_wis if r[2] != ""]
    tl = [r[2] for r in r_wis if r[2] != ""]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.plot(nl, tl, "o-", color=ORANGE, lw=2, ms=7, mec="white", mew=1.5, label="p(i) par parcours linéaire, O(n²)")
    ax.plot(ns, tb, "o-", color=BLEU, lw=2, ms=7, mec="white", mew=1.5, label="p(i) par recherche binaire, O(n log n)")
    ax.annotate(f"{tl[-1]:,.0f} ms".replace(",", " "), (nl[-1], tl[-1]), textcoords="offset points",
                xytext=(-8, 0), ha="right", va="center", fontsize=9, color=ENCRE)
    ax.annotate(f"{tb[-1]:,.0f} ms".replace(",", " "), (ns[-1], tb[-1]), textcoords="offset points",
                xytext=(0, 10), ha="center", fontsize=9, color=ENCRE)
    _style(ax, "La recherche binaire rend la PD quasi linéaire",
           "Weighted Interval Scheduling, temps total (tri + p(i) + dp + remontée)",
           "nombre de réservations n", "temps (ms)")
    _milliers(ax)
    _milliers(ax, "y")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig_wis_binary_vs_linear.png"))
    plt.close(fig)

    # 3. Ecart de revenu glouton vs PD
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    lab = [f"{r[0]:,}".replace(",", " ") for r in r_gap]
    vals = [r[1] for r in r_gap]
    bars = ax.bar(lab, vals, color=BLEU, width=0.5)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.1f} %", ha="center", fontsize=10, color=ENCRE)
    _style(ax, f"Le glouton perd environ {sum(vals) / len(vals):.0f} % du revenu optimal",
           "Sélection d'activités (nb max de jobs) vs PD pondérée, moyenne sur 5 tirages",
           "nombre de réservations n", "revenu perdu (%)")
    ax.set_ylim(0, max(vals) * 1.25)
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig_greedy_vs_dp.png"))
    plt.close(fig)

    # 4. SJF vs FCFS vs LJF
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    noms = list(r_sjf)
    v = [r_sjf[k] for k in noms]
    cols = [BLEU if k == "SJF" else GRIS for k in noms]
    bars = ax.bar(noms, v, color=cols, width=0.5)
    for b, x in zip(bars, v):
        ax.text(b.get_x() + b.get_width() / 2, x + max(v) * 0.02, f"{x:,.0f} ms".replace(",", " "),
                ha="center", fontsize=10, color=ENCRE)
    gain = 100 * (r_sjf["FCFS"] - r_sjf["SJF"]) / r_sjf["FCFS"]
    _style(ax, f"SJF réduit l'attente moyenne de {gain:.0f} % par rapport à FCFS",
           "Jobs batch non préemptifs avec dates d'arrivée, n = 2 000, 10 tirages",
           "politique d'ordonnancement", "attente moyenne (ms)")
    _milliers(ax, "y")
    ax.set_ylim(0, max(v) * 1.18)
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig_sjf.png"))
    plt.close(fig)

    # 5. D&C vs Kadane
    ts = [r[0] for r in r_burst]
    td = [r[1] for r in r_burst]
    tk = [r[2] for r in r_burst]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.plot(ts, td, "o-", color=ORANGE, lw=2, ms=7, mec="white", mew=1.5, label="Diviser pour Régner, O(T log T)")
    ax.plot(ts, tk, "o-", color=BLEU, lw=2, ms=7, mec="white", mew=1.5, label="Kadane, O(T)")
    ax.annotate(f"{td[-1]:,.0f} ms".replace(",", " "), (ts[-1], td[-1]), textcoords="offset points",
                xytext=(-8, 0), ha="right", va="center", fontsize=9, color=ENCRE)
    ax.annotate(f"{tk[-1]:,.0f} ms".replace(",", " "), (ts[-1], tk[-1]), textcoords="offset points",
                xytext=(0, 10), ha="center", fontsize=9, color=ENCRE)
    _style(ax, f"Kadane est {td[-1] / tk[-1]:.0f} fois plus rapide à T = {ts[-1]:,}".replace(",", " "),
           "Même intervalle trouvé par les deux méthodes (vérifié à chaque taille)",
           "nombre de mesures T", "temps (ms)")
    _milliers(ax)
    _milliers(ax, "y")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig_dc_vs_kadane.png"))
    plt.close(fig)
    print(f"  graphiques ecrits dans {RES}")


def run_all(quick=False):
    os.makedirs(RES, exist_ok=True)
    random.seed(0)
    if quick:
        t_dag, t_wis, max_lin = [1000, 5000, 10000, 20000], [100, 1000, 2000, 5000], 2000
        t_gap, t_burst = [100, 1000, 5000], [10000, 50000, 100000]
    else:
        t_dag = [1000, 10000, 25000, 50000, 100000]
        t_wis, max_lin = [100, 1000, 2500, 5000, 10000, 25000, 50000], 10000
        t_gap = [100, 1000, 10000, 50000]
        t_burst = [10000, 50000, 100000, 250000, 500000]
    t0 = time.perf_counter()
    print("Benchmarks (" + ("rapide" if quick else "complet") + ")")
    r_dag = bench_dag(t_dag)
    r_wis = bench_wis(t_wis, max_lin)
    r_gap = bench_gap(t_gap)
    r_sjf = bench_sjf(2000)
    r_burst = bench_burst(t_burst)
    graphiques(r_dag, r_wis, r_gap, r_sjf, r_burst)
    print(f"Termine en {time.perf_counter() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    run_all(quick="--quick" in sys.argv)
