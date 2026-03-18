from pathlib import Path

import numpy as np

from celestial_mechanics.horizons import read_horizons_ephemeris
from celestial_mechanics.integrator import default_sun_planet_config, integrate_newtonian_orbit


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_ASTRO = ROOT / "data" / "sample_horizons_mercury.txt"
SAMPLE_VECTOR = ROOT / "data" / "sample_mercury_heliocentric_vectors.txt"


def test_read_sample_astrometric():
    d = read_horizons_ephemeris(SAMPLE_ASTRO)
    assert d["meta"]["n_points"] >= 5
    assert len(d["seconds_elapsed"]) == d["meta"]["n_points"]
    assert np.all(np.diff(d["seconds_elapsed"]) > 0)


def test_vector_ephemeris_orbit_stays_bound():
    from celestial_mechanics.horizons_vectors import read_horizons_vector_ephemeris

    data = read_horizons_vector_ephemeris(SAMPLE_VECTOR)
    pos = data["position_m"]
    vel = data["velocity_m_s"]
    assert pos.shape[1] == 3
    cfg = default_sun_planet_config(dt_s=1800.0, max_steps=20_000)
    cfg.max_sim_time_s = 86400.0 * 10
    _, p, _ = integrate_newtonian_orbit(pos[0].copy(), vel[0].copy(), cfg)
    au = 149_597_870_700.0
    r = np.linalg.norm(p, axis=1)
    assert np.max(r) < 0.55 * au
    assert np.min(r) > 0.25 * au
