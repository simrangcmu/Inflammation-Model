"""
Tests for the small helper functions in abm_runner.py: tag, describe and days.

AUTHOR:   AI-generated (Claude)
REVIEWER: Srujana Dunnara
"""
import pytest

from abm_runner import tag, describe, days


def test_tag_builds_the_run_name():
    assert tag("healthy", 0.005, 0.04) == "healthy_pnr0.005_pmr0.04"
    assert tag("impaired", 0.02, 0.01) == "impaired_pnr0.02_pmr0.01"


def test_tag_matches_the_file_names_the_dashboard_looks_for():
    # the dashboard builds "<regime>_pnr<p_nr:g>_pmr<p_mr:g>" for every combination we ran
    for chemotaxis in ("healthy", "impaired"):
        for p_nr in (0.005, 0.01, 0.02):
            for p_mr in (0.01, 0.02, 0.04):
                assert tag(chemotaxis, p_nr, p_mr) == f"{chemotaxis}_pnr{p_nr:g}_pmr{p_mr:g}"


def test_days_converts_ticks_using_1440_ticks_per_day():
    assert days(1440) == 1.0
    assert days(0) == 0.0
    assert days(4000) == pytest.approx(2.78, abs=0.01)


def test_describe_gives_the_chemotaxis_values_for_each_setting():
    healthy = describe("healthy", 0.005, 0.04)
    impaired = describe("impaired", 0.02, 0.01)
    assert healthy == "Healthy chemotaxis (k = 80, sigma = 1), p_nr = 0.005, p_mr = 0.04"
    assert impaired == "Impaired chemotaxis (k = 8, sigma = 1.2), p_nr = 0.02, p_mr = 0.01"