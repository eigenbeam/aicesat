# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib>=3.8", "numpy>=1.26", "pyproj>=3.6"]
# ///
"""Figures of the 10-minute cut: levels, naming, granule extents, the AOI search, inside a granule.

Run alone to preview into cache/preview/:  uv run scripts/figs_core.py
"""
import json
from datetime import datetime

import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle
from pyproj import Transformer

from common import (ATL06, BEAM_COL, BEAMS, CMR, DEMO_GRANULE, OI, ROOT, box, gran_polys, load_granule,
                    new_fig, save)


# ---------------------------------------------------------------- fig01
def fig01_level3():
    fig = new_fig()
    fig.suptitle('Two meanings of "Level 3"', fontsize=34, weight="bold", y=0.96)
    # left: EOSDIS grid
    ax = fig.add_axes([0.05, 0.22, 0.4, 0.6])
    ax.set_title("NASA EOSDIS: Level 3", pad=14)
    for i in range(9):
        ax.axhline(i, color=OI["blue"], lw=2)
        ax.axvline(i, color=OI["blue"], lw=2)
    rng = np.random.default_rng(1)
    ax.imshow(rng.normal(size=(8, 8)).cumsum(0), extent=(0, 8, 0, 8), cmap="cividis", alpha=0.85)
    ax.set_xlim(0, 8); ax.set_ylim(0, 8); ax.set_xticks([]); ax.set_yticks([])
    fig.text(0.25, 0.13, '"Variables mapped on uniform\nspace-time grid scales"', ha="center", fontsize=24, style="italic")
    # right: ICESat-2 L3A along-track
    ax = fig.add_axes([0.55, 0.22, 0.4, 0.6])
    ax.set_title("ICESat-2: Level 3A", pad=14)
    t = np.linspace(0, 8, 60)
    for k, off in enumerate([-2.4, -2.25, -0.15, 0.0, 2.1, 2.25]):
        strong = k % 2 == 1
        x = 1.0 + 0.35 * t / 8 + off + 4
        ax.plot(x, t, "o", ms=8 if strong else 5, color=OI["orange"] if strong else OI["sky"])
    ax.set_xlim(0, 8); ax.set_ylim(0, 8); ax.set_xticks([]); ax.set_yticks([])
    ax.set_facecolor("#f4f4f4")
    fig.text(0.75, 0.13, "Geophysical values along each beam's track:\nNOT gridded", ha="center", fontsize=24, style="italic")
    save(fig, "level3_two_meanings", "schematic")


