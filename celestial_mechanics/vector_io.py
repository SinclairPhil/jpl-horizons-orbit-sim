"""Save vector ephemeris dict to file format readable by read_horizons_vector_ephemeris."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


def write_vector_ephemeris_csv(path: str | Path, data: dict[str, Any]) -> None:
    """Write $$SOE block: date, x_km, y_km, z_km, vx, vy, vz per row."""
    path = Path(path)
    pos = data["position_m"] / 1000.0
    vel = data["velocity_m_s"] / 1000.0
    labels = data.get("meta", {}).get("date_labels")
    if not labels or len(labels) != len(pos):
        raise ValueError("data.meta['date_labels'] required and must match row count")

    lines = [
        "! Written by celestial_mechanics.vector_io",
        f"! source={data.get('meta', {}).get('source', 'unknown')}",
        "$$SOE",
    ]
    for i in range(len(pos)):
        x, y, z = pos[i]
        vx, vy, vz = vel[i]
        lines.append(
            f"{labels[i]},{x:.12e},{y:.12e},{z:.12e},{vx:.12e},{vy:.12e},{vz:.12e}"
        )
    lines.append("$$EOE")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
