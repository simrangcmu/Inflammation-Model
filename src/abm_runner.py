"""
abm_runner.py: run the group's model (simulation.py) and record it for metrics, plots and video.

Author: <your name>.  Human reviewer: <REVIEWER NAME (fill in before submitting)>

    rec, snaps = run("healthy", p_nr=0.02, p_mr=0.04, ticks=12000, seed=0, snap_every=20)

Time scale: Bayani et al. 2020 set 1 tick = 1 minute, so 1440 ticks = 1 day.
The cell classes set their counters to 0 when imported, so this assumes one run per Python process.
"""
import random

import numpy as np

from apoptotic_neutrophils import ApoptoticNeutrophil
from simulation import simulation

TICKS_PER_DAY = 1440

# chemotaxis settings from Bayani et al. 2020 (Table 1): healthy and impaired cells
# k = strength of the response to the chemical gradient; sigma = persistence of direction

CHEMOTAXIS = {
    "healthy": dict(k=80.0, sigma=1.0),
    "impaired": dict(k=8.0, sigma=1.2),
}

# numbers recorded every tick: mean c, mean g, max c, neutrophils, apoptotic cells, macrophages, activated macrophages
KEYS = ("c", "g", "cmax", "N", "A", "M", "Mact")


def tag(chemotaxis, p_nr, p_mr):
    """File-name tag for one parameter set, e.g. healthy_pnr0.005_pmr0.04."""
    return f"{chemotaxis}_pnr{p_nr}_pmr{p_mr}"


def describe(chemotaxis, p_nr, p_mr):
    """Plain-text title for one parameter set (used in figure and video titles)."""
    k = CHEMOTAXIS[chemotaxis]
    return f"{chemotaxis.capitalize()} chemotaxis (k = {k['k']:g}, sigma = {k['sigma']:g}), p_nr = {p_nr}, p_mr = {p_mr}"


def days(ticks):
    """Convert ticks to days."""
    return ticks / TICKS_PER_DAY


def _positions(sim, agents):
    """(x, y) grid positions of a list of agents as an int16 array; an empty list gives shape (0, 2)."""
    return np.array([sim.grid.get_location(a) for a in agents], dtype=np.int16).reshape(-1, 2)


def _snapshot(sim, t):
    """Fields and cell positions at tick t, for the videos (grids transposed to [x, y] like the positions)."""
    c, g = sim.environment
    return dict(
        t=t,
        c=c.T.astype(np.float32),
        g=g.T.astype(np.float32),
        N=_positions(sim, sim.neutrophils),
        A=_positions(sim, sim.grid.get_agents_by_type(ApoptoticNeutrophil)),
        M=_positions(sim, sim.macrophages),
        Mact=np.array([m.activated for m in sim.macrophages], dtype=bool),
    )


def run(chemotaxis, p_nr, p_mr, ticks, seed, snap_every, progress=False):
    """Simulate `ticks` ticks. Returns (rec, snaps).

    rec    dict of arrays of length ticks + 1, keys as in KEYS: mean c, mean g, max c, neutrophils,
           apoptotic cells, macrophages and activated macrophages at every tick
    snaps  list of snapshot dicts, every `snap_every` ticks plus t = 0 and t = ticks
    """
    # seed both generators that the model uses
    random.seed(seed)
    np.random.seed(seed)

    ch = CHEMOTAXIS[chemotaxis]          # neutrophil settings (healthy or impaired)
    healthy = CHEMOTAXIS["healthy"]      # macrophages always keep the healthy settings

    # neutrophil settings (names are the ones active_neutrophils.py expects; symbols are from Table 1)
    neutrophil_params = {
        "movesPerTick_n": 2,               # neutrophils move twice per tick
        "n_k_grad": ch["k"],               # k_grad: strength of the response to the c gradient
        "n_sigma": ch["sigma"],            # sigma_mem: persistence of direction
        "prob_neutroReleasePro": 0.5,      # p_nc: chance per tick that an active neutrophil releases c
        "inc_neutroReleasePro": 0.001,     # delta_nc: how much c it adds when it does
    }
    # macrophage settings
    macrophage_params = {
        "movesPerTick_m": 1,               # macrophages move once per tick
        "prob_macroPhagoApop": 1.0,        # p_ma: chance of eating a neighbouring apoptotic cell
        "prob_macroReleaseAnti": 0.8,      # p_mg: chance per tick that an activated macrophage releases g
        "inc_macroReleaseAnti": 0.001,     # delta_mg: how much g it adds when it does
        "m_k_grad": healthy["k"],          # k_grad for macrophages
        "m_sigma": healthy["sigma"],       # sigma_mem for macrophages
        "prob_macroLeave": 0.8,            # p_ml: chance of leaving the tissue when c is low
        "thresh_macroLeave": 0.02,         # alpha_ml: c below this counts as "low"
    }
    # 100 x 100 tissue; the lists are empty because the simulation recruits its own cells
    sim = simulation(100, [], [], neutrophil_params, macrophage_params, pnr=p_nr, pmr=p_mr)

    rec = {}                              # start with an empty dictionary
    for k in KEYS:
        rec[k] = np.zeros(ticks + 1)      # give each name its own array of zeros
    snaps = []

    # nested function: record the values of interest at each tick and store them in rec
    def record(t):
        """Store this tick's values in rec."""
        c, g = sim.environment
        rec["c"][t], rec["g"][t], rec["cmax"][t] = c.mean(), g.mean(), c.max()
        rec["N"][t] = len(sim.neutrophils)
        rec["A"][t] = ApoptoticNeutrophil.apoptotic_counter
        rec["M"][t] = len(sim.macrophages)
        rec["Mact"][t] = sum(m.activated for m in sim.macrophages)

    # starting state, before any step
    record(0)
    if snap_every:
        snaps.append(_snapshot(sim, 0))
    for t in range(1, ticks + 1):
        sim.step()
        record(t)
        if snap_every and (t % snap_every == 0 or t == ticks):
            snaps.append(_snapshot(sim, t))
        if progress and t % 500 == 0:
            print(f"  t={t:5d}  mean c={rec['c'][t]:.4f}  N={rec['N'][t]:.0f} "
                  f"A={rec['A'][t]:.0f} M={rec['M'][t]:.0f}", flush=True)
    return rec, snaps