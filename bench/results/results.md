# Résultats des benchmarks

## 1. DAG — Kahn + chemin critique, O(V+E)

| V | E | V+E | temps (ms) | µs par (V+E) | pic mémoire (MB) |
|---|---|---|---|---|---|
| 1000 | 3054 | 4054 | 1.8 | 0.432 | 0.4 |
| 5000 | 15154 | 20154 | 10.3 | 0.513 | 1.8 |
| 10000 | 30152 | 40152 | 24.8 | 0.618 | 3.6 |
| 25000 | 74811 | 99811 | 70.6 | 0.708 | 12.4 |
| 50000 | 150530 | 200530 | 145.8 | 0.727 | 25.1 |
| 100000 | 300562 | 400562 | 368.9 | 0.921 | 50.0 |

Pente log-log : **1.16** (1 = linéaire)

## 2. DP — recherche binaire O(n log n) vs linéaire O(n²)

| n | binaire (ms) | linéaire (ms) | accélération |
|---|---|---|---|
| 100 | 0.1 | 0.2 | ×4 |
| 500 | 0.4 | 4.0 | ×11 |
| 1000 | 0.8 | 15.3 | ×20 |
| 2000 | 1.7 | 65.4 | ×38 |
| 3000 | 2.7 | 153.5 | ×58 |
| 4000 | 3.9 | 269.4 | ×70 |
| 5000 | 4.8 | — |  |
| 10000 | 11.6 | — |  |
| 25000 | 32.7 | — |  |
| 50000 | 76.8 | — |  |
| 100000 | 190.5 | — |  |

Pentes log-log : binaire **1.18**, linéaire **1.98** (≈2 → quadratique). Pic mémoire DP à n=100000 : 6.7 MB

## 3. Greedy vs DP — revenu perdu

| n | greedy : nb | greedy : revenu $ | DP : nb | DP : revenu $ | revenu perdu |
|---|---|---|---|---|---|
| 100 | 29 | 11,586 | 25 | 15,527 | 25.4 % |
| 1000 | 252 | 123,569 | 234 | 159,477 | 22.5 % |
| 10000 | 2497 | 1,275,121 | 2349 | 1,574,322 | 19.0 % |
| 50000 | 12639 | 6,339,346 | 11811 | 7,831,529 | 19.1 % |

## 4. Greedy batch — temps d'attente moyen (ms)

| n | SJF | FCFS | LJF | gain SJF vs FCFS |
|---|---|---|---|---|
| 100 | 35,894 | 50,796 | 69,631 | 29 % |
| 1000 | 330,491 | 497,068 | 659,598 | 34 % |
| 10000 | 3,350,773 | 5,047,920 | 6,689,780 | 34 % |

## 5. Max subarray — D&C vs Kadane

| T | D&C (ms) | Kadane (ms) | Kadane plus rapide de |
|---|---|---|---|
| 1000 | 1.3 | 0.0 | ×27.9 |
| 10000 | 16.2 | 0.5 | ×33.3 |
| 50000 | 83.9 | 2.4 | ×35.6 |
| 100000 | 171.5 | 5.1 | ×33.4 |
| 250000 | 471.4 | 13.3 | ×35.5 |
| 500000 | 968.7 | 27.1 | ×35.8 |

Les deux algorithmes renvoient la même somme maximale sur toutes les tailles.

## 6. Tri fusion — O(n log n)

| n | temps (ms) | ns par n·log2(n) |
|---|---|---|
| 1000 | 1.3 | 135 |
| 10000 | 18.4 | 138 |
| 50000 | 109.0 | 140 |
| 100000 | 231.7 | 140 |
| 250000 | 643.0 | 143 |
| 500000 | 1342.5 | 142 |

La dernière colonne reste presque constante : le temps suit bien n log n.
