"""Parse NASA JPL HORIZONS observer-table CSV-style ephemeris blocks."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from celestial_mechanics.angles import (
    dec_string_to_rad,
    ra_string_to_rad,
    seconds_between_horizons_dates,
)


def read_horizons_ephemeris(
    file_path: str | Path,
    *,
    ra_column: int = 3,
    dec_column: int = 4,
    distance_au_column: int = 7,
) -> dict[str, Any]:
    """
    Read ephemeris between $$SOE and $$EOE.

    Expects each data line: comma-separated; column 0 = date 'YYYY-Mon-DD HH:MM';
    RA/DEC as 'H M SS.S' / 'D M SS.S'; distance in AU at distance_au_column.

    Column indices match common HORIZONS CSV-style observer output; override if needed.
    """
    path = Path(file_path)
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines()]

    in_data = False
    start_time: str | None = None
    seconds_list: list[int] = []
    ra_list: list[float] = []
    dec_list: list[float] = []
    dist_m_list: list[float] = []

    au_m = 149_597_870_700.0

    for line in lines:
        if line == "$$EOE":
            break
        if line == "$$SOE":
            in_data = True
            continue
        if not in_data or not line or line.startswith("$"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) <= max(ra_column, dec_column, distance_au_column):
            continue
        try:
            t = parts[0]
            ra_s = parts[ra_column]
            dec_s = parts[dec_column]
            dist_au = float(parts[distance_au_column])
        except (ValueError, IndexError):
            continue

        if start_time is None:
            start_time = t
        dt_sec = seconds_between_horizons_dates(start_time, t)
        seconds_list.append(dt_sec)
        ra_list.append(ra_string_to_rad(ra_s))
        dec_list.append(dec_string_to_rad(dec_s))
        dist_m_list.append(dist_au * au_m)

    return {
        "seconds_elapsed": np.asarray(seconds_list, dtype=np.float64),
        "ra_rad": np.asarray(ra_list, dtype=np.float64),
        "dec_rad": np.asarray(dec_list, dtype=np.float64),
        "distance_m": np.asarray(dist_m_list, dtype=np.float64),
        "meta": {"path": str(path), "n_points": len(seconds_list)},
    }
