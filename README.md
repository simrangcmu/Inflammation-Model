# Spatial Agent-Based Model of Inflammation Resolution

Programming Project Repository for 02-601 Programming for Scientists

 
## 1. Background & Scientific Problem 
 
When you cut your finger or sprain an ankle, your body sends in immune cells to deal with the damage. Two kinds matter
here. **Neutrophils** arrive first, within minutes; they attack germs and clear debris, but they are short-lived and the
signals they release add to the inflammation (the redness and swelling). **Macrophages** arrive later; they clean up the
dying neutrophils and release signals that calm the inflammation down. If the cleanup keeps pace, the inflammation fades and the tissue heals. If it falls behind, the dying neutrophils burst and release even more of the inflammatory signal, and
the inflammation can stay switched on instead of fading, known as chronic inflammation. 

Bayani et al. (2020) showed that with an agent-based model, *where* cells are matters: macrophages must physically reach apoptotic neutrophils before those burst.

We reimplemented this model in Python by building a simulation of a small patch of injured tissue, with every immune cell as its own simulated "agent", to ask what makes the difference between healing and lingering inflammation. The simulation covers the first days after an injury (the runs here are 4000 minutes, about 2.8 days), not the months or years of long-term illness. You can watch the simulated cells move in the videos located in the simulation tab of the dashboard. 

Together, we wanted to know more about: **how do neutrophil chemotaxis and the recruitment probabilities of neutrophils (p_nr) and macrophages (p_mr) change whether and how fast inflammation resolves?**

## 2. Model and theory

Tissue is a periodic 100 x 100 grid. Two fields live on it: pro-inflammatory signal c and anti-inflammatory signal g.
Each follows diffusion with decay plus release by cells:

    dc/dt = D * laplacian(c) - gamma * c + (release of c by damage, neutrophils and burst apoptotic cells)
    dg/dt = D * laplacian(g) - gamma * g + (release of g by activated macrophages)

with D = 1.5 and gamma = 0.002; each tick is 10 sub-steps of dt = 0.1. A damaged disc (radius 10) starts at c = 1.

Agents:
- **Neutrophils** are recruited every 2 ticks where c > 0.05 and g < 0.015 (probability p_nr, cap 4000). They move 2 steps per tick,
  following the c gradient with weight exp(k * dc) combined with a Gaussian directional memory of width sigma. They release c,
  and after a lifespan of 60 to 1440 ticks become apoptotic.
- **Apoptotic neutrophils** burst after 60 to 720 ticks (secondary necrosis) and release a pulse of c.
- **Macrophages** are recruited every 5 ticks where c > 0.4 (probability p_mr, cap 1000), move 1 step per tick, eat apoptotic
  cells, become activated after the first, release g, and leave when local c is very low.
- **Chemotaxis settings** from the paper (Table 1): healthy k = 80, sigma = 1.0; impaired k = 8, sigma = 1.2.
We apply the impaired settings to neutrophils only; macrophages always keep the healthy values.
This follows the paper: the healthy and COPD values were calibrated from tracks of neutrophils (healthy people and
people with COPD), and its impaired-chemotaxis figure (Fig 11) is labelled "impaired neutrophil chemotaxis". The paper
gives macrophages the same chemotaxis rule as neutrophils, but it reports no macrophage-specific impaired values and does not test impaired macrophages, so we did not either.

An outcome is labelled **resolved** if the average of mean c over the last 20% of the run is below 25% of its starting
value, otherwise **chronic**. The **clear tick** is the first tick where mean c drops below 0.01. Both are our own
definitions, not the paper's, and neither looks at g. Bayani et al. (2020) take one tick as one minute, so 1440 ticks = 1 day.

## 3. Install and run

Python 3.11 or newer.

    pip install numpy matplotlib pandas imageio imageio-ffmpeg seaborn streamlit plotly pytest
    cd src
    python main.py 4000 healthy 0.005 0.02


main.py runs **one** simulation and takes four arguments, in this order: 
| Argument | Meaning | Allowed values |
|---|---|---|
| `ticks` | length of the run (1 tick = 1 minute) | a whole number above 0, e.g. 4000 (about 2.8 days) |
| `chemotaxis` | neutrophil chemotaxis setting | `healthy` or `impaired` |
| `p_nr` | neutrophil recruitment probability | 0 to 1, e.g. 0.005, 0.01, 0.02 |
| `p_mr` | macrophage recruitment probability | 0 to 1, e.g. 0.01, 0.02, 0.04 |
 
A 4000-tick run is slow because the model is object-based (it can take tens of minutes or more, depending on the parameters); a status line is printed every 500 ticks. Run one combination per command. The random seed is fixed at 0.

## 4. Example run and result

    python main.py 4000 healthy 0.005 0.04

With healthy chemotaxis and low neutrophil recruitment, mean c falls below 0.01 at tick 1714 and the run is labelled
resolved. A run of only 1500 ticks with the same settings did not clear and was labelled chronic, which shows that the
label depends on the length of the run. [TODO: replace or confirm these numbers with your own run of the final code, and
add one or two sentences reading `time_series.png`, `cell_counts.png` and the video: when the neutrophils peak, when the macrophages arrive, and when mean c drops.]

What the output figures show:
- `time_series.png`: mean c and g over time (inflammation falls for resolved runs, stays up for chronic ones).
- `cell_counts.png`: active neutrophils, apoptotic cells and macrophages over time.
- `grid_snapshots.png`: the grid at several times (grey = c; dots = cells).
- `heatmaps.png`: c and g fields at selected times.
- the `.mp4`: the grid, c and g heat maps and the mean c and g curves, tick by tick.

