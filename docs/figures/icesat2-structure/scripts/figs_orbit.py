# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib>=3.8", "numpy>=1.26", "pyproj>=3.6"]
# ///
"""Orbit figures: the RGTs on a global map, convergence at the pole, the 14 ATL03 regions of one orbit,
and RGT density by latitude.

Inputs (run these first): fetch_rgt.py -> cache/rgt/rgts.npz, fetch_cmr_orbit.py -> cache/cmr/orbit_ATL03_033819.json
Preview: uv run scripts/figs_orbit.py   (writes cache/preview/)
"""
import json
from functools import lru_cache

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm
from pyproj import Transformer

from common import CACHE, CMR, OI, aoi, gran_polys, new_fig, plot_coast, save

DEMO_RGT = 338
TAG_RGT = "real: ICESat-2 project RGT KMLs, cycle 19 (predicted tracks)"
NORTH = Transformer.from_crs("EPSG:4326", "EPSG:3413", always_xy=True)
R_EARTH = 6371.0088  # km, mean radius


@lru_cache(maxsize=1)
def rgts():
    d = np.load(CACHE / "rgt" / "rgts.npz")
    r = d["line_rgt"].astype(int)
    starts = np.r_[0, np.flatnonzero(np.diff(r)) + 1, r.size]
    lon, lat, asc = d["line_lon"].astype(float), d["line_lat"].astype(float), d["line_ascending"]
    out = {int(r[a]): (lon[a:b], lat[a:b], asc[a:b]) for a, b in zip(starts[:-1], starts[1:])}
    # each KML line stops one vertex short of the next RGT's equator crossing: close the gap
    n = len(out)
    for k in out:
        nxt = out[k % n + 1]
        lo, la, a = out[k]
        out[k] = (np.r_[lo, nxt[0][0]], np.r_[la, nxt[1][0]], np.r_[a, True])
    return out


def breaks(lon, lat):
    """Insert NaNs where a lon/lat line jumps across the dateline."""
    jump = np.flatnonzero(np.abs(np.diff(lon)) > 180) + 1
    return np.insert(lon, jump, np.nan), np.insert(lat, jump, np.nan)


def runs(mask):
    """(start, stop) index pairs of the True runs in mask."""
    m = np.r_[False, mask, False].astype(int)
    d = np.diff(m)
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def aoi_center():
    b = aoi()
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2


def world_axes(fig, rect=(0.065, 0.07, 0.85, 0.8)):
    ax = fig.add_axes(rect)
    plot_coast(ax, res="110m", lw=1.2, color="#9a9a9a")
    ax.set_xlim(-180, 180); ax.set_ylim(-90, 90); ax.set_aspect("equal")
    ax.set_xticks(range(-180, 181, 60)); ax.set_yticks(range(-90, 91, 30))
    ax.xaxis.set_major_formatter(lambda v, _: f"{abs(v):.0f}°{'W' if v < 0 else 'E' if v > 0 else ''}")
    ax.yaxis.set_major_formatter(lambda v, _: f"{abs(v):.0f}°{'S' if v < 0 else 'N' if v > 0 else ''}")
    ax.tick_params(labelsize=18)
    return ax


def draw_track(ax, k, lw=4, col_asc=OI["orange"], col_desc=OI["blue"], **kw):
    lon, lat, asc = rgts()[k]
    for a, b in runs(asc):
        ax.plot(*breaks(lon[a:b], lat[a:b]), color=col_asc, lw=lw, solid_capstyle="round", **kw)
    for a, b in runs(~asc):
        ax.plot(*breaks(lon[a:b], lat[a:b]), color=col_desc, lw=lw, solid_capstyle="round", **kw)


def mark_aoi(ax, xy=None, label="AOI", dx=8, dy=-14, fs=22):
    x, y = xy if xy is not None else aoi_center()
    ax.plot(x, y, marker="*", ms=26, color=OI["red"], mec="black", mew=1.5, zorder=10)
    if label:
        ax.annotate(label, (x, y), (x + dx, y + dy), fontsize=fs, color=OI["red"], weight="bold", zorder=10,
                    va="center", bbox=dict(fc="white", ec="none", alpha=0.85, pad=2),
                    arrowprops=dict(arrowstyle="-", color=OI["red"], lw=2.5))


