"""
Run the group's object-based model and record it for the figures and videos.

The model itself is the group's code, unchanged in its rules:
    simulation.py            the tick loop, recruitment of neutrophils and macrophages, the PDE updates
    grid.py                  the periodic 100 x 100 grid that holds the agents
    environment.py           the pro- (c) and anti-inflammatory (g) fields and the damaged disc
    active_neutrophils.py    neutrophils (chemotaxis, release of c, lifespan)
    apoptotic_neutrophils.py apoptotic cells (necrosis releases c)
    macrophage.py            macrophages (phagocytosis, activation, release of g, leaving)

This file only builds a `simulation` from a few named settings, steps it, and writes down what it
sees each tick (mean c and g, cell counts) and, every `snap_every` ticks, the fields and cell positions.
The recorded dictionaries have the keys that metrics.py, plots.py and video.py read.

    from abm_runner import run
    rec, snaps = run("healthy", p_nr=0.02, p_mr=0.04, ticks=12000, seed=0, snap_every=20)

Time scale: one tick is taken as about one minute (1440 ticks = 1 day), read off the neutrophil
lifespans (60 to 1440 ticks). This is our assumption, not a value stated in Bayani et al. 2020.
"""
import random

import numpy as np

from active_neutrophils import Neutrophil
from apoptotic_neutrophils import ApoptoticNeutrophil
from macrophage import Macrophage
from simulation import simulation

TICKS_PER_DAY = 1440

# chemotaxis settings from Bayani et al. 2020: healthy and impaired neutrophils
CHEMOTAXIS = {
    "healthy": dict(k=80.0, sigma=1.0),
    "impaired": dict(k=8.0, sigma=1.2),
}

# named runs used by main.py and the dashboard: Table 1 recruitment, the paper's two chemotaxis settings,
# and a lower neutrophil recruitment rate
SCENARIOS = {
    "healthy": dict(chemotaxis="healthy", p_nr=0.02, p_mr=0.04),
    "impaired": dict(chemotaxis="impaired", p_nr=0.02, p_mr=0.04),
    "low_pnr": dict(chemotaxis="healthy", p_nr=0.005, p_mr=0.04),
}
LABELS = {
    "healthy": "Healthy chemotaxis (k = 80, sigma = 1.0), p_nr = 0.02, p_mr = 0.04",
    "impaired": "Impaired neutrophil chemotaxis (k = 8, sigma = 1.2), p_nr = 0.02, p_mr = 0.04",
    "low_pnr": "Healthy chemotaxis, lower neutrophil recruitment (p_nr = 0.005), p_mr = 0.04",
}

KEYS = ("c", "g", "cmax", "N", "A", "M", "Mact")

def tag(chemotaxis, p_nr, p_mr):
    """File-name tag for one parameter set, e.g. healthy_pnr0.005_pmr0.04."""
    return f"{chemotaxis}_pnr{p_nr}_pmr{p_mr}"


def describe(chemotaxis, p_nr, p_mr):
    """Plain-text title for one parameter set (used in figure and video titles)."""
    k = CHEMOTAXIS[chemotaxis]
    return f"{chemotaxis.capitalize()} chemotaxis (k = {k['k']:g}, sigma = {k['sigma']:g}), p_nr = {p_nr}, p_mr = {p_mr}"

def days(ticks):
    """Convert ticks to days (1440 ticks = 1 day, an assumption)."""
    return ticks / TICKS_PER_DAY