## 5. Dashboard 
Rather than just displaying each of the runs on its own with the neutrophil recruitment probability and the macrophage recruitment probability, we decided to display it in an educational dashboard format so it is interactive for the user. The dashboard is split between three different tabs: background and model, simulation, and takeaways. 

The **background and model** talks briefly about how inflammation works, the pro-inflammatory and anti-inflammatory mediators involved, recruitment and movement schedules of macrophages and neutrophils, properties of macrophages, cytokines involvement, and whether it resolves to chronic or resolved state. 

The **simulation** tab allows users to pick the cytokine condition, and use the sliders to pick the selected PNR and PMR values. This pulls up the video of the example run and result (chronic or stable) for those inputs. There are 18 different combinations that the user can play around with. 

The **discussion and takeaways** tab explains how the simualtions rely on combinations of macrophage and neutrophil recruitment and their combined effects. It also mentions the limitations and future directions. 


## 6. Packages used and why
 
| Package | Used in | Why we use it |
|---|---|---|
| numpy | model, runner, plots, video | Holds the c and g fields as 100 x 100 arrays, does the diffusion update on whole arrays at once, and stores every recorded time series. `np.random.seed` makes runs repeatable. |
| matplotlib | `plots.py`, `video.py` | Draws the static figures and every frame of the video. The `Agg` backend draws to memory without a window, so the code also runs on a machine with no screen. |
| pandas | `main.py`, `compare.py` | Writes each run's per-tick record to `time_series.csv` and reads the CSVs back to build the comparison table. |
| imageio, imageio-ffmpeg | `video.py` | Writes the frames into an mp4 file one at a time, so memory stays small for long runs. imageio-ffmpeg supplies the H.264 encoder. |
| seaborn | `compare.py` | Heat map and colour palettes for the comparison figures. |
| streamlit | `dashboard/` | Builds the dashboard (tabs, controls, video player) without writing web code. |
| plotly | `dashboard/visualizations.py` | The interactive recruitment and movement schedule chart in the dashboard. |
| pytest | `src/tests/` | Runs the test suite. |
 
Standard library only: `random` (the model's random events and recruitment), `sys` and `os` (command-line arguments and
file paths), `unittest.mock` (tests).

## 7. Files

| File | Role |
|---|---|
| `src/main.py` | entry point: reads the four arguments, runs one simulation, classifies it, writes the table, summary, figures and video |
| `src/abm_runner.py` | builds the group's `simulation`, steps it and records mean c, g and cell counts (`rec`) and field snapshots (`snaps`) |
| `src/simulation.py`, `grid.py`, `environment.py` | tick loop and recruitment; periodic grid; c and g fields |
| `src/active_neutrophils.py`, `apoptotic_neutrophils.py`, `macrophage.py` | the agents |
| `src/metrics.py` | `classify_state` (resolved or chronic) |
| `src/plots.py`, `src/video.py` | the four still figures and the mp4 for each run |
| `src/compare.py` | compares finished runs |
| `src/dashboard/` | Streamlit dashboard (`app.py`, `controls.py`, `visualizations.py`) |
| `src/experiments.py`, `src/run_experiments.py` | short exploratory runs (200 ticks) of all 18 combinations; results in `time_series_results/` |
| `src/tests/` | pytest suite |

Flow: `main.py` -> `abm_runner.run()` -> `simulation.step()` -> `rec` and `snaps` -> `metrics.py` (label), `plots.py` (figures), `video.py` (mp4) -> `outputs/` and `output/`. `compare.py` reads the saved CSVs afterwards, and the dashboard plays the saved videos.

## 8. Limitations

- The paper does not state the order in which agents are updated; this can change outcomes.
- Neutrophil recruitment scans the grid row by row and stops at the cap, which favours low rows when the cap is reached.
- "Resolved" depends on the run length: "chronic" here means "not cleared within the run", not "never".
- Each setting is run once (seed 0), so the comparisons are descriptive; they do not test whether differences are larger than run-to-run variation.
- Impaired chemotaxis is applied to neutrophils only, as in the paper. Whether impairing macrophage chemotaxis as well would change the outcomes is untested here and, as far as we can tell, in the paper.
- The model describes days after an injury, not the months or years of chronic inflammatory conditions.

## 9. Authorship and AI use

macrophage.py, active_neutrophil.py, apoptotic_neutrophil.py, grid.py, and environment.py were all written by team members and verified by AI to catch bugs (Sathmayi Sridhar, Srujana Dunnara, Simran Gupta)

The dashboard written using AI assistance to understand more about UX/UI design, then verified by team members (Simran Gupta). She drew out a layout of how she wanted to dashboard to look like. 

main.py, abm_runner.py, metrics.py, plots.py, video.py, compare.py were written by team members (pseudocode and 70% of written code) and then finished and verified using AI assistance (Srujana Dunnara)

Test files were written with the assistance of AI (Sathmayi Sridhar, Srujana Dunnara)

Claude also suggested two small edits to team files: the prev_move fix in
macrophage.py and a speed-up in active_neutrophils.py. 

## 10. References

- Bayani, A., Dunster, J. L., Crofts, J. J., Nelson, M. R. (2020). Spatial considerations in the resolution of inflammation:
  Elucidating leukocyte interactions via an experimentally-calibrated agent-based model. PLoS Comput Biol 16(11): e1008413.
  https://doi.org/10.1371/journal.pcbi.1008413

No external datasets are used.