# ---------------------------------------------------------------- fig02
def fig02_levels():
    colls = json.loads((CMR / "collections.json").read_text())
    def lvl(p):
        rows = [r for r in colls[p] if r["provider"] == "NSIDC_CPRD"]
        return rows[-1]["level"] if rows else None
    fig = new_fig()
    fig.suptitle("Where the products sit, and what CMR records", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    rows = [
        ("L1", ["ATL01", "ATL02"], {}),
        ("L2A", ["ATL03"], {}),
        ("L3A", ["ATL06", "ATL07", "ATL08", "ATL09", "ATL10", "ATL12", "ATL13", "ATL24"], {}),
        ("L3B", ["ATL11", "ATL14", "ATL15", "ATL16", "ATL17", "ATL19", "ATL20", "ATL21", "ATL22", "ATL23"],
         {"ATL11", "ATL22"}),
    ]
    ys = [0.70, 0.52, 0.34, 0.16]
    H = 0.11
    ax.text(0.035, 0.865, "Level\n(title)", fontsize=22, weight="bold", ha="left", va="center")
    ax.text(0.993, 0.865, "CMR\nlevel field", fontsize=22, weight="bold", ha="right", va="center", multialignment="center")
    for (name, prods, along_l3b), y in zip(rows, ys):
        ax.text(0.035, y + H / 2, name, fontsize=30, weight="bold", va="center")
        x0, w = 0.11, 0.072
        for i, p in enumerate(prods):
            gridded = name == "L3B" and p not in along_l3b
            fc = "#e6e6e6" if name == "L1" else OI["blue"] if gridded else OI["orange"]
            box(ax, x0 + i * (w + 0.006), y, w, H, p[3:], fc, fs=24, tc="white" if gridded else "black", weight="bold",
                ec=OI["grey"] if name == "L1" else "black")
        lv = lvl(prods[-1]) if name == "L1" else lvl(prods[0])
        ax.text(0.95, y + H / 2, f'"{lv}"', fontsize=30, ha="center", va="center", family="monospace", color=OI["red"], weight="bold")
        if name == "L1":
            ax.text(x0 + 2 * (w + 0.006) + 0.01, y + H / 2, "ATL01 has no CMR collection; ATL02 is L1B",
                    fontsize=21, va="center", color="#555555")
    box(ax, 0.12, 0.04, 0.03, 0.05, "", OI["orange"]); ax.text(0.16, 0.065, "along-track", fontsize=22, va="center")
    box(ax, 0.33, 0.04, 0.03, 0.05, "", OI["blue"]); ax.text(0.37, 0.065, "gridded", fontsize=22, va="center")
    ax.text(0.52, 0.065, "ATL11, ATL22: L3B but still along-track", fontsize=22, va="center")
    save(fig, "levels_and_cmr", "levels from CMR collection metadata, v007 (ATL24 v003)")


# ---------------------------------------------------------------- fig03
def fig03_filename():
    fig = new_fig()
    fig.suptitle("Filename 'region' ≠ segment_id ≠ product segment", fontsize=32, weight="bold", y=0.96)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    parts = [("ATL03", OI["grey"]), ("_", None), ("20230606005535", OI["sky"]), ("_", None),
             ("1171", OI["orange"]), ("19", OI["green"]), ("01", OI["red"]), ("_", None),
             ("007", OI["purple"]), ("_", None), ("01", OI["purple"]), (".h5", None)]
    x = 0.08
    xs = {}
    for txt, c in parts:
        t = ax.text(x, 0.76, txt, fontsize=44, family="monospace", weight="bold", color=c or "black", va="center")
        w = len(txt) * 0.0222
        xs[txt + str(x)] = (x, w, c)
        if txt in ("1171", "19") or (txt == "01" and c == OI["red"]):
            pass
        x += w
    labels = [(0.08 + 0.0222 * 6, 14, "start time (UTC)", OI["sky"], 0.60, -0.04),
              (0.08 + 0.0222 * 21, 4, "RGT (1 of 1,387)", OI["orange"], 0.60, -0.05),
              (0.08 + 0.0222 * 25, 2, "cycle (91 days)", OI["green"], 0.52, 0.0),
              (0.08 + 0.0222 * 27, 2, "region (1 of 14)", OI["red"], 0.44, 0.06),
              (0.08 + 0.0222 * 30, 6, "version, revision", OI["purple"], 0.60, 0.08)]
    for x0, n, lab, c, ylab, dx in labels:
        xc = x0 + n * 0.0222 / 2
        ax.annotate(lab, (xc, 0.72), (xc + dx, ylab), ha="center", va="top", fontsize=22, color=c, weight="bold",
                    arrowprops=dict(arrowstyle="-", color=c, lw=3))
    # three meanings
    rows = [("region  (filename 'ss')", "1/14 orbit (latitude bands)", "1000s of km", OI["red"]),
            ("geolocation segment_id (ATL03)", "fixed ~20 m steps along the RGT", "~20 m", OI["black"]),
            ("product segments", "differ per product", "20–100+ m", OI["blue"])]
    for i, (a, b, c, col) in enumerate(rows):
        y = 0.28 - i * 0.1
        ax.text(0.06, y, a, fontsize=24, weight="bold", color=col, va="center")
        ax.text(0.47, y, b, fontsize=22, va="center")
        ax.text(0.94, y, c, fontsize=24, weight="bold", ha="right", va="center")
    save(fig, "filename_and_segment_names", "example filename from the ATL03 v007 user guide")


# ---------------------------------------------------------------- fig04
def fig04_segments():
    fig = new_fig()
    fig.suptitle("Each product cuts the same track differently", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes([0.2, 0.14, 0.76, 0.72])
    L = 200
    rows = ["ATL03", "ATL06", "ATL08", "ATL07 / ATL10"]
    y = {r: len(rows) - 1 - i for i, r in enumerate(rows)}
    # ATL03 20 m
    for s in range(0, L, 20):
        ax.add_patch(Rectangle((s, y["ATL03"] - 0.3), 20, 0.6, fc=OI["sky"] if (s // 20) % 2 else "white", ec="black", lw=2))
    # ATL06 40 m every 20 m
    for k, s in enumerate(range(0, L - 20, 20)):
        off = 0.22 if k % 2 else -0.22
        ax.add_patch(Rectangle((s, y["ATL06"] + off - 0.13), 40, 0.26, fc=OI["orange"], ec="black", lw=2, alpha=0.8))
    # ATL08 100 m + 20 m
    for s in range(0, L, 100):
        ax.add_patch(Rectangle((s, y["ATL08"] - 0.05), 100, 0.38, fc=OI["green"], ec="black", lw=2.5))
    for s in range(0, L, 20):
        ax.add_patch(Rectangle((s, y["ATL08"] - 0.38), 20, 0.25, fc="#b7e4d6", ec="black", lw=1.5))
    # ATL07 variable
    edges = np.cumsum([0, 23, 31, 18, 52, 14, 38, 24])
    for a, b in zip(edges[:-1], edges[1:]):
        ax.add_patch(Rectangle((a, y["ATL07 / ATL10"] - 0.3), b - a, 0.6, fc=OI["purple"], ec="black", lw=2, alpha=0.85))
    ax.set_xlim(0, L); ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_yticks([y[r] for r in rows]); ax.set_yticklabels(rows, fontsize=26, weight="bold")
    ax.set_xlabel("along-track distance (m)")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    notes = {"ATL03": "~20 m geolocation segments", "ATL06": "40 m, every 20 m (50% overlap)",
             "ATL08": "100 m (+ 20 m sub-segments)", "ATL07 / ATL10": "~150 signal photons:\nvariable length"}
    for r, t in notes.items():
        ax.text(L + 2, y[r], t, fontsize=20, va="center", clip_on=False)
    ax.set_position([0.22, 0.14, 0.46, 0.72])
    save(fig, "segment_definitions", "schematic; lengths from v007 user guides (ATL07 lengths illustrative)")


# ---------------------------------------------------------------- fig05
def fig05_extents():
    """Same pass over Greenland (2023-01-11), one granule per product: latitude span."""
    prods = ["ATL03", "ATL06", "ATL08", "ATL24", "ATL07", "ATL10", "ATL12", "ATL13"]
    fig = new_fig()
    fig.suptitle("Same pass over the AOI, different granule per product", fontsize=32, weight="bold", y=0.96)
    ax = fig.add_axes([0.13, 0.15, 0.6, 0.72])
    col = {"ATL03": OI["blue"], "ATL06": OI["blue"], "ATL08": OI["blue"], "ATL24": OI["blue"],
           "ATL07": OI["purple"], "ATL10": OI["purple"], "ATL12": OI["red"], "ATL13": OI["red"]}
    for i, p in enumerate(prods):
        d = json.loads((CMR / f"aoi_{p}.json").read_text())
        g = sorted(d["granules"], key=lambda g: g["temporal"]["RangeDateTime"]["BeginningDateTime"])[0]
        lat = np.concatenate([q[:, 1] for q in gran_polys(g)])
        t0 = g["temporal"]["RangeDateTime"]["BeginningDateTime"][11:16]
        t1 = g["temporal"]["RangeDateTime"]["EndingDateTime"][11:16]
        rgt = g["name"].split("_")[2][:4]
        yy = len(prods) - 1 - i
        ax.barh(yy, lat.max() - lat.min(), left=lat.min(), height=0.6, color=col[p], ec="black", lw=2)
        ax.text(92, yy, f"RGT {rgt}  {t0}–{t1}", va="center", fontsize=20, clip_on=False)
    ax.axhspan(-0.5, len(prods) - 0.5, xmin=0, xmax=0, color="none")
    ax.axvline(69.15, color="black", lw=3, ls="--")
    ax.text(67, len(prods) - 0.35, "AOI 69.1°N", ha="right", fontsize=20, weight="bold")
    ax.set_yticks(range(len(prods))); ax.set_yticklabels(prods[::-1], fontsize=24, weight="bold")
    ax.set_xlim(-90, 90); ax.set_xticks([-90, -60, -30, 0, 30, 60, 90])
    ax.set_xlabel("latitude span of the granule's CMR polygons (°)")
    ax.set_ylim(-0.6, len(prods) - 0.1)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    save(fig, "granule_extent_by_product", "real: CMR granule polygons, 2023-01-11 pass, v007 (ATL24 v003)")


# ---------------------------------------------------------------- fig06
def fig06_aoi_map():
    d = json.loads((CMR / "aoi_ATL06.json").read_text())
    aoi = d["aoi"]
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3413", always_xy=True)
    fig = new_fig()
    fig.suptitle(f"CMR answer for a 10 km box: {len(d['granules'])} ATL06 granules (2023)", fontsize=32, weight="bold", y=0.96)
    axes = [fig.add_axes([0.08, 0.13, 0.4, 0.73]), fig.add_axes([0.57, 0.13, 0.4, 0.73])]
    bx = np.array([[aoi[0], aoi[1]], [aoi[2], aoi[1]], [aoi[2], aoi[3]], [aoi[0], aoi[3]], [aoi[0], aoi[1]]])
    bxx, bxy = tr.transform(*np.array([np.linspace(a, b, 20) for a, b in zip(bx[:-1], bx[1:])]).transpose(2, 0, 1).reshape(2, -1))
    cx, cy = np.mean(bxx), np.mean(bxy)
    for ax, half, title in zip(axes, [1300e3, 40e3], ["all 19 granule polygons", "zoom: ±40 km around the box"]):
        ax.set_title(title, fontsize=26)
        for g in d["granules"]:
            for q in gran_polys(g):
                x, y = tr.transform(q[:, 0], q[:, 1])
                ax.fill(x / 1e3, y / 1e3, fc=OI["sky"], alpha=0.12, ec=OI["blue"], lw=2)
        ax.fill(bxx / 1e3, bxy / 1e3, fc=OI["red"], ec=OI["red"], lw=3)
        ax.set_xlim((cx - half) / 1e3, (cx + half) / 1e3); ax.set_ylim((cy - half) / 1e3, (cy + half) / 1e3)
        ax.set_aspect("equal")
        ax.set_xlabel("km (polar stereographic)", fontsize=20)
        ax.tick_params(labelsize=18)
    axes[0].annotate("AOI (red)", (cx / 1e3, cy / 1e3), (cx / 1e3 + 350, cy / 1e3 - 500), fontsize=22, color=OI["red"], weight="bold",
                     arrowprops=dict(arrowstyle="->", color=OI["red"], lw=3))
    save(fig, "cmr_polygons_vs_aoi", "real: CMR ATL06 v007 polygons, EPSG:3413", step="a")
    # step b: the same figure with the rows the files actually hold
    fig = plt.figure(figsize=(16, 9), dpi=120)
    fig.suptitle("Inside those polygons: where the beams actually ran", fontsize=32, weight="bold", y=0.96)
    ax = fig.add_axes([0.3, 0.14, 0.42, 0.7])
    summary = json.loads((ATL06 / "summary.json").read_text())
    half = 40e3
    for name in summary:
        beams, _, _ = load_granule(name)
        for v in beams.values():
            near = np.abs(v["lat"] - (aoi[1] + aoi[3]) / 2) < 0.5
            x, y = tr.transform(v["lon"][near], v["lat"][near])
            ax.plot(x / 1e3, y / 1e3, ".", ms=1.5, color="black", rasterized=True)
    for g in d["granules"]:
        for q in gran_polys(g):
            x, y = tr.transform(q[:, 0], q[:, 1])
            ax.fill(x / 1e3, y / 1e3, fc=OI["sky"], alpha=0.12, ec=OI["blue"], lw=2)
    ax.fill(bxx / 1e3, bxy / 1e3, fc="none", ec=OI["red"], lw=4)
    ax.set_xlim((cx - half) / 1e3, (cx + half) / 1e3); ax.set_ylim((cy - half) / 1e3, (cy + half) / 1e3)
    ax.set_aspect("equal"); ax.set_title("zoom: ±40 km around the box", fontsize=26)
    ax.set_xlabel("km (polar stereographic)", fontsize=20); ax.tick_params(labelsize=18)
    fig.text(0.74, 0.62, "black: ATL06 rows\n(6 beams × 19 granules)", fontsize=22, va="center")
    fig.text(0.74, 0.45, "blue: CMR polygons", fontsize=22, va="center", color=OI["blue"])
    fig.text(0.74, 0.35, "red: the box", fontsize=22, va="center", color=OI["red"])
    save(fig, "cmr_polygons_vs_aoi", "real: CMR ATL06 v007 polygons + lat/lon read from all 19 granules, EPSG:3413", step="b")


# ---------------------------------------------------------------- fig07
def fig07_counts():
    prods = [("ATL03", "photons (all)"), ("ATL06", "land ice"), ("ATL08", "land / vegetation"),
             ("ATL07", "sea ice"), ("ATL10", "sea ice freeboard"), ("ATL12", "ocean"),
             ("ATL13", "inland water"), ("ATL24", "near-shore bathymetry")]
    n, gb = [], []
    for p, _ in prods:
        d = json.loads((CMR / f"aoi_{p}.json").read_text())
        n.append(len(d["granules"])); gb.append(sum(g["size_mb"] for g in d["granules"]) / 1024)
    fig = new_fig()
    fig.suptitle("Ice-sheet box, 2023: CMR returns every product", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes([0.32, 0.2, 0.42, 0.68])
    yy = np.arange(len(prods))[::-1]
    ax.barh(yy, n, color=[OI["blue"]] * 3 + [OI["grey"]] * 5, ec="black", lw=2, height=0.65)
    ax.set_yticks(yy); ax.set_yticklabels([f"{p}  {s}" for p, s in prods], fontsize=22)
    for y_, v, g in zip(yy, n, gb):
        ax.text(v + 0.4, y_, f"{v}   ({g:,.1f} GB)", va="center", fontsize=22, weight="bold")
    ax.set_xlim(0, 30); ax.set_xlabel("granules returned by bbox + time search")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.5, 0.06, "Grey: the product's target surface isn't expected on an ice-sheet margin", ha="center", fontsize=22)
    save(fig, "cmr_returns_every_product", "real: CMR granule search, v007 (ATL24 v003); sizes from CMR metadata")


# ---------------------------------------------------------------- fig08

# ---------------------------------------------------------------- fig08a-c: inside the ATL06 granules
def fig08a_rows_in_granule():
    beams, meta, aoi = load_granule(DEMO_GRANULE)
    fig = new_fig()
    fig.suptitle("Inside one granule: where are the box's rows?", fontsize=34, weight="bold", y=0.965)
    fig.text(0.5, 0.86, DEMO_GRANULE, ha="center", fontsize=22, family="monospace", color=OI["grey"])
    ax = fig.add_axes([0.17, 0.27, 0.56, 0.53])
    nmax = max(v["lat"].size for v in beams.values())
    n_in = n_tot = 0
    for i, b in enumerate(BEAMS):
        y = len(BEAMS) - 1 - i
        ax.text(-0.02 * nmax, y, f"{b}", ha="right", va="center", fontsize=24, weight="bold", family="monospace")
        if b not in beams:
            ax.text(0, y, "group absent", va="center", fontsize=20)
            continue
        v = beams[b]
        n = v["lat"].size
        n_tot += n
        ax.add_patch(Rectangle((0, y - 0.3), n, 0.6, fc="#d9d9d9", ec="black", lw=2))
        idx = np.flatnonzero(v["inbox"])
        n_in += idx.size
        if idx.size:
            lo, hi = idx.min(), idx.max()
            w = max(hi - lo + 1, 0.006 * nmax)
            ax.add_patch(Rectangle((lo, y - 0.42), w, 0.84, fc=OI["red"], ec=OI["red"], lw=1))
            lab = f"rows {lo:,}–{hi:,}"
        else:
            lab = "none"
        ax.text(nmax * 1.03, y, lab, va="center", fontsize=22, color=OI["red"] if idx.size else "black", clip_on=False)
    ax.set_xlim(0, nmax); ax.set_ylim(-0.6, len(BEAMS) - 0.4)
    ax.set_yticks([]); ax.set_xlabel("row index in gtx/land_ice_segments/* arrays")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x/1e3:.0f}k"))
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    mb = meta["latlon_bytes"] / 1e6
    fig.text(0.5, 0.11, f"{n_in:,} of {n_tot:,} rows are in the box ({100*n_in/n_tot:.2f}%): one slice per pair, each at its own offset.",
             ha="center", fontsize=22)
    fig.text(0.5, 0.06, f"Search metadata doesn't carry these offsets: you read lat + lon of every beam ({mb:.1f} MB).",
             ha="center", fontsize=22)
    save(fig, "rows_inside_one_granule", "real: ATL06 v007, 2023-04-12, RGT 0338 cycle 19 region 03")


def fig08b_position_vs_row():
    beams, meta, aoi = load_granule(DEMO_GRANULE)
    fig = new_fig()
    fig.suptitle("Same place on the ground, a different row in each pair", fontsize=32, weight="bold", y=0.965)
    ax = fig.add_axes([0.11, 0.14, 0.56, 0.72])
    seg0 = min(v["seg"].min() for v in beams.values())
    xbox = np.mean([((v["seg"][v["inbox"]] - seg0) * 0.02).mean() for v in beams.values() if v["inbox"].any()])
    W = 60  # km either side of the box
    ylo, yhi = np.inf, -np.inf
    for bm, c, lab in zip(["gt1l", "gt2l", "gt3l"], [OI["blue"], OI["red"], OI["green"]],
                          ["pair 1 (gt1l/r)", "pair 2 (gt2l/r)", "pair 3 (gt3l/r)"]):
        v = beams[bm]
        x = (v["seg"] - seg0) * 0.02
        r = np.arange(x.size)
        w = np.abs(x - xbox) < W
        ax.plot(x[w], r[w], color=c, lw=5, label=lab)
        ylo, yhi = min(ylo, r[w].min()), max(yhi, r[w].max())
        if v["inbox"].any():
            i0 = np.flatnonzero(v["inbox"]).min()
            ax.plot(x[i0], i0, "o", ms=14, color=c, mec="black", mew=2, zorder=5)
            dx, dy, ha, va = {"gt1l": (3, -150, "left", "top"), "gt2l": (3, -150, "left", "top"),
                              "gt3l": (-3, 60, "right", "center")}[bm]
            ax.text(x[i0] + dx, i0 + dy, f"row {i0:,}", fontsize=22, color=c, weight="bold", va=va, ha=ha)
    # "dense" reference: a row for every 20 m segment, anchored at the start of the granule
    xs = np.array([xbox - W, xbox + W])
    ax.plot(xs, xs / 0.02, color="black", ls="--", lw=2.5, label="a row every 20 m\n(if none were missing)")
    xin = (np.concatenate([v["seg"][v["inbox"]] for v in beams.values()]) - seg0) * 0.02
    ax.axvspan(xin.min(), xin.max(), color="#bbbbbb", alpha=0.6, lw=0)
    ax.text(xbox, yhi + 1300, "the box", ha="center", fontsize=22, weight="bold")
    ax.set_xlim(xbox - W, xbox + W); ax.set_ylim(ylo - 300, max(yhi, (xbox + W) / 0.02) + 1600)
    ax.set_xlabel("along-track position from segment_id (km)")
    ax.set_ylabel("row index in the arrays")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, _: f"{y:,.0f}"))
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=22)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    save(fig, "position_vs_row", "real: ATL06 v007, same granule, ±60 km around the box; segment_id spacing 20 m")


def fig08d_slice_to_space_time():
    """One beam, one contiguous slice of rows -> where it lands along the track and in time."""
    d = np.load(ATL06 / f"{DEMO_GRANULE}.npz")
    t = np.load(ATL06 / f"{DEMO_GRANULE}_time.npz")
    b, i0, W, nblk = "gt1l", 99_000, 5_000, 5
    seg, dt, h = d[f"{b}_segment_id"], t[f"{b}_delta_time"], t[f"{b}_h_li"]
    N = seg.size
    sl = slice(i0, i0 + W)
    km = (seg[sl] - seg[i0]) * 0.02              # along-track distance from segment_id (20 m steps)
    sec = dt[sl] - dt[i0]                        # real delta_time, seconds since the slice's first row
    D = km[-1] + 0.02
    # typical span of a 5,000-row window in this beam, for the notes
    spans = (seg[W - 1::250][: (N - W) // 250] - seg[: (N - W) // 250 * 250: 250][: len(seg[W - 1::250][: (N - W) // 250])]) * 0.02
    print(f"fig08d: slice {i0}-{i0+W} spans {D:.1f} km, {sec[-1]:.1f} s; median 5k-row window {np.median(spans):.1f} km; "
          f"fill h_li in slice {int((h[sl] > 1e30).sum())}")
    cols = [OI["blue"], OI["orange"], OI["green"], OI["purple"], OI["red"]]
    blk = np.arange(W) // (W // nblk)

    fig = new_fig()
    fig.suptitle("One contiguous slice of the array: irregular in space and time", fontsize=32, weight="bold", y=0.965)
    ax = fig.add_axes([0.2, 0.06, 0.77, 0.82]); ax.axis("off")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    yT, yS, yP, hh = 0.9, 0.62, 0.24, 0.07
    # whole array
    ax.add_patch(Rectangle((0, yT), 1, hh * 0.7, fc="#d9d9d9", ec="black", lw=2))
    ax.add_patch(Rectangle((i0 / N, yT - 0.01), W / N, hh * 0.7 + 0.02, fc="black", ec="black"))
    ax.text(-0.01, yT + hh * 0.35, f"{b} h_li\n{N:,} rows", ha="right", va="center", fontsize=20, family="monospace")
    for xa, xb in ((i0 / N, 0), ((i0 + W) / N, 1)):
        ax.plot([xa, xb], [yT - 0.01, yS + hh], color="black", lw=1.5, ls=":")
    # the slice, uniform in row index
    for k in range(nblk):
        ax.add_patch(Rectangle((k / nblk, yS), 1 / nblk, hh, fc=cols[k], ec="black", lw=2))
        ax.text((k + 0.5) / nblk, yS + hh / 2, f"{W // nblk:,} rows", ha="center", va="center", fontsize=20,
                weight="bold", color="white" if k in (0, 3) else "black")
    for k in range(nblk + 1):
        ax.text(k / nblk, yS - 0.012, f"{i0 + k * W // nblk:,}", ha="right" if k == nblk else "center", va="top", fontsize=18)
    ax.text(-0.01, yS + hh / 2, "array rows", ha="right", va="center", fontsize=22, weight="bold")
    # connectors every 100 rows; block edges bold
    for r in range(0, W + 1, 100):
        rr = min(r, W - 1)
        xs_, xp = r / W, km[rr] / D
        edge = r % (W // nblk) == 0
        ax.plot([xs_, xp], [yS - 0.045, yP + hh + 0.005], color="black" if edge else "#9a9a9a",
                lw=3 if edge else 0.8, zorder=1)
    # where the rows land: runs of consecutive segment_ids drawn solid, gaps left empty
    ds = np.diff(seg[sl])
    starts = np.r_[0, np.flatnonzero(ds > 1) + 1]
    ends = np.r_[np.flatnonzero(ds > 1), W - 1]
    for a_, e_ in zip(starts, ends):
        x0, x1 = km[a_] / D, (km[e_] + 0.02) / D
        # a run may straddle a block edge: split it
        for k in np.unique(blk[a_:e_ + 1]):
            idx = np.arange(a_, e_ + 1)[blk[a_:e_ + 1] == k]
            ax.add_patch(Rectangle((km[idx[0]] / D, yP), (km[idx[-1]] - km[idx[0]] + 0.02) / D, hh,
                                   fc=cols[k], ec="none"))
    ax.add_patch(Rectangle((0, yP), 1, hh, fc="none", ec="black", lw=2))
    ax.text(-0.01, yP + hh / 2, "ground\nand time", ha="right", va="center", fontsize=22, weight="bold")
    # per-block extent in km and seconds
    for k in range(nblk):
        idx = np.flatnonzero(blk == k)
        a_, e_ = idx[0], idx[-1]
        L, T = km[e_] - km[a_] + 0.02, sec[e_] - sec[a_]
        ax.text((km[a_] + km[e_]) / 2 / D, yP - 0.02, f"{L:.0f} km\n{T:.1f} s", ha="center", va="top",
                fontsize=20, color=cols[k], weight="bold")
    # biggest gap
    g = int(np.argmax(ds))
    gx = (km[g] + km[g + 1]) / 2 / D
    ax.annotate(f"no rows: {(seg[sl][g+1] - seg[sl][g] - 1) * 0.02:.0f} km", (gx, yP + hh / 2), (gx, yP + hh + 0.13),
                ha="center", fontsize=20, weight="bold", arrowprops=dict(arrowstyle="->", lw=2.5), zorder=5,
                bbox=dict(fc="white", ec="none", pad=2))
    ax.text(1, 0.02, f"slice spans {D:.0f} km and {sec[-1]:.1f} s; at one row per 20 m it would be {W*0.02:.0f} km",
            ha="right", fontsize=20)
    save(fig, "slice_to_space_time", f"real: ATL06 v007, {DEMO_GRANULE[6:14]}, {b} rows {i0:,}–{i0+W:,}; time from delta_time")


def fig08e_chunk_footprints():
    """Gridded chunk -> tile is arithmetic; ATL06 chunk -> footprint depends on the data."""
    beams, meta, aoi = load_granule(DEMO_GRANULE)
    C = json.loads((ATL06 / f"{DEMO_GRANULE}_chunks.json").read_text())["gt1l/latitude"]["chunks"][0]
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3413", always_xy=True)
    ccol = [OI["blue"], OI["orange"]]

    def xy_breaks(v, idx):
        x, y = tr.transform(v["lon"][idx], v["lat"][idx])
        x, y = x / 1e3, y / 1e3
        gap = np.r_[False, np.diff(v["seg"][idx]) > 1]
        x, y = x.astype(float), y.astype(float)
        return np.insert(x, np.flatnonzero(gap), np.nan), np.insert(y, np.flatnonzero(gap), np.nan)

    fig = new_fig()
    fig.suptitle("What does one chunk cover?", fontsize=34, weight="bold", y=0.965)
    # --- left: gridded (schematic)
    axL = fig.add_axes([0.03, 0.2, 0.27, 0.6])
    n = 5
    axL.add_patch(Rectangle((1, 2), 2, 2, fc="#f6c9b0", ec="none"))
    for i in range(n + 1):
        axL.axhline(i, color="black", lw=2); axL.axvline(i, color="black", lw=2)
    for i in range(n):
        for j in range(n):
            axL.text(i + 0.5, j + 0.5, f"{i},{j}", ha="center", va="center", fontsize=18, color="#555555")
    axL.add_patch(Rectangle((1.6, 2.4), 0.9, 0.9, fc="none", ec=OI["red"], lw=5))
    axL.set_xlim(0, n); axL.set_ylim(0, n); axL.set_aspect("equal"); axL.axis("off")
    fig.text(0.165, 0.85, "Gridded (schematic)", ha="center", fontsize=24)
    fig.text(0.165, 0.12, "chunk = floor(position / tile size)\ncomputed from grid metadata", ha="center", fontsize=20)
    # --- middle: whole granule, gt1l, coloured by chunk
    axM = fig.add_axes([0.34, 0.1, 0.3, 0.72])
    v = beams["gt1l"]; N = v["lat"].size
    lens = []
    for k in range(int(np.ceil(N / C))):
        idx = np.arange(k * C, min((k + 1) * C, N))
        x, y = xy_breaks(v, idx)
        axM.plot(x, y, color=ccol[k % 2], lw=7, solid_capstyle="butt")
        L = (v["seg"][idx[-1]] - v["seg"][idx[0]] + 1) * 0.02
        lens.append(L)
        j = idx[len(idx) // 2]
        xm, ym = tr.transform(v["lon"][j], v["lat"][j])
        axM.text(xm / 1e3 + 45, ym / 1e3, f"chunk {k}: {L:.0f} km", va="center", fontsize=18, color=ccol[k % 2], weight="bold")
    ax_, ay_ = tr.transform((aoi[0] + aoi[2]) / 2, (aoi[1] + aoi[3]) / 2)
    axM.plot(ax_ / 1e3, ay_ / 1e3, "s", ms=16, mfc="none", mec=OI["red"], mew=4)
    axM.set_aspect("equal"); axM.axis("off")
    xl = axM.get_xlim(); axM.set_xlim(xl[0] - 50, xl[1] + 520)
    fig.text(0.49, 0.85, f"ATL06 gt1l: chunks of {C:,} rows", ha="center", fontsize=24)
    print("fig08e chunk lengths km:", [round(L) for L in lens])
    # --- right: zoom on the box, three pairs, coloured by chunk
    axR = fig.add_axes([0.68, 0.14, 0.3, 0.68])
    W = 25e3
    for b in ("gt1l", "gt2l", "gt3l"):
        v = beams[b]
        x, y = tr.transform(v["lon"], v["lat"])
        near = np.flatnonzero((np.abs(x - ax_) < W) & (np.abs(y - ay_) < W))
        for k in np.unique(near // C):
            idx = near[near // C == k]
            xx, yy = xy_breaks(v, idx)
            axR.plot(xx, yy, color=ccol[k % 2], lw=7, solid_capstyle="butt")
        # chunk boundary inside the window
        for k in np.unique(near // C)[1:]:
            xb, yb = x[k * C] / 1e3, y[k * C] / 1e3
            axR.plot(xb, yb, "_", ms=40, mew=5, color="black")
            if b == "gt1l":
                axR.text(xb - 2.2, yb, "chunk\nboundary", ha="right", va="center", fontsize=18)
        top = near[np.argmax(y[near])]
        axR.text(x[top] / 1e3, y[top] / 1e3 + 1.0, b[2], ha="center", va="bottom", fontsize=22, weight="bold")
    bx = np.array([[aoi[0], aoi[1]], [aoi[2], aoi[1]], [aoi[2], aoi[3]], [aoi[0], aoi[3]], [aoi[0], aoi[1]]])
    pts = np.concatenate([np.linspace(a, b_, 20) for a, b_ in zip(bx[:-1], bx[1:])])
    bxx, bxy = tr.transform(pts[:, 0], pts[:, 1])
    axR.plot(bxx / 1e3, bxy / 1e3, color=OI["red"], lw=4)
    axR.set_xlim((ax_ - W) / 1e3, (ax_ + W) / 1e3); axR.set_ylim((ay_ - W) / 1e3, (ay_ + W + 8e3) / 1e3)
    axR.set_aspect("equal"); axR.set_xticks([]); axR.set_yticks([])
    fig.text(0.83, 0.85, "Near the box: pairs 1, 2, 3", ha="center", fontsize=24)
    axR.text(ax_ / 1e3 - 8, ay_ / 1e3 - 17, "chunk 4", ha="right", fontsize=22, color=ccol[0], weight="bold")
    axR.text(ax_ / 1e3 + 7, ay_ / 1e3 + 14, "chunk 5", ha="left", fontsize=22, color=ccol[1], weight="bold")
    fig.text(0.66, 0.05, "ATL06: chunk → footprint has to be stored, not computed", ha="center", fontsize=22, weight="bold")
    save(fig, "chunk_footprints", "right two panels real: ATL06 v007, 2023-04-12, HDF5 chunk layout read from the file")


def hilbert_index(x, y, order=16):
    """Hilbert-curve distance for integer grid coords in [0, 2**order)."""
    n = 1 << order
    x, y = x.astype(np.int64), y.astype(np.int64)
    d = np.zeros_like(x)
    s_ = n >> 1
    while s_ > 0:
        rx = ((x & s_) > 0).astype(np.int64)
        ry = ((y & s_) > 0).astype(np.int64)
        d += s_ * s_ * ((3 * rx) ^ ry)
        m = ry == 0
        f = m & (rx == 1)
        x, y = np.where(f, n - 1 - x, x), np.where(f, n - 1 - y, y)
        x, y = np.where(m, y, x), np.where(m, x, y)
        s_ >>= 1
    return d


def fig08f_sort_order():
    """Same rows, two layouts, two queries: each layout makes one query cheap."""
    summary = json.loads((ATL06 / "summary.json").read_text())
    names = sorted(summary, key=lambda n: n.split("_")[1])
    aoi = json.loads((CMR / "aoi_ATL06.json").read_text())["aoi"]
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3413", always_xy=True)
    C = 10_000
    X, Y, G, BM, R, IN = [], [], [], [], [], []
    for gi, n in enumerate(names):
        d = np.load(ATL06 / f"{n}.npz")
        for bi, b in enumerate(BEAMS):
            lat, lon = d[f"{b}_latitude"], d[f"{b}_longitude"]
            x, y = tr.transform(lon, lat)
            X.append(x); Y.append(y); G.append(np.full(x.size, gi)); BM.append(np.full(x.size, bi))
            R.append(np.arange(x.size))
            IN.append((lon >= aoi[0]) & (lon <= aoi[2]) & (lat >= aoi[1]) & (lat <= aoi[3]))
    X, Y, G, BM, R, IN = map(np.concatenate, (X, Y, G, BM, R, IN))
    bx = np.array([[aoi[0], aoi[1]], [aoi[2], aoi[1]], [aoi[2], aoi[3]], [aoi[0], aoi[3]], [aoi[0], aoi[1]]])
    pts = np.concatenate([np.linspace(a, b_, 20) for a, b_ in zip(bx[:-1], bx[1:])])
    px, py = tr.transform(pts[:, 0], pts[:, 1])
    q = (px.min(), px.max(), py.min(), py.max())

    def groups(gid):
        o = np.argsort(gid, kind="stable"); g = gid[o]
        u, st = np.unique(g, return_index=True)
        en = np.r_[st[1:], g.size]
        xs, ys = X[o], Y[o]
        bb = (np.minimum.reduceat(xs, st), np.maximum.reduceat(xs, st), np.minimum.reduceat(ys, st), np.maximum.reduceat(ys, st))
        hit = (bb[0] <= q[1]) & (bb[1] >= q[0]) & (bb[2] <= q[3]) & (bb[3] >= q[2])
        return u, en - st, hit, bb

    gid_at = (G * 6 + BM) * 100 + R // C                       # the files' own HDF5 chunks
    qn = (1 << 16) - 1
    h = hilbert_index((X - X.min()) / (X.max() - X.min()) * qn, (Y - Y.min()) / (Y.max() - Y.min()) * qn)
    rank = np.empty(h.size, np.int64); rank[np.argsort(h, kind="stable")] = np.arange(h.size)
    gid_h = rank // C                                           # same rows re-sorted along a Hilbert curve
    gi = names.index(DEMO_GRANULE)
    pas = (G == gi) & (BM == 0) & (R >= 45_000) & (R < 55_000)  # one beam's 200 km pass through the box
    res = {}
    for key, gid in (("along", gid_at), ("hilbert", gid_h)):
        u, size, hit, bb = groups(gid)
        pg = np.unique(gid[pas])
        mix = [np.unique(G[gid == k]).size for k in pg] if key == "hilbert" else [1]
        res[key] = dict(u=u, hit=hit, bb=bb, read=int(size[hit].sum()), nhit=int(hit.sum()),
                        npass=pg.size, pass_read=int(size[np.searchsorted(u, pg)].sum()), mix=(min(mix), max(mix)))
    nin = int(IN.sum())
    print("fig08f:", {k: (v["nhit"], v["read"], v["npass"], v["pass_read"], v["mix"]) for k, v in res.items()}, "in box", nin, "rows", X.size)

    fig = new_fig()
    fig.suptitle("Re-sorting the rows trades one query for another", fontsize=32, weight="bold", y=0.965)
    cx, cy = np.mean(px), np.mean(py)
    Wd = 110e3
    ctx = (np.abs(X - cx) < Wd) & (np.abs(Y - cy) < Wd)
    ctx_i = np.flatnonzero(ctx)[::15]
    titles = {"along": "Along-track order (the files' own chunks)", "hilbert": "Re-sorted by space (Hilbert curve)"}
    for i, key in enumerate(("along", "hilbert")):
        ax = fig.add_axes([0.05 + i * 0.48, 0.3, 0.42, 0.56])
        ax.plot(X[ctx_i] / 1e3, Y[ctx_i] / 1e3, ",", color="#9a9a9a")
        r = res[key]
        for k in np.flatnonzero(r["hit"]):
            x0, x1, y0, y1 = (v[k] / 1e3 for v in r["bb"])
            if key == "along":
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec=OI["blue"], lw=1.2, alpha=0.7))
            else:
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=OI["sky"], alpha=0.45, ec=OI["blue"], lw=2.5))
        ax.plot(px / 1e3, py / 1e3, color=OI["red"], lw=4)
        ax.set_xlim((cx - Wd) / 1e3, (cx + Wd) / 1e3); ax.set_ylim((cy - Wd) / 1e3, (cy + Wd) / 1e3)
        ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(titles[key], fontsize=24, pad=10)
        fx = 0.26 + i * 0.48
        good_box, good_pass = key == "hilbert", key == "along"
        fig.text(fx, 0.205, f"box query: {r['nhit']} groups, {r['read']/nin:.1f}× rows read", ha="center", fontsize=22,
                 weight="bold" if good_box else "normal", color=OI["blue"] if good_box else "black")
        fig.text(fx, 0.145, f"200 km pass, in order: {r['npass']} groups, {r['pass_read']/10_000:.0f}×", ha="center", fontsize=22,
                 weight="bold" if good_pass else "normal", color=OI["blue"] if good_pass else "black")
    mx = res["hilbert"]["mix"]
    fig.text(0.5, 0.09, f"Same {X.size/1e6:.1f} M rows (19 ATL06 granules), groups of {C:,} rows. Blue: groups the box query must read.",
             ha="center", fontsize=20)
    fig.text(0.5, 0.05, f"Each Hilbert group along the pass mixes {mx[0]}–{mx[1]} granules.", ha="center", fontsize=20)
    save(fig, "sort_order_tradeoff", "real: ATL06 v007 lat/lon; group bounding boxes in EPSG:3413; ×: rows read ÷ rows wanted")


def classify_empty(beams, aoi):
    """For a granule with no rows in the box: do the beams' tracks cross the box (data missing) or miss it?"""
    latc = (aoi[1] + aoi[3]) / 2
    verdicts = []
    for v in beams.values():
        near = np.abs(v["lat"] - latc) < 0.5
        if near.sum() < 10:
            continue
        lo, hi = v["lat"][near].min(), v["lat"][near].max()
        if not (lo < aoi[1] and hi > aoi[3]):
            continue  # can't bracket the box from this beam
        k = np.polyfit(v["lat"][near], v["lon"][near], 1)
        verdicts.append(aoi[0] <= np.polyval(k, latc) <= aoi[2])
    if any(verdicts):
        return "crosses"
    if verdicts:
        return "misses"
    return "unknown"


def fig08c_granules_with_rows():
    summary = json.loads((ATL06 / "summary.json").read_text())
    rows = []
    for name in sorted(summary, key=lambda n: n.split("_")[1]):
        beams, meta, aoi = load_granule(name)
        good = sum(int((v["inbox"] & (v["q"] == 0)).sum()) for v in beams.values())
        anyr = sum(int(v["inbox"].sum()) for v in beams.values())
        why = "" if anyr else classify_empty(beams, aoi)
        rows.append((name, good, anyr, why))
    k = sum(1 for r in rows if r[2] > 0)
    fig = new_fig()
    fig.suptitle(f"Only {k} of {len(rows)} granules CMR returned have rows in the box",
                 fontsize=32, weight="bold", y=0.965)
    ax = fig.add_axes([0.24, 0.12, 0.5, 0.76])
    yy = np.arange(len(rows))[::-1]
    why_txt = {"misses": ("beams miss the box", OI["grey"]),
               "crosses": ("beams cross it, no rows (cloud?)", OI["orange"]),
               "unknown": ("no rows near the box", OI["orange"])}
    for y_, (name, good, anyr, why) in zip(yy, rows):
        if anyr:
            ax.barh(y_, anyr, color=OI["sky"], ec="black", lw=1.5, height=0.75)
            ax.barh(y_, good, color=OI["blue"], ec="black", lw=1.5, height=0.75)
            ax.text(anyr + 40, y_, f"{anyr:,}", va="center", fontsize=18)
        else:
            t, c = why_txt[why]
            ax.text(40, y_, f"0  {t}", va="center", fontsize=18, color=c, weight="bold")
    labels = [f"{n.split('_')[1][:8]}  RGT {n.split('_')[2][:4]}" for n, *_ in rows]
    ax.set_yticks(yy); ax.set_yticklabels(labels, fontsize=18, family="monospace")
    ax.set_xlim(0, 3400); ax.set_ylim(-0.9, len(rows) - 0.4)
    ax.set_xlabel("ATL06 rows inside the box (dark: quality flag = 0)")
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    save(fig, "granules_with_rows", "real: ATL06 v007 lat/lon read from all 19 granules CMR returned (2023)")
    return rows


def fig09_summary():
    fig = new_fig()
    fig.suptitle("Why space-time search over L2A / L3A is hard", fontsize=34, weight="bold", y=0.975)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    rows = [("L3A is along-track, not gridded;\nCMR level is just \"3\"", "Level can't tell you the data's shape"),
            ("Granule = 1/14 orbit, half orbit,\nor a full orbit, by product", "Same RGT + cycle ≠ same area"),
            ("Polygons trace the orbit,\nnot the product's surface mask", "Search returns files with nothing\nfor you (false positives)"),
            ("Segments differ per product;\nrows only where data was found", "Must open the file to find rows;\njoins need per-product logic")]
    for i, (a, b) in enumerate(rows):
        y = 0.68 - i * 0.18
        box(ax, 0.04, y, 0.42, 0.14, a, "#fde9c9", fs=22)
        ax.annotate("", (0.54, y + 0.07), (0.47, y + 0.07), arrowprops=dict(arrowstyle="-|>", lw=4, color="black"), xycoords="axes fraction")
        box(ax, 0.55, y, 0.41, 0.14, b, "#d4e7f5", fs=22)
    ax.text(0.25, 0.875, "Data organization", ha="center", fontsize=26, weight="bold")
    ax.text(0.755, 0.875, "Consequence for search", ha="center", fontsize=26, weight="bold")
    save(fig, "summary")


FIGURES = [fig01_level3, fig02_levels, fig03_filename, fig04_segments, fig05_extents, fig06_aoi_map, fig07_counts,
           fig08c_granules_with_rows, fig08a_rows_in_granule, fig08b_position_vs_row, fig08d_slice_to_space_time,
           fig08e_chunk_footprints, fig08f_sort_order, fig09_summary]

if __name__ == "__main__":
    for f in FIGURES:
        f()
