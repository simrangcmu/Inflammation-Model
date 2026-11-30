"""
Run the whole project on the group's object-based model.

    python src/main.py             # Table 1 baseline, 12000 ticks, figures, video (slow)
    python src/main.py --quick     # 1500 ticks, short test of the whole pipeline
    python src/main.py --chemotaxis healthy impaired --pnr 0.005 0.02 --pmr 0.04

What it does
  1. simulates the model for every combination of the chosen chemotaxis settings, p_nr values and p_mr values
  2. labels each run resolved or chronic (metrics.classify_state) and finds when mean c clears
  3. writes figures, one mp4 per run, a per-tick table (time_series.csv), results.json and summary.md to outputs/
"""
import argparse
import json
import multiprocessing as mp   # runs several parameter sets at the same time, one per CPU core
import os
import time

import numpy as np
import pandas as pd

import abm_runner   # builds and steps the group's simulation (simulation.py and the agent classes)
import plots        # static figures
import video        # mp4 renderer
from abm_runner import CHEMOTAXIS, describe, tag
from metrics import classify_state   # resolved / chronic label

# folders: HERE is src/, ROOT is the project folder that holds src/ and outputs/
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_TICKS = 4000   # one tick = 1 minute in the paper, so 12000 ticks is about 8.3 days


def _run_one(job):
    """Run one parameter set (or load its checkpoint); returns (name, records, snapshots)."""
    name, params, ticks, seed, snap_every = job
    import pickle
    # each finished run is saved in outputs/checkpoints so a stopped job does not lose it
    ck = os.path.join(ROOT, "outputs", "checkpoints")
    os.makedirs(ck, exist_ok=True)
    # the file name holds everything that changes the result, so a different setting never reuses an old file
    path = os.path.join(ck, f"{name}_{ticks}_{seed}_{snap_every}.pkl")
    if os.path.exists(path):                      # finished earlier: reuse it
        with open(path, "rb") as f:
            rec, snaps = pickle.load(f)
        print(f"  loaded {name} from checkpoint", flush=True)
        return name, rec, snaps
    t0 = time.time()
    # the actual simulation: rec holds per-tick numbers, snaps holds the grids and cell positions for videos
    rec, snaps = abm_runner.run(ticks=ticks, seed=seed, snap_every=snap_every, **params)
    with open(path, "wb") as f:                   # keep it at once
        pickle.dump((rec, snaps), f)
    print(f"  finished {name:<9s} in {(time.time() - t0) / 60:5.1f} min", flush=True)
    return name, rec, snaps


def run_scenarios(runs, ticks, seed, snap_every):
    """Run the parameter sets in parallel, one process each."""
    jobs = [(n, p, ticks, seed, snap_every) for n, p in runs.items()]
    # never start more worker processes than there are runs or CPU cores
    with mp.Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
        out = pool.map(_run_one, jobs, chunksize=1)   # chunksize=1: hand out one run at a time
    # split the (name, records, snapshots) triples into two dictionaries keyed by run name
    return {n: r for n, r, _ in out}, {n: s for n, _, s in out}


def clear_tick(rec, threshold=0.01):
    """First tick at which mean c falls below `threshold`, or None if it never does."""
    below = np.flatnonzero(rec["c"] < threshold)   # indices of all ticks where mean c is under the threshold
    return int(below[0]) if len(below) else None


