"""
Tests for metrics.classify_state (resolved or chronic).

AUTHOR:   AI-generated (Claude)
REVIEWER: Srujana Dunnara
"""
from metrics import classify_state


def test_resolved_when_the_end_is_far_below_the_start():
    # mean c starts at 1.0 and ends at 0.1, well under 25% of the start
    series = [1.0] * 2 + [0.1] * 8
    label, details = classify_state(series)
    assert label == "resolved"
    assert details["start"] == 1.0
    assert abs(details["tail_mean"] - 0.1) < 1e-9
    assert set(details) == {"start", "tail_mean", "relative_swing"}


def test_chronic_when_the_end_is_still_high():
    # mean c ends at 0.5, which is above 25% of the start
    series = [1.0] * 2 + [0.5] * 8
    label, details = classify_state(series)
    assert label == "chronic"
    assert abs(details["tail_mean"] - 0.5) < 1e-9


def test_exactly_25_percent_of_the_start_counts_as_chronic():
    # the rule is "below 25%", so a tail mean of exactly 25% is not resolved
    series = [1.0] * 8 + [0.25] * 2
    label, details = classify_state(series)
    assert details["tail_mean"] == 0.25
    assert label == "chronic"


def test_tail_fraction_chooses_which_part_of_the_run_is_averaged():
    # the series only drops in its very last tick
    series = [1.0] * 9 + [0.0]
    assert classify_state(series, tail_fraction=0.1)[0] == "resolved"   # tail is just the last tick
    assert classify_state(series, tail_fraction=0.5)[0] == "chronic"    # tail includes mostly high values