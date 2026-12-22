"""Cloud Data Center Task Scheduler & Resource Optimizer - interface en ligne de commande.

Exemples :
    python main.py generate
    python main.py dag     data/demo/dag_tasks.csv --plot figures/dag.png
    python main.py dag     data/demo/dag_cyclic.csv
    python main.py batch   data/demo/batch_jobs.csv
    python main.py select  data/demo/bookings.csv
    python main.py dp      data/demo/bookings.csv --plot figures/dp.png
    python main.py compare data/demo/bookings.csv
    python main.py burst   data/demo/cpu_deltas.csv --plot figures/burst.png
    python main.py rank    data/demo/telemetry.csv --plot figures/rank.png
    python main.py demo
    python main.py bench
"""
import argparse
import os
import sys
import time

from scheduler import io_utils, dag_ops, greedy, dp_interval, dc_burst, telemetry, generator

LINE = "=" * 66


def header(title):
    print("\n" + LINE)
    print("  " + title)
    print(LINE)


def table(cols, rows, limit=None):
    rows = [[str(c) for c in r] for r in rows]
    shown = rows if limit is None else rows[:limit]
    widths = [max(len(str(c)), *(len(r[i]) for r in shown)) if shown else len(str(c))
              for i, c in enumerate(cols)]
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(sep)
    print("| " + " | ".join(str(c).ljust(w) for c, w in zip(cols, widths)) + " |")
    print(sep)
    for r in shown:
        print("| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |")
    print(sep)
    if limit is not None and len(rows) > limit:
        print(f"  ... {len(rows) - limit} lignes supplémentaires (option --show)")


def timed(fn, *args, **kw):
    t0 = time.perf_counter()
    out = fn(*args, **kw)
    return out, (time.perf_counter() - t0) * 1000


def ensure_dir(path):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)


# ------------------------------------------------------------------ commandes
def cmd_generate(a):
    header("GÉNÉRATION DES JEUX DE DONNÉES")
    if a.cycle is not None:
        path = generator.generate_cyclic(a.cycle, a.out, seed=a.seed)
        print(f"  DAG de {a.cycle} tâches avec un cycle injecté : {path}")
        print(f"  À tester avec : python main.py dag {path}")
        return
    files = generator.generate_all(a.out, seed=a.seed)
    for f in files:
        print("  ", os.path.join(a.out, f))
    print(f"\n  {len(files)} fichiers créés (seed = {a.seed}).")


def cmd_dag(a):
    header("MODULE 1 - DAG : tri topologique (Kahn) + chemin critique")
    tasks = io_utils.load_dag(a.file)
    print(f"  Fichier : {a.file}   ({len(tasks)} tâches)")
    try:
        res, ms = timed(dag_ops.critical_path, tasks)
    except dag_ops.CycleError as e:
        print("\n  [ERREUR] DEADLOCK : dépendance cyclique détectée !")
        print("  Cycle : " + " -> ".join(e.cycle))
        print("  Exécution annulée : le pipeline ne peut pas être ordonnancé.")
        return 2
    print(f"  Arcs (dépendances) : {res['edges']}   |   temps de calcul : {ms:.2f} ms\n")
    print("  Ordre topologique d'exécution :")
    order = res["order"]
    print("   ", " -> ".join(order[:a.show]) + (" -> ..." if len(order) > a.show else ""))
    print()
    rows = [(t, tasks[t]["duration"], res["est"][t], res["eft"][t], res["slack"][t],
             "CRITIQUE" if res["slack"][t] == 0 else "")
            for t in order]
    table(["Tâche", "Durée", "EST", "Fin", "Marge", ""], rows, a.show)
    print(f"\n  >>> MAKESPAN (durée minimale du pipeline) : {res['makespan']} ms")
    cp = res["critical_path"]
    if len(cp) <= 20:
        print("  >>> CHEMIN CRITIQUE : " + " -> ".join(cp))
    else:
        print(f"  >>> CHEMIN CRITIQUE ({len(cp)} tâches) : " + " -> ".join(cp[:8])
              + " -> ... -> " + " -> ".join(cp[-4:]))
    if a.plot:
        from scheduler import viz
        ensure_dir(a.plot)
        viz.plot_dag(tasks, res, a.plot)
        print(f"  Figure enregistrée : {a.plot}")
    return 0