def direction_arrows(ax, k, fracs=(0.12, 0.38, 0.62, 0.88), color="black"):
    lon, lat, _ = rgts()[k]
    for f in fracs:
        i = int(f * (lon.size - 1))
        ax.annotate("", (lon[i + 3], lat[i + 3]), (lon[i], lat[i]),
                    arrowprops=dict(arrowstyle="-|>,head_length=1.0,head_width=0.5", color=color, lw=0, mutation_scale=22))


# ---------------------------------------------------------------- 04 a-c
def rgt_global():
    tracks = rgts()
    # a: one RGT
    fig = new_fig()
    fig.suptitle(f"One RGT is one orbit: RGT {DEMO_RGT:04d}", fontsize=34, weight="bold", y=0.96)
    ax = world_axes(fig)
    draw_track(ax, DEMO_RGT, lw=5)
    direction_arrows(ax, DEMO_RGT)
    lon, lat, _ = tracks[DEMO_RGT]
    ax.annotate("starts at the\nequator, northbound", (lon[0], lat[0]), (lon[0] + 25, lat[0] - 32), fontsize=22,
                arrowprops=dict(arrowstyle="-|>", lw=3, color="black"), ha="left")
    ax.annotate("turns at 88°N", (-120, 88), (-150, 62), fontsize=22, ha="center",
                arrowprops=dict(arrowstyle="-|>", lw=3, color="black"))
    mark_aoi(ax, label="AOI", dx=18, dy=8)
    ax.plot([], [], color=OI["orange"], lw=6, label="ascending (northbound)")
    ax.plot([], [], color=OI["blue"], lw=6, label="descending (southbound)")
    ax.legend(loc="lower left", fontsize=20, framealpha=0.95)
    save(fig, "rgts_on_the_globe", TAG_RGT, step="a")

    # b: one day = 15 consecutive RGTs
    day = list(range(DEMO_RGT, DEMO_RGT + 15))
    step = (tracks[DEMO_RGT + 1][0][0] - tracks[DEMO_RGT][0][0] + 180) % 360 - 180
    fig = new_fig()
    fig.suptitle("One day: ~15 orbits, each ~2,600 km further west", fontsize=34, weight="bold", y=0.96)
    ax = world_axes(fig)
    for k in day[1:]:
        draw_track(ax, k, lw=2.5, col_asc="#f3c983", col_desc="#8fbfe0")
    draw_track(ax, DEMO_RGT, lw=5)
    x0, x1 = tracks[DEMO_RGT][0][0], tracks[DEMO_RGT + 1][0][0]
    ax.annotate("", (x1, -3), (x0, -3), arrowprops=dict(arrowstyle="<|-|>", lw=3.5, color="black", mutation_scale=22))
    ax.text((x0 + x1) / 2, -9, f"next orbit:\n{abs(step):.1f}° = {abs(step) * 111.32:,.0f} km", ha="center", va="top", fontsize=22,
            bbox=dict(fc="white", ec="none", alpha=0.85))
    mark_aoi(ax, label=None)
    ax.text(0.01, 0.02, f"RGTs {day[0]:04d}–{day[-1]:04d}; bold: {DEMO_RGT:04d}", transform=ax.transAxes, fontsize=20,
            bbox=dict(fc="white", ec="none", alpha=0.85))
    save(fig, "rgts_on_the_globe", TAG_RGT, step="b")

    # c: one week of consecutive RGTs (consecutive, so the lines join at the equator), then the cycle's spacing
    eq = np.sort(np.array([tracks[k][0][0] for k in tracks]) % 360)
    gap_km = np.mean(np.diff(np.r_[eq, eq[0] + 360])) * 111.32
    week = [(DEMO_RGT - 1 + i) % len(tracks) + 1 for i in range(round(7 * len(tracks) / 91))]
    fig = new_fig()
    fig.suptitle(f"91 days fill the gaps: {len(tracks):,} RGTs", fontsize=34, weight="bold", y=0.96)
    ax = world_axes(fig)
    for k in week:
        draw_track(ax, k, lw=1.6)
    mark_aoi(ax, label=None)
    ax.text(0.01, 0.025, f"drawn: one week ({len(week)} RGTs)\nall {len(tracks):,}: neighbours ~{gap_km:.0f} km apart at the equator",
            transform=ax.transAxes, fontsize=22, bbox=dict(fc="white", ec="none", alpha=0.92))
    print(f"rgt_global: one week = RGTs {week[0]:04d}-{week[-1]:04d}; equator gap {gap_km:.1f} km; orbit step {step:.2f} deg")
    save(fig, "rgts_on_the_globe", TAG_RGT, step="c")


