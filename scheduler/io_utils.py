"""Lecture et validation des fichiers CSV d'entrée.

Toutes les fonctions lèvent ValueError avec un message clair en cas de
fichier vide, de colonne manquante ou de valeur invalide : le programme
ne plante jamais avec une trace Python illisible.
"""
import csv
import math
import os


def _open_rows(path, required_cols):
    if not os.path.isfile(path):
        raise ValueError(f"Fichier introuvable (ou dossier) : {path}")
    # utf-8-sig : accepte aussi les CSV enregistrés par Excel (marque BOM au début)
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError(f"Fichier vide : {path}")
        cols = [c.strip() for c in reader.fieldnames]
        missing = [c for c in required_cols if c not in cols]
        if missing:
            raise ValueError(f"{path} : colonnes manquantes {missing}")
        rows = []
        for line_no, row in enumerate(reader, start=2):
            row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
            rows.append((line_no, row))
    if not rows:
        raise ValueError(f"Aucune donnée dans {path}")
    return rows


def _num(value, path, line_no, col, cast=float, allow_negative=False):
    try:
        x = cast(value)
    except (TypeError, ValueError):
        raise ValueError(f"{path} ligne {line_no} : '{col}' invalide ({value!r})")
    if not math.isfinite(x):                # refuse nan et inf
        raise ValueError(f"{path} ligne {line_no} : '{col}' invalide ({value!r})")
    if not allow_negative and x < 0:
        raise ValueError(f"{path} ligne {line_no} : '{col}' négatif ({x})")
    return x


def _clean(x):
    """3.0 -> 3 (affichage plus lisible), 2.5 reste 2.5."""
    return int(x) if float(x).is_integer() else x


def _unique_id(row, col, seen, path, line_no):
    """Renvoie l'identifiant de la ligne ; refuse les vides et les doublons."""
    x = row[col]
    if not x:
        raise ValueError(f"{path} ligne {line_no} : {col} vide")
    if x in seen:
        raise ValueError(f"{path} ligne {line_no} : {col} en double '{x}'")
    seen.add(x)
    return x


def load_dag(path):
    """dag_tasks.csv -> {task_id: {"duration": int, "deps": [ids]}}"""
    rows = _open_rows(path, ["task_id", "duration_ms", "dependencies"])
    tasks, seen = {}, set()
    for line_no, row in rows:
        tid = _unique_id(row, "task_id", seen, path, line_no)
        dur = _num(row["duration_ms"], path, line_no, "duration_ms", int)
        deps = [d.strip() for d in row["dependencies"].split(";") if d.strip()]
        tasks[tid] = {"duration": dur, "deps": deps}
    return tasks


def load_bookings(path):
    """bookings.csv -> [(job_id, start, end, revenue)]"""
    rows = _open_rows(path, ["job_id", "start_time", "end_time", "revenue_usd"])
    out, seen = [], set()
    for line_no, row in rows:
        jid = _unique_id(row, "job_id", seen, path, line_no)
        s = _clean(_num(row["start_time"], path, line_no, "start_time"))
        e = _clean(_num(row["end_time"], path, line_no, "end_time"))
        r = _clean(_num(row["revenue_usd"], path, line_no, "revenue_usd"))
        if e <= s:
            raise ValueError(f"{path} ligne {line_no} : end_time <= start_time")
        out.append((jid, s, e, r))
    return out


def load_batch(path):
    """batch_jobs.csv -> [(job_id, duration)]"""
    rows = _open_rows(path, ["job_id", "duration_ms"])
    seen = set()
    return [(_unique_id(row, "job_id", seen, path, ln),
             _num(row["duration_ms"], path, ln, "duration_ms", int))
            for ln, row in rows]


def load_deltas(path):
    """cpu_deltas.csv -> [float] (valeurs positives ET négatives autorisées)"""
    rows = _open_rows(path, ["delta"])
    return [_clean(_num(row["delta"], path, ln, "delta", float, allow_negative=True))
            for ln, row in rows]


def load_telemetry(path):
    """telemetry.csv -> [(timestamp, server_id, cpu_load)]"""
    rows = _open_rows(path, ["timestamp", "server_id", "cpu_load"])
    out = []
    for line_no, row in rows:
        if not row["server_id"]:
            raise ValueError(f"{path} ligne {line_no} : server_id vide")
        t = _clean(_num(row["timestamp"], path, line_no, "timestamp"))
        load = _clean(_num(row["cpu_load"], path, line_no, "cpu_load"))
        out.append((t, row["server_id"], load))
    return out
