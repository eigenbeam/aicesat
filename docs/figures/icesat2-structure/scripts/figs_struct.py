# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib>=3.8", "numpy>=1.26", "pyproj>=3.6"]
# ///
"""Structure figures: derivation chain (03), beams and yaw (06), filenames (07), file hierarchy (08),
segment definitions (11), the three-hop lookup (15), the full summary (27b), and what an index bridges (28).

Inputs: cache/cmr (fetch_cmr.py), cache/atl06 (fetch_atl06_rows.py), cache/structure (probe_structure.py).
Run alone to preview into cache/preview/:  uv run scripts/figs_struct.py
"""
import json

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from pyproj import Transformer

from common import (BEAMS, CACHE, CMR, DEMO_GRANULE, OI, aoi, box, load_granule, new_fig, save)

STRUCT = CACHE / "structure"
ARROW = dict(arrowstyle="-|>", lw=3, color="black", mutation_scale=22, shrinkA=0, shrinkB=0)
LIGHT_OR = "#fde9c9"
LIGHT_BL = "#d4e7f5"


def arrow(ax, x0, y0, x1, y1, **kw):
    ax.annotate("", (x1, y1), (x0, y0), xycoords="axes fraction", arrowprops=ARROW | kw)


# ---------------------------------------------------------------- 03: derivation chain
def derivation():
    W, H = 0.075, 0.068
    rows = {"land ice": 0.79, "vegetation": 0.69, "inland water": 0.59, "bathymetry": 0.49,
            "ocean": 0.39, "sea ice": 0.29, "atmosphere": 0.17}
    l3a = {"land ice": "06", "vegetation": "08", "inland water": "13", "bathymetry": "24",
           "ocean": "12", "sea ice": "07", "atmosphere": "09"}
    uses09 = {"06", "07", "08", "12", "13"}
    XA, X10, XB1, XB2 = 0.36, 0.49, 0.63, 0.745
    l3b = [("land ice", "11", XB1, "along"), ("land ice", "14/15", XB2, "grid"), ("inland water", "22", XB1, "along"),
           ("ocean", "19/23", XB1, "grid"), ("sea ice", "20/21", XB1, "grid"), ("atmosphere", "16/17", XB1, "grid")]
    for step in "abc":
        fig = new_fig()
        fig.suptitle("Where each product comes from", fontsize=34, weight="bold", y=0.96)
        ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
        heads = [(0.10, "L1"), (0.2375, "L2A"), (0.4625, "L3A: along-track"), (0.73, "L3B")]
        for x, t in heads:
            if step == "a" and t in ("L1", "L3B"):
                continue
            ax.text(x, 0.88, t, ha="center", fontsize=26, weight="bold")
        # ATL03 (tall) and the in-scope L3A products
        top, bot = rows["land ice"] + H / 2, rows["sea ice"] - H / 2
        box(ax, 0.20, bot, W, top - bot, "ATL03\nphotons", OI["orange"], fs=20, weight="bold")
        for fam, y in rows.items():
            p = l3a[fam]
            if p == "09":
                continue
            box(ax, XA, y - H / 2, W, H, f"ATL{p}", OI["orange"], fs=22, weight="bold")
            arrow(ax, 0.275, y, XA, y)
            ax.text(0.995, y, fam, ha="right", va="center", fontsize=20, color="#555555", style="italic")
        y7 = rows["sea ice"]
        box(ax, X10, y7 - H / 2, W, H, "ATL10", OI["orange"], fs=22, weight="bold")
        arrow(ax, XA + W, y7, X10, y7)
        legend = [(OI["orange"], "black", "in scope: along-track")]
        if step in "bc":
            # upstream: ATL01 -> ATL02 -> ATL03 / ATL04 -> ATL09
            yc = 0.66
            box(ax, 0.015, yc - H / 2, W, H, "ATL01", "white", ec=OI["grey"], fs=22)
            box(ax, 0.105, yc - H / 2, W, H, "ATL02", "white", ec=OI["grey"], fs=22)
            arrow(ax, 0.09, yc, 0.105, yc)
            arrow(ax, 0.18, yc, 0.20, yc)
            ya = rows["atmosphere"]
            box(ax, 0.20, ya - H / 2, W, H, "ATL04", "white", ec=OI["grey"], fs=22)
            ax.annotate("", (0.20, ya), (0.1425, yc - H / 2), xycoords="axes fraction",
                        arrowprops=ARROW | dict(connectionstyle="angle,angleA=-90,angleB=180"))
            box(ax, XA, ya - H / 2, W, H, "ATL09", "white", ec=OI["purple"], lw=3.5, fs=22, weight="bold")
            arrow(ax, 0.275, ya, XA, ya)
            ax.text(0.995, ya, "atmosphere", ha="right", va="center", fontsize=20, color="#555555", style="italic")
            for fam, y in rows.items():
                if l3a[fam] in uses09:
                    ax.text(XA + W, y + H / 2, "09", ha="center", va="center", fontsize=18, weight="bold",
                            color="white", bbox=dict(boxstyle="circle,pad=0.22", fc=OI["purple"], ec="black", lw=1.5))
            # ATL07 bright leads feed ATL12
            ax.annotate("", (XA + 0.015, rows["ocean"] - H / 2), (XA + 0.015, y7 + H / 2), xycoords="axes fraction",
                        arrowprops=dict(arrowstyle="-|>", lw=3.5, ls=":", color="black", mutation_scale=20, shrinkA=0, shrinkB=0))
            ax.text(XA - 0.004, (rows["ocean"] + y7) / 2, "leads", ha="right", va="center", fontsize=18, style="italic")
            legend.append((OI["purple"], "black", "also reads ATL09 (atmosphere)"))
        if step == "c":
            for fam, p, x, kind in l3b:
                y = rows[fam]
                fc, ec = (LIGHT_BL, OI["blue"]) if kind == "grid" else (LIGHT_OR, OI["orange"])
                w = 0.09
                box(ax, x, y - H / 2, w, H, f"ATL{p}", fc, ec=ec, fs=20, tc="#333333", lw=3)
                src_x = {XB1: XA + W if fam != "sea ice" else X10 + W, XB2: XB1 + w}[x]
                if fam == "atmosphere":
                    src_x = XA + W
                arrow(ax, src_x, y, x, y, color="#777777", lw=2.5)
            legend += [(LIGHT_BL, OI["blue"], "L3B gridded"), (LIGHT_OR, OI["orange"], "L3B still along-track")]
        for i, (fc, ec, t) in enumerate(legend):
            x, ly = 0.02 + (i // 2) * 0.33, 0.075 - (i % 2) * 0.045
            if fc == OI["purple"]:
                ax.text(x + 0.012, ly, "09", ha="center", va="center", fontsize=18, weight="bold", color="white",
                        bbox=dict(boxstyle="circle,pad=0.22", fc=fc, ec="black", lw=1.5))
            else:
                box(ax, x, ly - 0.0175, 0.025, 0.035, "", fc, ec=ec)
            ax.text(x + 0.032, ly, t, va="center", fontsize=20)
        save(fig, "derivation_chain", "inputs: NSIDC user guides (v007, ATL24 v003, L3B)", step=step)


# ---------------------------------------------------------------- 06: beams, strong/weak, yaw
# Positions from the ATL03 v007 user guide, Figure 4 (spot -> GT, which spots lead).
FWD = {"gt1l": (6, "W"), "gt1r": (5, "S"), "gt2l": (4, "W"), "gt2r": (3, "S"), "gt3l": (2, "W"), "gt3r": (1, "S")}
BWD = {"gt1l": (1, "S"), "gt1r": (2, "W"), "gt2l": (3, "S"), "gt2r": (4, "W"), "gt3l": (5, "S"), "gt3r": (6, "W")}


def _beam_panel(ax, show_sw, labels, orient=None):
    """Schematic six-spot pattern. Cross-track: pairs 3.3 km apart; within-pair 90 m drawn wider (not to scale)."""
    pair_x = {1: -3.3, 2: 0.0, 3: 3.3}
    half = 0.6  # drawn half-separation within a pair (true value 45 m)
    for b in BEAMS:
        pnum = int(b[2]); side = b[3]
        x = pair_x[pnum] + (-half if side == "l" else half)
        y = 1.25 if side == "l" else -1.25  # left spots lead by ~2.5 km in both orientations (Figure 4)
        ax.plot([x, x], [-4.2, 4.2], color="#999999", lw=2.5, ls="--", zorder=1)
        spot, sw = (orient or FWD)[b]
        if show_sw:
            c, ms = (OI["orange"], 34) if sw == "S" else (OI["sky"], 20)
        else:
            c, ms = ("#666666", 24)
        ax.plot(x, y, "o", ms=ms, color=c, mec="black", mew=2, zorder=3)
        if labels:
            ax.text(x, 4.45 if side == "l" else -4.85, b, ha="center", fontsize=22, weight="bold", family="monospace")
            ax.text(x + (0.55 if side == "r" else -0.55), y, f"spot {spot}", ha="left" if side == "r" else "right",
                    va="center", fontsize=18)
    ax.plot([0, 0], [-4.2, 4.2], color="black", lw=4, zorder=2)
    ax.text(0.0, -2.9, "RGT", ha="center", va="center", rotation=90, fontsize=20, weight="bold",
            bbox=dict(fc="white", ec="none", pad=1))
    ax.annotate("", (-5.6, 3.0), (-5.6, -2.0), arrowprops=dict(arrowstyle="-|>", lw=4, color="black", mutation_scale=28))
    ax.text(-5.95, 0.5, "direction of travel", rotation=90, ha="center", va="center", fontsize=20)
    ax.set_xlim(-6.4, 5.6); ax.set_ylim(-5.4, 5.1); ax.axis("off")


def beams():
    titles = {"a": "Six beams in three pairs", "b": "Strong and weak beams",
              "c": "Ground-track names: forward orientation", "d": "After a yaw flip: same names, swapped beams"}
    for step in "abcd":
        fig = new_fig()
        fig.suptitle(titles[step], fontsize=34, weight="bold", y=0.96)
        if step == "d":
            axes = [fig.add_axes([0.02, 0.1, 0.47, 0.76]), fig.add_axes([0.51, 0.1, 0.47, 0.76])]
            for ax, o, t in zip(axes, [FWD, BWD], ["forward (sc_orient = 1)", "backward (sc_orient = 0)"]):
                _beam_panel(ax, True, True, o)
                ax.set_title(t, fontsize=26, pad=4)
        else:
            ax = fig.add_axes([0.04, 0.06, 0.56, 0.76])
            _beam_panel(ax, step in "bc", step == "c")
            if step == "c":
                ax.set_title("forward (sc_orient = 1)", fontsize=26, pad=4)
            tx = fig.add_axes([0.62, 0.1, 0.36, 0.78]); tx.axis("off")
            if step == "a":
                ax.annotate("", (-3.3, -3.6), (0, -3.6), arrowprops=dict(arrowstyle="<->", lw=3))
                ax.text(-1.65, -3.45, "≈ 3.3 km", ha="center", va="bottom", fontsize=22, weight="bold")
                lines = ["Pairs ≈ 3.3 km apart", "Within a pair ≈ 90 m apart\n(drawn wider here)",
                         "Left spot leads by ≈ 2.5 km", "RGT runs through pair 2"]
            elif step == "b":
                lines = ["Strong : weak energy ≈ 4 : 1", "One strong + one weak\nbeam in each pair",
                         "Big orange = strong\nsmall blue = weak"]
            else:
                lines = ["gt1l … gt3r name the\nposition on the ground", "Forward: left beams weak,\nright beams strong",
                         "Spot numbers run\nright to left (1 → 6)"]
            for i, t in enumerate(lines):
                tx.text(0.0, 0.92 - i * 0.22, t, fontsize=24, va="top", transform=tx.transAxes)
        save(fig, "beams_and_yaw", "schematic; geometry from the ATL03 v007 user guide (Fig. 4) and ATL07 guide; not to scale",
             step=step)
    _beams_real()


def _beams_real():
    beams_, meta, box_ = load_granule(DEMO_GRANULE)
    sc = int(np.load(CACHE / "atl06" / f"{DEMO_GRANULE}.npz")["sc_orient"][0])
    orient = BWD if sc == 0 else FWD
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3413", always_xy=True)
    latc = (box_[1] + box_[3]) / 2
    pts = {}
    for b, v in beams_.items():
        sel = np.abs(v["lat"] - latc) < 0.12
        x, y = tr.transform(v["lon"][sel], v["lat"][sel])
        pts[b] = np.c_[x, y]
    # rotate so the gt2l track runs up the page
    c = pts["gt2l"]
    d = np.polyfit(c[:, 1], c[:, 0], 1)[0]
    ang = np.arctan2(1.0, d)
    rot = np.array([[np.sin(ang), -np.cos(ang)], [np.cos(ang), np.sin(ang)]])
    x0, y0 = np.median(c, axis=0)
    loc = {b: (p - [x0, y0]) @ rot.T for b, p in pts.items()}
    cross = {b: float(np.median(p[np.abs(p[:, 1]) < 1000, 0])) for b, p in loc.items()}
    flip = 1 if cross["gt1l"] < cross["gt3r"] else -1
    loc = {b: p * [flip, 1] for b, p in loc.items()}
    cross = {b: v * flip for b, v in cross.items()}
    pc = [(cross[f"gt{k}l"] + cross[f"gt{k}r"]) / 2 for k in (1, 2, 3)]
    within = [abs(cross[f"gt{k}r"] - cross[f"gt{k}l"]) for k in (1, 2, 3)]
    fig = new_fig()
    fig.suptitle("The real six tracks near the box", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes([0.07, 0.6, 0.88, 0.26])
    for b in BEAMS:
        p = loc[b]
        strong = orient[b][1] == "S"
        ax.plot(p[:, 0] / 1e3, p[:, 1] / 1e3, ".", ms=6 if strong else 4, color=OI["orange"] if strong else OI["sky"])
    for k in range(2):
        ym = 1.6
        ax.annotate("", (pc[k + 1] / 1e3, ym), (pc[k] / 1e3, ym), arrowprops=dict(arrowstyle="<->", lw=3))
        ax.text((pc[k] + pc[k + 1]) / 2e3, ym + 0.25, f"{abs(pc[k + 1] - pc[k]) / 1e3:.2f} km", ha="center",
                fontsize=24, weight="bold")
    for k in range(3):
        ax.text(pc[k] / 1e3 + 0.12, -1.9, f"pair {k + 1}", ha="left", fontsize=22, weight="bold")
    ax.set_xlim(-4.2, 4.2); ax.set_ylim(-2.4, 2.6)
    ax.set_xlabel("cross-track (km)", labelpad=2); ax.set_ylabel("along (km)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    # zooms on each pair
    for k in range(3):
        zx = fig.add_axes([0.07 + k * 0.31, 0.08, 0.25, 0.27])
        for b in (f"gt{k + 1}l", f"gt{k + 1}r"):
            p = loc[b]
            strong = orient[b][1] == "S"
            near = np.abs(p[:, 1]) < 300
            zx.plot((p[near, 0] - pc[k]), p[near, 1], "o", ms=7 if strong else 5,
                    color=OI["orange"] if strong else OI["sky"], mec="black", mew=0.5)
            zx.text(cross[b] - pc[k], 330, b, ha="center", fontsize=20, weight="bold", family="monospace")
        zx.annotate("", (cross[f"gt{k + 1}r"] - pc[k], 0), (cross[f"gt{k + 1}l"] - pc[k], 0),
                    arrowprops=dict(arrowstyle="<->", lw=2.5))
        zx.text(0, 40, f"{within[k]:.0f} m", ha="center", va="bottom", fontsize=22, weight="bold",
                bbox=dict(fc="white", ec="none", pad=1))
        zx.set_xlim(-110, 110); zx.set_ylim(-300, 300)
        zx.set_xticks([-100, 0, 100]); zx.set_yticks([])
        zx.tick_params(labelsize=18)
        for s in ("top", "right", "left"):
            zx.spines[s].set_visible(False)
    fig.text(0.5, 0.42, f"zoom on each pair (m).  sc_orient = {sc} ({'backward' if sc == 0 else 'forward'}): "
             f"{'left' if sc == 0 else 'right'} beams strong (orange)", ha="center", fontsize=20)
    print("06e cross-track (m):", {b: round(v) for b, v in cross.items()}, "pairs", [round(p) for p in pc],
          "within", [round(w) for w in within])
    save(fig, "beams_and_yaw", f"real: ATL06 v007 {DEMO_GRANULE[6:14]} RGT 0338 at the box; rotated so the track runs up",
         step="e")


# ---------------------------------------------------------------- 07: real filenames
def filenames():
    order = ["ATL03", "ATL06", "ATL08", "ATL24", "ATL07", "ATL10", "ATL12", "ATL13"]
    names = {}
    for p in order:
        d = json.loads((CMR / f"aoi_{p}.json").read_text())
        g = sorted(d["granules"], key=lambda g: g["temporal"]["RangeDateTime"]["BeginningDateTime"])[0]
        names[p] = g["name"].split(".h5")[0] + ".h5"
    fig = new_fig()
    fig.suptitle("Same pass, eight filenames", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    cw = 0.01535  # monospace char width (axes fraction) at fontsize 29
    col = dict(dt=OI["sky"], rgt=OI["orange"], cyc=OI["green"], reg=OI["red"], ver=OI["purple"], hemi=OI["blue"])
    x0 = 0.04

    def draw(y, name):
        prod, rest = name.split("_", 1)
        segs = []
        if "-" in prod:
            segs += [(prod[:5], "black"), (prod[5:], col["hemi"])]
        else:
            segs += [(prod, "black")]
        parts = rest[:-3].split("_")
        segs += [("_", "black"), (parts[0], col["dt"]), ("_", "black"), (parts[1][:4], col["rgt"]),
                 (parts[1][4:6], col["cyc"]), (parts[1][6:], col["reg"])]
        for v in parts[2:]:
            segs += [("_", "black"), (v, col["ver"])]
        segs += [(".h5", "black")]
        x = x0
        for t, c in segs:
            ax.text(x, y, t, fontsize=29, family="monospace", color=c, weight="bold", va="center")
            x += cw * len(t)
    ys = np.linspace(0.76, 0.2, len(order))
    for p, y in zip(order, ys):
        draw(y, names[p])
    notes = [(ys[0], ys[3], "region 03 of 14\n(1/14 orbit);\nATL24 adds its\nown version"), (ys[4], ys[5], "-01 = north;\nregion always 01\n(half orbit)"),
             (ys[6], ys[7], "region always 01;\nRGT = first of\nfour orbits")]
    for ya, yb, t in notes:
        ax.plot([0.775, 0.775], [yb - 0.02, ya + 0.02], color="black", lw=3)
        ax.text(0.79, (ya + yb) / 2, t, fontsize=21, va="center")
    key = [("date + start time", col["dt"]), ("RGT", col["rgt"]), ("cycle", col["cyc"]), ("region", col["reg"]),
           ("version_revision", col["ver"]), ("hemisphere", col["hemi"])]
    x = x0
    for t, c in key:
        ax.text(x, 0.86, t, fontsize=21, color=c, weight="bold", va="center")
        x += 0.0122 * len(t) + 0.03
    save(fig, "filenames_per_product", "real: CMR granule names for the 2023-01-11 pass over the box; v007 (ATL24 v003)")


# ---------------------------------------------------------------- 08: file hierarchy
def hierarchy():
    rec = {p: json.loads((STRUCT / f"{p}.json").read_text()) for p in
           ["ATL03", "ATL06", "ATL07", "ATL08", "ATL10", "ATL12", "ATL13", "ATL24"]}
    a6 = rec["ATL06"]
    gname = a6["granule"]
    lis = a6["beam_tree"]["land_ice_segments/"]
    nrows = lis["h_li"]["shape"][0]
    chunk = lis["h_li"]["chunks"][0]
    for step in "abcd":
        fig = new_fig()
        fig.suptitle("Inside one granule file", fontsize=34, weight="bold", y=0.96)
        ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
        box(ax, 0.02, 0.45, 0.11, 0.1, "ATL06\nproduct", OI["orange"], fs=24, weight="bold")
        box(ax, 0.16, 0.42, 0.21, 0.16, "one granule (.h5)\nRGT 0338, cycle 18,\nregion 03", LIGHT_OR, fs=22)
        ax.text(0.2, 0.33, gname, ha="center", fontsize=18, family="monospace")
        arrow(ax, 0.13, 0.5, 0.17, 0.5)
        if step >= "b":
            ys = np.linspace(0.8, 0.2, 6)
            for b, y in zip(BEAMS, ys):
                hl = b == "gt1l" and step >= "c"
                box(ax, 0.43, y - 0.035, 0.09, 0.07, b, OI["sky"] if hl else "white", ec=OI["blue"], fs=22, weight="bold")
                ax.annotate("", (0.43, y), (0.37, 0.5), xycoords="axes fraction", arrowprops=ARROW | dict(lw=2))
            ax.text(0.475, 0.08, "+ orbit_info, ancillary_data,\nMETADATA, …", ha="center", fontsize=18, color="#555555")
        if step >= "c":
            groups = [("land_ice_segments/", 0.8), ("segment_quality/", 0.62), ("residual_histogram/", 0.44)]
            for g, y in groups:
                hl = g.startswith("land") and step == "d"
                box(ax, 0.58, y - 0.035, 0.18, 0.07, g, OI["sky"] if hl else "white", ec=OI["blue"], fs=20)
                ax.annotate("", (0.58, y), (0.52, 0.8), xycoords="axes fraction", arrowprops=ARROW | dict(lw=2))
        if step == "d":
            arrs = ["latitude", "longitude", "h_li", "delta_time", "segment_id", "… 4 more, 5 subgroups"]
            for i, a_ in enumerate(arrs):
                y = 0.86 - i * 0.075
                if not a_.startswith("…"):
                    ax.add_patch(Rectangle((0.8, y - 0.02), 0.035, 0.04, fc=OI["orange"], ec="black", lw=1.5,
                                           transform=ax.transAxes))
                ax.text(0.842, y, a_, fontsize=19, family="monospace", va="center")
            ax.annotate("", (0.8, 0.83), (0.76, 0.8), xycoords="axes fraction", arrowprops=ARROW | dict(lw=2))
            ax.text(0.8, 0.35, f"each a 1-D array:\n{nrows:,} rows\n(chunks of {chunk:,})\nrow = a segment\nwith valid data",
                    fontsize=21, va="center")
        save(fig, "file_hierarchy", f"real: group layout of {gname[:-3]} (gt1l)", step=step)
    _hierarchy_table(rec)


def _hierarchy_table(rec):
    rows = [("ATL03", "heights/", "photons"), ("ATL03", "geolocation/", "~20 m segments"),
            ("ATL06", "land_ice_segments/", "40 m segments (valid only)"), ("ATL08", "land_segments/", "100 m segments"),
            ("ATL07", "sea_ice_segments/", "~150-photon segments"), ("ATL10", "freeboard_segment/", "ATL07 segments kept"),
            ("ATL12", "ssh_segments/", "400–7,000 m segments"), ("ATL13", "(arrays directly under gt1l)", "short water segments"),
            ("ATL24", "(arrays directly under gt1l)", "classified photons")]
    fig = new_fig()
    fig.suptitle("Same path, different things in each product", fontsize=34, weight="bold", y=0.96)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    hdr_y = 0.86
    for x, t, ha in [(0.04, "product", "left"), (0.15, "gt1l/ …", "left"), (0.63, "rows in this granule", "right"),
                     (0.67, "one row is …", "left")]:
        ax.text(x, hdr_y, t, fontsize=24, weight="bold", ha=ha)
    for i, (p, g, meaning) in enumerate(rows):
        y = 0.78 - i * 0.075
        t = rec[p]["beam_tree"]
        if g.startswith("("):
            n = next(v["shape"][0] for k, v in t.items() if not k.endswith("/"))
        else:
            sub = t[g]
            n = next(v["shape"][0] for v in sub.values() if isinstance(v, dict) and "shape" in v and len(v["shape"]) == 1)
        if i % 2 == 0:
            ax.add_patch(Rectangle((0.03, y - 0.035), 0.94, 0.07, fc="#f2f2f2", ec="none", transform=ax.transAxes))
        ax.text(0.04, y, p, fontsize=24, weight="bold", va="center")
        ax.text(0.15, y, g, fontsize=22, family="monospace", va="center", color=OI["blue"] if not g.startswith("(") else OI["red"])
        ax.text(0.63, y, f"{n:,}", fontsize=24, va="center", ha="right", family="monospace")
        ax.text(0.67, y, meaning, fontsize=22, va="center")
    ax.text(0.5, 0.06, "Granules differ in extent: ATL07/10 cover half an orbit, ATL12/13 four orbits",
            ha="center", fontsize=20, color="#555555")
    save(fig, "file_hierarchy", "real: gt1l of one granule per product, 2023-01-11 pass (ATL12/13: the granule holding it)",
         step="e")


# ---------------------------------------------------------------- 11: segment definitions
def segments():
    L = 200
    rows = ["ATL03", "ATL06", "ATL08", "ATL07", "ATL10", "ATL13", "ATL12", "ATL24"]
    notes = {"ATL03": "~20 m geolocation segments", "ATL06": "40 m, every 20 m (50% overlap)",
             "ATL08": "100 m (+ 20 m values)", "ATL07": "~150 signal photons;\nreal: overlapping, 13–19 m",
             "ATL10": "ATL07 segments kept,\nplus leads", "ATL13": "≥ ~100 signal photons:\n~30 m to several 100 m",
             "ATL12": "one segment = 400–7,000 m\n(8,000 photons); 10 m bins", "ATL24": "per photon: no segments"}
    s7 = np.load(STRUCT / "atl07_seglen.npz")
    cx = s7["seg_dist_x"] - s7["seg_dist_x"][0] + s7["length"][0] / 2 + 2
    ln = s7["length"]
    rng = np.random.default_rng(3)
    y = {r: len(rows) - 1 - i for i, r in enumerate(rows)}
    for k in range(1, len(rows) + 1):
        shown = rows[:k]
        step = "abcdefgh"[k - 1]
        fig = new_fig()
        fig.suptitle("Each product cuts the same track differently", fontsize=34, weight="bold", y=0.965)
        ax = fig.add_axes([0.13, 0.14, 0.55, 0.76])
        if "ATL03" in shown:
            for s in range(0, L, 20):
                ax.add_patch(Rectangle((s, y["ATL03"] - 0.3), 20, 0.6, fc=OI["sky"] if (s // 20) % 2 else "white", ec="black", lw=2))
        if "ATL06" in shown:
            for j, s in enumerate(range(0, L - 20, 20)):
                off = 0.18 if j % 2 else -0.18
                ax.add_patch(Rectangle((s, y["ATL06"] + off - 0.12), 40, 0.24, fc=OI["orange"], ec="black", lw=2, alpha=0.85))
        if "ATL08" in shown:
            for s in range(0, L, 100):
                ax.add_patch(Rectangle((s, y["ATL08"] - 0.02), 100, 0.34, fc=OI["green"], ec="black", lw=2.5))
            for s in range(0, L, 20):
                ax.add_patch(Rectangle((s, y["ATL08"] - 0.34), 20, 0.24, fc="#b7e4d6", ec="black", lw=1.5))
        if "ATL07" in shown:
            j = 0
            for c, l_ in zip(cx, ln):
                if c - l_ / 2 > L:
                    break
                off = (0.18, -0.18)[j % 2]
                ax.add_patch(Rectangle((c - l_ / 2, y["ATL07"] + off - 0.12), l_, 0.24, fc=OI["purple"], ec="black", lw=1.5, alpha=0.85))
                j += 1
        if "ATL10" in shown:
            j = 0
            for c, l_ in zip(cx, ln):
                if c - l_ / 2 > L:
                    break
                if j % 5 != 3:  # illustrative: not every ATL07 segment becomes a freeboard segment
                    off = (0.18, -0.18)[j % 2]
                    lead = j in (10, 11)
                    ax.add_patch(Rectangle((c - l_ / 2, y["ATL10"] + off - 0.12), l_, 0.24,
                                           fc=OI["blue"] if lead else "#e2c6db", ec="black", lw=1.5))
                j += 1
        if "ATL13" in shown:
            e = np.cumsum([0, 42, 78, 35, 45])
            for a_, b_ in zip(e[:-1], e[1:]):
                ax.add_patch(Rectangle((a_, y["ATL13"] - 0.3), b_ - a_, 0.6, fc=OI["yellow"], ec="black", lw=2))
        if "ATL12" in shown:
            ax.add_patch(Rectangle((0, y["ATL12"] - 0.3), L, 0.6, fc="#cfe3f1", ec="black", lw=2, clip_on=True))
            for s in range(0, L + 1, 10):
                ax.plot([s, s], [y["ATL12"] - 0.3, y["ATL12"] + 0.3], color=OI["blue"], lw=1.5)
            ax.annotate("", (L + 9, y["ATL12"]), (L - 2, y["ATL12"]), annotation_clip=False,
                        arrowprops=dict(arrowstyle="-|>", lw=3, color="black", mutation_scale=22))
        if "ATL24" in shown:
            xs = np.sort(rng.uniform(0, L, 90))
            ax.scatter(xs, y["ATL24"] + rng.uniform(-0.25, 0.25, xs.size), s=45, c=OI["blue"], edgecolors="black", linewidths=0.6)
        ax.set_xlim(0, L); ax.set_ylim(-0.6, len(rows) - 0.4)
        ax.set_yticks([y[r] for r in rows])
        ax.set_yticklabels([r if r in shown else "" for r in rows], fontsize=24, weight="bold")
        ax.set_xlabel("along-track distance (m)")
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.tick_params(axis="y", length=0)
        for r in shown:
            ax.text(L + 12, y[r], notes[r], fontsize=19, va="center", clip_on=False)
        tag = "schematic from v007 user guides (ATL24 v003); ATL07: real lengths from one granule"
        save(fig, "segment_definitions", tag, step=step)


# ---------------------------------------------------------------- 15: the three hops
def rgt_segment_estimate(rgt=338):
    """segment_id range for the AOI from the published RGT line alone: distance from the ascending
    equator crossing / 20 m (cache/rgt/rgts.npz from fetch_rgt.py)."""
    from pyproj import Geod
    d = np.load(CACHE / "rgt" / "rgts.npz")
    m = d["line_rgt"] == rgt
    lon, lat = d["line_lon"][m].astype(float), d["line_lat"][m].astype(float)
    geod = Geod(ellps="WGS84")
    _, _, dist = geod.inv(lon[:-1], lat[:-1], lon[1:], lat[1:])
    cum = np.r_[0, np.cumsum(dist)]
    cum += dist[0] * lat[0] / (lat[1] - lat[0])  # extrapolate back to the equator
    asc = np.arange(lat.size) <= np.argmax(lat)
    box_ = aoi()
    return [float(np.interp(la, lat[asc], cum[asc]) / 20.0) for la in (box_[1], box_[3])]


def three_hops():
    beams_, meta, box_ = load_granule(DEMO_GRANULE)
    seg = np.concatenate([v["seg"][v["inbox"]] for v in beams_.values()])
    first_rows = {b: int(np.flatnonzero(v["inbox"])[0]) for b, v in beams_.items() if v["inbox"].any()}
    s0, s1 = int(seg.min()), int(seg.max())
    e0, e1 = rgt_segment_estimate()
    print(f"15: RGT-geometry estimate {e0:,.0f}-{e1:,.0f}; file {s0:,}-{s1:,}; offset {(e0 - s0) * 20 / 1e3:.1f} km")
    xs = [0.03, 0.36, 0.69]
    W, H = 0.28, 0.3
    heads = ["1. box → RGT, segment_ids", "2. RGT + cycle → granule", "3. segment_id → rows"]
    bodies = [f"RGT 0338\n÷ 20 m: {round(e0, -1):,.0f}–{round(e1, -1):,.0f}\nfile: {s0:,}–{s1:,}", f"cycle 19, region 03\n\n{DEMO_GRANULE[:20]}…",
              "first row in the box:\n" + " / ".join(f"{first_rows[b]:,}" for b in ("gt1l", "gt2l", "gt3l")) + "\n(pairs 1 / 2 / 3)"]
    needs = ["public RGT geometry: no file,\nbut segments average 20.04 m,\nso ÷ 20 m is ~17 km off here", "CMR search or the filename:\nno file opened",
             "the file itself:\nread lat/lon (or segment_quality)"]
    for k, step in enumerate("abc"):
        fig = new_fig()
        fig.suptitle("Finding the rows for a box takes three hops", fontsize=34, weight="bold", y=0.96)
        ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
        for i in range(k + 1):
            last = i == 2
            ax.text(xs[i] + W / 2, 0.8, heads[i], ha="center", fontsize=22, weight="bold")
            box(ax, xs[i], 0.42, W, H, bodies[i], OI["orange"] if last else LIGHT_OR, fs=22,
                ec=OI["red"] if last else "black", lw=4 if last else 2.5)
            ax.text(xs[i] + W / 2, 0.33, needs[i], ha="center", va="top", fontsize=21,
                    color=OI["red"] if last else "black", weight="bold" if last else "normal")
            if i:
                arrow(ax, xs[i] - 0.05, 0.57, xs[i], 0.57)
        if step == "c":
            ax.text(0.5, 0.12, "Hops 1 and 2 are arithmetic or metadata.\nHop 3 depends on the contents: rows exist only where data was found.",
                    ha="center", va="center", fontsize=22)
        save(fig, "three_hop_lookup", f"real: RGT 0338 line (cycle 19 KML), ATL06 v007 {DEMO_GRANULE[6:14]} rows in the box", step=step)


# ---------------------------------------------------------------- 27b: full summary
def summary_full():
    rows = [("10", "Photons are intermittent", "Granule footprint ≠ data footprint"),
            ("11", "Segments differ per product", "Joins need per-product segment logic"),
            ("12", "Same segment, different ground", "Time series need spatial matching"),
            ("13", "Segments overlap", "One point → several rows"),
            ("14", "Arrays are sparse, with fill", "Row number ≠ position"),
            ("15", "No lon/lat → row lookup", "Must open files to find rows"),
            ("16", "Granules span huge areas", "A hit means a big read"),
            ("17", "Granule extent differs by product", "Same RGT + cycle ≠ same area"),
            ("18", "Tracks pile up near the poles", "Polar queries fan out")]
    fig = new_fig()
    fig.suptitle("Each issue, and what it does to search", fontsize=34, weight="bold", y=0.975)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.text(0.27, 0.865, "Data organization", ha="center", fontsize=26, weight="bold")
    ax.text(0.76, 0.865, "Consequence for search", ha="center", fontsize=26, weight="bold")
    for i, (n, a_, b_) in enumerate(rows):
        y = 0.77 - i * 0.084
        ax.text(0.035, y + 0.034, n, ha="center", va="center", fontsize=20, color="#555555")
        box(ax, 0.06, y, 0.42, 0.07, a_, "#fde9c9", fs=22)
        ax.annotate("", (0.545, y + 0.035), (0.49, y + 0.035), arrowprops=dict(arrowstyle="-|>", lw=3.5, color="black"),
                    xycoords="axes fraction")
        box(ax, 0.555, y, 0.415, 0.07, b_, "#d4e7f5", fs=22)
    ax.text(0.035, 0.865, "fig", ha="center", fontsize=18, color="#555555")
    save(fig, "summary", step="b")


# ---------------------------------------------------------------- 28: what an index bridges
def index_bridge():
    beams_, meta, box_ = load_granule(DEMO_GRANULE)
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3413", always_xy=True)
    bx0, by0 = tr.transform(box_[0], box_[1]); bx1, by1 = tr.transform(box_[2], box_[3])
    cxm, cym = (bx0 + bx1) / 2, (by0 + by1) / 2
    cell = 4000.0
    fig = new_fig()
    fig.suptitle("What a spatial index has to bridge", fontsize=34, weight="bold", y=0.96)
    # right: 2-D cells with the real tracks
    ax = fig.add_axes([0.58, 0.14, 0.4, 0.62])
    half = 12000
    gx = np.arange(np.floor((cxm - half) / cell) * cell, cxm + half + cell, cell)
    gy = np.arange(np.floor((cym - half) / cell) * cell, cym + half + cell, cell)
    for x in gx:
        ax.axvline((x - cxm) / 1e3, color="#bbbbbb", lw=1.5)
    for y in gy:
        ax.axhline((y - cym) / 1e3, color="#bbbbbb", lw=1.5)
    table = []
    for b, col in zip(["gt1l", "gt2l", "gt3l"], [OI["blue"], OI["red"], OI["green"]]):
        v = beams_[b]
        x, y = tr.transform(v["lon"], v["lat"])
        near = (np.abs(x - cxm) < half) & (np.abs(y - cym) < half)
        ax.plot((x[near] - cxm) / 1e3, (y[near] - cym) / 1e3, ".", ms=4, color=col)
        top = np.argmax(y[near])
        ax.text((x[near][top] - cxm) / 1e3, half / 1e3 + 0.4, b, ha="center", fontsize=18, family="monospace", weight="bold")
        idx = np.flatnonzero(near)
        ci = np.floor(x[idx] / cell).astype(int); cj = np.floor(y[idx] / cell).astype(int)
        key = ci * 100000 + cj
        brk = np.flatnonzero(np.diff(key)) + 1
        for seg_ in np.split(np.arange(idx.size), brk):
            table.append((b, int(ci[seg_[0]]), int(cj[seg_[0]]), int(idx[seg_[0]]), int(idx[seg_[-1]])))
    hl = sorted({(t[1], t[2]) for t in table if t[0] == "gt2l"})[len({(t[1], t[2]) for t in table if t[0] == "gt2l"}) // 2]
    ax.add_patch(Rectangle(((hl[0] * cell - cxm) / 1e3, (hl[1] * cell - cym) / 1e3), cell / 1e3, cell / 1e3,
                           fc=OI["yellow"], ec="black", lw=3, alpha=0.6, zorder=0))
    ax.set_xlim(-half / 1e3, half / 1e3); ax.set_ylim(-half / 1e3, half / 1e3); ax.set_aspect("equal")
    ax.set_title("2-D cells (any grid or DGGS)", fontsize=26, pad=32)
    ax.set_xlabel("km"); ax.tick_params(labelsize=18)
    # left: 1-D references
    lx = fig.add_axes([0.03, 0.12, 0.5, 0.72]); lx.axis("off")
    lx.text(0.0, 0.97, "1-D along-track references", fontsize=26, weight="bold", va="top", transform=lx.transAxes)
    lx.text(0.0, 0.86, "(granule, beam, row range)", fontsize=22, family="monospace", va="top", transform=lx.transAxes)
    hits = [t for t in table if (t[1], t[2]) == hl]
    lx.text(0.0, 0.7, "The yellow cell holds:", fontsize=22, va="top", transform=lx.transAxes)
    for i, (b, _, _, r0, r1) in enumerate(hits[:4]):
        lx.text(0.03, 0.6 - i * 0.09, f"{DEMO_GRANULE[6:14]}  {b}  rows {r0:,}–{r1:,}", fontsize=21, family="monospace",
                va="top", transform=lx.transAxes)
    lx.text(0.0, 0.18, "× every granule, beam and product,\nboth directions: cell → rows and row → cell",
            fontsize=22, va="top", transform=lx.transAxes)
    fig.text(0.515, 0.5, "⇄", fontsize=60, ha="center", va="center")
    save(fig, "index_bridge", f"real tracks: ATL06 v007 {DEMO_GRANULE[6:14]}, 4 km EPSG:3413 cells for illustration")


FIGURES = [derivation, beams, filenames, hierarchy, segments, three_hops, summary_full, index_bridge]

if __name__ == "__main__":
    for f in FIGURES:
        f()
