"""
Compare HORIZONS-derived trajectory with Newtonian integration;
optional real-time-style animation (matplotlib).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation

from celestial_mechanics.coordinates import ephemeris_to_cartesian
from celestial_mechanics.horizons import read_horizons_ephemeris
from celestial_mechanics.horizons_vectors import read_horizons_vector_ephemeris
from celestial_mechanics.integrator import (
    default_sun_planet_config,
    integrate_newtonian_orbit,
    specific_orbital_energy,
)
from celestial_mechanics.plot_theme import (
    COL,
    apply_mission_rcparams,
    draw_sun_mission,
    plot_glow_line,
    plot_glow_markers,
    reset_plain_rcparams,
    setup_mission_axes,
    set_window_title,
    style_axes_mission,
    style_figure_mission,
)


def _first_data_line_after_soe(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8", errors="replace")
    in_soe = False
    for line in text.splitlines():
        s = line.strip()
        if s == "$$SOE":
            in_soe = True
            continue
        if s == "$$EOE":
            break
        if not in_soe or not s or s.startswith("!") or s.startswith("$"):
            continue
        return s
    return None


def _row_is_vector_ephemeris(parts: list[str]) -> bool:
    if len(parts) < 7:
        return False
    try:
        for j in range(1, 7):
            float(parts[j])
    except ValueError:
        return False
    return True


def ephemeris_file_is_vector_format(path: Path) -> bool:
    line = _first_data_line_after_soe(path)
    if not line:
        return False
    parts = [p.strip() for p in line.split(",")]
    return _row_is_vector_ephemeris(parts)


_ASTROMETRIC_WARN = """
WARNING: This file looks like astrometric RA/DEC + range (observer → target).
That is NOT the planet’s heliocentric state. A Sun-centered integrator will
give wrong orbits (e.g. escape). For a correct plot use Sun-centered vectors:
  data/sample_mercury_heliocentric_vectors.txt
