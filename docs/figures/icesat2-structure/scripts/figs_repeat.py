# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib>=3.8", "numpy>=1.26", "pyproj>=3.6"]
# ///
"""Repeat passes of one RGT: where the beams land pass to pass (fig 12), and ATL06's overlapping
40 m windows next to another pass's (fig 13).

Inputs: ../cache/repeat/*.npz (Greenland, RGT 0338) and ../cache/repeat/baltoro/*.npz (Karakoram,
RGT 1011), from fetch_repeat.py.
Run alone to preview into cache/preview/:  uv run scripts/figs_repeat.py
"""
from datetime import date, timedelta

import matplotlib.dates as mdates
import numpy as np
from matplotlib.patches import Rectangle
from pyproj import Transformer

from common import BEAMS, CACHE, OI, aoi, new_fig, save

REPEAT = CACHE / "repeat"
FILL = 1e30
PAD = 0.06  # fetch_repeat.py reads rows within PAD degrees of latitude of each site
BALTORO = (35.68, 35.78)  # latitude band of the Karakoram site in fetch_repeat.py
TO_3413 = Transformer.from_crs("EPSG:4326", "EPSG:3413", always_xy=True)
NOT_ON_RGT_UNTIL = date(2019, 4, 1)   # ICESat-2 Technical Specs page
OFFPOINT_FROM = date(2019, 8, 1)      # ATL03/06/08/11 v007 user guides, appendix A
PAIR_COL = {"gt1": OI["blue"], "gt2": OI["orange"], "gt3": OI["green"]}
# pattern shifts labelled per panel: {cycle: label height in km}
ANNOTATE = ({2: 5.6, 4: -7.0}, {11: 10.2})
YEAR_COL = {2019: OI["blue"], 2020: OI["sky"], 2021: OI["green"], 2022: OI["orange"],
            2023: OI["red"], 2024: OI["purple"], 2025: OI["black"], 2026: OI["grey"]}


def load_passes(site=""):
    """One dict per granule: name, cycle, date, sc_orient, and per beam the near-site arrays (fill removed)."""
    out = []
    for f in sorted((REPEAT / site).glob("ATL06_*.npz")):
        d = np.load(f)
        name = f.name[:-4]
        t = name.split("_")
        p = dict(name=name, cycle=int(t[2][4:6]), date=date(int(t[1][:4]), int(t[1][4:6]), int(t[1][6:8])),
                 orient=int(d["sc_orient"][0]), beams={})
        for b in BEAMS:
            if f"{b}_latitude" not in d:
                continue
            v = {k: d[f"{b}_{k}"] for k in ("latitude", "longitude", "segment_id", "atl06_quality_summary",
                                             "x_atc", "y_atc")}
            ok = (np.abs(v["y_atc"]) < FILL) & (np.abs(v["latitude"]) < 90)
            if ok.sum():
                p["beams"][b] = {k: a[ok] for k, a in v.items()}
        out.append(p)
    return out


def beam_offset(v, lat_band, min_rows=3):
    """Median y_atc (m) of a beam's rows inside a latitude band, or None."""
    m = (v["latitude"] >= lat_band[0]) & (v["latitude"] <= lat_band[1])
    return float(np.median(v["y_atc"][m])) if m.sum() >= min_rows else None


def on_rgt(p, lat_band, tol=500.0):
    """Is the centre pair within tol of the RGT (nominally +-45 m)? False for off-pointed passes."""
    ys = [beam_offset(p["beams"][b], lat_band) for b in ("gt2l", "gt2r") if b in p["beams"]]
    ys = [y for y in ys if y is not None]
    return bool(ys) and all(abs(y) < tol for y in ys)


def runs(x, y, gap):
    """Index ranges split where consecutive points jump by more than gap."""
    br = np.nonzero(np.hypot(np.diff(x), np.diff(y)) > gap)[0] + 1
    return np.split(np.arange(x.size), br)


