"""Shared style, paths and helpers for every figure module.

A figure function builds a matplotlib figure and calls save(fig, slug, tag, step).
make_figures.py sets the sink, which gives the figure its talk-order number
(out/figNN<step>_<slug>.png/.svg) and adds it to the PDFs. Run a figure module
on its own and save() writes previews to cache/preview/ instead.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
CMR = CACHE / "cmr"
ATL06 = CACHE / "atl06"
OUT = ROOT / "out"
PREVIEW = CACHE / "preview"

# Okabe-Ito (colorblind-safe)
OI = dict(orange="#E69F00", sky="#56B4E9", green="#009E73", yellow="#F0E442",
          blue="#0072B2", red="#D55E00", purple="#CC79A7", black="#000000", grey="#8C8C8C")
plt.rcParams.update({
    "font.size": 22, "axes.titlesize": 30, "axes.labelsize": 24, "xtick.labelsize": 20,
    "ytick.labelsize": 20, "legend.fontsize": 20, "lines.linewidth": 3, "axes.linewidth": 2,
    "font.family": "DejaVu Sans", "svg.fonttype": "none",
})

BEAMS = ["gt1l", "gt1r", "gt2l", "gt2r", "gt3l", "gt3r"]
BEAM_COL = [OI["blue"], OI["sky"], OI["red"], OI["orange"], OI["green"], OI["purple"]]
DEMO_GRANULE = "ATL06_20230412120800_03381903_007_01.h5"

_SINK = None


def set_sink(fn):
    global _SINK
    _SINK = fn


def new_fig():
    return plt.figure(figsize=(16, 9), dpi=120)  # 1920x1080


def save(fig, slug, tag=None, step=""):
    """Hand a finished figure to the deck. step = "a", "b", ... for a build sequence."""
    if tag:
        fig.text(0.995, 0.01, tag, ha="right", va="bottom", fontsize=18, color=OI["grey"], style="italic")
    if _SINK is None:
        PREVIEW.mkdir(parents=True, exist_ok=True)
        fig.savefig(PREVIEW / f"{slug}{'_' + step if step else ''}.png", dpi=120)
        plt.close(fig)
        return
    _SINK(fig, slug, step)


def box(ax, x, y, w, h, text, fc, ec="black", fs=22, tc="black", lw=2.5, ls="-", weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.005,rounding_size=0.01",
                                fc=fc, ec=ec, lw=lw, ls=ls, transform=ax.transAxes))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc,
            transform=ax.transAxes, weight=weight)


def gran_polys(g):
    """CMR granule record -> list of (n, 2) lon/lat arrays."""
    geo = g["spatial"]["HorizontalSpatialDomain"]["Geometry"]
    return [np.array([(p["Longitude"], p["Latitude"]) for p in gp["Boundary"]["Points"]]) for gp in geo["GPolygons"]]


def aoi():
    """The talk's area of interest, (lon0, lat0, lon1, lat1)."""
    return json.loads((CMR / "aoi_ATL06.json").read_text())["aoi"]


def load_granule(name):
    """Cached ATL06 lat/lon/segment_id/quality per beam, with an in-AOI mask."""
    d = np.load(ATL06 / f"{name}.npz")
    box_ = aoi()
    beams = {}
    for b in BEAMS:
        if f"{b}_latitude" not in d:
            continue
        lat, lon = d[f"{b}_latitude"], d[f"{b}_longitude"]
        inbox = (lon >= box_[0]) & (lon <= box_[2]) & (lat >= box_[1]) & (lat <= box_[3])
        beams[b] = dict(lat=lat, lon=lon, seg=d[f"{b}_segment_id"], q=d[f"{b}_atl06_quality_summary"], inbox=inbox)
    return beams, json.loads(str(d["meta"])), box_


def coastlines(res="50m"):
    """Natural Earth coastlines (cache/ne/, v5.1.2) as a list of (n, 2) lon/lat arrays."""
    d = json.loads((CACHE / "ne" / f"ne_{res}_coastline.geojson").read_text())
    out = []
    for f in d["features"]:
        g = f["geometry"]
        parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        out.extend(np.asarray(p, dtype=float) for p in parts)
    return out


def plot_coast(ax, transformer=None, res="50m", scale=1.0, **kw):
    """Draw coastlines; transformer is a pyproj Transformer (always_xy) or None for lon/lat axes."""
    kw = {"color": "#555555", "lw": 1.2, "zorder": 1} | kw
    for c in coastlines(res):
        x, y = c[:, 0], c[:, 1]
        if transformer is not None:
            x, y = transformer.transform(x, y)
        ax.plot(np.asarray(x) / scale, np.asarray(y) / scale, **kw)