or export from HORIZONS with center @ Sun (see data/HORIZONS_EXPORT.md).
"""


def _savefig(fig, save_path: str | Path | None, styled: bool) -> None:
    if not save_path:
        return
    fc = COL["bg"] if styled else "white"
    fig.savefig(save_path, dpi=160, facecolor=fc, edgecolor="none", bbox_inches="tight")
    print(f"Saved {save_path}")


def run_comparison(
    horizons_path: str | Path,
    *,
    dt_s: float,
    ra_col: int = 3,
    dec_col: int = 4,
    dist_col: int = 7,
    start_index: int = 1,
    show: bool = True,
    save_path: str | Path | None = None,
    styled: bool = True,
) -> None:
    """Plot ephemeris track vs integrated orbit (XY, AU)."""
    raw = read_horizons_ephemeris(
        horizons_path,
        ra_column=ra_col,
        dec_column=dec_col,
        distance_au_column=dist_col,
    )
    data = ephemeris_to_cartesian(raw)
    pos = data["position_m"]
    vel = data["velocity_m_s"]
    times = data["seconds_elapsed"]
    au = 149_597_870_700.0

    if len(pos) < 2:
        raise SystemExit("Need at least 2 ephemeris points.")

    i0 = max(0, min(start_index, len(pos) - 2))
    r0 = pos[i0].astype(np.float64)
    v0 = vel[i0].astype(np.float64)
    t0 = float(times[i0])
    t_end = float(times[-1]) - t0
    if t_end <= 0:
        t_end = 86400.0 * 7

    cfg = default_sun_planet_config(dt_s=dt_s)
    cfg.max_sim_time_s = t_end
    t_int, p_int, v_int = integrate_newtonian_orbit(r0, v0, cfg)

    # Energy drift diagnostic
    gm = cfg.gm
    e0 = specific_orbital_energy(p_int[0], v_int[0], gm)
    e1 = specific_orbital_energy(p_int[-1], v_int[-1], gm)
    rel = abs((e1 - e0) / max(abs(e0), 1e-20))
    print(f"Specific energy relative drift (integration): {rel:.2e}")

    if styled:
        apply_mission_rcparams()
    else:
        reset_plain_rcparams()
    fig, ax = plt.subplots(figsize=(12, 10.2) if styled else (9, 9))
    px, py = pos[:, 0] / au, pos[:, 1] / au
    qx, qy = p_int[:, 0] / au, p_int[:, 1] / au
    if styled:
        seed = abs(hash(str(horizons_path))) % (2**31)
        setup_mission_axes(ax, px, py, qx, qy, star_seed=seed)
        plot_glow_line(ax, px, py, COL["jpl"], COL["jpl_glow"], label="Observer table (parsed)", z=3)
        plot_glow_markers(ax, px, py, COL["jpl"], COL["jpl_glow"], ms=5.5, z=6)
        plot_glow_line(ax, qx, qy, COL["model"], COL["model_glow"], label=f"Newtonian · Δt = {dt_s:.0f} s", z=8)
        draw_sun_mission(ax)
        style_figure_mission(
            fig,
            headline="Orbit comparison",
            subline="Heliocentric ecliptic J2000 · plane (AU)",
            footer=f"Specific energy drift ≈ {rel:.1e}  ·  Astrometric file mode",
        )
        ax.set_title("Trajectory overlay", loc="left", pad=12)
        set_window_title(fig, "Celestial mechanics · ephemeris vs model")
    else:
        ax.plot(px, py, "b.-", label="HORIZONS (parsed)", markersize=4)
        ax.plot(qx, qy, "r-", alpha=0.85, lw=1.2, label=f"Newtonian (dt={dt_s}s)")
        ax.scatter([0], [0], c="gold", s=120, zorder=5, edgecolors="orange", label="Sun")
        ax.set_title("Celestial mechanics: ephemeris vs Newtonian model")
    ax.set_aspect("equal")
    ax.set_xlabel("x (AU)")
    ax.set_ylabel("y (AU)")
    ax.legend(loc="upper right", fontsize=9)
    if not styled:
        ax.grid(True, alpha=0.3)
    plt.tight_layout(rect=[0, 0.04, 1, 0.86] if styled else None)
    _savefig(fig, save_path, styled)
    if show:
        plt.show()
    else:
        plt.close(fig)


def run_comparison_vectors(
    horizons_path: str | Path | None = None,
    *,
    dt_s: float,
    data: dict | None = None,
    start_index: int = 0,
    show: bool = True,
    save_path: str | Path | None = None,
    reference_label: str = "Reference (ephemeris)",
    title: str = "Heliocentric orbit: ephemeris vs Newtonian model",
    styled: bool = True,
    mission_headline: str = "Ephemeris validation",
    data_source_footer: str = "",
) -> None:
    """Heliocentric r,v from file or preloaded dict; reference vs Newtonian integration."""
    if data is None:
        if horizons_path is None:
            raise ValueError("Provide horizons_path or data=")
        data = read_horizons_vector_ephemeris(horizons_path)
    pos = data["position_m"]
    vel = data["velocity_m_s"]
    times = data["seconds_elapsed"]
    au = 149_597_870_700.0

    if len(pos) < 2:
        raise SystemExit("Need at least 2 ephemeris points.")

    i0 = max(0, min(start_index, len(pos) - 2))
    r0 = pos[i0].astype(np.float64)
    v0 = vel[i0].astype(np.float64)
    t_end = float(times[-1]) - float(times[i0])
    if t_end <= 0:
        t_end = 86400.0 * 7

    cfg = default_sun_planet_config(dt_s=dt_s)
    cfg.max_sim_time_s = t_end
    _, p_int, v_int = integrate_newtonian_orbit(r0, v0, cfg)

    gm = cfg.gm
    e0 = specific_orbital_energy(p_int[0], v_int[0], gm)
    e1 = specific_orbital_energy(p_int[-1], v_int[-1], gm)
    rel = abs((e1 - e0) / max(abs(e0), 1e-20))
    print(f"Specific energy relative drift (integration): {rel:.2e}")

    if styled:
        apply_mission_rcparams()
    else:
        reset_plain_rcparams()
    fig, ax = plt.subplots(figsize=(12, 10.2) if styled else (9, 9))
    px, py = pos[:, 0] / au, pos[:, 1] / au
    qx, qy = p_int[:, 0] / au, p_int[:, 1] / au
    footer_bits = [f"Energy drift ≈ {rel:.1e}", f"integrator Δt = {dt_s:.0f} s"]
    if data_source_footer:
        footer_bits.append(data_source_footer)
    footer = "  ·  ".join(footer_bits)

    if styled:
        meta = data.get("meta", {})
        seed = abs(hash(str(meta.get("path", "")) + title + str(meta.get("body", "")))) % (2**31)
        setup_mission_axes(ax, px, py, qx, qy, star_seed=seed)
        plot_glow_line(ax, px, py, COL["jpl"], COL["jpl_glow"], label=reference_label, z=3)
        plot_glow_markers(ax, px, py, COL["jpl"], COL["jpl_glow"], ms=5.5, z=6)
        plot_glow_line(ax, qx, qy, COL["model"], COL["model_glow"], label=f"Newtonian · Δt = {dt_s:.0f} s", z=8)
        draw_sun_mission(ax)
        style_figure_mission(
            fig,
            headline=mission_headline,
            subline="Heliocentric ecliptic J2000 · AU",
            footer=footer,
        )
        ax.set_title(title, loc="left", pad=12)
        set_window_title(fig, "Orbit simulator · JPL vs Newtonian")
    else:
        ax.plot(px, py, "b.-", label=reference_label, markersize=4)
        ax.plot(qx, qy, "r-", alpha=0.85, lw=1.2, label=f"Newtonian (dt={dt_s}s)")
        ax.scatter([0], [0], c="gold", s=120, zorder=5, edgecolors="orange", label="Sun")
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
    ax.set_aspect("equal")
    ax.set_xlabel("x (AU)")
    ax.set_ylabel("y (AU)")
    ax.legend(loc="upper right", fontsize=9)
    plt.tight_layout(rect=[0, 0.06, 1, 0.82] if styled else None)
    _savefig(fig, save_path, styled)
    if show:
        plt.show()
    else:
        plt.close(fig)


def run_animation(
    horizons_path: str | Path | None = None,
    *,
    dt_s: float,
    ra_col: int = 3,
    dec_col: int = 4,
    dist_col: int = 7,
    interval_ms: int = 50,
    trail_ephemeris: bool = True,
    use_vectors: bool = False,
    vector_data: dict | None = None,
    styled: bool = True,
    anim_title: str = "Orbit propagation",
) -> None:
    """Animate integrated orbit in real time alongside ephemeris samples."""
    if vector_data is not None:
        pos = vector_data["position_m"]
        vel = vector_data["velocity_m_s"]
        data = vector_data
    elif use_vectors:
        if horizons_path is None:
            raise ValueError("horizons_path required")
        data = read_horizons_vector_ephemeris(horizons_path)
        pos = data["position_m"]
        vel = data["velocity_m_s"]
    else:
        raw = read_horizons_ephemeris(
            horizons_path,
            ra_column=ra_col,
            dec_column=dec_col,
            distance_au_column=dist_col,
        )
        data = ephemeris_to_cartesian(raw)
        pos = data["position_m"]
        vel = data["velocity_m_s"]
    times = data["seconds_elapsed"]
    au = 149_597_870_700.0

    if len(pos) < 2:
        raise SystemExit("Need at least 2 ephemeris points.")

    r0 = pos[1].astype(np.float64)
    v0 = vel[1].astype(np.float64)
    t_span = float(times[-1] - times[1])
    cfg = default_sun_planet_config(dt_s=dt_s, max_steps=500_000)
    cfg.max_sim_time_s = max(t_span, 86400.0)
    _, p_int, _ = integrate_newtonian_orbit(r0, v0, cfg)

    # Subsample animation frames
    n_frames = min(400, len(p_int))
    idx = np.linspace(0, len(p_int) - 1, n_frames, dtype=int)
    frames_xy = p_int[idx] / au
    ep_xy = pos / au

    if styled:
        apply_mission_rcparams()
    else:
        reset_plain_rcparams()
    fig, ax = plt.subplots(figsize=(12, 10) if styled else (8, 8))
    if styled:
        aseed = abs(hash(anim_title)) % (2**31)
        setup_mission_axes(ax, ep_xy[:, 0], ep_xy[:, 1], frames_xy[:, 0], frames_xy[:, 1], star_seed=aseed)
        draw_sun_mission(ax)
        if trail_ephemeris:
            ax.plot(
                ep_xy[:, 0],
                ep_xy[:, 1],
                "--",
                color=COL["trail"],
                alpha=0.55,
                lw=2.2,
                label="Reference ephemeris",
                zorder=12,
            )
        (line_integrated,) = ax.plot([], [], "-", color=COL["model"], lw=3.2, label="Newtonian propagation", zorder=15)
        (point_integrated,) = ax.plot(
            [],
            [],
            "o",
            color=COL["model_bright"],
            markersize=10,
            markeredgecolor=COL["panel"],
            markeredgewidth=1.0,
            zorder=18,
        )
        style_figure_mission(
            fig,
            headline="Live propagation",
            subline="Velocity Verlet · heliocentric AU",
            footer="",
        )
        ax.set_title(anim_title, loc="left", pad=12)
        set_window_title(fig, "Orbit animation · Newtonian")
    else:
        ax.scatter([0], [0], c="gold", s=200, zorder=6, edgecolors="orange", label="Sun")
        if trail_ephemeris:
            ax.plot(ep_xy[:, 0], ep_xy[:, 1], "c--", alpha=0.6, lw=1, label="HORIZONS")
        (line_integrated,) = ax.plot([], [], "r-", lw=1.5, label="Integrated")
        (point_integrated,) = ax.plot([], [], "ro", markersize=6)
        ax.set_title("Orbit animation (Newtonian propagation)")
        ax.grid(True, alpha=0.3)

    if not styled:
        pad = 0.15
        all_x = np.concatenate([ep_xy[:, 0], frames_xy[:, 0]])
        all_y = np.concatenate([ep_xy[:, 1], frames_xy[:, 1]])
        xm, xM = all_x.min(), all_x.max()
        ym, yM = all_y.min(), all_y.max()
        ax.set_xlim(xm - pad * (xM - xm + 0.1), xM + pad * (xM - xm + 0.1))
        ax.set_ylim(ym - pad * (yM - ym + 0.1), yM + pad * (yM - ym + 0.1))
    ax.set_aspect("equal")
    ax.set_xlabel("x (AU)")
    ax.set_ylabel("y (AU)")
    ax.legend(loc="upper right", fontsize=9)

    def update(frame: int) -> tuple:
        xy = frames_xy[: frame + 1]
        line_integrated.set_data(xy[:, 0], xy[:, 1])
        point_integrated.set_data([frames_xy[frame, 0]], [frames_xy[frame, 1]])
        return line_integrated, point_integrated

    anim = FuncAnimation(fig, update, frames=len(frames_xy), interval=interval_ms, blit=not styled)
    plt.tight_layout(rect=[0, 0.02, 1, 0.82] if styled else None)
    plt.show()


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Celestial Mechanics Simulator — HORIZONS + Newtonian integration",
    )
    p.add_argument(
        "horizons_file",
        nargs="?",
        default=None,
        help="Path to HORIZONS $$SOE/$$EOE export (not needed with --live)",
    )
    p.add_argument(
        "--live",
        metavar="BODY",
        type=str,
        default="",
        help="Fetch live ephemeris from NASA/JPL Horizons API: mercury, venus, earth, mars, jupiter, saturn, uranus, neptune, pluto",
    )
    p.add_argument("--start", type=str, default=None, help="Horizons start date e.g. 2025-Mar-18 (default: today UTC)")
    p.add_argument("--stop", type=str, default=None, help="Horizons stop date (default: start + 30d)")
    p.add_argument(
        "--step",
        type=str,
        default="1d",
        help="Horizons output step, no space (e.g. 1d, 6h, 12h)",
    )
    p.add_argument(
        "--save-ephem",
        type=str,
        default="",
        help="After --live, save ephemeris to this path for offline reuse",
    )
    p.add_argument("--dt", type=float, default=3600.0, help="Integration step (seconds)")
    p.add_argument("--animate", action="store_true", help="Real-time-style orbit animation")
    p.add_argument("--no-show", action="store_true", help="Save only, do not display")
    p.add_argument("--save", type=str, default="", help="Save comparison plot to PNG")
    p.add_argument("--ra-col", type=int, default=3)
    p.add_argument("--dec-col", type=int, default=4)
    p.add_argument("--dist-col", type=int, default=7)
    p.add_argument(
        "--vectors",
        action="store_true",
        help="Force Sun-centered vector ephemeris (date, x,y,z km, vx,vy,vz km/s)",
    )
    p.add_argument(
        "--astrometric",
        action="store_true",
        help="Force RA/DEC + AU distance (observer table); not for Sun-centered orbit match",
    )
    p.add_argument(
        "--plain",
        action="store_true",
        help="White matplotlib style (disables starfield/glow; default is dark mission UI)",
    )
    return p


def main() -> None:
    args = build_arg_parser().parse_args()
    styled = not args.plain
    if args.plain:
        print(
            "\n  Using --plain (white default style). For the dark starfield mission view, "
            "run the same command **without** --plain.\n"
        )
    live_body = (args.live or "").strip()

    if live_body:
        from celestial_mechanics.jpl_horizons_live import fetch_live_ephemeris
        from celestial_mechanics.vector_io import write_vector_ephemeris_csv

        try:
            live_data = fetch_live_ephemeris(
                live_body,
                start=args.start,
                stop=args.stop,
                step_size=args.step,
            )
        except Exception as e:
            raise SystemExit(f"JPL Horizons fetch failed: {e}") from e

        m = live_data["meta"]
        print(
            f"NASA/JPL Horizons: {m.get('n_points')} points | body={m.get('body')} | "
            f"{m.get('start')} → {m.get('stop')} | step={m.get('step')}"
        )
        if args.save_ephem:
            write_vector_ephemeris_csv(args.save_ephem, live_data)
            print(f"Saved ephemeris to {args.save_ephem}")

        ref = "JPL Horizons (NASA/JPL live)"
        title = f"Heliocentric orbit — {live_body.title()} (live ephemeris vs Newtonian)"
        if args.animate:
            run_animation(
                None,
                dt_s=args.dt,
                use_vectors=True,
                vector_data=live_data,
                styled=styled,
                anim_title=f"{live_body.title()} — propagation",
            )
            return
        run_comparison_vectors(
            None,
            dt_s=args.dt,
            data=live_data,
            show=not args.no_show,
            save_path=(args.save or None) or None,
            reference_label=ref,
            title=title,
            styled=styled,
            mission_headline="Trajectory validation",
            data_source_footer="NASA/JPL Horizons API",
        )
        return

    if not args.horizons_file:
        raise SystemExit("Provide horizons_file or --live BODY (e.g. --live mercury)")

    path = Path(args.horizons_file)
    if not path.is_file():
        raise SystemExit(f"File not found: {path}")

    use_vectors = args.vectors or (
        not args.astrometric and ephemeris_file_is_vector_format(path)
    )
    if args.astrometric:
        use_vectors = False
    if not use_vectors and not args.astrometric and not ephemeris_file_is_vector_format(path):
        print(_ASTROMETRIC_WARN.strip())

    if args.animate:
        run_animation(
            path,
            dt_s=args.dt,
            ra_col=args.ra_col,
            dec_col=args.dec_col,
            dist_col=args.dist_col,
            use_vectors=use_vectors,
            styled=styled,
        )
        return

    save = args.save or None
    if use_vectors:
        run_comparison_vectors(
            path,
            dt_s=args.dt,
            show=not args.no_show,
            save_path=save or None,
            styled=styled,
            data_source_footer="Local vector ephemeris file",
        )
    else:
        run_comparison(
            path,
            dt_s=args.dt,
            ra_col=args.ra_col,
            dec_col=args.dec_col,
            dist_col=args.dist_col,
            show=not args.no_show,
            save_path=save,
            styled=styled,
        )


if __name__ == "__main__":
    main()
