"""
Tests for abm_runner, using a tiny fake simulation so that no real model is run.

The fake stands in for simulation.simulation: it has the same attributes that run() reads
(environment, neutrophils, macrophages, grid, step), but every tick just raises c and g by a
fixed amount, so the expected numbers are easy to work out by hand.

AUTHOR:   AI-generated (Claude)
REVIEWER: Srujana Dunnara
"""
import numpy as np
import pytest

import abm_runner
from abm_runner import KEYS, run


class FakeCell:
    """A cell with a position and an activated flag."""
    def __init__(self, position, activated=False):
        self.position = position
        self.activated = activated


class FakeGrid:
    def get_location(self, agent):
        return agent.position

    def get_agents_by_type(self, agent_type):
        return []                                        # no apoptotic cells


class FakeSimulation:
    """c is 0.1 * tick and g is 0.01 * tick everywhere on a 4 x 6 field (rows = y, columns = x)."""
    def __init__(self, *args, **kwargs):
        self.time = 0
        self.environment = (np.zeros((4, 6)), np.zeros((4, 6)))
        self.neutrophils = [FakeCell((1, 2)), FakeCell((5, 3))]
        self.macrophages = [FakeCell((3, 0), activated=True)]
        self.grid = FakeGrid()

    def step(self):
        self.time += 1
        self.environment[0][:] = 0.1 * self.time
        self.environment[1][:] = 0.01 * self.time


@pytest.fixture
def fake_run(monkeypatch):
    """Make abm_runner use the fake simulation, then run 5 ticks with a snapshot every 2 ticks."""
    monkeypatch.setattr(abm_runner, "simulation", FakeSimulation)
    return run("healthy", 0.005, 0.04, ticks=5, seed=0, snap_every=2)


def test_rec_has_every_key_with_one_value_per_tick_plus_the_start(fake_run):
    rec, snaps = fake_run
    assert set(rec) == set(KEYS)
    for key in KEYS:
        assert len(rec[key]) == 6                        # ticks + 1


def test_rec_stores_the_values_of_each_tick(fake_run):
    rec, snaps = fake_run
    assert np.allclose(rec["c"], [0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    assert np.allclose(rec["g"], [0.0, 0.01, 0.02, 0.03, 0.04, 0.05])
    assert np.allclose(rec["cmax"], rec["c"])
    assert np.all(rec["N"] == 2) and np.all(rec["M"] == 1) and np.all(rec["Mact"] == 1)


def test_snapshots_are_taken_at_the_start_every_snap_every_ticks_and_the_end(fake_run):
    rec, snaps = fake_run
    assert [s["t"] for s in snaps] == [0, 2, 4, 5]
    # snap_every = 0 means no snapshots at all
    _, no_snaps = run("healthy", 0.005, 0.04, ticks=5, seed=0, snap_every=0)
    assert no_snaps == []


def test_a_snapshot_holds_transposed_fields_and_cell_positions(fake_run):
    rec, snaps = fake_run
    s = snaps[1]                                         # the snapshot at tick 2
    assert set(s) == {"t", "c", "g", "N", "A", "M", "Mact"}
    assert s["c"].shape == (6, 4)                        # the 4 x 6 field is stored as [x, y]
    assert s["c"].dtype == np.float32
    assert np.allclose(s["c"], 0.2)
    assert s["N"].tolist() == [[1, 2], [5, 3]]
    assert s["M"].tolist() == [[3, 0]]
    assert s["A"].shape == (0, 2)                        # no apoptotic cells: an empty (0, 2) array
    assert s["Mact"].tolist() == [True]