def build(chemotaxis="healthy", p_nr=0.02, p_mr=0.04, impair_macrophages=False):
    """Create the group's `simulation` with the chosen chemotaxis and recruitment settings.

    By default only neutrophil chemotaxis is impaired (the paper's impaired-chemotaxis experiment is about
    neutrophils); macrophages keep the healthy settings. Set impair_macrophages=True to impair both.
    """
    ch = CHEMOTAXIS[chemotaxis]
    healthy = CHEMOTAXIS["healthy"]
    mac = ch if impair_macrophages else healthy

    neutrophil_params = {
        "movesPerTick_n": 2,
        "n_k_grad": ch["k"],
        "n_sigma": ch["sigma"],
        "prob_neutroReleasePro": 0.5,
        "inc_neutroReleasePro": 0.001,
    }
    macrophage_params = {
        "movesPerTick_m": 1,
        "prob_macroPhagoApop": 1.0,
        "prob_macroReleaseAnti": 0.8,
        "inc_macroReleaseAnti": 0.001,
        "m_k_grad": mac["k"],
        "m_sigma": mac["sigma"],
        "prob_macroLeave": 0.8,
        "thresh_macroLeave": 0.02,
    }
    return simulation(
        grid_size=100,
        neutrophil_positions=[],
        macrophage_positions=[],
        neutrophil_params=neutrophil_params,
        macrophage_params=macrophage_params,
        pnr=p_nr,
        pmr=p_mr,
    )


def _positions(sim, agents):
    """Return the (x, y) grid positions of a list of agents as an int16 array."""
    pts = [sim.grid.get_location(a) for a in agents]
    return np.array(pts, dtype=np.int16).reshape(-1, 2)


def _snapshot(sim, t):
    """Capture the c and g fields and all cell positions at tick t, for the videos."""
    c, g = sim.environment
    macrophages = list(sim.macrophages)
    return dict(
        t=t,
        c=c.T.astype(np.float32),                 # indexed [x, y] like the positions; the environment is indexed [y, x]
        g=g.T.astype(np.float32),
        N=_positions(sim, sim.neutrophils),
        A=_positions(sim, sim.grid.get_agents_by_type(ApoptoticNeutrophil)),
        M=_positions(sim, macrophages),
        Mact=np.array([m.activated for m in macrophages], dtype=bool),
    )


def run(chemotaxis="healthy", p_nr=0.02, p_mr=0.04, ticks=12000, seed=0, snap_every=0,
        impair_macrophages=False, progress=False):
    """Simulate `ticks` ticks. Returns (records, snapshots).

    records    dict of arrays of length ticks + 1 (mean c, mean g, max c, active neutrophils N,
               apoptotic cells A, macrophages M, activated macrophages Mact)
    snapshots  list of dicts, every `snap_every` ticks plus t = 0 and t = ticks
    """
    random.seed(seed)
    np.random.seed(seed)
    # the agent classes keep running counts on the class itself; start each run from zero
    ApoptoticNeutrophil.apoptotic_counter = 0
    Neutrophil.neutrophil_counter = 0
    Macrophage.macrophage_counter = 0

    sim = build(chemotaxis, p_nr, p_mr, impair_macrophages)
    rec = {k: np.zeros(ticks + 1) for k in KEYS}
    snaps = []

    def record(t):
        """Store this tick's mean c, mean g, max c and cell counts in `rec`."""
        c, g = sim.environment
        rec["c"][t], rec["g"][t], rec["cmax"][t] = c.mean(), g.mean(), c.max()
        rec["N"][t] = len(sim.neutrophils)
        rec["A"][t] = ApoptoticNeutrophil.apoptotic_counter
        rec["M"][t] = len(sim.macrophages)
        rec["Mact"][t] = sum(m.activated for m in sim.macrophages)

    record(0)
    if snap_every:
        snaps.append(_snapshot(sim, 0))
    for t in range(1, ticks + 1):
        sim.step()
        record(t)
        if snap_every and (t % snap_every == 0 or t == ticks):
            snaps.append(_snapshot(sim, t))
        if progress and t % 500 == 0:
            print(f"  t={t:5d}  mean c={rec['c'][t]:.4f}  mean g={rec['g'][t]:.5f}  "
                  f"N={rec['N'][t]:.0f} A={rec['A'][t]:.0f} M={rec['M'][t]:.0f}", flush=True)
    return rec, snaps
