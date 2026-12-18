"""Module Greedy : SJF / FCFS / LJF (jobs batch non préemptifs)
et sélection d'activités non pondérée.  Complexité : O(n log n).
"""

POLICIES = ("FCFS", "SJF", "LJF")


def schedule_batch(jobs, policy="SJF"):
    """jobs = [(job_id, duration)], tous arrivés à t = 0.

    Retourne l'ordre d'exécution, le temps d'attente de chaque job,
    le temps d'attente moyen et le temps de rotation (turnaround) moyen.
    """
    if policy == "FCFS":
        order = list(jobs)                                  # ordre du fichier
    elif policy == "SJF":
        order = sorted(jobs, key=lambda j: j[1])            # plus court d'abord
    elif policy == "LJF":
        order = sorted(jobs, key=lambda j: -j[1])           # plus long d'abord
    else:
        raise ValueError(f"Politique inconnue : {policy}")

    clock = 0
    rows = []
    for job_id, d in order:
        rows.append((job_id, d, clock, clock + d))  # (id, durée, attente, fin)
        clock += d
    n = len(rows) or 1
    return {
        "policy": policy,
        "schedule": rows,
        "avg_wait": sum(r[2] for r in rows) / n,
        "avg_turnaround": sum(r[3] for r in rows) / n,
    }


def activity_selection(bookings):
    """Maximise le NOMBRE de réservations acceptées (revenu ignoré).

    Tri par heure de fin, puis on prend chaque réservation compatible
    avec la dernière acceptée (compatibilité : start >= fin précédente).
    """
    chosen = []
    last_end = float("-inf")
    for b in sorted(bookings, key=lambda b: b[2]):
        if b[1] >= last_end:
            chosen.append(b)
            last_end = b[2]
    return {"selected": chosen, "count": len(chosen),
            "revenue": sum(b[3] for b in chosen)}
