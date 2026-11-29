"""
The two disease scenarios and how to run them, separate from main.py so that the
dashboard (or anything else) can import them.

    from scenarios import SCENARIOS, run_scenarios, classify
    recs, snaps = run_scenarios(ticks=12000)

Time scale: lifespans in Table 1 (60-1440 ticks for a neutrophil) only make sense if one
tick is about one minute, so 1440 ticks = 1 day. This is an assumption read off the
parameters, not a value stated in the paper. A run of 12000 ticks is therefore about 8 days;
the model describes the first days of an inflammatory response, not months or years of RA.
"""
import multiprocessing as mp
import os
import time

import fast_abm as F
from metrics import classify_state

TICKS_PER_DAY = 1440
DEFAULT_TICKS = 12000
EXPECTED = {"resolution": "resolved", "chronic": "chronic"}

# the same insult and healthy chemotaxis (Table 1); only neutrophil recruitment differs.
# Bayani et al. 2020: the Table 1 baseline is chronic, and reducing neutrophil recruitment switches it to healthy.
SCENARIOS = {
    "resolution": F.P(p_nr=0.005),
    "chronic": F.P(),
}
LABELS = {
    "resolution": "Resolution: low neutrophil recruitment (p_nr = 0.005)",
    "chronic": "Chronic: baseline recruitment (p_nr = 0.02)",
}


def days(ticks):
    return ticks / TICKS_PER_DAY


def _run_one(job):
    name, params, ticks, seed, snap_every = job
    t0 = time.time()
    rec, snaps = F.run(params, T=ticks, seed=seed, snap_every=snap_every)
    print(f"  finished {name:<14s} in {time.time() - t0:4.0f} s", flush=True)
    return name, rec, snaps


def run_scenarios(ticks=DEFAULT_TICKS, seed=0, snap_every=10, scenarios=None, processes=None):
    """Run the scenarios in parallel. Returns (records, snapshots), each a dict by name."""
    scenarios = scenarios or SCENARIOS
    jobs = [(n, p, ticks, seed, snap_every) for n, p in scenarios.items()]
    processes = processes or min(len(jobs), os.cpu_count() or 1)
    with mp.Pool(processes) as pool:
        results = pool.map(_run_one, jobs)
    return {n: r for n, r, _ in results}, {n: s for n, _, s in results}


def classify(recs):
    """{name: (label, details)} using metrics.classify_state on mean c."""
    return {n: classify_state(r["c"]) for n, r in recs.items()}
