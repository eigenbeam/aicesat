# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["earthaccess>=0.18", "h5py>=3.12", "numpy>=1.26"]
# ///
"""ATL08 rows for the demo pass (2023-04-12, RGT 0338, cycle 19, region 03), all six beams.

Reads gtx/land_segments/{segment_id_beg, segment_id_end, latitude, longitude} and
gtx/land_segments/terrain/h_te_best_fit, plus each variable's _FillValue.

    EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/fetch_atl08_presence.py
Output: ../cache/atl08/<granule>.npz and <granule>.json
"""
import json
from pathlib import Path

import earthaccess
import h5py
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cache" / "atl08"
OUT.mkdir(parents=True, exist_ok=True)
NAME = "ATL08_20230412120800_03381903_007_01.h5"
BEAMS = ["gt1l", "gt1r", "gt2l", "gt2r", "gt3l", "gt3r"]
VARS = ["segment_id_beg", "segment_id_end", "latitude", "longitude", "terrain/h_te_best_fit"]


def main():
    earthaccess.login(strategy="environment")
    res = earthaccess.search_data(short_name="ATL08", version="007", provider="NSIDC_CPRD", granule_name=NAME)
    assert len(res) == 1, len(res)
    out, meta = {}, {"name": NAME, "beams": {}, "fill": {}}
    with h5py.File(earthaccess.open(res)[0], "r") as h:
        out["sc_orient"] = h["orbit_info/sc_orient"][:]
        tot = 0
        for b in BEAMS:
            g = f"{b}/land_segments"
            if g not in h:
                meta["beams"][b] = {"rows": 0}
                continue
            for v in VARS:
                ds = h[f"{g}/{v}"]
                out[f"{b}_{v.split('/')[-1]}"] = ds[:]
                tot += ds.id.get_storage_size()
                if "_FillValue" in ds.attrs:
                    meta["fill"][v] = float(ds.attrs["_FillValue"])
            meta["beams"][b] = {"rows": int(out[f"{b}_segment_id_beg"].size),
                                "beam_type": h[b].attrs.get("atlas_beam_type", b"").decode()}
        meta["bytes_read"] = int(tot)
        meta["h_te_best_fit_attrs"] = {k: (v.decode() if isinstance(v, bytes) else str(v))
                                       for k, v in h[f"gt1l/land_segments/terrain/h_te_best_fit"].attrs.items()
                                       if k in ("long_name", "description", "units", "_FillValue")}
    out["meta"] = np.array(json.dumps(meta))
    np.savez_compressed(OUT / f"{NAME}.npz", **out)
    (OUT / f"{NAME}.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
