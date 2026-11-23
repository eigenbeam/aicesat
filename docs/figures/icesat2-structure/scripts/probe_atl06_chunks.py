# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["earthaccess>=0.18", "h5py>=3.12"]
# ///
"""Print the HDF5 chunk layout of ATL06 land_ice_segments datasets (metadata only).
    EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/probe_atl06_chunks.py [GRANULE]"""
import json, sys
from pathlib import Path
import earthaccess, h5py
NAME = sys.argv[1] if len(sys.argv) > 1 else "ATL06_20230412120800_03381903_007_01.h5"
earthaccess.login(strategy="environment")
res = earthaccess.search_data(short_name="ATL06", version="007", provider="NSIDC_CPRD", granule_name=NAME)
out = {}
with h5py.File(earthaccess.open(res)[0], "r") as h:
    for b in ["gt1l", "gt2l", "gt3l"]:
        for v in ["latitude", "longitude", "h_li", "delta_time", "segment_id"]:
            ds = h[f"{b}/land_ice_segments/{v}"]
            out[f"{b}/{v}"] = {"shape": ds.shape, "chunks": ds.chunks, "compression": ds.compression,
                               "n_chunks": ds.id.get_num_chunks(), "stored_bytes": ds.id.get_storage_size()}
dest = Path(__file__).resolve().parent.parent / "cache" / "atl06" / f"{NAME}_chunks.json"
dest.write_text(json.dumps(out, indent=1))
for k, v in out.items():
    print(k, v)
