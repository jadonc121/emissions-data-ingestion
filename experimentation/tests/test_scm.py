import numpy as np
import pandas as pd
import pytest

pytest.importorskip("scipy")  # in the optional "experimentation" dependency group

from experimentation.rggi.scm import fit, placebo_gaps, summarize

TRAIN, POST = ("2000-01", "2005-12"), ("2006-01", "2008-12")


@pytest.fixture
def panel():
    """Six donors, and a target that is exactly 60% A and 40% B (after indexing)."""
    rng = np.random.default_rng(0)
    idx = pd.period_range("2000-01", "2008-12", freq="M")
    donors = pd.DataFrame(100 + rng.normal(0, 10, (len(idx), 6)), index=idx, columns=list("ABCDEF"))
    indexed = donors / donors.loc[slice(*TRAIN)].mean()
    return (0.6 * indexed.A + 0.4 * indexed.B).rename("T") * 5000, donors


def test_fit_recovers_known_weights(panel):
    gap, w = fit(*panel, TRAIN)
    assert w["A"] == pytest.approx(0.6, abs=1e-3)
    assert w["B"] == pytest.approx(0.4, abs=1e-3)
    assert w.sum() == pytest.approx(1) and (w >= 0).all()
    assert gap.abs().max() < 0.1


def test_fit_recovers_a_planted_effect(panel):
    target, donors = panel
    target = target.copy()
    target.loc[slice(*POST)] -= 0.2 * target.loc[slice(*TRAIN)].mean()
    gaps = placebo_gaps(target, donors, lambda y, x: fit(y, x, TRAIN)[0])
    result = summarize(gaps, TRAIN, POST)
    assert result["gap"] == pytest.approx(-20, abs=0.2)
    assert result["p_gap"] == pytest.approx(1 / 7)  # largest of seven units


def test_fit_ignores_data_after_training(panel):
    target, donors = panel
    changed = donors.copy()
    changed.loc[slice(*POST)] *= 3
    pd.testing.assert_series_equal(fit(target, donors, TRAIN)[1], fit(target, changed, TRAIN)[1])
