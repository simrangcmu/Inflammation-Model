"""
Author: Srujana Dunnara
Verified and debugged by: AI (Claude)

compare.py: compare finished runs without running the model again.

Every `python main.py ...` run leaves image_outputs/<tag>/time_series.csv, where <tag> looks like
healthy_pnr0.005_pmr0.04. This script reads all of those files, measures each run, and writes into
image_outputs/comparison/:
    comparison.csv        one row per run: outcome, clear tick, peaks, end state
    compare_curves.png    mean c over time for every run
    compare_outcomes.png  p_nr by p_mr grid: resolved or chronic, and when it cleared
    compare_speed.png     among the resolved runs: how fast did they clear?
    compare_cells.png     neutrophils, apoptotic cells and macrophages over time in every run

    python compare.py                    (from src/; reads <project folder>/image_outputs)
    python compare.py path/to/image_outputs    (a different image_outputs folder)
"""
import glob
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")                    # draw to files only, no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D

from metrics import classify_state       # resolved or chronic label
from plots import BLUE, ORANGE, AQUA, INK, INK2   # shared figure colours

# run folder name, for example healthy_pnr0.005_pmr0.04
NAME_PATTERN = re.compile(r"^(healthy|impaired)_pnr([0-9.eE+-]+)_pmr([0-9.eE+-]+)$")
CLEAR_LEVEL = 0.01                       # mean c below this counts as cleared
CURVE_COLOURS = ["#0072B2", "#E69F00", "#AA3377", "#009E73", "#56B4E9", "#000000"]   # one per p_nr value
CHEMO_COLOURS = {"healthy": BLUE, "impaired": ORANGE}
LINE_STYLES = ["-", "--", ":", "-."]     # one per p_mr value
MARKERS = ["o", "s", "^", "D"]           # one per p_nr value


# 1: find and load the finished runs
def load_runs(outputs_folder):
    """Return a list of runs; each is a dict with chemotaxis, p_nr, p_mr and its per-tick table."""
    runs = []
    for csv_path in sorted(glob.glob(os.path.join(outputs_folder, "*", "time_series.csv"))):
        match = NAME_PATTERN.match(os.path.basename(os.path.dirname(csv_path)))
        if match is None:
            continue                     # not a run folder
        chemotaxis, p_nr, p_mr = match.groups()
        runs.append(dict(chemotaxis=chemotaxis, p_nr=float(p_nr), p_mr=float(p_mr), table=pd.read_csv(csv_path)))
    return runs


# 2: measure one run
def measure_run(table):
    """Turn one run's per-tick table into a dictionary of summary numbers."""
    c = table["c"].to_numpy()
    label, details = classify_state(c)

    below = np.flatnonzero(c < CLEAR_LEVEL)            # ticks where mean c is under the clear level
    clear_tick = float(below[0]) if len(below) > 0 else np.nan   # NaN = never cleared

    tail_start = int(len(table) * 0.8)                 # the last 20% of the run, as in metrics.py
    return dict(
        outcome=label,
        resolved=int(label == "resolved"),             # 1 or 0, so that averages give a fraction
        clear_tick=clear_tick,
        start_c=details["start"],
        peak_c=float(c.max()),
        total_c=float(c.sum()),                        # area under the mean c curve
        tail_mean=details["tail_mean"],
        peak_neutrophils=float(table["N"].max()),
        tail_apoptotic=float(table["A"].iloc[tail_start:].mean()),   # dead cells waiting to be cleared
        end_macrophages=float(table["M"].iloc[-1]),
    )


# 3: one table with a row per run, and a summary by factor
def build_table(runs):
    """One row per run: its parameters plus the numbers from measure_run."""
    rows = []
    for run in runs:
        row = dict(chemotaxis=run["chemotaxis"], p_nr=run["p_nr"], p_mr=run["p_mr"])
        row.update(measure_run(run["table"]))
        rows.append(row)
    return pd.DataFrame(rows).sort_values(["chemotaxis", "p_nr", "p_mr"]).reset_index(drop=True)


def print_factor_summary(df):
    """Print the fraction of runs that resolved for each value of each parameter."""
    for factor in ("p_nr", "p_mr", "chemotaxis"):
        summary = df.groupby(factor)["resolved"].agg(fraction_resolved="mean", runs="count")
        print(f"\nResolved, by {factor}:")
        print(summary.to_string())


