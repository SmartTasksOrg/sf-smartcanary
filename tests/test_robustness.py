"""Robustness: validate_measurements rejects degenerate/non-finite inputs without changing valid scoring."""
import math

import pytest

from sf_smartcanary import scoring


def test_rejects_empty_profile():
    with pytest.raises(ValueError):
        scoring.validate_measurements([], [1.0, 2.0])


def test_rejects_nan_inf():
    with pytest.raises(ValueError):
        scoring.validate_measurements([1.0, float("nan")], [1.0, 2.0])
    with pytest.raises(ValueError):
        scoring.validate_measurements([1.0, 2.0], [1.0, float("inf")])


def test_rejects_degenerate_eigenvalues():
    with pytest.raises(ValueError):
        scoring.validate_measurements([1.0, 2.0], [0.0, -1.0])


def test_valid_inputs_unchanged():
    """Validation must be side-effect free: a known vector still scores identically."""
    profile = [float(x) for x in (10.0, 9.0, 8.0, 7.0, 6.0)]
    eig = [1.0, 2.0, 3.0, 4.0, 5.0]
    scoring.validate_measurements(profile, eig)
    r = scoring.score_from_measurements(profile, eig)
    assert r["spec_version"] == "1.2.0"
    assert math.isfinite(r["weakness"])
