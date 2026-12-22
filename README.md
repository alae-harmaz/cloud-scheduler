# Cloud Data Center Task Scheduler & Resource Optimizer

Projet 3 — Algorithmes & Complexité (Pr. Khalid BOUKHDIR, ENSEM).

Moteur d'ordonnancement pour data center couvrant quatre paradigmes :

| Paradigme | Problème | Algorithme | Complexité |
|---|---|---|---|
| Graphes | Pipeline de microservices dépendants | Tri topologique de Kahn + chemin critique (CPM) + détection de cycle | O(V + E) |
| Glouton | Jobs batch / réservations non pondérées | SJF (vs FCFS, LJF) + Activity Selection | O(n log n) |
| Programmation dynamique | Réservations qui se chevauchent, prix différents | Weighted Interval Scheduling + recherche binaire + backtracking | O(n log n) |
| Diviser pour régner | Pic de charge CPU | Max Subarray D&C (vs Kadane O(T)) | O(T log T) |
| Diviser pour régner | Classement des serveurs (télémétrie) | Agrégation + tri fusion écrit à la main | O(N + S log S) |

## Installation

```bash
git clone https://github.com/alae-harmaz/cloud-scheduler.git
cd cloud-scheduler
pip install -r requirements.txt      # seulement matplotlib (pour les figures)
```

Python 3.8 ou plus. Les algorithmes n'utilisent que la bibliothèque standard ; la recherche binaire et le tri fusion sont écrits à la main.

## Utilisation

```bash
python main.py demo                                   # toute la démo sur les petits fichiers
python main.py generate                               # régénérer data/ (seed 42)

python main.py dag     data/demo/dag_tasks.csv --plot figures/dag.png
python main.py dag     data/demo/dag_cyclic.csv       # cycle détecté et affiché
python main.py batch   data/demo/batch_jobs.csv       # SJF vs FCFS vs LJF
python main.py select  data/demo/bookings.csv         # glouton (max nombre)
python main.py dp      data/demo/bookings.csv --plot figures/dp.png
python main.py compare data/demo/bookings.csv         # revenu perdu par le glouton
python main.py burst   data/demo/cpu_deltas.csv --plot figures/burst.png
python main.py rank    data/demo/telemetry.csv --plot figures/rank.png   # --by total|avg|peak
python main.py generate --cycle 200                   # un DAG avec un cycle injecté

python main.py bench                                  # benchmarks + graphes (~30 s)
python -m unittest discover tests -v                  # 35 tests unitaires
```

Option `--show N` : nombre de lignes affichées dans les tableaux.

## Formats d'entrée

| Fichier | Colonnes |
|---|---|
| `dag_tasks.csv` | `task_id, duration_ms, dependencies` (dépendances séparées par `;`) |
| `bookings.csv` | `job_id, start_time, end_time, revenue_usd` |
| `batch_jobs.csv` | `job_id, duration_ms` |
| `cpu_deltas.csv` | `delta` (valeurs positives ou négatives) |
| `telemetry.csv` | `timestamp, server_id, cpu_load` |

Convention : deux réservations sont compatibles si `end_time(A) <= start_time(B)`.

## Structure

```
main.py                 interface en ligne de commande
scheduler/
  io_utils.py           lecture + validation des CSV
  dag_ops.py            Kahn, détection de cycle, chemin critique
  greedy.py             SJF / FCFS / LJF, activity selection
  dp_interval.py        weighted interval scheduling (+ vérificateur brute force)
  dc_burst.py           max subarray D&C, Kadane (+ brute force)
  telemetry.py          agrégation par serveur + tri fusion
  generator.py          jeux de données synthétiques
  viz.py                figures matplotlib
tests/test_all.py       tests unitaires
bench/benchmark.py      benchmarks -> bench/results/
data/                   jeux de données (small 100, medium 1k, large 10k, xlarge 50k)
data/demo/              petits fichiers lisibles pour la démonstration
```

## Résultats principaux

Voir `bench/results/results.md` et les graphes `bench/results/*.png`.

- DAG : temps presque linéaire en V + E.
- DP : la recherche binaire O(n log n) devient de plus en plus avantageuse face au balayage O(n²) (pente log-log ≈ 2).
- Le glouton qui maximise le nombre de réservations perd environ 20 % du revenu par rapport à la DP (74 % sur la démo).
- SJF réduit le temps d'attente moyen de 34 % par rapport à FCFS sur 10 000 jobs.
- Kadane O(T) est nettement plus rapide que le D&C O(T log T), avec la même somme maximale.
- Tri fusion : le temps suit la courbe n log n.