def cmd_batch(a):
    header("MODULE 2a - GREEDY : SJF vs FCFS vs LJF (jobs batch)")
    jobs = io_utils.load_batch(a.file)
    print(f"  Fichier : {a.file}   ({len(jobs)} jobs, tous arrivés à t = 0)\n")
    results = [greedy.schedule_batch(jobs, p) for p in greedy.POLICIES]
    sjf = next(r for r in results if r["policy"] == "SJF")
    print("  Ordonnancement SJF (Shortest Job First) :")
    table(["Job", "Durée", "Attente", "Fin"], sjf["schedule"], a.show)
    print("\n  Comparaison des politiques :")
    table(["Politique", "Attente moyenne", "Rotation moyenne"],
          [(r["policy"], f"{r['avg_wait']:.1f}", f"{r['avg_turnaround']:.1f}")
           for r in sorted(results, key=lambda r: r["avg_wait"])])
    best = min(results, key=lambda r: r["avg_wait"])
    print(f"\n  >>> Meilleure politique : {best['policy']}")


def cmd_select(a):
    header("MODULE 2b - GREEDY : sélection d'activités (revenu ignoré)")
    bookings = io_utils.load_bookings(a.file)
    res, ms = timed(greedy.activity_selection, bookings)
    print(f"  {len(bookings)} réservations  |  temps : {ms:.2f} ms\n")
    table(["Job", "Début", "Fin", "Revenu $"], res["selected"], a.show)
    print(f"\n  >>> {res['count']} réservations acceptées - revenu = ${res['revenue']:,.0f}")


def cmd_dp(a):
    header("MODULE 3 - DP : Weighted Interval Scheduling (+ recherche binaire)")
    bookings = io_utils.load_bookings(a.file)
    res, ms = timed(dp_interval.weighted_interval, bookings)
    print(f"  {len(bookings)} réservations  |  temps : {ms:.2f} ms\n")
    if len(bookings) <= 20:
        print("  Table DP (jobs triés par heure de fin) :")
        rows = [(i, j[0], j[1], j[2], f"{j[3]:g}", res["p"][i], f"{res['dp'][i]:g}")
                for i, j in enumerate(res["jobs_sorted"], start=1)]
        table(["i", "Job", "Début", "Fin", "Revenu", "p(i)", "dp[i]"], rows)
        print()
    print("  Réservations retenues (backtracking) :")
    table(["Job", "Début", "Fin", "Revenu $"], res["selected"], a.show)
    print(f"\n  >>> REVENU MAXIMAL : ${res['revenue']:,.0f}  ({res['count']} réservations)")
    if a.plot:
        from scheduler import viz
        ensure_dir(a.plot)
        viz.plot_bookings(bookings, res["selected"], a.plot,
                          f"DP - revenu maximal ${res['revenue']:,.0f}")
        print(f"  Figure enregistrée : {a.plot}")


def cmd_compare(a):
    header("GREEDY (nombre) vs DP (revenu) : combien perd-on en ignorant les prix ?")
    bookings = io_utils.load_bookings(a.file)
    g = greedy.activity_selection(bookings)
    d = dp_interval.weighted_interval(bookings)
    loss = 100 * (d["revenue"] - g["revenue"]) / d["revenue"] if d["revenue"] else 0
    table(["Méthode", "Réservations", "Revenu $"],
          [("Greedy (activity selection)", g["count"], f"{g['revenue']:,.0f}"),
           ("DP (weighted interval)", d["count"], f"{d['revenue']:,.0f}")])
    print(f"\n  >>> Revenu perdu par le greedy : {loss:.1f} %")
    if a.plot:
        from scheduler import viz
        ensure_dir(a.plot)
        base, ext = os.path.splitext(a.plot)
        viz.plot_bookings(bookings, g["selected"], f"{base}_greedy{ext}",
                          f"Greedy - {g['count']} réservations, ${g['revenue']:,.0f}")
        viz.plot_bookings(bookings, d["selected"], f"{base}_dp{ext}",
                          f"DP - {d['count']} réservations, ${d['revenue']:,.0f}")
        print(f"  Figures : {base}_greedy{ext} et {base}_dp{ext}")


def cmd_burst(a):
    header("MODULE 4 - D&C : détection du pic de charge CPU (max subarray)")
    deltas = io_utils.load_deltas(a.file)
    dc, ms_dc = timed(dc_burst.max_subarray_dc, deltas)
    kd, ms_k = timed(dc_burst.kadane, deltas)
    print(f"  {len(deltas)} mesures de deltas CPU\n")
    table(["Algorithme", "Début", "Fin", "Somme max", "Temps (ms)"],
          [("Diviser pour régner O(T log T)", dc[0], dc[1], f"{dc[2]:g}", f"{ms_dc:.2f}"),
           ("Kadane O(T)", kd[0], kd[1], f"{kd[2]:g}", f"{ms_k:.2f}")])
    ok = abs(dc[2] - kd[2]) < 1e-9
    print(f"\n  >>> Vérification croisée : {'OK, mêmes résultats' if ok else 'ÉCHEC'}")
    print(f"  >>> Pic de charge entre t = {dc[0]} et t = {dc[1]} (hausse nette {dc[2]:g})")
    if a.plot:
        from scheduler import viz
        ensure_dir(a.plot)
        viz.plot_burst(deltas, dc, a.plot)
        print(f"  Figure enregistrée : {a.plot}")


