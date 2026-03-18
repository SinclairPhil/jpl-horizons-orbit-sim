import math

import pytest

from celestial_mechanics.angles import (
    dec_string_to_rad,
    ra_string_to_rad,
    seconds_between_horizons_dates,
)


def test_ra_zero():
    r = ra_string_to_rad("0 0 0.0")
    assert abs(r) < 1e-9


def test_ra_six_hours():
    r = ra_string_to_rad("6 0 0.0")
    assert abs(r - math.pi / 2) < 1e-9


def test_dec_equator():
    d = dec_string_to_rad("0 0 0.0")
    assert abs(d) < 1e-9


def test_dec_north():
    d = dec_string_to_rad("45 0 0.0")
    assert abs(d - math.radians(45)) < 1e-9


def test_seconds_between():
    s = seconds_between_horizons_dates("2001-Jan-01 12:00", "2001-Jan-02 12:00")
    assert s == 86400


def test_ra_invalid():
    with pytest.raises(ValueError):
        ra_string_to_rad("bad")
