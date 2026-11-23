# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib>=3.8", "numpy>=1.26", "pyproj>=3.6"]
# ///
"""Photon-level and granule-level figures: the ATL03 photon cloud (10), sparse arrays (14),
granule footprints (16).

Inputs (run the fetch scripts first):
  cache/atl03/<ATL03 demo granule>_window.npz   fetch_atl03_window.py
  cache/atl08/<ATL08 demo granule>.npz          fetch_atl08_presence.py
  cache/footprints/footprints.npz               fetch_footprints.py
  cache/atl06/, cache/cmr/                      fetch_atl06_rows.py, fetch_atl06_time.py, fetch_cmr.py
Run alone to preview into cache/preview/:  uv run scripts/figs_atl03.py
"""
import json

import matplotlib.ticker
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from pyproj import Transformer

from common import ATL06, BEAMS, CACHE, CMR, DEMO_GRANULE, OI, aoi, gran_polys, new_fig, plot_coast, save

ATL03_WINDOW = CACHE / "atl03" / "ATL03_20230412120800_03381903_007_01.h5_window.npz"
ATL08_DEMO = CACHE / "atl08" / "ATL08_20230412120800_03381903_007_01.h5.npz"
FOOTPRINTS = CACHE / "footprints"
FILL = 1e30  # ATL06 h_li and ATL08 h_te_best_fit _FillValue is 3.4028235e+38


# ---------------------------------------------------------------- 10: photon cloud
def _window_beam(d, b):
    """Photon along-track km (from the window start), heights, land-ice confidence; ATL06 rows in the window."""
    seg, cnt, dx = d[f"{b}_seg"], d[f"{b}_cnt"], d[f"{b}_dx"]
    idx = np.repeat(np.arange(seg.size), cnt)  # photon -> its 20 m geolocation segment
    x = (dx[idx] + d[f"{b}_dist_ph_along"] - dx[0]) / 1e3
    conf = d[f"{b}_signal_conf_ph"][:, 3]  # columns: land, ocean, sea ice, land ice, inland water
    a6 = np.load(ATL06 / f"{DEMO_GRANULE}.npz")
    t6 = np.load(ATL06 / f"{DEMO_GRANULE}_time.npz")
    s6 = a6[f"{b}_segment_id"]
    m = (s6 >= seg[0]) & (s6 <= seg[-1])
    # an ATL06 row with segment_id s is centred on the start of ATL03 segment s
    x6 = (dx[np.searchsorted(seg, s6[m])] - dx[0]) / 1e3
    h6 = t6[f"{b}_h_li"][m]
    return x, d[f"{b}_h_ph"], conf, x6, h6, (dx[-1] + 20 - dx[0]) / 1e3


def _gaps(x6, length, min_km=0.1):
    """Stretches of the window with no ATL06 row (spacing > min_km)."""
    edges = np.concatenate([[0.0], x6, [length]])
    d = np.diff(edges)
    k = np.flatnonzero(d > min_km)
    return [(edges[i], edges[i + 1]) for i in k]


CONF_STYLE = [  # (values, label, colour, marker size)
    ((-1,), "not considered", "#dcdcdc", 1.6),
    ((0, 1), "background", "#a3a3a3", 1.6),
    ((-2,), "instrument (TEP)", OI["purple"], 1.6),
    ((2,), "signal: low", OI["blue"], 6.0),
    ((3,), "signal: medium", OI["orange"], 6.0),
    ((4,), "signal: high", OI["red"], 6.0),
]


