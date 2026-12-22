"""Figures pour la présentation (matplotlib)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

RED, GREY, BLUE, GREEN = "#d62728", "#9e9e9e", "#1f77b4", "#2ca02c"


def plot_dag(tasks, result, path):
    """Graphe en couches (niveau = profondeur topologique), chemin critique en rouge."""
    order = result["order"]
    level = {}
    for t in order:
        level[t] = 1 + max((level[u] for u in tasks[t]["deps"]), default=-1)
    layers = {}
    for t in order:
        layers.setdefault(level[t], []).append(t)
    pos = {}
    for lv, nodes in layers.items():
        for k, t in enumerate(nodes):
            pos[t] = (lv, -(k - (len(nodes) - 1) / 2))

    crit = set(result["critical_path"])
    crit_edges = set(zip(result["critical_path"], result["critical_path"][1:]))
    fig, ax = plt.subplots(figsize=(14, 5))
    boxes = {}
    for t, (x, y) in pos.items():
        c = RED if t in crit else BLUE
        boxes[t] = ax.text(x, y, f"{t}\n{tasks[t]['duration']} ms", ha="center",
                           va="center", fontsize=11, fontweight="bold", color=c,
                           zorder=4, bbox=dict(boxstyle="round,pad=0.6", fc="white",
                                               ec=c, lw=2.5))
    for v in tasks:
        for u in tasks[v]["deps"]:
            on = (u, v) in crit_edges
            ax.add_patch(FancyArrowPatch(pos[u], pos[v], arrowstyle="-|>",
                         mutation_scale=18, patchA=boxes[u].get_bbox_patch(),
                         patchB=boxes[v].get_bbox_patch(), shrinkA=2, shrinkB=2,
                         color=RED if on else GREY, lw=2.5 if on else 1.2, zorder=2))
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.set_xlim(min(xs) - 0.6, max(xs) + 0.6)
    ax.set_ylim(min(ys) - 0.6, max(ys) + 0.6)
    ax.set_title(f"Pipeline DAG - chemin critique en rouge "
                 f"(makespan = {result['makespan']} ms)", fontsize=15)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_bookings(bookings, selected, path, title):
    """Diagramme de Gantt : réservations retenues en vert."""
    sel = {b[0] for b in selected}
    bs = sorted(bookings, key=lambda b: b[1])
    fig, ax = plt.subplots(figsize=(10, 0.45 * len(bs) + 1.5))
    for k, (jid, s, e, r) in enumerate(bs):
        c = GREEN if jid in sel else GREY
        ax.barh(k, e - s, left=s, color=c, alpha=0.9 if jid in sel else 0.45)
        ax.text(s + (e - s) / 2, k, f"{jid}  ${r:g}", ha="center", va="center",
                fontsize=8, color="white" if jid in sel else "black")
    ax.set_yticks([])
    ax.set_xlabel("temps")
    ax.set_title(title)
    ax.invert_yaxis()
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_burst(deltas, result, path):
    s, e, best = result
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    colors = [GREEN if v >= 0 else RED for v in deltas]
    a1.bar(range(len(deltas)), deltas, color=colors, width=1.0)
    a1.axvspan(s - 0.5, e + 0.5, color="gold", alpha=0.3, label="pic détecté")
    a1.set_ylabel("delta CPU")
    a1.legend(loc="upper right")
    cum, acc = [], 0
    for v in deltas:
        acc += v
        cum.append(acc)
    a2.plot(cum, color=BLUE)
    a2.axvspan(s - 0.5, e + 0.5, color="gold", alpha=0.3)
    a2.set_ylabel("charge cumulée")
    a2.set_xlabel("instant t")
    a1.set_title(f"Burst maximal : t = {s} -> {e}   (hausse nette = {best:g})")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_ranking(ranking, by, path, top=15):
    """Classement des serveurs, le plus chargé en haut (rouge)."""
    rows = ranking[:top]
    fig, ax = plt.subplots(figsize=(10, 0.5 * len(rows) + 1.5))
    vals = [r[by] for r in rows]
    bars = ax.barh([r["server"] for r in rows], vals,
                   color=[RED] + [BLUE] * (len(rows) - 1))
    ax.bar_label(bars, labels=[f"{v:.4g}" if by == "avg" else f"{v:g}" for v in vals], padding=4)
    ax.invert_yaxis()
    ax.set_xlabel({"total": "charge cumulée", "avg": "charge moyenne (%)",
                   "peak": "pic de charge (%)"}[by])
    ax.set_title("Serveurs classés par tri fusion")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
