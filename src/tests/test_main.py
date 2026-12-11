"""
Tests for main.clear_tick (the first tick at which mean c falls below the threshold).

AUTHOR:   AI-generated (Claude)
REVIEWER: Srujana Dunnara
"""
import numpy as np

from main import clear_tick


def test_clear_tick_is_the_first_tick_below_the_threshold():
    rec = {"c": np.array([0.03, 0.02, 0.009, 0.005, 0.001])}
    assert clear_tick(rec) == 2


def test_clear_tick_is_none_when_mean_c_never_clears():
    rec = {"c": np.array([0.03, 0.02, 0.015, 0.012, 0.011])}
    assert clear_tick(rec) is None


def test_clear_tick_is_zero_when_the_run_starts_below_the_threshold():
    rec = {"c": np.array([0.005, 0.004, 0.003])}
    result = clear_tick(rec)
    assert result == 0
    assert isinstance(result, int)


def test_clear_tick_uses_a_strict_comparison_and_a_custom_threshold():
    rec = {"c": np.array([0.5, 0.01, 0.005])}
    assert clear_tick(rec) == 2                      # 0.01 is not below 0.01
    assert clear_tick(rec, threshold=0.6) == 0       # a higher threshold clears at once