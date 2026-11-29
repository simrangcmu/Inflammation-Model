"""
Run the whole project on the group's object-based model (simulation.py, grid.py, environment.py,
active_neutrophils.py, apoptotic_neutrophils.py, macrophage.py).

    python src/main.py             # full run: 12000 ticks, 3 scenarios, figures, videos (a few hours: the object model is slow)
    python src/main.py --quick     # 1500 ticks, short test of the whole pipeline (about 10 minutes)

What it does
  1. simulates the spatial agent-based model (Bayani et al. 2020) for three named runs (abm_runner.SCENARIOS):
       healthy    Table 1 values: healthy chemotaxis, p_nr = 0.02, p_mr = 0.04
       impaired   the same recruitment with impaired neutrophil chemotaxis (k = 8, sigma = 1.2)
       low_pnr    healthy chemotaxis with lower neutrophil recruitment (p_nr = 0.005)
  2. labels every trajectory resolved or chronic (metrics.classify_state) and records when mean c clears
  3. writes figures, one mp4 per run (for the dashboard), a results table and a summary into outputs/
"""
import argparse
import json
import multiprocessing as mp
import os
import time

import numpy as np

import abm_runner
import plots
import video
from abm_runner import LABELS, SCENARIOS
from metrics import classify_state

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_TICKS = 12000


def _run_one(job):
    name, ticks, seed, snap_every = job
    t0 = time.time()
    rec, snaps = abm_runner.run(ticks=ticks, seed=seed, snap_every=snap_every, **SCENARIOS[name])
    print(f"  finished {name:<9s} in {(time.time() - t0) / 60:5.1f} min", flush=True)
    return name, rec, snaps


def run_scenarios(ticks, seed, snap_every, names=None):
    names = list(names or SCENARIOS)
    jobs = [(n, ticks, seed, snap_every) for n in names]
    with mp.Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
        out = pool.map(_run_one, jobs, chunksize=1)
    return {n: r for n, r, _ in out}, {n: s for n, _, s in out}


def clear_tick(rec, threshold=0.01):
    below = np.flatnonzero(rec["c"] < threshold)
    return int(below[0]) if len(below) else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(ROOT, "outputs"), help="output folder")
    ap.add_argument("--ticks", type=int, default=DEFAULT_TICKS, help="ticks to simulate (1440 ticks = 1 day, assumed)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--snap-every", type=int, default=20, help="video frame spacing in ticks")
    ap.add_argument("--fps", type=int, default=25)
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--quick", action="store_true", help="short test run: 1500 ticks, fewer bootstraps")
    args = ap.parse_args()
    if args.quick:
        args.ticks = 1500
    os.makedirs(args.out, exist_ok=True)
    start = time.time()

    print(f"[1/3] agent-based model (group's object-based code), {args.ticks} ticks, {len(SCENARIOS)} runs")
    recs, snaps = run_scenarios(args.ticks, args.seed, args.snap_every)

    print("[2/3] classifying trajectories")
    table = []
    for name, rec in recs.items():
        label, det = classify_state(rec["c"])
        table.append(dict(scenario=name, classified=label, clear_tick=clear_tick(rec), **det))
        print(f"  {name:9s} -> {label:9s} clear tick {clear_tick(rec)}")

    print("[3/3] figures" + ("" if args.no_video else " and videos"))
    labels = {n: classify_state(r["c"])[0] for n, r in recs.items()}
    short = {"healthy": "Healthy chemotaxis", "impaired": "Impaired chemotaxis", "low_pnr": "Low p_nr (0.005)"}
    plots.fig_three_states(recs, labels, os.path.join(args.out, "fig1_time_series.png"), titles=short)
    plots.fig_cells(recs, short, os.path.join(args.out, "fig3_cell_counts.png"))
    times = np.linspace(0, args.ticks, 5).round().astype(int).tolist()
    plots.fig_snapshots(snaps, short, times, os.path.join(args.out, "fig4_grid_snapshots.png"))
    plots.fig_heatmaps(snaps, short, times, os.path.join(args.out, "fig6_heatmaps.png"))
    if not args.no_video:
        for name in recs:        # one video per run, for the dashboard
            video.render_scenario(os.path.join(args.out, f"video_{name}.mp4"),
                                  snaps[name], recs[name], LABELS[name], fps=args.fps)

    np.savez_compressed(os.path.join(args.out, "abm_time_series.npz"),
                        **{f"{n}_{k}": v for n, r in recs.items() for k, v in r.items()})
    with open(os.path.join(args.out, "results.json"), "w") as f:
        json.dump({"ticks": args.ticks, "seed": args.seed, "classification": table}, f, indent=2, default=float)
    write_summary(os.path.join(args.out, "summary.md"), args, table, recs)
    print(f"done in {(time.time() - start) / 60:.1f} min -> {args.out}")
    return 0


def write_summary(path, args, table, recs):
    lines = ["# Run summary", "", f"{args.ticks} ticks, seed {args.seed}.", "",
             "## Outcomes (metrics.classify_state; clear tick = first tick with mean c below 0.01)", "",
             "| scenario | classified | clear tick | tail mean | relative swing |", "|---|---|---|---|---|"]
    for r in table:
        lines.append(f"| {r['scenario']} | {r['classified']} | {r['clear_tick']} | {r['tail_mean']:.4g} | {r['relative_swing']:.3g} |")
    lines += ["", "## End state of each run", "",
              "| scenario | neutrophils | apoptotic | macrophages | activated | mean c | mean g |", "|---|---|---|---|---|---|---|"]
    for n, r in recs.items():
        lines.append(f"| {n} | {r['N'][-1]:.0f} | {r['A'][-1]:.0f} | {r['M'][-1]:.0f} | {r['Mact'][-1]:.0f} | "
                     f"{r['c'][-1]:.4f} | {r['g'][-1]:.5f} |")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
