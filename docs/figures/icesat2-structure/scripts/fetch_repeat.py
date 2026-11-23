# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["earthaccess>=0.18", "h5py>=3.12", "numpy>=1.26"]
# ///
"""Repeat passes of one RGT over a small site, ATL06 v007, whole mission: rows near the site only.

Sites:
  greenland (default)  RGT 0338 region 03 over the talk's AOI (Jakobshavn margin), every cycle.
  baltoro              RGT 1011 region 06 over Baltoro Glacier, Karakoram (35.68-35.78 N), 15 cycles
                       spread over the mission: the mid-latitude off-pointing case.

Per pair, read the left beam's full latitude array to find the rows within PAD degrees of
the AOI's latitude band (rows are aligned within a pair), then read only those rows of
  land_ice_segments/{latitude, longitude, segment_id, atl06_quality_summary,
                     ground_track/x_atc, ground_track/y_atc}
for both beams of the pair, plus orbit_info/sc_orient. h5py fetches only the chunks it touches.

    EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/fetch_repeat.py [--site=baltoro] [--dry-run]
Output: ../cache/repeat[/<site>]/<granule>.npz and summary.json
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import earthaccess
import h5py
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AOI = json.loads((ROOT / "cache" / "cmr" / "aoi_ATL06.json").read_text())["aoi"]
SITE = next((a.split("=")[1] for a in sys.argv if a.startswith("--site=")), "greenland")
SITES = {
    "greenland": dict(out=ROOT / "cache" / "repeat", pattern="ATL06_*_0338??03_007_*",  # RGT 0338, region 03
                      lat=(AOI[1], AOI[3]), cycles=None),
    "baltoro": dict(out=ROOT / "cache" / "repeat" / "baltoro", pattern="ATL06_*_1011??06_007_*",  # RGT 1011, region 06
                    lat=(35.68, 35.78), cycles={1, 2, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 24, 27, 30}),
}
OUT = SITES[SITE]["out"]
OUT.mkdir(parents=True, exist_ok=True)
BLOCK = 64 * 1024  # HTTP range-request size; earthaccess.open's 4 MB blocks fetch ~20x the chunk bytes here
PAD = 0.06  # degrees of latitude either side of the site (~6.7 km)
LAT0, LAT1 = SITES[SITE]["lat"][0] - PAD, SITES[SITE]["lat"][1] + PAD
PATTERN = SITES[SITE]["pattern"]
VARS = {"latitude": "latitude", "longitude": "longitude", "segment_id": "segment_id",
        "atl06_quality_summary": "atl06_quality_summary",
        "x_atc": "ground_track/x_atc", "y_atc": "ground_track/y_atc"}


def chunk_bytes(ds, i0, i1):
    """Stored bytes of the chunks of a 1-D dataset that rows [i0, i1) touch."""
    if ds.chunks is None:
        return ds.id.get_storage_size()
    c = ds.chunks[0]
    return sum(ds.id.get_chunk_info_by_coord((k,)).size for k in range((i0 // c) * c, i1, c))


def read_one(gran_ur, fobj):
    name = gran_ur.split(".h5")[0] + ".h5"
    dest = OUT / f"{name}.npz"
    if dest.exists():
        return name, json.loads(str(np.load(dest)["meta"]))
    t0 = time.time()
    out, meta = {}, {"name": name, "pairs": {}, "stored_bytes": 0}
    with h5py.File(fobj, "r") as h:
        out["sc_orient"] = h["orbit_info/sc_orient"][:]
        for pair in ("gt1", "gt2", "gt3"):
            beams = [b for b in (pair + "l", pair + "r") if f"{b}/land_ice_segments/latitude" in h]
            if not beams:
                continue
            lat_ds = h[f"{beams[0]}/land_ice_segments/latitude"]
            lat = lat_ds[:]
            meta["stored_bytes"] += lat_ds.id.get_storage_size()
            idx = np.nonzero((lat >= LAT0) & (lat <= LAT1))[0]
            if idx.size == 0:
                meta["pairs"][pair] = {"rows": 0}
                continue
            i0, i1 = int(idx.min()), int(idx.max()) + 1
            meta["pairs"][pair] = {"rows": i1 - i0, "row0": i0, "ref": beams[0]}
            for b in beams:
                g = h[f"{b}/land_ice_segments"]
                if g["latitude"].shape != lat_ds.shape:
                    raise RuntimeError(f"{name} {b}: rows not aligned with {beams[0]}")
                for k, path in VARS.items():
                    ds = g[path]
                    out[f"{b}_{k}"] = ds[i0:i1]
                    meta["stored_bytes"] += chunk_bytes(ds, i0, i1)
    meta["seconds"] = round(time.time() - t0, 1)
    req = getattr(getattr(fobj, "cache", None), "total_requested_bytes", None)
    meta["requested_bytes"] = req
    out["meta"] = np.array(json.dumps(meta))
    np.savez_compressed(dest, **out)
    return name, meta


_FS = None


def run(job):
    global _FS
    gran_ur, url = job
    if _FS is None:
        earthaccess.login(strategy="environment")
        _FS = earthaccess.get_fsspec_https_session()
    with _FS.open(url, mode="rb", block_size=BLOCK, cache_type="blockcache") as f:
        return read_one(gran_ur, f)


def main(dry=False, limit=None):
    earthaccess.login(strategy="environment")
    res = earthaccess.search_data(short_name="ATL06", version="007", provider="NSIDC_CPRD",
                                  granule_name=PATTERN)
    res = sorted(res, key=lambda g: g["umm"]["GranuleUR"])
    if SITES[SITE]["cycles"]:
        res = [g for g in res if int(g["umm"]["GranuleUR"].split("_")[2][4:6]) in SITES[SITE]["cycles"]]
    print(len(res), "granules for", SITE, PATTERN)
    if dry:
        for g in res:
            print(" ", g["umm"]["GranuleUR"])
        return
    if limit:
        res = res[:limit]
    # h5py holds a global lock, so threads serialize; use processes (each logs in from the environment).
    jobs = [(g["umm"]["GranuleUR"], next(u for u in g.data_links(access="external") if u.endswith(".h5")))
            for g in res]
    with ProcessPoolExecutor(6) as ex:
        results = list(ex.map(run, jobs))
    summary = {n: m for n, m in results}
    old = json.loads((OUT / "summary.json").read_text()) if (OUT / "summary.json").exists() else {}
    old.update(summary)
    (OUT / "summary.json").write_text(json.dumps(old, indent=1))
    sb = sum(m["stored_bytes"] for m in old.values())
    rq = [m.get("requested_bytes") for m in old.values()]
    rq_tot = sum(r for r in rq if r) if any(rq) else None
    print(f"done: {len(old)} granules; stored bytes of chunks touched {sb/1e6:.1f} MB;"
          f" bytes requested over HTTP {rq_tot/1e6 if rq_tot else float('nan'):.1f} MB")


if __name__ == "__main__":
    lim = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--limit=")), None)
    main(dry="--dry-run" in sys.argv, limit=lim)
