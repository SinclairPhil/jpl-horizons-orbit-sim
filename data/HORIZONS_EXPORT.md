# NASA HORIZONS export (ephemeris)

## Easiest: live fetch from JPL (no manual export)

```bash
python -m celestial_mechanics.simulator --live mercury --dt 3600
```

Uses the [Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html) over HTTPS (internet required).

---

## Manual export: Sun-centered **vectors**

To compare with a **Newtonian Sun-centered** integrator you need position and velocity **relative to the Sun**, not sky coordinates from Earth.

1. **[Horizons](https://ssd.jpl.nasa.gov/horizons/app.html/)** → target (e.g. Mercury).
2. **Center**: `Sun` (or `500@10` / body center that gives heliocentric vectors — check Horizons docs).
3. Table type: **OBSERVER** or **VECTOR** as available; choose output with **x,y,z** and **vx,vy,vz** in **km** and **km/s**.
4. Save as CSV between `$$SOE` and `$$EOE`, one row per time:

   `YYYY-Mon-DD HH:MM, x_km, y_km, z_km, vx_km_s, vy_km_s, vz_km_s`

5. Run (auto-detects vector format):

   `python -m celestial_mechanics.simulator your_vectors.txt --dt 3600`

See `sample_mercury_heliocentric_vectors.txt` for layout.

## Astrometric RA/DEC + range (optional, limited)

Observer-table **RA, DEC, delta** describes direction and range **from the observer** (often Earth) to the target. That is **not** the planet’s heliocentric orbit. The `--astrometric` path is for parsing experiments only; it will **not** match a Sun-centered two-body model. Use `--vectors` / vector export for physical orbit comparison.

If you still use RA/DEC mode with custom columns:

```bash
python -m celestial_mechanics.simulator your.txt --astrometric --ra-col 3 --dec-col 4 --dist-col 7
```
