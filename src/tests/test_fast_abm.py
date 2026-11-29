import pytest
import numpy as np

import fast_abm as F
from metrics import classify_state


def test_without_cells_the_field_only_diffuses_and_decays():
    """no recruitment: total c must fall exactly like exp(-gamma t) (diffusion conserves mass)."""
    p = F.P(p_nr=0.0, p_mr=0.0)
    rec, _ = F.run(p, T=200, seed=0)
    total0, total = rec["c"][0] * p.L ** 2, rec["c"][-1] * p.L ** 2
    assert np.isclose(total, total0 * np.exp(-p.gam_c * 200), rtol=1e-3)


def test_same_seed_gives_the_same_run():
    a, _ = F.run(F.P(), T=120, seed=3)
    b, _ = F.run(F.P(), T=120, seed=3)
    assert np.array_equal(a["N"], b["N"]) and np.array_equal(a["c"], b["c"])


def test_population_caps_are_respected():
    rec, _ = F.run(F.P(), T=600, seed=0)
    assert (rec["N"] + rec["A"]).max() <= 4000
    assert rec["M"].max() <= 1000


def test_recruitment_thresholds_no_neutrophils_without_signal():
    """c below 0.05 everywhere: nothing is ever recruited."""
    rec, _ = F.run(F.P(c0=0.01), T=100, seed=0)
    assert rec["N"].max() == 0 and rec["M"].max() == 0


def test_snapshots_are_recorded_at_the_requested_spacing():
    _, snaps = F.run(F.P(), T=50, seed=0, snap_every=10)
    assert [s["t"] for s in snaps] == [0, 10, 20, 30, 40, 50]
    assert snaps[0]["c"].shape == (100, 100)


def test_small_insult_resolves_quickly():
    small, _ = F.run(F.P(r=5.0), T=3000, seed=0)
    assert classify_state(small["c"])[0] == "resolved"
    assert small["N"][-1] < 50


@pytest.mark.slow
def test_paper_benchmarks_baseline_chronic_low_pnr_and_small_insult_resolve():
    """Bayani et al. 2020: the Table 1 baseline is chronic; r = 5 or fewer recruited neutrophils gives healthy;
    impaired chemotaxis stays chronic. (Not reproduced: c0 = 0.5 healthy, and rescue by raising p_mr.)"""
    base, _ = F.run(F.P(), T=6000, seed=0)
    small, _ = F.run(F.P(r=5.0), T=6000, seed=0)
    low_pnr, _ = F.run(F.P(p_nr=0.005), T=6000, seed=0)
    impaired, _ = F.run(F.P(k_grad=8.0, sigma_mem=1.2), T=6000, seed=0)
    assert classify_state(base["c"])[0] == "chronic"
    assert classify_state(small["c"])[0] == "resolved"
    assert classify_state(low_pnr["c"])[0] == "resolved"
    assert classify_state(impaired["c"])[0] == "chronic"
    assert impaired["N"][-1] > 3000


def test_macrophages_that_eat_are_activated():
    rec, _ = F.run(F.P(), T=400, seed=0)
    assert rec["eaten"][-1] > 0 and rec["Mact"][-1] > 0


def test_no_macrophage_monopoly_on_apoptotic_cells():
    """With order="random" most macrophages have engulfed a cell by tick 400. The default
    order="oldest" lets a few old macrophages eat most cells (47 of 111 activated) but is the
    setting that reproduces the paper's chronic baseline. The object-based engine gives 103 of 109."""
    rec, _ = F.run(F.P(order="random"), T=400, seed=1)
    assert rec["Mact"][-1] / rec["M"][-1] > 0.7