def photon_cloud():
    d = np.load(ATL03_WINDOW)
    meta = json.loads(str(d["meta"]))
    beams = [("gt1l", "strong"), ("gt1r", "weak")]
    for b, kind in beams:
        assert meta["beams"][b]["group_attrs"]["atlas_beam_type"] == kind
    data = {b: _window_beam(d, b) for b, _ in beams}
    L = data["gt1l"][5]
    for b, _ in beams:
        x, h, conf, x6, h6, _L = data[b]
        n = h.size
        sig = (conf >= 2).sum()
        print(f"fig10 {b}: {n:,} photons, land-ice signal (conf>=2) {sig:,} = {100 * sig / n:.1f}%, "
              f"not considered {(conf == -1).sum():,}, TEP {(conf == -2).sum():,}; ATL06 rows in window {x6.size}, "
              f"fill {(h6 > FILL).sum()}; gaps >1 km: " +
              ", ".join(f"{a:.1f}-{c:.1f}" for a, c in _gaps(x6, _L) if c - a > 1))
    steps = [("a", f"Every downlinked photon, {L:.0f} km of one beam pair"),
             ("b", "Coloured by signal confidence (land-ice column of signal_conf_ph)"),
             ("c", "Where ATL06 made a row (black): only where there is surface signal")]
    for step, sub in steps:
        fig = new_fig()
        fig.suptitle("Photons are intermittent: the surface comes and goes", fontsize=32, weight="bold", y=0.975)
        fig.text(0.42, 0.895, sub, ha="center", fontsize=24)
        axes = [fig.add_axes([0.085, 0.535, 0.66, 0.33]), fig.add_axes([0.085, 0.155, 0.66, 0.33])]
        for ax, (b, kind) in zip(axes, beams):
            x, h, conf, x6, h6, _L = data[b]
            if step == "a":
                ax.plot(x, h, ".", ms=1.6, color="black", rasterized=True)
            else:
                for vals, lab, col, ms in CONF_STYLE:
                    m = np.isin(conf, vals)
                    ax.plot(x[m], h[m], ".", ms=ms, color=col, rasterized=True)
            if step == "c":
                for a, c in _gaps(x6, _L):
                    if c - a > 0.5:
                        ax.axvspan(a, c, color=OI["yellow"], alpha=0.35, lw=0, zorder=0)
                ok = h6 < FILL
                ax.plot(x6[ok], h6[ok], "o", ms=3, color="black", zorder=5)
            ax.set_xlim(0, L)
            ax.set_ylim(1000, 2560)
            ax.set_ylabel("height (m)")
            ax.text(0.01, 0.95, f"{b}  {kind} beam", transform=ax.transAxes, fontsize=22, weight="bold",
                    va="top", bbox=dict(fc="white", ec="none", alpha=0.85, pad=2))
            for s_ in ("top", "right"):
                ax.spines[s_].set_visible(False)
        axes[0].tick_params(labelbottom=False)
        axes[1].set_xlabel("along-track distance from the window start (km)")
        if step == "a":
            axes[0].annotate("ice surface", (3.5, 2010), (1.0, 1300), fontsize=22, weight="bold",
                             arrowprops=dict(arrowstyle="->", lw=3))
            axes[0].annotate("downlink band with\nno surface in it", (23.5, 1690), (25, 1150), fontsize=22,
                             weight="bold", arrowprops=dict(arrowstyle="->", lw=3))
        if step in ("b", "c"):
            handles = [Line2D([], [], ls="", marker="o", ms=12, color=col, label=lab) for _, lab, col, _ in CONF_STYLE]
            if step == "c":
                handles += [Line2D([], [], ls="", marker="o", ms=12, color="black", label="ATL06 row (h_li)"),
                            Patch(fc=OI["yellow"], alpha=0.35, label="no ATL06 rows")]
            fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.765, 0.48), frameon=False,
                       fontsize=21, handletextpad=0.3)
        if step == "c":
            g = max(_gaps(data["gt1l"][3], L), key=lambda ac: ac[1] - ac[0])
            axes[0].text((g[0] + g[1]) / 2, 2440, f"no ATL06 rows for {g[1] - g[0]:.1f} km", ha="center",
                         fontsize=22, weight="bold", bbox=dict(fc="white", ec="none", alpha=0.85, pad=2))
        save(fig, "photon_cloud", "real: ATL03 + ATL06 v007, 2023-04-12, RGT 0338 cycle 19, segment_id 438,300–441,000",
             step=step)