def main():
    """Parse arguments, run the parameter sets, classify them, write figures, videos and summary."""
    # ---- command-line options ----
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(ROOT, "outputs"))                 # where results are written
    ap.add_argument("--ticks", type=int, default=DEFAULT_TICKS)                     # run length
    ap.add_argument("--chemotaxis", nargs="+", default=["healthy"], choices=list(CHEMOTAXIS))   # healthy and/or impaired
    ap.add_argument("--pnr", type=float, nargs="+", default=[0.02])                 # neutrophil recruitment (Table 1: 0.02)
    ap.add_argument("--pmr", type=float, nargs="+", default=[0.04])                 # macrophage recruitment (Table 1: 0.04)
    ap.add_argument("--seed", type=int, default=0)                                  # random seed, same seed = same run
    ap.add_argument("--snap-every", type=int, default=20)                           # video frame every N ticks
    ap.add_argument("--fps", type=int, default=25)                                  # video frames per second
    ap.add_argument("--no-video", action="store_true")                              # skip the mp4 files
    ap.add_argument("--quick", action="store_true")                                 # short test run
    args = ap.parse_args()
    if args.quick:
        args.ticks = 1500
    os.makedirs(args.out, exist_ok=True)
    start = time.time()

    # ---- step 1: build one run for every combination of chemotaxis, p_nr and p_mr, then simulate them ----
    runs = {tag(c, a, b): dict(chemotaxis=c, p_nr=a, p_mr=b)
            for c in args.chemotaxis for a in args.pnr for b in args.pmr}
    titles = {n: describe(**p) for n, p in runs.items()}    # long titles for the videos
    print(f"[1/3] agent-based model, {args.ticks} ticks, {len(runs)} runs")
    recs, snaps = run_scenarios(runs, args.ticks, args.seed, args.snap_every)

    # ---- step 2: label every run as resolved or chronic ----
    print("[2/3] classifying trajectories")
    table = []
    for name, rec in recs.items():
        label, det = classify_state(rec["c"])    # looks only at the mean c series (not g)
        table.append(dict(scenario=name, classified=label, clear_tick=clear_tick(rec), **det))
        print(f"  {name} -> {label:9s} clear tick {clear_tick(rec)}")

    # ---- step 3: figures and videos ----
    print("[3/3] figures" + ("" if args.no_video else " and videos"))
    labels = {n: classify_state(r["c"])[0] for n, r in recs.items()}
    short = {n: f"{p['chemotaxis']}, p_nr {p['p_nr']}, p_mr {p['p_mr']}" for n, p in runs.items()}   # short panel titles
    plots.fig_three_states(recs, labels, os.path.join(args.out, "fig1_time_series.png"), titles=short)
    plots.fig_cells(recs, short, os.path.join(args.out, "fig3_cell_counts.png"))
    # five evenly spaced times (start to end) for the snapshot and heat-map figures
    times = np.linspace(0, args.ticks, 5).round().astype(int).tolist()
    plots.fig_snapshots(snaps, short, times, os.path.join(args.out, "fig4_grid_snapshots.png"))
    plots.fig_heatmaps(snaps, short, times, os.path.join(args.out, "fig6_heatmaps.png"))
    if not args.no_video:
        for name in recs:        # one video per run
            video.render_scenario(os.path.join(args.out, f"video_{name}.mp4"),
                                  snaps[name], recs[name], titles[name], fps=args.fps)

    # every run's per-tick numbers in one table (opens in Excel): run, tick, c, g, cmax, N, A, M, Mact
    rows = [pd.DataFrame({"run": n, "tick": np.arange(len(r["c"])), **r}) for n, r in recs.items()]
    pd.concat(rows).to_csv(os.path.join(args.out, "time_series.csv"), index=False)

    # outcome of each run, in a machine-readable file
    with open(os.path.join(args.out, "results.json"), "w") as f:
        json.dump({"ticks": args.ticks, "seed": args.seed, "classification": table}, f, indent=2, default=float)
    # outcome of each run, in a readable file
    write_summary(os.path.join(args.out, "summary.md"), args, table, recs)
    print(f"done in {(time.time() - start) / 60:.1f} min -> {args.out}")
    return 0


def write_summary(path, args, table, recs):
    """Write summary.md: one row per scenario with outcome, clear tick and cell peaks."""
    # first table: the outcome of each run
    lines = ["# Run summary", "", f"{args.ticks} ticks, seed {args.seed}.", "",
             "## Outcomes (metrics.classify_state; clear tick = first tick with mean c below 0.01)", "",
             "| scenario | classified | clear tick | tail mean | relative swing |", "|---|---|---|---|---|"]
    for r in table:
        lines.append(f"| {r['scenario']} | {r['classified']} | {r['clear_tick']} | {r['tail_mean']:.4g} | {r['relative_swing']:.3g} |")
    # second table: what the tissue looks like at the last tick ([-1] is the last recorded value)
    lines += ["", "## End state of each run", "",
              "| scenario | neutrophils | apoptotic | macrophages | activated | mean c | mean g |", "|---|---|---|---|---|---|---|"]
    for n, r in recs.items():
        lines.append(f"| {n} | {r['N'][-1]:.0f} | {r['A'][-1]:.0f} | {r['M'][-1]:.0f} | {r['Mact'][-1]:.0f} | "
                     f"{r['c'][-1]:.4f} | {r['g'][-1]:.5f} |")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    # exit with main()'s return value (0 = success)
    raise SystemExit(main())
