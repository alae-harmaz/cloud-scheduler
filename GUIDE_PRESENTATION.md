# Guide : lancer le projet, faire les captures, préparer la soutenance

---

## Étape 1 : installer et lancer (10 min)

1. Installe **Python 3** (python.org). Sous Windows, coche **« Add Python to PATH »**.
2. Dézippe `cloud-scheduler.zip` et ouvre le dossier dans **VS Code**.
3. Ouvre le terminal (`Ctrl + ù` ou menu Terminal > New Terminal) puis tape :

```bash
pip install -r requirements.txt
python -m unittest discover tests -v
```

✅ La dernière ligne doit afficher **`OK`** (24 tests).
Sous Mac ou Linux, remplace `python` par `python3` et `pip` par `pip3`.

---

## Étape 2 : mettre le projet sur GitHub (obligatoire, 10 min)

1. Sur github.com, clique **New repository**, nomme-le `cloud-scheduler`, choisis **Public** et ne coche rien d'autre.
2. Dans le terminal du projet :

```bash
git init
git add .
git commit -m "Cloud Data Center Task Scheduler - projet 3"
git branch -M main
git remote add origin https://github.com/TON_PSEUDO/cloud-scheduler.git
git push -u origin main
```

3. Ajoute ton binôme : **Settings > Collaborators**.
4. Remplace `<URL_DU_REPO>` dans le README par le vrai lien, et mets ce lien dans le rapport.

---

## Étape 3 : les captures d'écran

**Avant de capturer :** mets le terminal en grand, zoome avec `Ctrl +` (2 ou 3 fois) pour que le texte soit lisible au projecteur.
Raccourci capture : **Windows** `Win + Shift + S`, **Mac** `Cmd + Shift + 4`.

| # | Commande à lancer | Ce que la capture montre | Slide |
|---|---|---|---|
| 1 | `python -m unittest discover tests -v` | 24 tests OK | Validation |
| 2 | `python main.py dag data/demo/dag_tasks.csv --plot figures/dag.png` | Tableau EST / marge + makespan + chemin critique | DAG |
| 3 | *(image)* `figures/dag.png` | Graphe avec le chemin critique en rouge | DAG |
| 4 | `python main.py dag data/demo/dag_cyclic.csv` | Le deadlock détecté et le cycle affiché | DAG |
| 5 | `python main.py batch data/demo/batch_jobs.csv` | SJF meilleur que FCFS et LJF | Greedy |
| 6 | `python main.py dp data/demo/bookings.csv --plot figures/dp.png` | Table DP avec p(i), dp[i] et le résultat | DP |
| 7 | `python main.py compare data/demo/bookings.csv --plot figures/cmp.png` | Greedy $500 contre DP $1 950, soit **74 % perdus** | Greedy vs DP |
| 8 | *(images)* `figures/cmp_greedy.png` + `figures/cmp_dp.png` | Les deux Gantt côte à côte | Greedy vs DP |
| 9 | `python main.py burst data/demo/cpu_deltas.csv --plot figures/burst.png` | D&C = Kadane, pic entre t = 6 et t = 14 | D&C |
| 10 | *(image)* `figures/burst.png` | Le pic surligné en jaune | D&C |
| 11 | `python main.py dag data/dag_large.csv --show 5` | Ça passe sur 10 000 tâches | Passage à l'échelle |
| 12 | `python main.py bench` | Le terminal pendant les mesures | Complexité |
| 13 | *(images)* `bench/results/*.png` | Les 4 graphes de complexité | Complexité |

Les images (3, 8, 10, 13) sont des fichiers PNG : insère-les directement dans PowerPoint avec **Insertion > Image**, pas besoin de les capturer.

---

## Étape 4 : plan des slides (environ 15 diapos, 15 min)

1. **Titre** : noms du binôme, Pr. BOUKHDIR, lien GitHub
2. **Le problème** : un data center reçoit des pipelines ML, des jobs batch et des réservations clients. Si l'ordonnancement est mauvais, on viole les SLA et on perd de l'argent.
3. **Architecture** : 4 modules, 4 paradigmes (reprends le tableau du README)
4. **DAG : l'idée.** Analogie : une recette de cuisine, on ne peut pas cuire avant d'avoir coupé.
5. **DAG : la démo** (captures 2 et 3)
6. **DAG : le cycle** (capture 4)
7. **Greedy : SJF** (capture 5). Analogie : à la caisse, faire passer d'abord celui qui a 1 article.
8. **DP : l'idée** : la récurrence `dp[i] = max(dp[i-1], r_i + dp[p(i)])`
9. **DP : la démo** (capture 6)
10. **Greedy contre DP** (captures 7 et 8). C'est **le moment fort** de la présentation.
11. **D&C : l'idée** : couper en deux, meilleur à gauche, à droite ou à cheval
12. **D&C : la démo** (captures 9 et 10)
13. **Complexité** : graphes DAG et DP
14. **Complexité** : graphes D&C contre Kadane et Greedy contre DP
15. **Conclusion** : ce qui marche, les limites, la suite possible