# ---------------------------------------------------------------- 14: sparse arrays
def _runs(mask):
    """(start, length) runs of True in a boolean array."""
    m = np.concatenate([[False], mask, [False]]).astype(np.int8)
    d = np.diff(m)
    s, e = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return list(zip(s, e - s))


def sparse_arrays():
    a6 = np.load(ATL06 / f"{DEMO_GRANULE}.npz")
    t6 = np.load(ATL06 / f"{DEMO_GRANULE}_time.npz")
    a8 = np.load(ATL08_DEMO)
    lo = min(min(a6[f"{b}_segment_id"].min() for b in BEAMS), min(a8[f"{b}_segment_id_beg"].min() for b in BEAMS))
    hi = max(max(a6[f"{b}_segment_id"].max() for b in BEAMS), max(a8[f"{b}_segment_id_end"].max() for b in BEAMS))
    n = hi - lo + 1
    strips = []  # (label, product, valid mask, fill mask, text)
    for b in BEAMS:
        s6 = a6[f"{b}_segment_id"] - lo
        f6 = t6[f"{b}_h_li"] > FILL
        v = np.zeros(n, bool); f = np.zeros(n, bool)
        v[s6[~f6]] = True; f[s6[f6]] = True
        first, last = s6.min(), s6.max()
        cov = s6.size / (last - first + 1)
        strips.append((b, "ATL06", v, f, f"{100 * cov:.0f}% rows, {f6.sum():,} fill"))
        print(f"fig14 ATL06 {b}: {s6.size:,} rows over {last - first + 1:,} 20 m posts = {100 * cov:.1f}%; fill h_li {f6.sum():,}")
        sb, se = a8[f"{b}_segment_id_beg"] - lo, a8[f"{b}_segment_id_end"] - lo
        f8 = a8[f"{b}_h_te_best_fit"] > FILL
        v = np.zeros(n, bool); f = np.zeros(n, bool)
        for s_, e_, bad in zip(sb, se, f8):
            (f if bad else v)[s_:e_ + 1] = True
        cov8 = (se - sb + 1).sum() / (se.max() - sb.min() + 1)
        strips.append((b, "ATL08", v, f, f"{100 * cov8:.0f}%, {f8.sum():,} fill"))
        print(f"fig14 ATL08 {b}: {sb.size:,} rows covering {(se - sb + 1).sum():,} of {se.max() - sb.min() + 1:,} "
              f"20 m segments = {100 * cov8:.1f}%; fill h_te_best_fit {f8.sum():,}")
    fig = new_fig()
    fig.suptitle("Rows exist only where each product found something", fontsize=32, weight="bold", y=0.975)
    ax = fig.add_axes([0.15, 0.2, 0.62, 0.63])
    H = 0.8
    ys = []
    for i, (b, prod, v, f, txt) in enumerate(strips):
        y = len(strips) - 1 - i + (0.25 if prod == "ATL06" else 0) - (i // 2) * 0.5
        ys.append(y)
        ax.broken_barh([(lo + s, l) for s, l in _runs(v)], (y - H / 2, H), color=OI["blue"], lw=0, rasterized=True)
        ax.broken_barh([(lo + s, max(l, 1)) for s, l in _runs(f)], (y - H / 2, H), color=OI["red"], lw=0,
                       rasterized=True)
        ax.add_patch(matplotlib.patches.Rectangle((lo, y - H / 2), n, H, fc="none", ec="black", lw=1.2))
        ax.text(hi + 0.012 * n, y, txt, va="center", fontsize=19, clip_on=False)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{b}  {p}" if p == "ATL06" else p for b, p, *_ in strips], fontsize=19, family="monospace")
    ax.set_ylim(min(ys) - 0.7, max(ys) + 1.3)
    ax.set_xlim(lo, hi)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x_, _: f"{x_ / 1e3:.0f}k"))
    ax.set_xlabel("segment_id (20 m steps along the track)")
    for s_ in ("top", "right", "left"):
        ax.spines[s_].set_visible(False)
    ax.tick_params(axis="y", length=0)
    # latitude on top, from ATL06 gt2l
    s2, la2 = a6["gt2l_segment_id"], a6["gt2l_latitude"]
    top = ax.secondary_xaxis("top", functions=(lambda s: np.interp(s, s2, la2), lambda l: np.interp(l, la2, s2)))
    top.set_xticks([60, 65, 70, 75, 80])
    top.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda l, _: f"{l:.0f}°N"))
    top.tick_params(labelsize=20)
    # AOI
    box_ = aoi()
    latc = (box_[1] + box_[3]) / 2
    sc = np.interp(latc, la2, s2)
    ax.axvline(sc, color=OI["black"], lw=2.5, ls="--", zorder=0)
    ax.text(sc + 0.004 * n, max(ys) + 0.85, "AOI", ha="left", va="center", fontsize=20, weight="bold")
    handles = [Patch(fc=OI["blue"], label="row with a value"), Patch(fc=OI["red"], label="row, fill value"),
               Patch(fc="white", ec="black", label="no row")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=22, bbox_to_anchor=(0.46, 0.035))
    save(fig, "sparse_arrays",
         "real: ATL06 + ATL08 v007, 2023-04-12, RGT 0338 cycle 19; ATL08 row drawn over segment_id_beg–end")


