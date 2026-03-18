# Celestial Mechanics Simulator

Python tool that **integrates planetary orbits** with a **Newtonian two-body model** (Sun + one body, velocity Verlet) and compares the result to **NASA/JPL Horizons** ephemeris—either fetched live from the [JPL Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html) or loaded from saved **vector** tables (`$$SOE` … `$$EOE`).

**Also included:** parsing of astrometric RA/DEC + range tables, **central-difference** velocity estimates on discrete samples, and configurable integration step size `dt` for numerical experiments.

---

## Requirements

- Python **3.10+**
- `numpy`, `matplotlib`  
- `pytest` (only if you run tests)

---

## Install

```bash
git clone https://github.com/<user>/<repo>.git
cd <repo>
python3 -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

On macOS/Linux, use `python3` if `python` is not available.

---

## Run

From the repo root, set `PYTHONPATH` so the package resolves:

```bash
export PYTHONPATH=.
# or: PYTHONPATH=. python3 ...
```

### Live ephemeris (internet required)

Sun-centered state vectors from JPL, then plot reference vs integrated orbit:

```bash
PYTHONPATH=. python3 -m celestial_mechanics.simulator --live mercury --dt 3600
```

| Option | Example |
|--------|---------|
| Body | `mercury`, `venus`, `earth`, `mars`, `jupiter`, `saturn`, `uranus`, `neptune`, `pluto`, or Horizons ID (e.g. `301` Moon) |
| Window | `--start 2025-Mar-01 --stop 2025-Jun-01` |
| Ephemeris step | `--step 1d` or `6h`, `12h` (no space in value) |
| Save ephemeris | `--save-ephem data/out.txt --no-show` |
| Plot only | `--no-show --save plot.png` |

### Local vector file

```bash
PYTHONPATH=. python3 -m celestial_mechanics.simulator data/sample_mercury_heliocentric_vectors.txt --dt 3600
```

Vector rows: calendar timestamp, `x,y,z` (km), `vx,vy,vz` (km/s). See `data/HORIZONS_EXPORT.md` for manual Horizons exports. The bundled `sample_mercury_heliocentric_vectors.txt` is a small synthetic arc for testing.

### Animation

```bash
PYTHONPATH=. python3 -m celestial_mechanics.simulator --live earth --dt 1800 --animate
```

**Default view:** dark space background, **random starfield**, **glowing** cyan (ephemeris) and orange (model) paths, bright Sun. Window title is set (not just “Figure 1”).

### Optional: install CLI

```bash
pip install -e .
celestial-sim --live mars --dt 3600
```

---

## Tests

```bash
pytest tests/ -q
```

---

## Project layout

| Path | Role |
|------|------|
| `celestial_mechanics/simulator.py` | CLI, plotting, animation |
| `celestial_mechanics/jpl_horizons_live.py` | Horizons API client + response parser |
| `celestial_mechanics/horizons.py` | Astrometric ephemeris parser |
| `celestial_mechanics/horizons_vectors.py` | Vector ephemeris file parser |
| `celestial_mechanics/vector_io.py` | Write ephemeris dict to vector CSV |
| `celestial_mechanics/coordinates.py` | Spherical → Cartesian; central differences |
| `celestial_mechanics/integrator.py` | `GM☉`, velocity Verlet |
| `celestial_mechanics/plot_theme.py` | Mission-style plot colors & layout |
| `celestial_mechanics/angles.py` | RA/DEC strings, time deltas |
| `data/` | Samples + Horizons export notes |
| `tests/` | Pytest |

---

## License

MIT — see [LICENSE](LICENSE).

Ephemeris data comes from NASA/JPL services; use their API responsibly. This project is for education and research, not certified flight dynamics.
