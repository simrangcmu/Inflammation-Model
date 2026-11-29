# Author: Claude (Anthropic AI assistant), written for the team. AI-generated.
# Human reviewer: REVIEWER NAME (fill in before submitting)
"""
Static figures for the report: the two agent-based disease states,
cell counts, grid snapshots and heat maps.

Colours are the validated palette slots 1-3; series are also told apart by line
style and direct labels, so the figures do not depend on colour alone.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import PowerNorm

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, SURF, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df"


def style():
    """Apply the shared matplotlib style used by every figure."""
    plt.rcParams.update({
        "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
        "axes.edgecolor": INK2, "axes.labelcolor": INK2, "xtick.color": INK2,
        "ytick.color": INK2, "text.color": INK, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.6, "axes.axisbelow": True, "font.size": 10,
        "axes.titlesize": 10.5, "axes.titleweight": "bold", "lines.linewidth": 1.8,
    })


style()


# --------------------------------------------------------------------------- disease states
def fig_three_states(abm, labels, path, titles=None):
    """
    abm    dict name -> record dict from abm_runner.run (any number of runs, one column each)
    labels dict name -> classifier label
    titles dict name -> column title (optional)
    Rows: pro-inflammatory level, anti-inflammatory level, phase plane.
    """
    names = list(abm)
    fig, axs = plt.subplots(3, len(names), figsize=(4.6 * len(names), 9.2), squeeze=False)
    for j, name in enumerate(names):
        rec = abm[name]
        T = np.arange(len(rec["c"]))
        axs[0, j].plot(T, rec["c"], color=BLUE)
        axs[1, j].plot(T, rec["g"], color=ORANGE, ls="--")
        axs[2, j].plot(rec["c"], rec["g"], color=INK, lw=1.4)
        axs[2, j].plot(rec["c"][0], rec["g"][0], "o", mfc=SURF, mec=INK, ms=7, zorder=5)
        axs[2, j].plot(rec["c"][-1], rec["g"][-1], "o", color=INK, ms=7, zorder=5)
        axs[0, j].set_ylabel("mean c  (pro-inflammatory)" if j == 0 else "")
        axs[1, j].set_ylabel("mean g  (anti-inflammatory)" if j == 0 else "")
        axs[1, j].set_xlabel("time (ticks)")
        axs[0, j].set_xlabel("time (ticks)")
        axs[2, j].set_xlabel("mean c")
        axs[2, j].set_ylabel("mean g" if j == 0 else "")
        axs[0, j].set_title(f"{(titles or {}).get(name, name)}\n{labels[name]}", fontsize=9.5)
    fig.suptitle("Mean pro- (c) and anti-inflammatory (g) levels in the agent-based model\n(open dot = start, filled dot = end)",
                 fontsize=10.5, color=INK2, y=0.995)
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=140)
    plt.close(fig)


# --------------------------------------------------------------------------- cell counts
def fig_cells(abm, names, path):
    """Plot neutrophil, apoptotic and macrophage counts over time."""
    fig, axs = plt.subplots(1, len(names), figsize=(4.4 * len(names), 3.8), sharey=True)
    axs = np.atleast_1d(axs)
    for ax, (key, title) in zip(axs, names.items()):
        rec = abm[key]
        T = np.arange(len(rec["N"]))
        ax.plot(T, rec["N"], color=BLUE, label="active neutrophils")
        ax.plot(T, rec["A"], color=ORANGE, ls="--", label="apoptotic neutrophils")
        ax.plot(T, rec["M"], color=AQUA, ls=":", lw=2.2, label="macrophages")
        ax.set_title(title)
        ax.set_xlabel("time (ticks)")
        ax.set_ylim(0, 4300)
    axs[0].set_ylabel("number of cells")
    axs[-1].legend(frameon=False, fontsize=8.5, loc="center right")
    plt.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


# --------------------------------------------------------------------------- grid snapshots
def fig_snapshots(snaps_by_name, titles, times, path):
    """Rows = scenarios, columns = times. Grey = c, dots = cells."""
    n = len(snaps_by_name)
    fig, axs = plt.subplots(n, len(times), figsize=(2.9 * len(times), 3.0 * n), squeeze=False)
    for i, (name, snaps) in enumerate(snaps_by_name.items()):
        by_t = {s["t"]: s for s in snaps}
        ticks = sorted(by_t)
        for j, want in enumerate(times):
            s = by_t[min(ticks, key=lambda t: abs(t - want))]
            ax = axs[i, j]
            ax.grid(False)
            ax.imshow(s["c"].T, origin="lower", cmap="Greys", norm=PowerNorm(gamma=0.35, vmin=0, vmax=1))
            if len(s["N"]):
                ax.scatter(s["N"][:, 0], s["N"][:, 1], s=1.2, color=BLUE, lw=0)
            if len(s["A"]):
                ax.scatter(s["A"][:, 0], s["A"][:, 1], s=7, color=ORANGE, lw=0)
            if len(s["M"]):
                ax.scatter(s["M"][:, 0], s["M"][:, 1], s=16, color=AQUA, edgecolor=INK, lw=0.4)
            ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"t = {s['t']}", fontsize=9.5)
            if j == 0:
                ax.set_ylabel(titles[name], fontsize=9.5)
    fig.suptitle("Grid snapshots (grey = pro-inflammatory c on a square-root-like scale; blue = neutrophils, orange = apoptotic, green = macrophages)",
                 fontsize=10, color=INK2)
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=140)
    plt.close(fig)


def fig_heatmaps(snaps_by_name, titles, times, path):
    """Heat maps of the mediator fields on the 100 x 100 grid (no agents drawn).
    For each scenario: top row c (pro-inflammatory), bottom row g (anti-inflammatory),
    one linear colour scale per row so the columns can be compared in time."""
    names = list(snaps_by_name)
    nt = len(times)
    fig, axs = plt.subplots(2 * len(names), nt, figsize=(2.7 * nt + 0.9, 2.65 * 2 * len(names)), squeeze=False)
    for i, name in enumerate(names):
        by_t = {s["t"]: s for s in snaps_by_name[name]}
        ticks = sorted(by_t)
        chosen = [by_t[min(ticks, key=lambda t: abs(t - w))] for w in times]
        for r, (key, label, cmap) in enumerate((("c", "c  pro-inflammatory", "inferno"),
                                                ("g", "g  anti-inflammatory", "viridis"))):
            row = 2 * i + r
            vmax = max(float(s[key].max()) for s in chosen) or 1e-6
            for j, s in enumerate(chosen):
                ax = axs[row, j]
                ax.grid(False)
                im = ax.imshow(s[key].T, origin="lower", cmap=cmap, vmin=0, vmax=vmax)
                ax.set_xticks([]); ax.set_yticks([])
                if row % 2 == 0:
                    ax.set_title(f"t = {s['t']}", fontsize=9.5)
                if j == 0:
                    ax.set_ylabel(f"{titles[name]}\n{label}".replace("\n\n", "\n"), fontsize=8.5)
            cb = fig.colorbar(im, ax=axs[row, :].tolist(), fraction=0.025, pad=0.02)
            cb.ax.tick_params(labelsize=8)
    fig.suptitle("Heat maps of the mediator concentrations on the tissue grid "
                 "(as in Bayani et al. 2020; colour scale is linear and shared within each row)",
                 fontsize=10, color=INK2)
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