# ---------------------------------------------------------------- 16: granule footprints
def granule_footprints():
    meta = json.loads((FOOTPRINTS / "footprints.json").read_text())
    fp = np.load(FOOTPRINTS / "footprints.npz")
    polys = {}
    for p in ("ATL03", "ATL07", "ATL10"):
        d = json.loads((CMR / f"aoi_{p}.json").read_text())
        g = [g for g in d["granules"] if g["name"].startswith(meta[p]["name"])]
        assert len(g) == 1, p
        polys[p] = gran_polys(g[0])
    # north polar stereographic (true scale 70°N, the EPSG:3413 parameters) rotated so the pass runs left-right
    tr = Transformer.from_crs("EPSG:4326", "+proj=stere +lat_0=90 +lat_ts=70 +lon_0=45 +datum=WGS84 +units=m",
                              always_xy=True)
    fig = new_fig()
    fig.suptitle("One region granule vs one hemispheric granule (same pass)", fontsize=32, weight="bold", y=0.975)
    ax = fig.add_axes([0.02, 0.05, 0.96, 0.84])
    plot_coast(ax, tr, res="110m", scale=1e3, lw=1.3, color="#777777")
    for lat in (30, 50, 70):  # graticule circles
        lon = np.linspace(-180, 180, 361)
        x, y = tr.transform(lon, np.full_like(lon, lat))
        ax.plot(x / 1e3, y / 1e3, color="#bbbbbb", lw=1, ls=":", zorder=0)
    ax.plot(0, 0, "+", ms=22, mew=3, color="black", zorder=7)
    xg, yg = tr.transform(-36, 74)
    ax.text(xg / 1e3, yg / 1e3, "Greenland", fontsize=20, style="italic", color="#555555", ha="center", zorder=7)
    ax.text(80, -330, "N pole", fontsize=20, weight="bold", zorder=7, bbox=dict(fc="white", ec="none", alpha=0.8, pad=1))

    def band(ps, col, lw, alpha, z):
        for q in ps:
            x, y = tr.transform(q[:, 0], q[:, 1])
            ax.fill(x / 1e3, y / 1e3, fc=col, ec=col, lw=lw, alpha=alpha, zorder=z, joinstyle="round")

    def line(p, col, lw, z, step=20):
        lat, lon = fp[f"{p}_lat"][::step], fp[f"{p}_lon"][::step]
        x, y = tr.transform(lon, lat)
        x, y = x / 1e3, y / 1e3
        brk = np.flatnonzero(np.hypot(np.diff(x), np.diff(y)) > 30) + 1  # gaps > 30 km
        for xs, ys in zip(np.split(x, brk), np.split(y, brk)):
            ax.plot(xs, ys, color=col, lw=lw, zorder=z, solid_capstyle="round")

    band(polys["ATL07"], OI["purple"], 16, 0.4, 2)
    band(polys["ATL03"], OI["blue"], 16, 0.45, 3)
    line("ATL03", OI["blue"], 5, 5)
    line("ATL07", OI["purple"], 6, 5)
    line("ATL10", OI["orange"], 2.5, 6)
    box_ = aoi()
    xa, ya = tr.transform((box_[0] + box_[2]) / 2, (box_[1] + box_[3]) / 2)
    ax.plot(xa / 1e3, ya / 1e3, "o", ms=16, mfc="none", mec=OI["red"], mew=4, zorder=8)
    ax.annotate("AOI", (xa / 1e3, ya / 1e3), (xa / 1e3 - 1100, ya / 1e3 - 1150), fontsize=24, weight="bold",
                color=OI["red"], ha="center", arrowprops=dict(arrowstyle="->", color=OI["red"], lw=3))
    # labels (white boxes: they sit on coastlines)
    lab = dict(fontsize=21, weight="bold", ha="center", va="center", zorder=9,
               bbox=dict(fc="white", ec="none", alpha=0.85, pad=3))
    lat7 = np.concatenate([q[:, 1] for q in polys["ATL07"]])
    lat3 = np.concatenate([q[:, 1] for q in polys["ATL03"]])
    x3, y3 = tr.transform(fp["ATL03_lon"], fp["ATL03_lat"])
    x7, y7 = tr.transform(fp["ATL07_lon"], fp["ATL07_lat"])
    share = meta["ATL03"]["segments_with_photons"] / meta["ATL03"]["segments"]
    ax.text(-3700, 1050, f"ATL03 region-03 granule:\n{lat3.min():.1f}–{lat3.max():.1f}°N, photons in\n"
            f"{share:.1%} of its 20 m segments", color=OI["blue"], **lab)
    ax.text(2500, 1000, f"sea-ice rows only:\n{fp['ATL07_lat'][0]:.1f}°N → {fp['ATL07_lat'].max():.0f}°N → "
            f"{fp['ATL07_lat'].min():.1f}°N", color=OI["purple"], **lab)
    ax.text(3900, -1050, f"ATL07-01 / ATL10-01 granule:\n{len(polys['ATL07'])} polygons, "
            f"{lat7.min():.0f}°N → {lat7.max():.0f}°N → {lat7.min():.0f}°N", color=OI["purple"], **lab)
    handles = [Patch(fc=OI["purple"], alpha=0.4, label="CMR polygon, ATL07-01 = ATL10-01"),
               Patch(fc=OI["blue"], alpha=0.45, label="CMR polygon, ATL03"),
               Line2D([], [], color=OI["blue"], lw=5, label="ATL03 rows"),
               Line2D([], [], color=OI["purple"], lw=6, label="ATL07 rows"),
               Line2D([], [], color=OI["orange"], lw=3, label="ATL10 rows")]
    ax.legend(handles=handles, loc="lower left", fontsize=19, frameon=True, framealpha=0.9, ncol=2)
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlim(-7900, 7900)
    ax.set_ylim(-2300, 1500)
    ax.axis("off")
    save(fig, "granule_footprints",
         "real: CMR polygons + rows read from the files (one strong beam each), 2023-01-11 RGT 0338; polar stereographic")


FIGURES = [photon_cloud, sparse_arrays, granule_footprints]

if __name__ == "__main__":
    for f in FIGURES:
        f()