def bare(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ---------------------------------------------------------------- fig 12
def repeat_passes():
    box_ = aoi()
    band = (box_[1], box_[3])
    good = [p for p in load_passes() if on_rgt(p, band)]

    # ---- 12a: a small map window on the centre pair, and y_atc per pass
    # window centre: the latitude in the box where the most passes have gt2l rows
    lats = np.arange(band[0] + 0.003, band[1] - 0.003, 0.0005)
    cnt = [sum(1 for p in good if "gt2l" in p["beams"] and np.any(np.abs(p["beams"]["gt2l"]["latitude"] - la) < 0.0007))
           for la in lats]
    latc = float(lats[int(np.argmax(cnt))])
    cx, cy = [], []
    for p in good:
        for b in ("gt2l", "gt2r"):
            if b in p["beams"]:
                v = p["beams"][b]
                k = int(np.argmin(np.abs(v["latitude"] - latc)))
                if abs(v["latitude"][k] - latc) < 0.0007:
                    x, y = TO_3413.transform(v["longitude"][k], v["latitude"][k])
                    cx.append(x); cy.append(y)
    x0, y0 = float(np.mean(cx)), float(np.mean(cy))
    half = 150.0

    fig = new_fig()
    ax = fig.add_axes([0.05, 0.15, 0.40, 0.71])
    rgt = {+1: {"gt2l": [], "gt2r": []}, -1: {"gt2l": [], "gt2r": []}}
    drawn = set()
    for p in sorted(good, key=lambda p: p["date"]):
        for b in ("gt2l", "gt2r"):
            if b not in p["beams"]:
                continue
            v = p["beams"][b]
            x, y = TO_3413.transform(v["longitude"], v["latitude"])
            x, y = np.asarray(x) - x0, np.asarray(y) - y0
            m = (np.abs(x) < 4 * half) & (np.abs(y) < 4 * half)
            if m.sum() < 2:
                continue
            x, y, ya = x[m], y[m], v["y_atc"][m]
            for r in runs(x, y, 60):
                if r.size > 1:
                    ax.plot(x[r], y[r], color=YEAR_COL[p["date"].year], lw=3, alpha=0.9, solid_capstyle="round")
                    if np.any((np.abs(x[r]) < half) & (np.abs(y[r]) < half)):
                        drawn.add(p["name"])
            # the RGT: step back from each row by y_atc along the track normal. The sign is taken from the data
            # (the one that makes gt2l and gt2r agree), not from the attribute text.
            dx, dy = np.gradient(x), np.gradient(y)
            n = np.hypot(dx, dy)
            for sgn in (+1, -1):
                rgt[sgn][b].append(np.c_[x + sgn * ya * dy / n, y - sgn * ya * dx / n])

    def line(pts):
        pts = np.concatenate(pts)
        return np.polyfit(pts[:, 1], pts[:, 0], 1)  # near-straight here: x(y)
    gap = {s: abs(np.polyval(line(rgt[s]["gt2l"]), 0) - np.polyval(line(rgt[s]["gt2r"]), 0)) for s in (+1, -1)}
    sgn = min(gap, key=gap.get)
    k = line(rgt[sgn]["gt2l"] + rgt[sgn]["gt2r"])
    print(f"12a: RGT from gt2l vs gt2r: {gap[sgn]:.1f} m apart with sign {sgn:+d}, {gap[-sgn]:.1f} m with {-sgn:+d}"
          f" ({'positive y_atc = left of travel' if sgn > 0 else 'positive y_atc = right of travel'})")
    yy = np.array([-half, half])
    ax.plot(np.polyval(k, yy), yy, color="black", lw=3, ls="--", zorder=5)
    ax.set_xlim(-half, half); ax.set_ylim(-half, half); ax.set_aspect("equal")
    ax.set_xlabel("polar stereographic x (m)", fontsize=20); ax.set_ylabel("y (m)", fontsize=20)
    ax.set_title(f"300 m window in the box: {len(drawn)} passes", fontsize=24, pad=10)
    ax.tick_params(labelsize=18)
    yl = -half * 0.88
    ax.text(np.polyval(k, yl) + 6, yl, "RGT", fontsize=22, weight="bold", va="center", ha="left")
    # which bundle is which beam (from the pass nearest the median)
    for b in ("gt2l", "gt2r"):
        p = next(p for p in good if p["name"] in drawn and b in p["beams"])
        v = p["beams"][b]
        x, y = TO_3413.transform(v["longitude"], v["latitude"])
        x, y = np.asarray(x) - x0, np.asarray(y) - y0
        i = int(np.argmin(np.abs(y - half * 0.75)))
        ax.text(x[i] + (28 if np.polyval(k, y[i]) < x[i] else -28), y[i], b, fontsize=22, weight="bold",
                ha="left" if np.polyval(k, y[i]) < x[i] else "right", va="center")

    # right: y_atc per pass, centre pair
    ax2 = fig.add_axes([0.57, 0.25, 0.40, 0.61])
    spread = {}
    for b, mk in (("gt2l", "o"), ("gt2r", "s")):
        ys = []
        for p in good:
            if b in p["beams"]:
                y = beam_offset(p["beams"][b], band)
                if y is not None:
                    ys.append(y)
                    ax2.plot(p["date"], y, mk, ms=13, color=YEAR_COL[p["date"].year], mec="black", mew=1.2)
        spread[b] = (min(ys), max(ys), len(ys))
    ax2.axhline(0, color="black", lw=3, ls="--")
    ax2.set_ylim(-100, 100)
    ax2.set_ylabel("y_atc: distance from RGT (m)", fontsize=22)
    ax2.set_title("each pass: median y_atc in the box", fontsize=24, pad=10)
    ax2.xaxis.set_major_locator(mdates.YearLocator(2)); ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_xlim(date(2019, 1, 1), date(2026, 12, 31))
    ax2.tick_params(labelsize=18)
    bare(ax2)
    for b, ylab in (("gt2l", 82), ("gt2r", -82)):
        lo, hi, n = spread[b]
        a_, b_ = sorted((abs(lo), abs(hi)))
        ax2.text(date(2019, 2, 1), ylab, f"{b}: {a_:.0f}–{b_:.0f} m {'left' if lo > 0 else 'right'} of the RGT",
                 fontsize=20, va="center", weight="bold")
    # outer pairs, same passes
    outer = {}
    for b in ("gt1l", "gt1r", "gt3l", "gt3r"):
        ys = [beam_offset(p["beams"][b], band) for p in good if b in p["beams"]]
        ys = [y for y in ys if y is not None]
        outer[b] = max(ys) - min(ys)
    ctr = max(spread[b][1] - spread[b][0] for b in spread)
    fig.suptitle(f"Same RGT, {len(good)} passes: each beam wanders over {ctr:.0f}–{max(outer.values()):.0f} m",
                 fontsize=32, weight="bold", y=0.965)
    fig.text(0.57, 0.135, f"Outer beams (gt1, gt3) wander more: {min(outer.values()):.0f}–{max(outer.values()):.0f} m",
             fontsize=20)
    for i, (yr, c) in enumerate(YEAR_COL.items()):
        fig.text(0.57 + i * 0.05, 0.07, str(yr), color=c, fontsize=20, weight="bold", ha="left")
    save(fig, "repeat_passes_same_rgt",
         f"real: ATL06 v007, RGT 0338, {len(good)} passes on the RGT, 2019–2026", step="a")
    a_stats = dict(n=len(good), drawn=len(drawn), latc=latc, centre=spread, outer=outer, y_atc_sign=sgn)

    # ---- 12b: pointing history, polar site vs mid-latitude site (all rows fetched near each site)
    fig = new_fig()
    fig.suptitle("Pointing moves the whole six-beam pattern by kilometres", fontsize=32, weight="bold", y=0.965)
    sites = [("", (band[0] - PAD, band[1] + PAD), "Greenland, 69°N (RGT 0338)"),
             ("baltoro", (BALTORO[0] - PAD, BALTORO[1] + PAD), "Karakoram, 36°N (RGT 1011)")]
    b_stats = {}
    for i, (site, bnd, title) in enumerate(sites):
        ax = fig.add_axes([0.075 + i * 0.475, 0.22, 0.41, 0.64])
        ax.axvspan(date(2018, 10, 1), NOT_ON_RGT_UNTIL, color=OI["grey"], alpha=0.3, lw=0)
        ax.axvline(OFFPOINT_FROM, color=OI["red"], lw=3, ls=":")
        rows, shifts = [], []
        for p in load_passes(site):
            offs = {b: beam_offset(v, bnd, min_rows=1) for b, v in p["beams"].items()}
            offs = {b: y for b, y in offs.items() if y is not None}
            for b, y in offs.items():
                ax.plot(p["date"], y / 1e3, "o", ms=12, color=PAIR_COL[b[:3]], mec="black", mew=1)
            rows.append((p["cycle"], p["date"].isoformat(), {b: round(y) for b, y in offs.items()}))
            # label the largest shift of the pattern at this site (centre pair, or the pattern via any beam)
            nominal = {"gt1l": 3290, "gt1r": 3200, "gt2l": 45, "gt2r": -45, "gt3l": -3200, "gt3r": -3290}
            if offs:
                shift = float(np.median([y - nominal[b] for b, y in offs.items()]))
                shifts.append((abs(shift), shift, p, max(offs.values())))
        b_stats[site or "greenland"] = rows
        for _, shift, p, ytop in shifts:
            if p["cycle"] in ANNOTATE[i]:
                txt = f"{p['date']:%b %Y}: {shift / 1e3:+.1f} km".replace("-", "−")
                ax.text(p["date"] + timedelta(days=75), ANNOTATE[i][p["cycle"]], txt, fontsize=20, weight="bold",
                        ha="left", va="center", bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
        ax.set_xlim(date(2018, 10, 1), date(2026, 12, 31))
        ax.set_ylim(-8, 15)
        ax.set_yticks([-6, -3, 0, 3, 6, 9, 12, 15])
        ax.axhline(0, color="black", lw=2, ls="--")
        ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.set_title(title, fontsize=24, pad=10)
        ax.set_ylabel("each beam's y_atc (km)" if i == 0 else "")
        ax.tick_params(labelsize=18)
        bare(ax)
    fig.text(0.075, 0.105, "Grey: before 1 Apr 2019, not pointed at the RGT", fontsize=20, color="#444444")
    fig.text(0.075, 0.06, "Red dotted: 1 Aug 2019, land off-pointing begins", fontsize=20, color=OI["red"])
    for j, (pr, c) in enumerate(PAIR_COL.items()):
        fig.text(0.555 + j * 0.1, 0.105, f"pair {pr[-1]}", color=c, fontsize=20, weight="bold")
    fig.text(0.555, 0.06, "l and r beams (90 m apart) share a dot", fontsize=20, color="#444444")
    save(fig, "repeat_passes_pointing",
         "real: ATL06 v007 y_atc near each site; dates from the v007 user guides and the ICESat-2 Technical Specs page",
         step="b")
    return a_stats, b_stats


# ---------------------------------------------------------------- fig 13
def segment_overlap(beam="gt2l", cycles=(7, 8), nseg=7):
    """Top: one pass's ATL06 40 m windows posted every 20 m. Bottom: two passes' ~11 m wide tracks at true scale.

    Cycles 7 and 8 (Apr and Jul 2020) are consecutive cycles that both have >1,500 rows in the box; their
    cross-track offset is mid-range for the centre pair over all passes (fig 12a: 16 m spread).
    """
    box_ = aoi()
    band = (box_[1], box_[3])
    ps = {p["cycle"]: p for p in load_passes() if p["cycle"] in cycles}
    pa, pb = ps[cycles[0]], ps[cycles[1]]
    va, vb = pa["beams"][beam], pb["beams"][beam]
    ina = (va["latitude"] >= band[0]) & (va["latitude"] <= band[1])
    inb = (vb["latitude"] >= band[0]) & (vb["latitude"] <= band[1])
    common = np.intersect1d(va["segment_id"][ina], vb["segment_id"][inb])
    # the run of nseg consecutive segment_ids present in both passes nearest the middle of their overlap
    ok = [i for i in range(common.size - nseg + 1) if common[i + nseg - 1] - common[i] == nseg - 1]
    if not ok:
        raise RuntimeError(f"no {nseg} consecutive common segments for cycles {cycles}")
    start = min(ok, key=lambda i: abs(i - common.size // 2))
    seg = common[start:start + nseg]
    s0 = int(seg[0])
    sel = {}
    for key, v in (("a", va), ("b", vb)):
        m = np.isin(v["segment_id"], seg)
        sel[key] = (v["x_atc"][m], v["y_atc"][m], v["segment_id"][m])
    x_ref = float(sel["a"][0].min()) - 20.0
    span = nseg * 20 + 20
    xmax = span + 75

    fig = new_fig()
    fig.suptitle("Overlap along track (segments) and across it (passes)", fontsize=32, weight="bold", y=0.965)
    # top: one pass, windows in two lanes
    ax = fig.add_axes([0.08, 0.60, 0.86, 0.24])
    xs, ys, sid = sel["a"]
    for x, s in zip(xs - x_ref, sid):
        up = s % 2 == 1
        ax.add_patch(Rectangle((x - 20, 0.15 if up else -0.95), 40, 0.8, fc=OI["blue"], ec="black", lw=2.5))
        ax.plot([x, x], [-1.15, 1.15], color="black", lw=1.5, ls=":")
    ax.plot(xs - x_ref, np.zeros_like(xs), "o", color="black", ms=9, zorder=5)
    ax.set_xlim(-2, xmax); ax.set_ylim(-2.0, 2.4)
    ax.set_yticks([]); ax.tick_params(labelsize=18)
    for s_ in ("top", "right", "left"):
        ax.spines[s_].set_visible(False)
    ax.annotate("", (0, 1.65), (40, 1.65), arrowprops=dict(arrowstyle="<->", lw=3))
    ax.text(42, 1.65, "one segment: 40 m", ha="left", va="center", fontsize=20)
    ax.annotate("", (20, -1.55), (40, -1.55), arrowprops=dict(arrowstyle="<->", lw=3, color=OI["red"]))
    ax.text(42, -1.55, "centres 20 m apart", ha="left", va="center", fontsize=20, color=OI["red"])
    ax.text(span + 6, 0, f"{pa['date']:%b %Y}\n{beam}, cycle {pa['cycle']}", color=OI["blue"], fontsize=20,
            weight="bold", va="center")
    ax.set_title("One pass: every ground point sits in two segments (lanes offset only for visibility)",
                 fontsize=22, loc="left", pad=6)

    # bottom: both passes, true scale
    ax2 = fig.add_axes([0.08, 0.13, 0.86, 0.36], sharex=ax)
    med = []
    for key, p, col in (("a", pa, OI["blue"]), ("b", pb, OI["orange"])):
        xs, ys, _ = sel[key]
        order = np.argsort(xs)
        xs, ys = xs[order] - x_ref, ys[order]
        xx = np.r_[xs[0] - 20, xs, xs[-1] + 20]
        yy = np.r_[ys[0], ys, ys[-1]]
        ax2.fill_between(xx, yy - 5.5, yy + 5.5, color=col, alpha=0.45, lw=0)
        ax2.plot(xx, yy - 5.5, color=col, lw=2.5); ax2.plot(xx, yy + 5.5, color=col, lw=2.5)
        ax2.plot(xs, ys, "o", color="black", ms=8, zorder=5)
        med.append((p, float(np.median(ys)), col))
    lo_p, hi_p = sorted(med, key=lambda t: t[1])
    ax2.text(span + 6, lo_p[1] - 3, f"{lo_p[0]['date']:%b %Y} (cycle {lo_p[0]['cycle']})", color=lo_p[2],
             fontsize=20, weight="bold", va="top")
    ax2.text(span + 6, hi_p[1] + 3, f"{hi_p[0]['date']:%b %Y} (cycle {hi_p[0]['cycle']})", color=hi_p[2],
             fontsize=20, weight="bold", va="bottom")
    ylo = lo_p[1] - 14
    ax2.set_ylim(ylo, ylo + 34)
    ax2.set_aspect("equal")
    ax2.set_xlabel(f"along-track x_atc (m), from segment_id {s0:,}", fontsize=22)
    ax2.set_ylabel("y_atc (m)", fontsize=22)
    ax2.tick_params(labelsize=18)
    bare(ax2)
    dy = hi_p[1] - lo_p[1]
    ax2.set_title(f"Two passes, true scale: ~11 m wide tracks, centres {dy:.0f} m apart", fontsize=22, loc="left", pad=6)
    save(fig, "segment_overlap_two_passes",
         f"real: ATL06 v007 {beam}, RGT 0338, inside the box; track width ~11 m from the ATL06 v007 user guide")
    return dict(a=pa["name"], b=pb["name"], dy=dy, s0=s0, ya=med[0][1], yb=med[1][1])


FIGURES = [repeat_passes, segment_overlap]

if __name__ == "__main__":
    for f in FIGURES:
        print(f.__name__, f())
