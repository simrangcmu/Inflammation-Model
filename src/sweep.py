"""
Recruitment sweep on the group's object-based model: neutrophil (p_nr) and macrophage (p_mr)
recruitment probabilities at the paper's two chemotaxis settings.

    python src/sweep.py                                  # default grid, 12000 ticks, seed 0, one video per run
    python src/sweep.py --pnr 0.005 0.02 --pmr 0.04      # choose the values
    python src/sweep.py --no-video --ticks 4000          # quicker
    python src/sweep.py --plot-only                      # redraw the figure from outputs/sweep/sweep_runs.csv

The object-based model is slow (about 0.4 s per tick with 4000 neutrophils), so every finished run is
appended to outputs/sweep/sweep_runs.csv at once and a restart skips runs that are already there.
Writes, per run: outputs/sweep/series_<tag>_seed<N>.csv (mean c, g and cell counts for every tick)
and outputs/sweep/videos/<tag>.mp4; and once: outputs/sweep/sweep_runs.csv, manifest.json (for the
dashboard) and fig8_recruitment_sweep.png.
<tag> looks like healthy_pnr0.005_pmr0.04.
"""
import argparse
import json
import multiprocessing as mp   # run several parameter sets at the same time, one per CPU core
import os

import matplotlib
matplotlib.use("Agg")          # draw figures to files without opening a window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import abm_runner                         # builds and steps the group's simulation
from metrics import classify_state        # resolved / chronic label
from plots import AQUA, INK, INK2, ORANGE # shared figure colours

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # project folder (holds src/ and outputs/)
# default grid: every combination of these values is run
PNR = [0.005, 0.01, 0.02]      # neutrophil recruitment probabilities (Table 1 value is 0.02)
PMR = [0.01, 0.02, 0.04]       # macrophage recruitment probabilities (Table 1 value is 0.04)
CHEMOTAXIS = ["healthy", "impaired"]   # the paper's two chemotaxis settings


def tag_of(chemotaxis, p_nr, p_mr):
    """Build the file-name tag for one parameter set, e.g. healthy_pnr0.005_pmr0.04."""
    return f"{chemotaxis}_pnr{p_nr}_pmr{p_mr}"


def _one(job):
    """Run one parameter set, save its series and (optionally) its video; returns a result row."""
    chemotaxis, p_nr, p_mr, seed, ticks, out_dir, video_on = job
    # simulate; snapshots (grids and cell positions for the video) are only kept when a video is wanted
    rec, snaps = abm_runner.run(chemotaxis, p_nr, p_mr, ticks=ticks, seed=seed, snap_every=20 if video_on else 0, progress=True)
    tag = tag_of(chemotaxis, p_nr, p_mr)
    # per-tick numbers for this run, as a table that opens in Excel
    pd.DataFrame({"tick": np.arange(len(rec["c"])), **rec}).to_csv(
        os.path.join(out_dir, f"series_{tag}_seed{seed}.csv"), index=False)
    label, _ = classify_state(rec["c"])          # resolved or chronic (looks only at mean c)
    below = np.flatnonzero(rec["c"] < 0.01)      # all ticks where mean c is under the clear threshold
    if video_on:
        import video                             # imported here so --no-video runs do not need the video code
        title = f"{chemotaxis.capitalize()} chemotaxis, p_nr = {p_nr}, p_mr = {p_mr}  ({label})"
        video.render_scenario(os.path.join(out_dir, "videos", f"{tag}.mp4"), snaps, rec, title, progress=False)
    # one row of the results table; clear_tick is the first tick below the threshold, or None
    return dict(chemotaxis=chemotaxis, p_nr=p_nr, p_mr=p_mr, seed=seed, ticks=ticks, outcome=label,
                clear_tick=int(below[0]) if len(below) else None,
                neutrophil_peak=int(rec["N"].max()), macrophage_peak=int(rec["M"].max()),
                activated_peak=int(rec["Mact"].max()), c_end=round(float(rec["c"][-1]), 5), g_end=round(float(rec["g"][-1]), 5))


def run(out_dir, pnr, pmr, chemotaxis, seeds, ticks, video_on):
    """Run every parameter set not yet in sweep_runs.csv, in parallel, appending each result as it finishes."""
    os.makedirs(os.path.join(out_dir, "videos"), exist_ok=True)
    csv = os.path.join(out_dir, "sweep_runs.csv")
    # runs already saved in the results table are skipped, so a stopped sweep can be restarted
    done = set()
    if os.path.exists(csv):
        d = pd.read_csv(csv)
        done = set(zip(d.chemotaxis, d.p_nr, d.p_mr, d.seed, d.ticks))
    # every combination of chemotaxis, p_nr, p_mr and seed that is not done yet
    jobs = [(c, a, b, s, ticks, out_dir, video_on) for c in chemotaxis for a in pnr for b in pmr for s in seeds
            if (c, a, b, s, ticks) not in done]
    # slowest runs (most neutrophils) first so the cores stay busy to the end
    jobs.sort(key=lambda j: -j[1])
    print(f"  {len(done)} runs already done, {len(jobs)} to run", flush=True)
    with mp.Pool(min(len(jobs), os.cpu_count() or 1) or 1) as pool:
        # imap_unordered hands back each result as soon as that run finishes, in any order
        for i, r in enumerate(pool.imap_unordered(_one, jobs, chunksize=1), 1):
            # append this run's row to the table right away (write the header only for a new file)
            pd.DataFrame([r]).to_csv(csv, mode="a", header=not os.path.exists(csv), index=False)
            print(f"  {i}/{len(jobs)} {r['chemotaxis']} p_nr={r['p_nr']} p_mr={r['p_mr']} seed={r['seed']} -> "
                  f"{r['outcome']} (clear tick {r['clear_tick']})", flush=True)
    return csv


