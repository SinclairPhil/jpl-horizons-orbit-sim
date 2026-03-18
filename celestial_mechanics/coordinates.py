"""Spherical (RA/DEC + range) to Cartesian; central-difference velocities."""

from __future__ import annotations

from typing import Any

import numpy as np


def ephemeris_to_cartesian(data: dict[str, Any]) -> dict[str, Any]:
    """
    Add position_m (N,3) in meters (heliocentric-style: x toward RA=0 DEC=0 convention)
    and velocity_m_s via central differences where possible.

    For uniform time steps uses (r_{i+1}-r_{i-1})/Δt; otherwise (r_{i+1}-r_{i-1})/(t_{i+1}-t_{i-1}).
    Endpoints use forward/backward differences.
    """
    ra = np.asarray(data["ra_rad"], dtype=np.float64)
    dec = np.asarray(data["dec_rad"], dtype=np.float64)
    r = np.asarray(data["distance_m"], dtype=np.float64)
    times = np.asarray(data["seconds_elapsed"], dtype=np.float64)
    n = len(r)
    if n == 0:
        out = dict(data)
        out["position_m"] = np.zeros((0, 3))
        out["velocity_m_s"] = np.zeros((0, 3))
        return out

    x = r * np.cos(dec) * np.cos(ra)
    y = r * np.cos(dec) * np.sin(ra)
    z = r * np.sin(dec)
    pos = np.column_stack([x, y, z])

    vel = np.zeros_like(pos)
    if n == 1:
        out = dict(data)
        out["position_m"] = pos
        out["velocity_m_s"] = vel
        return out

    dt = np.diff(times)
    uniform = len(dt) > 0 and np.allclose(dt, dt[0], rtol=1e-9, atol=1e-6)
    dt_mid = float(dt[0]) if uniform else 0.0

    # Interior: central difference
    for i in range(1, n - 1):
        if uniform:
            denom = 2.0 * dt_mid
        else:
            denom = float(times[i + 1] - times[i - 1])
        if denom <= 0:
            denom = max(float(times[i + 1] - times[i]), 1.0)
        vel[i] = (pos[i + 1] - pos[i - 1]) / denom

    # Endpoints
    vel[0] = (pos[1] - pos[0]) / max(float(times[1] - times[0]), 1.0)
    vel[-1] = (pos[-1] - pos[-2]) / max(float(times[-1] - times[-2]), 1.0)

    out = dict(data)
    out["position_m"] = pos
    out["velocity_m_s"] = vel
    return out
