"""Tests unitaires.  Lancer :  python -m unittest discover tests -v"""
import bisect
import os
import random
import tempfile
import unittest

from scheduler import dag_ops, greedy, dp_interval, dc_burst, telemetry, generator, io_utils


def T(d, deps=()):
    return {"duration": d, "deps": list(deps)}


class TestDAG(unittest.TestCase):
    def test_critical_path_hand_example(self):
        tasks = {"A": T(3), "B": T(2, ["A"]), "C": T(4, ["A"]), "D": T(1, ["B", "C"])}
        r = dag_ops.critical_path(tasks)
        self.assertEqual(r["makespan"], 8)                 # A(3) + C(4) + D(1)
        self.assertEqual(r["critical_path"], ["A", "C", "D"])
        self.assertEqual(r["slack"]["B"], 2)
        self.assertEqual(r["slack"]["C"], 0)

    def test_order_respects_dependencies(self):
        tasks = generator.gen_dag(500, seed=1)
        order, _ = dag_ops.topological_sort(tasks)
        pos = {t: i for i, t in enumerate(order)}
        self.assertEqual(len(order), 500)
        for v, info in tasks.items():
            for u in info["deps"]:
                self.assertLess(pos[u], pos[v])

    def test_cycle_detected_and_reported(self):
        tasks = {"A": T(1, ["C"]), "B": T(1, ["A"]), "C": T(1, ["B"]), "D": T(1)}
        with self.assertRaises(dag_ops.CycleError) as ctx:
            dag_ops.topological_sort(tasks)
        cyc = ctx.exception.cycle
        self.assertEqual(cyc[0], cyc[-1])
        self.assertEqual(set(cyc), {"A", "B", "C"})
        for u, v in zip(cyc, cyc[1:]):                     # chaque arc existe vraiment
            self.assertIn(u, tasks[v]["deps"])

    def test_injected_cycle(self):
        with self.assertRaises(dag_ops.CycleError):
            dag_ops.topological_sort(generator.gen_dag(200, inject_cycle=True, seed=3))

    def test_self_loop(self):
        with self.assertRaises(dag_ops.CycleError):
            dag_ops.topological_sort({"A": T(1, ["A"])})

    def test_unknown_dependency(self):
        with self.assertRaises(ValueError):
            dag_ops.critical_path({"A": T(1, ["ZZZ"])})

    def test_zero_duration_tasks_stay_on_path(self):
        r = dag_ops.critical_path({"A": T(0), "B": T(5, ["A"]), "C": T(0, ["B"])})
        self.assertEqual(r["critical_path"], ["A", "B", "C"])
        self.assertEqual(r["makespan"], 5)


class TestGreedy(unittest.TestCase):
    def test_sjf_is_best(self):
        for seed in range(20):
            jobs = generator.gen_batch(50, seed=seed)
            w = {p: greedy.schedule_batch(jobs, p)["avg_wait"] for p in greedy.POLICIES}
            self.assertLessEqual(w["SJF"], w["FCFS"])     # SJF est optimal
            self.assertLessEqual(w["FCFS"], w["LJF"])     # LJF est le pire ordre

    def test_activity_selection_count_optimal(self):
        rng = random.Random(0)
        for _ in range(30):
            b = generator.gen_bookings(10, seed=rng.random())
            unit = [(j, s, e, 1) for j, s, e, _ in b]       # revenu 1 => DP = max nombre
            self.assertEqual(greedy.activity_selection(b)["count"],
                             dp_interval.weighted_interval(unit)["revenue"])


class TestDP(unittest.TestCase):
    def test_hand_example(self):
        b = [("A", 0, 3, 5), ("B", 1, 9, 20), ("C", 3, 6, 5), ("D", 6, 9, 5)]
        r = dp_interval.weighted_interval(b)
        self.assertEqual(r["revenue"], 20)
        self.assertEqual([x[0] for x in r["selected"]], ["B"])

    def test_touching_intervals_are_compatible(self):
        b = [("A", 0, 5, 10), ("B", 5, 10, 10)]           # f_A == s_B  => compatibles
        self.assertEqual(dp_interval.weighted_interval(b)["revenue"], 20)

    def test_against_brute_force(self):
        for seed in range(40):
            b = generator.gen_bookings(12, seed=seed)
            r = dp_interval.weighted_interval(b)
            self.assertEqual(r["revenue"], dp_interval.brute_force(b))
            self.assertEqual(sum(x[3] for x in r["selected"]), r["revenue"])
            s = sorted(r["selected"], key=lambda x: x[2])
            for x, y in zip(s, s[1:]):
                self.assertLessEqual(x[2], y[1])           # aucun chevauchement

    def test_binary_equals_linear(self):
        b = generator.gen_bookings(300, seed=7)
        self.assertEqual(dp_interval.weighted_interval(b, True)["revenue"],
                         dp_interval.weighted_interval(b, False)["revenue"])

    def test_handwritten_binary_search(self):
        rng = random.Random(2)
        for _ in range(200):
            f = sorted(rng.randint(0, 30) for _ in range(rng.randint(0, 20)))
            x, hi = rng.randint(-1, 31), rng.randint(0, len(f))
            self.assertEqual(dp_interval.last_compatible(f, x, hi),
                             bisect.bisect_right(f, x, 0, hi))

    def test_dp_never_worse_than_greedy(self):
        b = generator.gen_bookings(1000, seed=5)
        self.assertGreaterEqual(dp_interval.weighted_interval(b)["revenue"],
                                greedy.activity_selection(b)["revenue"])


