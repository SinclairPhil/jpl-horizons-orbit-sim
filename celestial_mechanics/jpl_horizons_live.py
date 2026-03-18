"""
Fetch heliocentric state vectors from NASA/JPL SSD Horizons API (live ephemeris).

API: https://ssd-api.jpl.nasa.gov/doc/horizons.html
Data is computed on JPL servers using the same DE440/441 ephemeris as the web app.
"""

from __future__ import annotations

import datetime as dt
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

import numpy as np

HORIZONS_API = "https://ssd.jpl.nasa.gov/api/horizons.api"

# Horizons major-body COMMAND codes (unique IDs)
LIVE_BODY_COMMANDS: dict[str, str] = {
    "mercury": "199",
    "venus": "299",
    "earth": "399",
    "mars": "499",
    "jupiter": "599",
    "saturn": "699",
    "uranus": "799",
    "neptune": "899",
    "pluto": "999",
}

# Sun body center (coordinate origin)
CENTER_SUN = "500@10"

USER_AGENT = "CelestialMechanicsSimulator/1.0 (educational; contact: github)"

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MONTH_TO_NUM = {m: i + 1 for i, m in enumerate(_MONTHS)}


def format_horizons_date(d: dt.datetime) -> str:
    return f"{d.year}-{_MONTHS[d.month - 1]}-{d.day:02d}"


def parse_horizons_date(s: str) -> dt.datetime:
    parts = s.strip().split("-")
    if len(parts) != 3:
        raise ValueError(s)
    y, mon, day = int(parts[0]), parts[1], int(parts[2])
    return dt.datetime(y, _MONTH_TO_NUM[mon], day)


def _parse_jpl_calendar_date(field: str) -> dt.datetime:
    s = field.strip()
    s = re.sub(r"^A\.D\.\s*", "", s, flags=re.I).strip()
    if "." in s and s.count(":") >= 2:
        base, frac = s.rsplit(".", 1)
        if frac.isdigit() and len(frac) <= 6:
            s = base
    for fmt in ("%Y-%b-%d %H:%M:%S", "%Y-%b-%d %H:%M"):
        try:
            return dt.datetime.strptime(s[: len("2025-Mar-18 00:00:00")], fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse JPL calendar field: {field!r}")


def parse_horizons_api_vector_block(text: str) -> dict[str, Any]:
    """
    Parse $$SOE … $$EOE vector table from Horizons API text (CSV rows).

    Each row: JD, Calendar (TDB), X, Y, Z, VX, VY, VZ, ...
    """
    if "$$SOE" not in text or "$$EOE" not in text:
        snippet = text[:1200].replace("\n", " ")
        raise RuntimeError(f"Horizons API returned no ephemeris table: {snippet}")

    in_soe = False
    rows: list[tuple[dt.datetime, np.ndarray, np.ndarray]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if line == "$$EOE":
            break
        if line == "$$SOE":
            in_soe = True
            continue
        if not in_soe or not line or line.startswith("$"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 8:
            continue
        try:
            cal = parts[1]
            x, y, z = float(parts[2]), float(parts[3]), float(parts[4])
            vx, vy, vz = float(parts[5]), float(parts[6]), float(parts[7])
        except (ValueError, IndexError):
            continue
        try:
            t = _parse_jpl_calendar_date(cal)
        except ValueError:
            continue
        rows.append((t, np.array([x, y, z], dtype=np.float64), np.array([vx, vy, vz], dtype=np.float64)))

    if len(rows) < 2:
        raise RuntimeError("No vector rows parsed from Horizons response. Check COMMAND, dates, and API status.")

    t0 = rows[0][0]
    times = np.array([(r[0] - t0).total_seconds() for r in rows], dtype=np.float64)
    pos = np.stack([r[1] for r in rows]) * 1000.0  # km → m
    vel = np.stack([r[2] for r in rows]) * 1000.0  # km/s → m/s
    date_labels = [
        f"{format_horizons_date(r[0])} {r[0].hour:02d}:{r[0].minute:02d}:{r[0].second:02d}" for r in rows
    ]

    return {
        "seconds_elapsed": times,
        "position_m": pos,
        "velocity_m_s": vel,
        "meta": {
            "n_points": len(rows),
            "mode": "jpl_horizons_api",
            "source": HORIZONS_API,
            "first_utc": t0.isoformat(),
            "date_labels": date_labels,
        },
    }


def fetch_live_ephemeris(
    body: str,
    *,
    start: str | None = None,
    stop: str | None = None,
    step_size: str = "1d",
    center: str = CENTER_SUN,
    timeout_s: float = 60.0,
) -> dict[str, Any]:
    """
    body: key from LIVE_BODY_COMMANDS (e.g. 'mercury', 'mars') or raw COMMAND e.g. '199'.

    start / stop: Horizons calendar strings e.g. '2025-Mar-18'. Default: today → today+30d (UTC).
    step_size: e.g. '1d', '6h', '12h' (no space — API is picky).
    """
    b = body.strip().lower()
    command = LIVE_BODY_COMMANDS.get(b, body.strip())
    if not command.isdigit():
        raise ValueError(
            f"Unknown body {body!r}. Use one of {list(LIVE_BODY_COMMANDS)} or a Horizons COMMAND id (e.g. 199)."
        )

    if start is None:
        start = format_horizons_date(dt.datetime.utcnow())
    if stop is None:
        stop = format_horizons_date(parse_horizons_date(start) + dt.timedelta(days=30))

    params = {
        "format": "text",
        "MAKE_EPHEM": "YES",
        "EPHEM_TYPE": "VECTORS",
        "COMMAND": f"'{command}'",
        "CENTER": f"'{center}'",
        "START_TIME": start,
        "STOP_TIME": stop,
        "STEP_SIZE": step_size,
        "OUT_UNITS": "KM-S",
        "CSV_FORMAT": "YES",
    }
    qs = urllib.parse.urlencode(params)
    url = f"{HORIZONS_API}?{qs}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            text = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Horizons HTTP {e.code}: {e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Horizons network error: {e}") from e

    data = parse_horizons_api_vector_block(text)
    data["meta"]["body"] = body
    data["meta"]["command"] = command
    data["meta"]["start"] = start
    data["meta"]["stop"] = stop
    data["meta"]["step"] = step_size
    return data