def write_manifest(out_dir, csv):
    """List every video with its parameters, so the dashboard can look one up from the chosen values."""
    d = pd.read_csv(csv)
    # keep one row per parameter set: the lowest seed, and the latest row if a set was run twice
    d = d[d.seed == d.seed.min()].drop_duplicates(["chemotaxis", "p_nr", "p_mr"], keep="last")
    rows = []
    for _, r in d.iterrows():
        # turn numpy values into plain Python values (and missing values into None) so json can save them
        row = {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in r.items()}
        row["file"] = f"videos/{tag_of(r.chemotaxis, r.p_nr, r.p_mr)}.mp4"      # where the dashboard finds the video
        row["k_grad"], row["sigma_mem"] = (abm_runner.CHEMOTAXIS[r.chemotaxis][k] for k in ("k", "sigma"))
        rows.append(row)
    # the lists of available values let the dashboard build its selectors
    manifest = dict(ticks_per_day=abm_runner.TICKS_PER_DAY,
                    p_nr_values=sorted(d.p_nr.unique().tolist()), p_mr_values=sorted(d.p_mr.unique().tolist()),
                    chemotaxis_values=sorted(d.chemotaxis.unique().tolist()), videos=rows)
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)


def plot(csv, path):
    """Draw the p_nr x p_mr heat map of outcomes from sweep_runs.csv."""
    d = pd.read_csv(csv)
    settings = [c for c in CHEMOTAXIS if c in set(d.chemotaxis)]     # one panel per chemotaxis setting that was run
    fig, axs = plt.subplots(1, len(settings), figsize=(5.6 * len(settings), 4.4), squeeze=False)
    for ax, st in zip(axs[0], settings):
        s = d[d.chemotaxis == st]
        pnr, pmr = sorted(s.p_nr.unique()), sorted(s.p_mr.unique())
        resolved = np.zeros((len(pnr), len(pmr)))      # fraction of runs resolved in each cell (0 to 1)
        for i, a in enumerate(pnr):
            for j, b in enumerate(pmr):
                c = s[(s.p_nr == a) & (s.p_mr == b)]
                resolved[i, j] = (c.outcome == "resolved").mean() if len(c) else np.nan
                clear = c.clear_tick.dropna()
                # text in each cell: median clear tick (or "not cleared") and how many runs it covers
                ax.text(j, i, (f"{int(clear.median())}" if len(clear) else "not cleared") + f"\n({len(c)} run{'s' * (len(c) != 1)})",
                        ha="center", va="center", fontsize=9, color=INK)
        # colour each cell by the fraction resolved (orange = none, green = all); empty cells are left blank
        ax.imshow(np.ma.masked_invalid(resolved), origin="lower", aspect="auto", vmin=0, vmax=1,
                  cmap=matplotlib.colors.ListedColormap([ORANGE, "#f0c9a8", "#bfe3d2", AQUA]))
        ax.set_xticks(range(len(pmr))); ax.set_xticklabels(pmr)
        ax.set_yticks(range(len(pnr))); ax.set_yticklabels(pnr)
        ax.set_xlabel("macrophage recruitment  p_mr"); ax.set_ylabel("neutrophil recruitment  p_nr")
        ax.grid(False)
        k = abm_runner.CHEMOTAXIS[st]
        ax.set_title(f"{st.capitalize()} chemotaxis (k = {k['k']:g}, sigma = {k['sigma']:g})", fontsize=10)
    fig.suptitle("Tick at which mean c falls below 0.01 (text); green = resolved by the end of the run, orange = not",
                 fontsize=10, color=INK2, y=1.0)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    # command-line options (see the examples at the top of the file)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(ROOT, "outputs", "sweep"))                      # output folder
    ap.add_argument("--pnr", type=float, nargs="+", default=PNR)                                  # p_nr values
    ap.add_argument("--pmr", type=float, nargs="+", default=PMR)                                  # p_mr values
    ap.add_argument("--chemotaxis", nargs="+", default=CHEMOTAXIS, choices=list(abm_runner.CHEMOTAXIS))   # healthy and/or impaired
    ap.add_argument("--seeds", type=int, nargs="+", default=[0])                                  # random seeds (more seeds = repeats)
    ap.add_argument("--ticks", type=int, default=4000)                                           # run length
    ap.add_argument("--no-video", action="store_true")                                            # skip the mp4 files
    ap.add_argument("--plot-only", action="store_true")                                           # only redraw from saved results
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    csv = os.path.join(a.out, "sweep_runs.csv")
    if not a.plot_only:
        run(a.out, a.pnr, a.pmr, a.chemotaxis, a.seeds, a.ticks, not a.no_video)
    write_manifest(a.out, csv)                                    # dashboard lookup file
    plot(csv, os.path.join(a.out, "fig8_recruitment_sweep.png"))  # summary heat map