class TestDC(unittest.TestCase):
    def test_classic_example(self):
        a = [-2, 1, -3, 4, -1, 2, 1, -5, 4]
        self.assertEqual(dc_burst.max_subarray_dc(a), (3, 6, 6))
        self.assertEqual(dc_burst.kadane(a), (3, 6, 6))

    def test_all_negative(self):
        a = [-8, -3, -6, -2, -5]
        self.assertEqual(dc_burst.max_subarray_dc(a)[2], -2)
        self.assertEqual(dc_burst.kadane(a)[2], -2)

    def test_single_element(self):
        self.assertEqual(dc_burst.max_subarray_dc([7]), (0, 0, 7))

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(200):
            a = [rng.randint(-20, 20) for _ in range(rng.randint(1, 60))]
            bf = dc_burst.brute_force(a)[2]
            for algo in (dc_burst.max_subarray_dc, dc_burst.kadane):
                s, e, v = algo(a)
                self.assertEqual(v, bf)
                self.assertEqual(sum(a[s:e + 1]), v)      # l'intervalle est cohérent

    def test_empty(self):
        with self.assertRaises(ValueError):
            dc_burst.kadane([])


class TestTelemetry(unittest.TestCase):
    def test_merge_sort_equals_sorted(self):
        rng = random.Random(4)
        for _ in range(200):
            a = [rng.randint(-50, 50) for _ in range(rng.randint(0, 80))]
            self.assertEqual(telemetry.merge_sort(a), sorted(a, reverse=True))

    def test_merge_sort_empty_and_single(self):
        self.assertEqual(telemetry.merge_sort([]), [])
        self.assertEqual(telemetry.merge_sort([7]), [7])

    def test_merge_sort_is_stable(self):
        a = [("x", 1), ("y", 2), ("z", 1), ("t", 2)]       # à égalité, ordre d'arrivée
        self.assertEqual([e[0] for e in telemetry.merge_sort(a, key=lambda e: e[1])],
                         ["y", "t", "x", "z"])

    def test_rank_servers(self):
        logs = [(0, "A", 10), (1, "B", 50), (2, "A", 20), (3, "A", 30)]
        by_total = telemetry.rank_servers(logs, "total")
        self.assertEqual([(s["server"], s["total"]) for s in by_total], [("A", 60), ("B", 50)])
        self.assertEqual(by_total[0]["avg"], 20)
        self.assertEqual(by_total[0]["peak"], 30)
        self.assertEqual(telemetry.rank_servers(logs, "avg")[0]["server"], "B")


class TestInputValidation(unittest.TestCase):
    def _tmp(self, content):
        f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
        f.write(content)
        f.close()
        self.addCleanup(os.remove, f.name)
        return f.name

    def test_empty_file(self):
        with self.assertRaises(ValueError):
            io_utils.load_dag(self._tmp(""))

    def test_header_only(self):
        with self.assertRaises(ValueError):
            io_utils.load_bookings(self._tmp("job_id,start_time,end_time,revenue_usd\n"))

    def test_negative_duration(self):
        with self.assertRaises(ValueError):
            io_utils.load_dag(self._tmp("task_id,duration_ms,dependencies\nA,-5,\n"))

    def test_bad_interval(self):
        with self.assertRaises(ValueError):
            io_utils.load_bookings(self._tmp(
                "job_id,start_time,end_time,revenue_usd\nJ1,10,5,100\n"))

    def test_non_numeric(self):
        with self.assertRaises(ValueError):
            io_utils.load_deltas(self._tmp("delta\n3\nabc\n"))

    def test_missing_column(self):
        with self.assertRaises(ValueError):
            io_utils.load_dag(self._tmp("task_id,duration_ms\nA,5\n"))

    def test_excel_bom_accepted(self):
        path = self._tmp("\ufefftask_id,duration_ms,dependencies\nA,5,\n")
        self.assertEqual(io_utils.load_dag(path)["A"]["duration"], 5)

    def test_nan_and_inf_rejected(self):
        for bad in ("A,0,3,nan", "A,0,inf,10"):
            with self.assertRaises(ValueError):
                io_utils.load_bookings(self._tmp(
                    "job_id,start_time,end_time,revenue_usd\n" + bad + "\n"))

    def test_duplicate_job_rejected(self):
        with self.assertRaises(ValueError):
            io_utils.load_bookings(self._tmp(
                "job_id,start_time,end_time,revenue_usd\nA,0,3,5\nA,4,6,10\n"))

    def test_directory_rejected(self):
        with self.assertRaises(ValueError):
            io_utils.load_dag(tempfile.gettempdir())

    def test_missing_file(self):
        with self.assertRaises(ValueError):
            io_utils.load_dag("n_existe_pas.csv")


if __name__ == "__main__":
    unittest.main()