# 4: figure 1, mean c over time for every run
def fig_curves(runs, path):
    """One panel per chemotaxis setting; colour = p_nr, line style = p_mr."""
    chemos = [c for c in ("healthy", "impaired") if any(r["chemotaxis"] == c for r in runs)]
    p_nr_values = sorted({r["p_nr"] for r in runs})
    p_mr_values = sorted({r["p_mr"] for r in runs})
    colours = {a: CURVE_COLOURS[i % len(CURVE_COLOURS)] for i, a in enumerate(p_nr_values)}
    styles = {b: LINE_STYLES[i % len(LINE_STYLES)] for i, b in enumerate(p_mr_values)}

    fig, axs = plt.subplots(1, len(chemos), figsize=(6.2 * len(chemos), 4.4), sharey=True, squeeze=False)
    panel = dict(zip(chemos, axs[0]))
    for run in runs:
        panel[run["chemotaxis"]].plot(run["table"]["tick"], run["table"]["c"], color=colours[run["p_nr"]],
                                      ls=styles[run["p_mr"]], lw=1.8, alpha=0.9,
                                      label=f"p_nr {run['p_nr']:g}, p_mr {run['p_mr']:g}")
    for chemo, ax in panel.items():
        ax.axhline(CLEAR_LEVEL, color=INK2, ls=":", lw=1)
        ax.set_title(f"{chemo.capitalize()} chemotaxis")
        ax.set_xlabel("time (ticks; 1440 ticks = 1 day)")
    axs[0, 0].set_ylabel("mean c  (pro-inflammatory)")
    handles, labels = axs[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=7.5, frameon=False)   # below the panels
    fig.suptitle(f"Mean pro-inflammatory level in every run (dotted line = {CLEAR_LEVEL}, counted as cleared)",
                 fontsize=10, color=INK2)
    fig.tight_layout(rect=(0, 0.13, 1, 0.95))
    fig.savefig(path, dpi=140)
    plt.close(fig)


# 5: figure 2, which parameter combinations resolved
def fig_outcomes(df, path):
    """A p_nr by p_mr grid per chemotaxis setting; colour = resolved or chronic, text = when it cleared."""
    chemos = [c for c in ("healthy", "impaired") if c in set(df["chemotaxis"])]
    fig, axs = plt.subplots(1, len(chemos), figsize=(5.4 * len(chemos), 4.4), squeeze=False)
    for ax, chemo in zip(axs[0], chemos):
        group = df[df["chemotaxis"] == chemo]
        p_nr_values = sorted(group["p_nr"].unique())
        p_mr_values = sorted(group["p_mr"].unique())
        resolved = np.full((len(p_nr_values), len(p_mr_values)), np.nan)   # NaN = combination not run
        text = np.full(resolved.shape, "", dtype=object)
        for i, a in enumerate(p_nr_values):
            for j, b in enumerate(p_mr_values):
                rows = group[(group["p_nr"] == a) & (group["p_mr"] == b)]
                if len(rows) == 0:
                    continue
                run = rows.iloc[0]
                resolved[i, j] = run["resolved"]
                first_line = "resolved" if run["resolved"] == 1 else "chronic"
                second_line = "not cleared" if pd.isna(run["clear_tick"]) else f"cleared at {int(run['clear_tick'])}"
                text[i, j] = f"{first_line}\n{second_line}"
        sns.heatmap(resolved, ax=ax, mask=np.isnan(resolved), annot=text, fmt="", vmin=0, vmax=1,
                    cmap=ListedColormap([ORANGE, AQUA]), cbar=False, linewidths=2,
                    linecolor="white", annot_kws={"fontsize": 9, "color": INK},
                    xticklabels=[f"{b:g}" for b in p_mr_values], yticklabels=[f"{a:g}" for a in p_nr_values])
        ax.invert_yaxis()                                # lowest p_nr at the bottom
        ax.tick_params(axis="y", rotation=0)
        ax.set_xlabel("macrophage recruitment  p_mr")
        ax.set_ylabel("neutrophil recruitment  p_nr")
        ax.set_title(f"{chemo.capitalize()} chemotaxis", fontsize=10)
    fig.suptitle("Outcome of each run (green = resolved, orange = chronic; text = tick at which mean c fell below "
                 f"{CLEAR_LEVEL})", fontsize=9.5, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=140)
    plt.close(fig)


