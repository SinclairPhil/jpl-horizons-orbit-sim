"""
Celestial Mechanics Simulator — Newtonian propagation, NASA HORIZONS ephemeris,
central-difference kinematics, and configurable time integration.
"""

__version__ = "1.0.0"

from celestial_mechanics.angles import dec_string_to_rad, ra_string_to_rad, seconds_between_horizons_dates
from celestial_mechanics.horizons import read_horizons_ephemeris
from celestial_mechanics.horizons_vectors import read_horizons_vector_ephemeris
from celestial_mechanics.coordinates import ephemeris_to_cartesian
from celestial_mechanics.integrator import TwoBodyConfig, integrate_newtonian_orbit
from celestial_mechanics.jpl_horizons_live import fetch_live_ephemeris

__all__ = [
    "dec_string_to_rad",
    "ra_string_to_rad",
    "seconds_between_horizons_dates",
    "read_horizons_ephemeris",
    "read_horizons_vector_ephemeris",
    "ephemeris_to_cartesian",
    "TwoBodyConfig",
    "integrate_newtonian_orbit",
    "fetch_live_ephemeris",
]