def cmd_rank(a):
    header("MODULE 4b - D&C : classement des serveurs (tri fusion)")
    logs = io_utils.load_telemetry(a.file)
    ranking, ms = timed(telemetry.rank_servers, logs, a.by)
    print(f"  {len(logs)} logs  ->  {len(ranking)} serveurs  |  temps : {ms:.2f} ms\n")
    rows = [(i, s["server"], s["count"], f"{s['total']:g}", f"{s['avg']:.1f}", f"{s['peak']:g}")
            for i, s in enumerate(ranking, start=1)]
    table(["Rang", "Serveur", "Logs", "Charge cumulée", "Moyenne %", "Pic %"], rows, a.show)
    ok = ranking == sorted(telemetry.aggregate(logs), key=lambda s: s[a.by], reverse=True)
    print(f"\n  >>> Vérification avec sorted() de Python : {'OK, même ordre' if ok else 'ÉCHEC'}")
    print(f"  >>> Serveur le plus chargé : {ranking[0]['server']}  (critère : {a.by})")
    if a.plot:
        from scheduler import viz
        ensure_dir(a.plot)
        viz.plot_ranking(ranking, a.by, a.plot)
        print(f"  Figure enregistrée : {a.plot}")


def cmd_demo(a):
    d = a.dir
    fig = a.figures
    ns = argparse.Namespace
    cmd_dag(ns(file=f"{d}/dag_tasks.csv", show=30, plot=f"{fig}/demo_dag.png"))
    cmd_dag(ns(file=f"{d}/dag_cyclic.csv", show=30, plot=None))
    cmd_batch(ns(file=f"{d}/batch_jobs.csv", show=30))
    cmd_select(ns(file=f"{d}/bookings.csv", show=30))
    cmd_dp(ns(file=f"{d}/bookings.csv", show=30, plot=f"{fig}/demo_dp.png"))
    cmd_compare(ns(file=f"{d}/bookings.csv", plot=f"{fig}/demo_compare.png"))
    cmd_burst(ns(file=f"{d}/cpu_deltas.csv", plot=f"{fig}/demo_burst.png"))
    cmd_rank(ns(file=f"{d}/telemetry.csv", show=30, by="total", plot=f"{fig}/demo_rank.png"))


def cmd_bench(a):
    from bench import benchmark
    benchmark.run(quick=a.quick)


def main(argv=None):
    p = argparse.ArgumentParser(description="Cloud Data Center Task Scheduler & Resource Optimizer")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("generate", help="créer les jeux de données synthétiques")
    s.add_argument("--out", default="data")
    s.add_argument("--seed", type=int, default=42)
    s.add_argument("--cycle", type=int, metavar="N",
                   help="créer seulement un DAG de N tâches avec un cycle injecté")
    s.set_defaults(fn=cmd_generate)

    for name, fn, helptxt, plot in [
        ("dag", cmd_dag, "tri topologique + chemin critique", True),
        ("batch", cmd_batch, "SJF vs FCFS vs LJF", False),
        ("select", cmd_select, "sélection d'activités greedy", False),
        ("dp", cmd_dp, "weighted interval scheduling", True),
        ("compare", cmd_compare, "greedy vs DP (revenu perdu)", True),
        ("burst", cmd_burst, "pic de charge : D&C vs Kadane", True),
        ("rank", cmd_rank, "classement des serveurs par tri fusion", True),
    ]:
        s = sub.add_parser(name, help=helptxt)
        s.add_argument("file")
        s.add_argument("--show", type=int, default=15, help="nb de lignes affichées")
        if plot:
            s.add_argument("--plot", help="chemin d'une image PNG à générer")
        if name == "rank":
            s.add_argument("--by", choices=telemetry.CRITERIA, default="total",
                           help="critère de classement")
        s.set_defaults(fn=fn)

    s = sub.add_parser("demo", help="lancer toute la démo sur les petits fichiers")
    s.add_argument("--dir", default="data/demo")
    s.add_argument("--figures", default="figures")
    s.set_defaults(fn=cmd_demo)

    s = sub.add_parser("bench", help="suite complète de benchmarks + graphes")
    s.add_argument("--quick", action="store_true", help="tailles réduites (test rapide)")
    s.set_defaults(fn=cmd_bench)

    args = p.parse_args(argv)
    try:
        code = args.fn(args)
    except ValueError as e:
        print(f"\n  [ERREUR] Données invalides : {e}")
        return 1
    return code or 0


if __name__ == "__main__":
    sys.exit(main())