# 6: figure 3, how fast the resolved runs cleared
def fig_speed(df, path):
    """Clear tick against p_mr for the resolved runs only; colour = chemotaxis, marker = p_nr."""
    resolved = df[df["resolved"] == 1]
    if len(resolved) == 0:
        print("No resolved runs, so compare_speed.png was not made.")
        return
    p_nr_values = sorted(resolved["p_nr"].unique())
    markers = {a: MARKERS[i % len(MARKERS)] for i, a in enumerate(p_nr_values)}
    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    for chemo in ("healthy", "impaired"):
        for a in p_nr_values:
            part = resolved[(resolved["chemotaxis"] == chemo) & (resolved["p_nr"] == a)]
            if len(part) == 0:
                continue
            part = part.sort_values("p_mr")
            ax.plot(part["p_mr"], part["clear_tick"], marker=markers[a], color=CHEMO_COLOURS[chemo],
                    lw=1.6, ms=7, label=f"{chemo}, p_nr {a:g}")
    p_mr_values = sorted(resolved["p_mr"].unique())
    ax.set_xticks(p_mr_values)
    ax.set_xticklabels([f"{b:g}" for b in p_mr_values])
    ax.set_xlabel("macrophage recruitment  p_mr")
    ax.set_ylabel(f"tick at which mean c fell below {CLEAR_LEVEL}")
    ax.legend(frameon=False, fontsize=8)
    ax.set_title("Speed of resolution among the resolved runs (lower = faster)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


# 7: figure 4, cell populations in every run
def fig_cells(runs, path):
    """One panel per p_nr (rows) and p_mr (columns) with the three cell counts over time;
    colour = cell type (as in the video), solid line = healthy, dashed line = impaired."""
    p_nr_values = sorted({r["p_nr"] for r in runs})
    p_mr_values = sorted({r["p_mr"] for r in runs})
    cell_types = [("N", "active neutrophils", BLUE), ("A", "apoptotic neutrophils", ORANGE),
                  ("M", "macrophages", AQUA)]
    line_style = {"healthy": "-", "impaired": "--"}

    fig, axs = plt.subplots(len(p_nr_values), len(p_mr_values), figsize=(4.0 * len(p_mr_values), 2.7 * len(p_nr_values)),
                            sharex=True, sharey=True, squeeze=False)
    for run in runs:
        ax = axs[p_nr_values.index(run["p_nr"]), p_mr_values.index(run["p_mr"])]
        for column, _, colour in cell_types:
            ax.plot(run["table"]["tick"], run["table"][column], color=colour, lw=1.6,
                    ls=line_style[run["chemotaxis"]], alpha=0.95)
    for i, p_nr in enumerate(p_nr_values):
        for j, p_mr in enumerate(p_mr_values):
            ax = axs[i, j]
            ax.set_yscale("symlog", linthresh=10)      # log-like scale that still shows 0, so 4000 and 20 both fit
            ax.set_ylim(0, 6000)
            ax.set_yticks([0, 10, 100, 1000])
            ax.set_yticklabels(["0", "10", "100", "1000"])
            ax.set_title(f"p_nr {p_nr:g}, p_mr {p_mr:g}", fontsize=9)
            if j == 0:
                ax.set_ylabel("cells")
            if i == len(p_nr_values) - 1:
                ax.set_xlabel("time (ticks)")

    handles = [Line2D([], [], color=colour, lw=2, label=name) for _, name, colour in cell_types]
    handles += [Line2D([], [], color=INK2, lw=2, ls="-", label="healthy chemotaxis"),
                Line2D([], [], color=INK2, lw=2, ls="--", label="impaired chemotaxis")]
    fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=8.5, frameon=False)
    fig.suptitle("Cell populations over time in every run (log-like scale; one run per setting)",
                 fontsize=10.5, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    fig.savefig(path, dpi=140)
    plt.close(fig)


# 8: put it together
def main():
    """Load every finished run, measure it, print the comparison and save the table and figures."""
    if len(sys.argv) == 1:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        outputs_folder = os.path.join(root, "image_outputs")
    elif len(sys.argv) == 2:
        outputs_folder = sys.argv[1]
    else:
        raise ValueError("Error: use  python compare.py  or  python compare.py path/to/image_outputs")

    runs = load_runs(outputs_folder)
    if len(runs) == 0:
        raise ValueError(f"Error: no finished runs found in {outputs_folder} (run main.py first).")
    print(f"Found {len(runs)} runs in {outputs_folder}")

    df = build_table(runs)
    out_folder = os.path.join(outputs_folder, "comparison")
    os.makedirs(out_folder, exist_ok=True)
    df.to_csv(os.path.join(out_folder, "comparison.csv"), index=False)

    print("\n" + df[["chemotaxis", "p_nr", "p_mr", "outcome", "clear_tick", "peak_c", "tail_mean"]].to_string(index=False))
    print_factor_summary(df)

    fig_curves(runs, os.path.join(out_folder, "compare_curves.png"))
    fig_outcomes(df, os.path.join(out_folder, "compare_outcomes.png"))
    fig_speed(df, os.path.join(out_folder, "compare_speed.png"))
    fig_cells(runs, os.path.join(out_folder, "compare_cells.png"))
    print(f"\nSuccess! Table and four figures saved in {out_folder}")


if __name__ == "__main__":
    main()