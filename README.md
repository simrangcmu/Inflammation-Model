# Spatial Agent-Based Model of Inflammation Resolution

Programming Project Repository for 02-601 Programming for Scientists

## 1. Scientific problem

After tissue damage, neutrophils arrive first, release pro-inflammatory signals and die. Macrophages arrive later,
eat the dying (apoptotic) neutrophils and release anti-inflammatory signals. If dying neutrophils are not eaten in
time they burst and release more pro-inflammatory signal, so inflammation can fail to resolve (chronic inflammation, as in
rheumatoid arthritis). Bayani et al. (2020) showed with an agent-based model that *where* cells are matters: macrophages
must physically reach apoptotic neutrophils before those burst.

We reimplement this model in Python with our own classes and modularized functions to ask: 
**how do neutrophil chemotaxis and the recruitment probabilities of neutrophils (p_nr) and macrophages (p_mr) change whether and how fast inflammation resolves?**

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
- **Chemotaxis settings** from the paper: healthy k = 80, sigma = 1.0; impaired k = 8, sigma = 1.2.

An outcome is labelled **resolved** if the average of mean c over the last 20% of the run is below 25% of its starting
value, otherwise **chronic**. The **clear tick** is the first tick where mean c drops below 0.01. Both are our own
definitions, not the paper's, and neither looks at g. One tick is taken as one minute (1440 ticks = 1 day); this is our assumption.

## 3. Install and run

Python 3.9 or newer.

    pip install -r requirements.txt
    cd src
    python main.py --quick      # about 10 minutes: whole pipeline at 1500 ticks (a test; most runs will not resolve yet)
    python main.py              # full run: 3 named scenarios, 12000 ticks each (hours; the object model is slow)

Your own parameters (all from inside `src/`):

    python sweep.py --pnr 0.005 --pmr 0.04 --chemotaxis healthy --ticks 4000
    python sweep.py --pnr 0.005 0.02 --pmr 0.04 --chemotaxis healthy impaired     # a small grid
    python sweep.py --plot-only                                                    # redraw the summary figure

Or directly from Python:

    from abm_runner import run
    rec, snaps = run("healthy", p_nr=0.005, p_mr=0.04, ticks=4000, seed=0, snap_every=20)

Other commands: `python -m pytest -q --ignore=tests/test_simulation.py` (tests), `streamlit run dashboard/app.py` (dashboard).
Results are written to `outputs/` (figures, one mp4 per run, `results.json`, `summary.md`) and `outputs/sweep/`
(`sweep_runs.csv`, `videos/`, `manifest.json`, `fig8_recruitment_sweep.png`). Model files must have lowercase names
(`simulation.py`, ...) because they are imported in lowercase.

## 4. Example run and result

    python sweep.py --pnr 0.005 --pmr 0.04 --chemotaxis healthy

printed `healthy p_nr=0.005 p_mr=0.04 seed=0 -> resolved (clear tick 1714)`: with healthy chemotaxis and low neutrophil
recruitment, mean c falls below 0.01 at tick 1714 and the run is labelled resolved. A run of only 1500 ticks with the
same settings did not clear and was labelled chronic, which shows that the label depends on the length of the run.
Add the results of your own runs (outcome and clear tick per parameter set) from `outputs/sweep/sweep_runs.csv` here.

What the output figures show:
- `fig1_time_series`: mean c and g over time for each scenario (inflammation falls for resolved runs, stays up for chronic ones).
- `fig3_cell_counts`: active neutrophils, apoptotic cells and macrophages over time.
- `fig4_grid_snapshots`: the grid at several times (grey = c; dots = cells).
- `fig6_heatmaps`: c and g fields at selected times.
- `fig8_recruitment_sweep`: outcome and clear tick for each p_nr / p_mr pair, per chemotaxis setting.
- `video_<name>.mp4`: the grid, c and g heat maps and the mean c and g curves, tick by tick.

## 5. Files

| File | Role |
|---|---|
| `src/main.py` | entry point: three named scenarios, classification, figures, videos, summary |
| `src/abm_runner.py` | builds the group's `simulation`, steps it and records mean c, g and cell counts |
| `src/simulation.py`, `grid.py`, `environment.py` | tick loop and recruitment; periodic grid; c and g fields |
| `src/active_neutrophils.py`, `apoptotic_neutrophils.py`, `macrophage.py` | the agents |
| `src/metrics.py` | `classify_state` (resolved or chronic) |
| `src/plots.py`, `src/video.py` | figures and per-run mp4s |
| `src/sweep.py` | parameter sweep with one video per run, resumable |
| `src/dashboard/` | Streamlit dashboard (`video_tab.py` plays the mp4s) |
| `src/tests/` | pytest suite |

Flow: `main.py` / `sweep.py` -> `abm_runner.run()` -> `simulation.step()` -> time series -> `metrics.py`, `plots.py`, `video.py`.

## 6. Limitations

- The paper does not state the order in which agents are updated; this can change outcomes.
- Neutrophil recruitment scans the grid row by row and stops at the cap, which favours low rows when the cap is reached.
- "Resolved" depends on the run length, and the time scale is assumed.
- The model describes days after an injury, not the months or years of chronic inflammatory conditions.

## 7. Authorship and AI use

macrophage.py, active_neutrophil.py, apoptotic_neutrophil.py, grid.py, and environment.py were all written by team members and verified by AI to catch bugs. 

The dashboard written using AI assistance to understand more about UX/UI design, then verified by team members. 

main.py, abm_runner.py, metrics.py, plots.py, video.py, sweep.py were developed by team members (pseudocode and 70% of written code) and then finished and verified using AI assistance. Two new test files and this README were written with AI assistance and verified by Claude. 

 
Claude also suggested two small edits to team files: the prev_move fix in
macrophage.py and a speed-up in active_neutrophils.py. 

## 8. References

- Bayani, A., Dunster, J. L., Crofts, J. J., Nelson, M. R. (2020). Spatial considerations in the resolution of inflammation:
  Elucidating leukocyte interactions via an experimentally-calibrated agent-based model. PLoS Comput Biol 16(11): e1008413.
  https://doi.org/10.1371/journal.pcbi.1008413

No external datasets are used.

Fix: 
- introductory paragraph about biological context for a non scentific user 
- dasbhoard - results section (we need to write about how the data is imported through the files into the dashboard)
- how a user can see the dasbhoard (what are they looking at)
- packages