---

## Étape 5 : comprendre chaque module (à savoir expliquer à l'oral)

### Module 1 — Kahn + chemin critique
- **Kahn** : on met dans une file les tâches sans dépendance. On en retire une, on « coche » ses successeurs, et un successeur qui n'a plus aucune dépendance entre dans la file.
- **Cycle** : si à la fin on n'a pas traité toutes les tâches, celles qui restent s'attendent mutuellement, c'est un deadlock. Pour **afficher** le cycle, on remonte les prédécesseurs restants jusqu'à retomber sur une tâche déjà vue.
- **EST** : une tâche commence quand **la plus lente** de ses dépendances a fini : `EST[v] = max(EST[u] + durée[u])`.
- **Chemin critique** : la chaîne de tâches qui ont une **marge de 0**. Si l'une d'elles prend du retard, tout le pipeline prend du retard.
- **Pourquoi O(V + E)** : chaque tâche entre une seule fois dans la file et chaque arc est parcouru une seule fois.

### Module 2 — Greedy
- **SJF** : passer les jobs courts d'abord minimise l'attente totale, parce qu'un job long placé en premier fait attendre **tout le monde** derrière lui.
- **Activity selection** : on prend toujours la réservation qui **finit le plus tôt**, ce qui laisse le plus de place pour les suivantes. C'est optimal **pour le nombre**, mais pas pour le revenu.

### Module 3 — DP (le plus important, 25 %)
- Les réservations sont triées par heure de fin. Pour chaque réservation i, deux choix :
  - **je la refuse** → j'obtiens `dp[i-1]`
  - **je l'accepte** → j'obtiens `revenu[i] + dp[p(i)]`, où `p(i)` est la dernière réservation compatible
- **p(i) par recherche binaire** : les heures de fin sont triées, donc on peut chercher par dichotomie en O(log n) au lieu de tout parcourir en O(n).
- **Complexité** : tri O(n log n) + n recherches O(log n) + remplissage O(n) = **O(n log n)**. Avec un balayage linéaire, on aurait O(n²), et le benchmark le confirme (pente proche de 2).
- **Backtracking** : on repart de la fin. Si accepter i donnait le meilleur résultat, on garde i et on saute à p(i) ; sinon on recule à i-1.

### Module 4 — D&C
- On coupe le tableau en deux. Le meilleur intervalle est soit **entièrement à gauche**, soit **entièrement à droite**, soit **à cheval sur le milieu**. Ce dernier se calcule en O(n) en partant du milieu vers l'extérieur.
- Récurrence `T(n) = 2T(n/2) + O(n)`, donc **O(n log n)** (même schéma que le tri fusion).
- **Kadane** : si la somme courante devient négative, elle ne peut que nuire à la suite, donc on repart de zéro. Cela donne O(n), environ 25 fois plus rapide en pratique.

---

## Étape 6 : questions probables du prof

| Question | Réponse courte |
|---|---|
| Pourquoi pas un DFS pour le tri topologique ? | C'est possible aussi, en O(V+E). Kahn détecte le cycle naturellement (des tâches restent non traitées). |
| Pourquoi le greedy n'est pas optimal pour le revenu ? | Notre démo : il prend 8 petites réservations à $500 alors que 3 grosses valent $1 950. |
| Et si deux réservations se touchent (fin = début) ? | On les considère compatibles (`f_j ≤ s_i`), c'est testé. |
| Pourquoi faire le D&C si Kadane est plus rapide ? | Le D&C est exigé par l'énoncé, et Kadane sert à vérifier que les résultats sont justes. |
| Tous les deltas sont négatifs ? | On renvoie le plus grand élément (le moins négatif), c'est testé. |
| Comment vous êtes sûrs que la DP est juste ? | Comparaison avec une force brute sur 40 cas aléatoires, plus un test « aucun chevauchement ». |
| Pourquoi la pente DAG est environ 1,1 et pas 1,0 ? | Effets du cache mémoire de Python sur les grands graphes. Le temps par arc reste presque constant (0,45 à 0,76 µs). |
| Mémoire de la DP ? | O(n) : un tableau dp et un tableau p, soit 6 Mo pour 100 000 réservations. |

---

## Étape 7 : le jour J

- **Démo live** : lance `python main.py demo`. Ça exécute tout en quelques secondes. Si tu veux avancer module par module, utilise les commandes de l'étape 3.
- **Plan B** : si le PC ou le projecteur pose problème, les captures sont dans les slides.
- **Répartition de la parole** : A présente le DAG et le Greedy, B présente la DP et le D&C, la complexité se fait à deux.
- Lisez le code de vos modules au moins une fois : le prof peut demander « montrez-moi où est la recherche binaire » (`scheduler/dp_interval.py`, fonction `compute_p`).
