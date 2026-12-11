"""
Author: Srujana Dunnara
Verified and debugged by: AI (Claude)

Run the whole project on the group's object-based model.


What it does
  1. simulates the model for input (chemotaxis settings, p_nr values and p_mr values)
  2. labels each run resolved or chronic (metrics.classify_state) and finds when mean c clears
    3. writes figures, one mp4 per run and a per-tick table (time_series.csv) to image_outputs/ and mp4_output/
"""
import sys
import os

import numpy as np
import pandas as pd

import abm_runner   # builds and steps the group's simulation (simulation.py and the agent classes)
import plots        # static figures
import video        # mp4 renderer
from abm_runner import CHEMOTAXIS, describe, tag
from metrics import classify_state   # resolved / chronic label

# folders: HERE is src/, ROOT is the project folder that holds src/ , mp4_output/ , and image_outputs/
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_TICKS = 4000   # one tick = 1 minute in the paper, so 12000 ticks is about 8.3 days




def clear_tick(rec, threshold=0.01):
    """First tick at which mean c falls below the threshold, or None if it never does."""
    below = np.flatnonzero(rec["c"] < threshold)    # positions where mean c is under the threshold
    if len(below) > 0:
        return int(below[0])
    return None

def main():
    print("Let's simulate an immune system!")

    # four values after main.py: ticks chemotaxis p_nr p_mr
    if len(sys.argv) != 5:
        raise ValueError(
            "Error: incorrect number of command line arguments. Four desired."
        )

    ticks = int(sys.argv[1])
    #chemotaxis = healthy or impaired
    chemotaxis = sys.argv[2]
    p_nr = float(sys.argv[3])
    p_mr = float(sys.argv[4])

    # check the values before doing any work
    if chemotaxis not in abm_runner.CHEMOTAXIS:
        raise ValueError(
            f"Error: chemotaxis must be one of {list(abm_runner.CHEMOTAXIS)}, got '{chemotaxis}'."
        )
    if ticks <= 0:
        raise ValueError("Error: ticks must be greater than 0.")
    if not (0 <= p_nr <= 1) or not (0 <= p_mr <= 1):
        raise ValueError("Error: p_nr and p_mr must be between 0 and 1.")

    # settings that are not command-line arguments
    seed = 0
    snap_every = 20
    fps = 25

    # establish the output path: <project folder>/mp4_output/<tag>.mp4
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_folder = os.path.join(root, "mp4_output")
    os.makedirs(output_folder, exist_ok=True)
    tag = abm_runner.tag(chemotaxis, p_nr, p_mr)
    video_path = os.path.join(output_folder, f"{tag}.mp4")

   
    # run the simulation for the given parameters
    rec, snaps = abm_runner.run(chemotaxis=chemotaxis, p_nr=p_nr, p_mr=p_mr, ticks=ticks,
                                seed=seed, snap_every=snap_every, progress=True)

    # label the run: resolved or chronic, and when mean c first drops below 0.01
    label, details = classify_state(rec["c"])
    cleared_at = clear_tick(rec)
    if cleared_at is None:
        clear_text = "not cleared"
    else:
        clear_text = f"tick {cleared_at}"
    print(f"Outcome: {label}; mean c first below 0.01: {clear_text}")

    # one folder per run, so different runs do not overwrite each other
    run_folder = os.path.join(root, "image_outputs", tag)
    os.makedirs(run_folder, exist_ok=True)

    # per-tick numbers, one row per tick (opens in Excel)
    table = pd.DataFrame({"tick": np.arange(len(rec["c"])), **rec})
    table.to_csv(os.path.join(run_folder, "time_series.csv"), index=False)

    # summary of the run as a text file
    with open(os.path.join(run_folder, "summary.txt"), "w") as f:
        f.write(f"Run: {tag}\n")
        f.write(f"Ticks: {ticks}\n")
        f.write(f"Seed: {seed}\n")
        f.write(f"Chemotaxis: {chemotaxis}\n")
        f.write(f"p_nr: {p_nr}\n")
        f.write(f"p_mr: {p_mr}\n")
        f.write(f"Outcome: {label}\n")
        f.write(f"Mean c first below 0.01: {clear_text}\n")
        f.write(f"Mean c over the last 20% of the run: {details['tail_mean']:.5f}\n")
        f.write(f"Final mean c: {rec['c'][-1]:.5f}\n")
        f.write(f"Final mean g: {rec['g'][-1]:.5f}\n")
        f.write(f"Final active neutrophils: {rec['N'][-1]:.0f}\n")
        f.write(f"Final apoptotic neutrophils: {rec['A'][-1]:.0f}\n")
        f.write(f"Final macrophages: {rec['M'][-1]:.0f}\n")
    print(f"Saved time_series.csv and summary.txt in {run_folder}")


    # the plot functions take dictionaries keyed by run name, so wrap this one run
    recs = {tag: rec}
    snaps_by_name = {tag: snaps}
    labels = {tag: label}
    short = {tag: f"{chemotaxis}, p_nr {p_nr}, p_mr {p_mr}"}    # short title for the panels

    # five evenly spaced ticks, from the start to the end of the run
    times = np.linspace(0, ticks, 5).round().astype(int).tolist()

    # generate the figures (calls functions in plots.py) and save them in the run's folder
    plots.fig_three_states(recs, labels, os.path.join(run_folder, "time_series.png"), titles=short)
    plots.fig_cells(recs, short, os.path.join(run_folder, "cell_counts.png"))
    plots.fig_snapshots(snaps_by_name, short, times, os.path.join(run_folder, "grid_snapshots.png"))
    plots.fig_heatmaps(snaps_by_name, short, times, os.path.join(run_folder, "heatmaps.png"))
    print(f"Saved four figures in {run_folder}")

    # make the video of the run, saved where the dashboard looks for it
    title = f"{abm_runner.describe(chemotaxis, p_nr, p_mr)} ({label})"
    video.render_scenario(video_path, snaps, rec, title, fps=fps)
    print(f"Saved video: {video_path}")

    print(f"Success! Finished {tag}")

if __name__ == "__main__":
    main()