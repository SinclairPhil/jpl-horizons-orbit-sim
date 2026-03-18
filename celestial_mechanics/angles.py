"""Right ascension / declination string parsing (HORIZONS-style) and time deltas."""

from __future__ import annotations

import datetime
from math import pi


def ra_string_to_rad(ra: str) -> float:
    """
    Convert RA from 'H M SS.S' (hours, minutes, seconds) to radians in [0, 2π).
    """
    parts = ra.strip().split()
    if len(parts) < 3:
        raise ValueError(f"RA must be 'H M SS.S', got: {ra!r}")

    h0 = float(parts[0])
    sign = -1 if h0 < 0 else 1
    hours = h0
    minutes = sign * float(parts[1])
    seconds = sign * float(parts[2])

    ra_deg = hours * 15.0 + minutes * 0.25 + seconds / 240.0
    ra_rad = ra_deg / 360.0 * 2.0 * pi

    while ra_rad >= 2 * pi:
        ra_rad -= 2 * pi
    while ra_rad < 0:
        ra_rad += 2 * pi
    return ra_rad


def dec_string_to_rad(dec: str) -> float:
    """
    Convert declination from 'D M SS.S' to radians in (-π, π].
    """
    parts = dec.strip().split()
    if len(parts) < 3:
        raise ValueError(f"DEC must be 'D M SS.S', got: {dec!r}")

    d0 = float(parts[0])
    sign = -1 if d0 < 0 else 1
    degrees = d0
    minutes = sign * float(parts[1])
    seconds = sign * float(parts[2])

    dec_deg = degrees + minutes / 60.0 + seconds / 3600.0
    dec_rad = dec_deg / 360.0 * 2.0 * pi

    while dec_rad > pi:
        dec_rad -= 2 * pi
    while dec_rad <= -pi:
        dec_rad += 2 * pi
    return dec_rad


def _parse_horizons_timestamp(s: str) -> datetime.datetime:
    s = s.strip()
    for fmt in ("%Y-%b-%d %H:%M:%S.%f", "%Y-%b-%d %H:%M:%S", "%Y-%b-%d %H:%M"):
        try:
            return datetime.datetime.strptime(s[:26], fmt)
        except ValueError:
            continue
    raise ValueError(f"Expected YYYY-Mon-DD HH:MM[:SS], got: {s!r}")


def seconds_between_horizons_dates(start: str, end: str) -> int:
    """
    Seconds between two HORIZONS-style timestamps (Mon = Jan, Feb, ...).
    Accepts 'YYYY-Mon-DD HH:MM' or with seconds.
    """
    t0 = _parse_horizons_timestamp(start)
    t1 = _parse_horizons_timestamp(end)
    return int((t1 - t0).total_seconds())
