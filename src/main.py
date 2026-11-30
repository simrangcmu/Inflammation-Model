"""
Run the whole project on the group's object-based model.

    python src/main.py             # Table 1 baseline, 12000 ticks, figures, video (slow)
    python src/main.py --quick     # 1500 ticks, short test of the whole pipeline
    python src/main.py --chemotaxis healthy impaired --pnr 0.005 0.02 --pmr 0.04
"""
import argparse, json, multiprocessing as mp, os, time
import numpy as np
import pandas as pd
import abm_runner, plots, video
from abm_runner import CHEMOTAXIS, describe, tag
from metrics import classify_state

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_TICKS = 12000


def _run_one(job):
    """Run one parameter set (or load its checkpoint); returns (name, records, snapshots)."""
    name, params, ticks, seed, snap_every = job
    import pickle
    ck = os.path.join(ROOT, "outputs", "checkpoints")
    os.makedirs(ck, exist_ok=True)
    path = os.path.join(ck, f"{name}_{ticks}_{seed}_{snap_every}.pkl")
    if os.path.exists(path):                      # finished earlier: reuse it
        with open(path, "rb") as f:
            rec, snaps = pickle.load(f)
        print(f"  loaded {name} from checkpoint", flush=True)
        return name, rec, snaps
    t0 = time.time()
    rec, snaps = abm_runner.run(ticks=ticks, seed=seed, snap_every=snap_every, **params)
    with open(path, "wb") as f:                   # keep it at once
        pickle.dump((rec, snaps), f)
    print(f"  finished {name:<9s} in {(time.time() - t0) / 60:5.1f} min", flush=True)
    return name, rec, snaps


def run_scenarios(runs, ticks, seed, snap_every):
    """Run the parameter sets in parallel, one process each."""
    jobs = [(n, p, ticks, seed, snap_every) for n, p in runs.items()]
    with mp.Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
        out = pool.map(_run_one, jobs, chunksize=1)
    return {n: r for n, r, _ in out}, {n: s for n, _, s in out}


def clear_tick(rec, threshold=0.01):
    """First tick at which mean c falls below `threshold`, or None if it never does."""
    below = np.flatnonzero(rec["c"] < threshold)
    return int(below[0]) if len(below) else None


def main():
    """Parse arguments, run the parameter sets, classify them, write figures, videos and summary."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(ROOT, "outputs"))
    ap.add_argument("--ticks", type=int, default=DEFAULT_TICKS)
    ap.add_argument("--chemotaxis", nargs="+", default=["healthy"], choices=list(CHEMOTAXIS))
    ap.add_argument("--pnr", type=float, nargs="+", default=[0.02])
    ap.add_argument("--pmr", type=float, nargs="+", default=[0.04])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--snap-every", type=int, default=20)
    ap.add_argument("--fps", type=int, default=25)
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    if args.quick:
        args.ticks = 1500
    os.makedirs(args.out, exist_ok=True)
    start = time.time()

    runs = {tag(c, a, b): dict(chemotaxis=c, p_nr=a, p_mr=b)
            for c in args.chemotaxis for a in args.pnr for b in args.pmr}
    titles = {n: describe(**p) for n, p in runs.items()}
    print(f"[1/3] agent-based model, {args.ticks} ticks, {len(runs)} runs")
    recs, snaps = run_scenarios(runs, args.ticks, args.seed, args.snap_every)

    print("[2/3] classifying trajectories")
    table = []
    for name, rec in recs.items():
        label, det = classify_state(rec["c"])
        table.append(dict(scenario=name, classified=label, clear_tick=clear_tick(rec), **det))
        print(f"  {name} -> {label:9s} clear tick {clear_tick(rec)}")

    print("[3/3] figures" + ("" if args.no_video else " and videos"))
    labels = {n: classify_state(r["c"])[0] for n, r in recs.items()}
    short = {n: f"{p['chemotaxis']}, p_nr {p['p_nr']}, p_mr {p['p_mr']}" for n, p in runs.items()}
    plots.fig_three_states(recs, labels, os.path.join(args.out, "fig1_time_series.png"), titles=short)
    plots.fig_cells(recs, short, os.path.join(args.out, "fig3_cell_counts.png"))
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

    with open(os.path.join(args.out, "results.json"), "w") as f:
        json.dump({"ticks": args.ticks, "seed": args.seed, "classification": table}, f, indent=2, default=float)
    write_summary(os.path.join(args.out, "summary.md"), args, table, recs)
    print(f"done in {(time.time() - start) / 60:.1f} min -> {args.out}")
    return 0


def write_summary(path, args, table, recs):
    """Write summary.md: one row per scenario with outcome, clear tick and cell peaks."""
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