# ---------------------------------------------------------------- 05 a-b
def polar_axes(ax, half=3400):
    plot_coast(ax, NORTH, res="50m", scale=1e3, lw=1.3, color="#8a8a8a")
    ax.set_xlim(-half, half); ax.set_ylim(-half, half); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for la in (60, 70, 80):
        t = np.linspace(-180, 180, 361)
        x, y = NORTH.transform(t, np.full_like(t, la))
        ax.plot(np.array(x) / 1e3, np.array(y) / 1e3, color="#bbbbbb", lw=1.2, ls=":", zorder=0)


def north_xy(lon, lat):
    keep = lat > 50
    lon, lat = np.where(keep, lon, np.nan), np.where(keep, lat, np.nan)
    x, y = NORTH.transform(lon, lat)
    return np.asarray(x) / 1e3, np.asarray(y) / 1e3


def rgt_polar():
    tracks = rgts()
    ax_rect = [0.05, 0.05, 0.5, 0.83]
    ax_x, ax_y = NORTH.transform(*aoi_center())
    # a: one day
    fig = new_fig()
    fig.suptitle("Near the pole, orbits crowd together", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes(ax_rect)
    polar_axes(ax)
    for k in range(DEMO_RGT + 1, DEMO_RGT + 15):
        lon, lat, _ = tracks[k]
        ax.plot(*north_xy(lon, lat), color=OI["sky"], lw=2.5)
    lon, lat, _ = tracks[DEMO_RGT]
    ax.plot(*north_xy(lon, lat), color=OI["blue"], lw=5)
    ax.plot(ax_x / 1e3, ax_y / 1e3, "*", ms=26, color=OI["red"], mec="black", mew=1.5, zorder=10)
    fig.text(0.6, 0.62, "One day: 15 RGTs", fontsize=26, weight="bold", color=OI["blue"])
    fig.text(0.6, 0.54, f"bold: RGT {DEMO_RGT:04d}", fontsize=24, color=OI["blue"])
    fig.text(0.6, 0.46, "★ AOI (Jakobshavn)", fontsize=24, color=OI["red"], weight="bold")
    fig.text(0.6, 0.34, "dotted: 60°, 70°, 80°N", fontsize=22, color="#777777")
    save(fig, "rgts_converge_at_pole", "real: ICESat-2 project RGT KMLs, cycle 19; EPSG:3413", step="a")

    # b: the full cycle, with a zoom on the pole hole
    fig = new_fig()
    fig.suptitle(f"One cycle: {len(tracks):,} RGTs converge on an 88° hole", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes(ax_rect)
    polar_axes(ax)
    zx = fig.add_axes([0.6, 0.12, 0.36, 0.64])
    for k in tracks:
        lon, lat, _ = tracks[k]
        x, y = north_xy(lon, lat)
        ax.plot(x, y, color=OI["blue"], lw=0.35, alpha=0.6)
        if k % 4 == 0:
            zx.plot(x, y, color=OI["blue"], lw=0.8, alpha=0.8)
    ax.plot(ax_x / 1e3, ax_y / 1e3, "*", ms=26, color=OI["red"], mec="black", mew=1.5, zorder=10)
    half = 450
    zx.set_xlim(-half, half); zx.set_ylim(-half, half); zx.set_aspect("equal"); zx.set_xticks([]); zx.set_yticks([])
    t = np.linspace(-180, 180, 361)
    x88, y88 = NORTH.transform(t, np.full_like(t, 88.0))
    zx.plot(np.array(x88) / 1e3, np.array(y88) / 1e3, color=OI["red"], lw=3, ls="--")
    zx.text(0, 0, "no data\npoleward\nof 88°N", ha="center", va="center", fontsize=22, weight="bold",
            bbox=dict(fc="white", ec="none", alpha=0.9))
    zx.set_title(f"zoom: ±{half} km, every 4th RGT", fontsize=24)
    ax.add_patch(plt.Rectangle((-half, -half), 2 * half, 2 * half, fill=False, ec="black", lw=2.5))
    for s in zx.spines.values():
        s.set_linewidth(2.5)
    save(fig, "rgts_converge_at_pole", "real: all 1,387 RGTs from the project's cycle 19 KMLs; EPSG:3413", step="b")


# ---------------------------------------------------------------- 09a
REGION_BOUNDS = [0, 27, 59.5, 80, -27, -50, -79]


def regions_on_orbit():
    d = json.loads((CMR / "orbit_ATL03_033819.json").read_text())
    fig = new_fig()
    fig.suptitle("One orbit = 14 ATL03 granules: the 'ss' in ttttccss", fontsize=34, weight="bold", y=0.96)
    ax = world_axes(fig)
    for b in REGION_BOUNDS:
        ax.axhline(b, color="#bbbbbb", lw=1.5, ls="--", zorder=0)
        lab = "Eq." if b == 0 else f"{abs(b):g}°{'N' if b > 0 else 'S'}"
        ax.text(181, b, lab, va="center", ha="left", fontsize=18, color="#777777", clip_on=False)
    cols = [OI["orange"], OI["blue"], OI["green"]]
    lon0, lat0 = aoi_center()
    for i, g in enumerate(d["granules"]):
        ss = g["name"].split("_")[2][6:8]
        pts = np.concatenate(gran_polys(g))
        for q in gran_polys(g):
            ax.plot(*breaks(q[:, 0], q[:, 1]), color=cols[i % 3], lw=7, solid_capstyle="butt")
        # label: beside the strip, west of the ascending side, east of the descending side
        lat_mid = np.mean([pts[:, 1].min(), pts[:, 1].max()])
        near = pts[np.argmin(np.abs(pts[:, 1] - lat_mid))]
        if ss in ("04", "11"):
            x, y = (-110, 84) if ss == "04" else (40, -85)
        elif near[0] < 0 and ss != "03":
            x, y = near[0] - 14, lat_mid
        else:
            x, y = near[0] + 14, lat_mid
        ax.text(x, y, ss, ha="center", va="center", fontsize=22, weight="bold", color="black",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=cols[i % 3], lw=3))
    mark_aoi(ax, (lon0, lat0), label="AOI is in region 03", dx=-115, dy=-2)
    save(fig, "fourteen_regions_one_orbit", "real: CMR ATL03 v007 granule polygons, RGT 0338 cycle 19 (2023-04-12)")


# ---------------------------------------------------------------- 18 a-b
def track_segments():
    """Midpoint lon/lat and great-circle length (km) of every RGT line segment."""
    lon_m, lat_m, length = [], [], []
    for lon, lat, _ in rgts().values():
        la, lo = np.radians(lat), np.radians(lon)
        c = np.sin(la[:-1]) * np.sin(la[1:]) + np.cos(la[:-1]) * np.cos(la[1:]) * np.cos(np.diff(lo))
        length.append(R_EARTH * np.arccos(np.clip(c, -1, 1)))
        # midpoint via unit vectors (safe across the dateline and near the pole)
        v = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
        m = v[:, :-1] + v[:, 1:]
        lat_m.append(np.degrees(np.arctan2(m[2], np.hypot(m[0], m[1]))))
        lon_m.append(np.degrees(np.arctan2(m[1], m[0])))
    return np.concatenate(lon_m), np.concatenate(lat_m), np.concatenate(length)


def polar_density():
    lon, lat, ln = track_segments()
    # a: km of RGT per 100 x 100 km on a 50 km polar grid
    cell = 50.0
    half = 3400
    sel = lat > 50
    x, y = NORTH.transform(lon[sel], lat[sel])
    x, y = np.asarray(x) / 1e3, np.asarray(y) / 1e3
    edges = np.arange(-half, half + cell, cell)
    H, _, _ = np.histogram2d(x, y, bins=[edges, edges], weights=ln[sel])
    H = H * (100 * 100) / (cell * cell)
    fig = new_fig()
    fig.suptitle("Track density grows toward the pole", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes([0.05, 0.05, 0.5, 0.83])
    cx = (edges[:-1] + edges[1:]) / 2
    _, clat = NORTH.transform(*np.meshgrid(cx * 1e3, cx * 1e3, indexing="ij"), direction="INVERSE")
    Hm = np.ma.masked_where((H <= 0) | (clat < 51), H)
    im = ax.pcolormesh(edges, edges, Hm.T, cmap="cividis", norm=LogNorm(vmin=1000, vmax=30000))
    plot_coast(ax, NORTH, res="50m", scale=1e3, lw=1.3, color="white", zorder=3)
    ax.set_xlim(-half, half); ax.set_ylim(-half, half); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax_x, ax_y = NORTH.transform(*aoi_center())
    ax.plot(ax_x / 1e3, ax_y / 1e3, "*", ms=26, color=OI["red"], mec="white", mew=2, zorder=10)
    cax = fig.add_axes([0.58, 0.12, 0.022, 0.7])
    cb = fig.colorbar(im, cax=cax, extend="max")
    cb.set_label("km of RGT per 100 × 100 km,\none 91-day cycle", fontsize=22)
    cb.ax.tick_params(labelsize=18)
    # value at the AOI cell
    i = np.clip(np.searchsorted(edges, ax_x / 1e3) - 1, 0, H.shape[0] - 1)
    j = np.clip(np.searchsorted(edges, ax_y / 1e3) - 1, 0, H.shape[1] - 1)
    eq_val = equator_density(lon, lat, ln)
    fig.text(0.70, 0.62, "Equator:", fontsize=24, weight="bold")
    fig.text(0.70, 0.56, f"~{eq_val:,.0f} km", fontsize=24)
    fig.text(0.70, 0.46, "★ AOI (69°N):", fontsize=24, weight="bold", color=OI["red"])
    fig.text(0.70, 0.40, f"~{H[i, j]:,.0f} km", fontsize=24, color=OI["red"])
    fig.text(0.70, 0.30, "per 100 × 100 km\nper cycle", fontsize=22, color="#555555")
    print(f"polar_density: equator {eq_val:.0f} km/1e4 km2, AOI cell {H[i, j]:.0f}, max {H.max():.0f}")
    save(fig, "polar_overlap_density", "real: all 1,387 RGT centre lines, cycle 19; 50 km cells, EPSG:3413", step="a")

    # b: density vs latitude, normalized to the equator
    band = 0.5
    be = np.arange(-90, 90 + band, band)
    L, _ = np.histogram(lat, bins=be, weights=ln)
    area = 2 * np.pi * R_EARTH ** 2 * (np.sin(np.radians(be[1:])) - np.sin(np.radians(be[:-1])))
    dens = L / area
    mid = (be[:-1] + be[1:]) / 2
    eq = dens[np.abs(mid) < 5].mean()
    north = mid > 0
    ratio_n = dens[north] / eq
    ratio_s = dens[~north][::-1] / eq
    rel = (ratio_n + ratio_s) / 2
    lat_n = mid[north]
    fig = new_fig()
    fig.suptitle("RGT length per unit area, relative to the equator", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes([0.1, 0.14, 0.62, 0.72])
    ok = rel > 0
    ax.plot(lat_n[ok], rel[ok], color=OI["blue"], lw=4.5)
    ax.set_yscale("log")
    ax.set_xlim(0, 90); ax.set_xticks(range(0, 91, 10))
    ax.set_xlabel("latitude (°, north and south averaged)")
    ax.set_ylabel("× the equator")
    ax.set_yticks([1, 2, 5, 10, 20, 50]); ax.yaxis.set_minor_formatter(lambda v, _: "")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}")
    ax.grid(True, which="major", color="#dddddd", lw=1.2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    marks = [(aoi_center()[1], OI["red"], "AOI"), (80, "black", ""), (86, "black", "")]
    for la, c, name in marks:
        v = np.interp(la, lat_n[ok], rel[ok])
        ax.plot(la, v, "o", ms=14, color=c, mec="black", zorder=5)
        ax.text(la - 1.5, v * 1.25, f"{name + ' ' if name else ''}{la:.0f}°: ×{v:.1f}", ha="right", fontsize=22,
                color=c, weight="bold")
    ax.axvline(88, color=OI["red"], lw=3, ls="--")
    ax.text(87.5, ax.get_ylim()[0] * 1.15, "88°", ha="right", fontsize=22, color=OI["red"], weight="bold")
    fig.text(0.76, 0.6, "Every orbit\nreaches 88°,\nso tracks pile\nup toward\nthe pole", fontsize=24, va="center")
    print("polar_density: ratios", {la: round(float(np.interp(la, lat_n[ok], rel[ok])), 2) for la in (30, 60, 69.15, 80, 86, 87.5)})
    save(fig, "polar_overlap_density", "real: all 1,387 RGT centre lines, cycle 19; 0.5° bands", step="b")


def equator_density(lon, lat, ln):
    """km of RGT per 100 x 100 km within 5° of the equator."""
    sel = np.abs(lat) < 5
    area = 2 * np.pi * R_EARTH ** 2 * 2 * np.sin(np.radians(5))
    return ln[sel].sum() / area * 1e4


FIGURES = [rgt_global, rgt_polar, regions_on_orbit, polar_density]

if __name__ == "__main__":
    for f in FIGURES:
        f()
