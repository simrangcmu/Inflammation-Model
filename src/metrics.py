# Author: Claude (Anthropic AI assistant), written for the team. AI-generated.
# Human reviewer: REVIEWER NAME (fill in before submitting)
"""
Measurements for the inflammation model.

History         records summary numbers tick by tick (works with the object-based
                Simulation: history.record(sim))
classify_state  labels a time series (mean c) as "resolved" or "chronic"
"""
import numpy as np


class History:
    """Tick-by-tick record of a Simulation (see Simulation.snapshot)."""

    def __init__(self):
        """Start with empty per-tick lists."""
        self.rows = []

    def record(self, simulation):
        """Append one tick's summary numbers."""
        self.rows.append(simulation.snapshot())

    def array(self, key):
        """Return the recorded series as a numpy array."""
        return np.array([row[key] for row in self.rows])

    def __len__(self):
        """Number of ticks recorded."""
        return len(self.rows)


def classify_state(series, tail_fraction=0.2, resolved_fraction=0.25):
    """
    Label an inflammation time series (mean c).

    resolved   the final stretch is below `resolved_fraction` (25%) of the starting
               level (the inflammation has cleared)
    chronic    the final stretch is still high

    Returns (label, details), where details is a dict of the numbers used.
    """
    series = np.asarray(series, dtype=float)
    start = series[0]            # level right after the insult
    tail = series[int(len(series) * (1 - tail_fraction)):]
    mean_tail = tail.mean()
    swing = (tail.max() - tail.min()) / mean_tail if mean_tail > 0 else 0.0

    details = {"start": float(start), "tail_mean": float(mean_tail),
               "relative_swing": float(swing)}
    if mean_tail < resolved_fraction * start:
        return "resolved", details
    return "chronic", details
