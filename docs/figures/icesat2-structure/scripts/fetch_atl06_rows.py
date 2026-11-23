# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["earthaccess>=0.18", "h5py>=3.12", "numpy>=1.26"]
# ///
"""Read only the ATL06 arrays needed to find which rows of each granule fall inside the AOI.

For every ATL06 granule that CMR returns for the AOI (see fetch_cmr.py), read per beam
  land_ice_segments/{latitude, longitude, segment_id, atl06_quality_summary}
plus orbit_info/sc_orient, and record the compressed on-disk size of the latitude and
longitude datasets (the bytes you must fetch just to locate the AOI rows).

Auth: EARTHDATA_TOKEN in the environment, e.g.
    EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/fetch_atl06_rows.py
Output: ../cache/atl06/<granule>.npz and ../cache/atl06/summary.json
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import earthaccess
import h5py
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cache" / "atl06"
OUT.mkdir(parents=True, exist_ok=True)
BEAMS = ["gt1l", "gt1r", "gt2l", "gt2r", "gt3l", "gt3r"]
VARS = ["latitude", "longitude", "segment_id", "atl06_quality_summary"]


def read_one(gran, fobj):
    name = gran["meta"]["native-id"]
    dest = OUT / f"{name}.npz"
    if dest.exists():
        return name, json.loads(str(np.load(dest)["meta"]))
    t0 = time.time()
    out, meta = {}, {"name": name, "beams": {}}
    with h5py.File(fobj, "r") as h:
        out["sc_orient"] = h["orbit_info/sc_orient"][:]
        meta["file_bytes"] = None
        scan = 0
        for b in BEAMS:
            g = f"{b}/land_ice_segments"
            if g not in h:
                meta["beams"][b] = {"rows": 0, "latlon_bytes": 0}
                continue
            for v in VARS:
                out[f"{b}_{v}"] = h[f"{g}/{v}"][:]
            nb = sum(h[f"{g}/{v}"].id.get_storage_size() for v in ("latitude", "longitude"))
            scan += nb
            meta["beams"][b] = {"rows": int(out[f"{b}_latitude"].size), "latlon_bytes": int(nb)}
        meta["latlon_bytes"] = int(scan)
    meta["seconds"] = round(time.time() - t0, 1)
    out["meta"] = np.array(json.dumps(meta))
    np.savez_compressed(dest, **out)
    return name, meta


def main():
    aoi = json.loads((ROOT / "cache" / "cmr" / "aoi_ATL06.json").read_text())
    earthaccess.login(strategy="environment")
    lon0, lat0, lon1, lat1 = aoi["aoi"]
    t0, t1 = aoi["temporal"].split(",")
    res = earthaccess.search_data(short_name="ATL06", version=aoi["collection"]["version"], provider="NSIDC_CPRD",
                                  bounding_box=(lon0, lat0, lon1, lat1), temporal=(t0, t1))
    print(len(res), "granules from earthaccess (CMR said", len(aoi["granules"]), ")")
    files = earthaccess.open(res)
    with ThreadPoolExecutor(6) as ex:
        results = list(ex.map(lambda gf: read_one(*gf), zip(res, files)))
    summary = {n: m for n, m in results}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    tot = sum(m["latlon_bytes"] for m in summary.values())
    print(f"done: {len(summary)} granules, lat/lon on-disk bytes {tot/1e6:.1f} MB")


if __name__ == "__main__":
    main()
