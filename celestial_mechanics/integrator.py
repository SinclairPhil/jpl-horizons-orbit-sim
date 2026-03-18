"""Newtonian two-body (planet + massive Sun at origin); velocity Verlet; dt control."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from celestial_mechanics.constants import G_SI, M_SUN_KG


@dataclass
class TwoBodyConfig:
    """Central mass at origin; test particle in Newtonian gravity."""

    gm: float  # G * M_central (m³/s²)
    dt_s: float  # fixed step (seconds)
    max_steps: int = 50_000
    # Optional: stop when simulated time exceeds this (seconds)
    max_sim_time_s: float | None = None


def _accel(r: np.ndarray, gm: float) -> np.ndarray:
    rm = np.linalg.norm(r)
    if rm < 1.0:
        rm = 1.0
    return -gm * r / (rm**3)


def integrate_newtonian_orbit(
    r0_m: np.ndarray,
    v0_m_s: np.ndarray,
    cfg: TwoBodyConfig,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Velocity Verlet integration. Returns times_s, positions (N,3), velocities (N,3).
    """
    r = np.asarray(r0_m, dtype=np.float64).copy()
    v = np.asarray(v0_m_s, dtype=np.float64).copy()
    dt = float(cfg.dt_s)
    if dt <= 0:
        raise ValueError("dt_s must be positive")

    times = [0.0]
    positions = [r.copy()]
    velocities = [v.copy()]
    gm = cfg.gm
    t = 0.0

    for _ in range(cfg.max_steps):
        if cfg.max_sim_time_s is not None and t + dt > cfg.max_sim_time_s + 1e-9:
            break
        a0 = _accel(r, gm)
        r = r + v * dt + 0.5 * a0 * dt * dt
        a1 = _accel(r, gm)
        v = v + 0.5 * (a0 + a1) * dt
        t += dt
        times.append(t)
        positions.append(r.copy())
        velocities.append(v.copy())
        if cfg.max_sim_time_s is not None and t >= cfg.max_sim_time_s - 1e-9:
            break

    return (
        np.asarray(times, dtype=np.float64),
        np.asarray(positions, dtype=np.float64),
        np.asarray(velocities, dtype=np.float64),
    )


def default_sun_planet_config(dt_s: float, max_steps: int = 100_000) -> TwoBodyConfig:
    """Sun as point mass at origin; GM = G * M_sun."""
    return TwoBodyConfig(gm=G_SI * M_SUN_KG, dt_s=dt_s, max_steps=max_steps)


def specific_orbital_energy(r: np.ndarray, v: np.ndarray, gm: float) -> float:
    """E = v²/2 - GM/r (J/kg for unit mass)."""
    rm = max(np.linalg.norm(r), 1.0)
    return 0.5 * np.dot(v, v) - gm / rm
