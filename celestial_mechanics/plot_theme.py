"""
Mission-style visualization: dark space, starfield, glowing trajectories.
Inspired by flight-dynamics displays (not official NASA branding).
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

COL = {
    "bg": "#02060d",
    "panel": "#070f1a",
    "grid": "#1c3555",
    "text": "#eef6ff",
    "muted": "#7a9ab8",
    "jpl": "#00f0ff",
    "jpl_glow": "#006680",
    "model": "#ff7a33",
    "model_glow": "#803910",
    "model_bright": "#ffcc99",
    "sun_glow": "#ff9500",
    "sun_core": "#fffef0",
    "sun_ring": "#ffcc00",
    "trail": "#5ae8ff",
    "star": "#a8d4ff",
}


def apply_mission_rcparams() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": COL["bg"],
            "axes.facecolor": COL["panel"],
            "axes.edgecolor": COL["grid"],
            "axes.labelcolor": COL["text"],
            "axes.titlecolor": COL["text"],
            "text.color": COL["text"],
            "xtick.color": COL["muted"],
            "ytick.color": COL["muted"],
            "grid.color": COL["grid"],
            "grid.alpha": 0.55,
            "grid.linewidth": 0.5,
            "axes.grid": True,
            "axes.axisbelow": True,
            "font.size": 11,
            "axes.labelsize": 12,
            "axes.titlesize": 16,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "legend.framealpha": 0.94,
            "legend.facecolor": "#0d1a2d",
            "legend.edgecolor": COL["jpl"],
            "legend.labelcolor": COL["text"],
            "legend.fontsize": 10,
            "font.family": "sans-serif",
            "font.sans-serif": [
                "DejaVu Sans",
                "Helvetica Neue",
                "Helvetica",
                "Arial",
                "sans-serif",
            ],
        }
    )


def reset_plain_rcparams() -> None:
    plt.rcdefaults()
    plt.rcParams.update({"axes.grid": True, "grid.alpha": 0.3})


def add_starfield(ax: Axes, xmin: float, xmax: float, ymin: float, ymax: float, *, seed: int = 42) -> None:
    rng = np.random.default_rng(seed)
    n = 220
    sx = rng.uniform(xmin, xmax, n)
    sy = rng.uniform(ymin, ymax, n)
    bright = rng.choice([0.15, 0.35, 0.55, 0.85], size=n, p=[0.5, 0.28, 0.15, 0.07])
    sizes = rng.uniform(0.4, 2.8, n)
    ax.scatter(
        sx,
        sy,
        s=sizes,
        c=COL["star"],
        alpha=bright,
        zorder=0,
        linewidths=0,
        rasterized=True,
    )


def _lims_with_padding(px: np.ndarray, py: np.ndarray, qx: np.ndarray, qy: np.ndarray) -> tuple[float, float, float, float]:
    xs = np.concatenate([px.ravel(), qx.ravel(), [0.0]])
    ys = np.concatenate([py.ravel(), qy.ravel(), [0.0]])
    xr = float(np.ptp(xs)) or 0.2
    yr = float(np.ptp(ys)) or 0.2
    span = max(xr, yr, 0.08)
    pad = 0.14 * span
    xm, xM = float(xs.min() - pad), float(xs.max() + pad)
    ym, yM = float(ys.min() - pad), float(ys.max() + pad)
    return xm, xM, ym, yM


def setup_mission_axes(
    ax: Axes,
    px: np.ndarray,
    py: np.ndarray,
    qx: np.ndarray,
    qy: np.ndarray,
    *,
    star_seed: int = 42,
) -> None:
    xm, xM, ym, yM = _lims_with_padding(px, py, qx, qy)
    ax.set_xlim(xm, xM)
    ax.set_ylim(ym, yM)
    add_starfield(ax, xm, xM, ym, yM, seed=star_seed)
    style_axes_mission(ax)


def plot_glow_line(
    ax: Axes,
    x: np.ndarray,
    y: np.ndarray,
    color: str,
    glow: str,
    *,
    lw: float = 2.8,
    glow_lw: float = 10,
    z: int = 3,
    label: str | None = None,
) -> None:
    ax.plot(x, y, color=glow, lw=glow_lw, alpha=0.2, solid_capstyle="round", zorder=z)
    ax.plot(x, y, color=glow, lw=glow_lw * 0.45, alpha=0.35, solid_capstyle="round", zorder=z + 1)
    ax.plot(x, y, color=color, lw=lw, alpha=0.98, solid_capstyle="round", zorder=z + 2, label=label)


def plot_glow_markers(ax: Axes, x: np.ndarray, y: np.ndarray, color: str, glow: str, *, ms: float = 6, z: int = 5) -> None:
    ax.scatter(x, y, s=(ms + 4) ** 2, c=glow, alpha=0.35, zorder=z)
    ax.scatter(
        x,
        y,
        s=ms**2,
        c=color,
        edgecolors=COL["panel"],
        linewidths=0.6,
        zorder=z + 1,
    )


def style_figure_mission(fig: Figure, *, headline: str, subline: str, footer: str = "") -> None:
    fig.patch.set_facecolor(COL["bg"])
    fig.subplots_adjust(left=0.09, right=0.95, top=0.78, bottom=0.09)
    fig.text(
        0.065,
        0.925,
        headline.upper(),
        fontsize=11,
        fontweight="800",
        color=COL["jpl"],
        va="center",
        ha="left",
        transform=fig.transFigure,
    )
    fig.text(
        0.065,
        0.888,
        subline,
        fontsize=9.5,
        color=COL["muted"],
        va="center",
        ha="left",
        transform=fig.transFigure,
    )
    if footer:
        fig.text(
            0.065,
            0.028,
            footer,
            fontsize=8,
            color=COL["muted"],
            alpha=0.92,
            va="bottom",
            ha="left",
            transform=fig.transFigure,
        )


def draw_sun_mission(ax: Axes) -> None:
    ax.scatter([0], [0], s=2800, c=COL["sun_glow"], alpha=0.08, zorder=4, linewidths=0)
    ax.scatter([0], [0], s=1400, c=COL["sun_glow"], alpha=0.18, zorder=5, linewidths=0)
    ax.scatter([0], [0], s=650, c=COL["sun_glow"], alpha=0.35, zorder=6, linewidths=0)
    ax.scatter(
        [0],
        [0],
        s=260,
        c=COL["sun_core"],
        edgecolors=COL["sun_ring"],
        linewidths=2.2,
        zorder=20,
        label="Sun",
    )


def style_axes_mission(ax: Axes) -> None:
    ax.set_facecolor(COL["panel"])
    for spine in ax.spines.values():
        spine.set_color(COL["jpl"])
        spine.set_linewidth(1.0)
        spine.set_alpha(0.45)


def set_window_title(fig: Figure, title: str) -> None:
    try:
        m = fig.canvas.manager
        if m is not None and hasattr(m, "set_window_title"):
            m.set_window_title(title)
    except Exception:
        pass
