"""Heliocentric state vectors (Sun-centered) — correct input for two-body integration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from celestial_mechanics.angles import seconds_between_horizons_dates


def read_horizons_vector_ephemeris(file_path: str | Path) -> dict[str, Any]:
    """
    Parse $$SOE … $$EOE where each row is:

        date, x_km, y_km, z_km, vx_km_s, vy_km_s, vz_km_s

    As produced by HORIZONS when center is Sun (or SSB with light-time etc. —
    use Sun-centered vectors for this simulator).

    Positions in kilometers, velocities in km/s.
    """
    path = Path(file_path)
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines()]

    in_data = False
    start_time: str | None = None
    times: list[float] = []
    pos: list[list[float]] = []
    vel: list[list[float]] = []

    for line in lines:
        if line == "$$EOE":
            break
        if line == "$$SOE":
            in_data = True
            continue
        if not in_data or not line or line.startswith("$") or line.startswith("!"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 7:
            continue
        try:
            t = parts[0]
            x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
            vx, vy, vz = float(parts[4]), float(parts[5]), float(parts[6])
        except (ValueError, IndexError):
            continue

        if start_time is None:
            start_time = t
        dt_sec = float(seconds_between_horizons_dates(start_time, t))
        times.append(dt_sec)
        pos.append([x * 1000.0, y * 1000.0, z * 1000.0])
        vel.append([vx * 1000.0, vy * 1000.0, vz * 1000.0])

    p = np.asarray(pos, dtype=np.float64)
    v = np.asarray(vel, dtype=np.float64)
    return {
        "seconds_elapsed": np.asarray(times, dtype=np.float64),
        "position_m": p,
        "velocity_m_s": v,
        "meta": {"path": str(path), "n_points": len(times), "mode": "heliocentric_vectors"},
    }
