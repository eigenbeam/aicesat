# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["earthaccess>=0.18", "h5py>=3.12", "numpy>=1.26"]
# ///
"""Read land_ice_segments/delta_time (and h_li) for every beam of one ATL06 granule.

    EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/fetch_atl06_time.py [GRANULE_NAME]
Output: ../cache/atl06/<granule>_time.npz
"""
import sys
from pathlib import Path

import earthaccess
import h5py
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cache" / "atl06"
OUT.mkdir(parents=True, exist_ok=True)
BEAMS = ["gt1l", "gt1r", "gt2l", "gt2r", "gt3l", "gt3r"]
NAME = sys.argv[1] if len(sys.argv) > 1 else "ATL06_20230412120800_03381903_007_01.h5"

earthaccess.login(strategy="environment")
res = earthaccess.search_data(short_name="ATL06", version="007", provider="NSIDC_CPRD", granule_name=NAME)
assert len(res) == 1, f"expected 1 granule, got {len(res)}"
out = {}
with h5py.File(earthaccess.open(res)[0], "r") as h:
    for b in BEAMS:
        g = f"{b}/land_ice_segments"
        if g in h:
            out[f"{b}_delta_time"] = h[f"{g}/delta_time"][:]
            out[f"{b}_h_li"] = h[f"{g}/h_li"][:]
np.savez_compressed(OUT / f"{NAME}_time.npz", **out)
print("wrote", OUT / f"{NAME}_time.npz", {k: v.size for k, v in out.items()})
