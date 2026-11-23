# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["earthaccess>=0.18", "h5py>=3.12", "numpy>=1.26"]
# ///
"""Where the data actually are, inside three granules of the same pass (2023-01-11, RGT 0338).

ATL03 region granule:  gtx/geolocation/{reference_photon_lat, reference_photon_lon, segment_ph_cnt}
ATL07-01 (hemispheric): gtx/sea_ice_segments/{latitude, longitude}
ATL10-01 (hemispheric): gtx/freeboard_segment/{latitude, longitude}  (path checked in the file)
One strong beam per granule (atlas_beam_type attribute). Also records each file's top-level
group list and the beam groups' subgroup names.

    EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/fetch_footprints.py
Output: ../cache/footprints/footprints.npz and footprints.json
"""
import json
from pathlib import Path

import earthaccess
import h5py
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cache" / "footprints"
OUT.mkdir(parents=True, exist_ok=True)
GRANULES = {
    "ATL03": ("ATL03_20230111162817_03381803_007_01.h5", "geolocation", "reference_photon_lat", "reference_photon_lon"),
    "ATL07": ("ATL07-01_20230111161245_03381801_007_01.h5", "sea_ice_segments", "latitude", "longitude"),
    "ATL10": ("ATL10-01_20230111161245_03381801_007_01.h5", "freeboard_segment", "latitude", "longitude"),
}


def main():
    earthaccess.login(strategy="environment")
    out, meta = {}, {}
    for prod, (name, grp, vlat, vlon) in GRANULES.items():
        res = earthaccess.search_data(short_name=prod, version="007", provider="NSIDC_CPRD", granule_name=name)
        assert len(res) == 1, (name, len(res))
        with h5py.File(earthaccess.open(res)[0], "r") as h:
            strong = [b for b in ("gt1l", "gt1r", "gt2l", "gt2r", "gt3l", "gt3r")
                      if b in h and h[b].attrs.get("atlas_beam_type", b"").decode() == "strong"]
            b = "gt2l" if "gt2l" in strong else ("gt2r" if "gt2r" in strong else strong[0])
            g = h[f"{b}/{grp}"]
            lat, lon = g[vlat][:], g[vlon][:]
            nbytes = g[vlat].id.get_storage_size() + g[vlon].id.get_storage_size()
            if prod == "ATL03":
                cnt = g["segment_ph_cnt"][:]
                nbytes += g["segment_ph_cnt"].id.get_storage_size()
                keep = cnt > 0
                meta_extra = {"segments": int(cnt.size), "segments_with_photons": int(keep.sum())}
                lat, lon = lat[keep], lon[keep]
            else:
                meta_extra = {"rows": int(lat.size)}
            out[f"{prod}_lat"], out[f"{prod}_lon"] = lat, lon
            meta[prod] = {"name": name, "beam": b, "strong_beams": strong, "path": f"{b}/{grp}/{vlat}",
                          "top_groups": sorted(h.keys()), "beam_subgroups": sorted(h[b].keys()),
                          "sc_orient": h["orbit_info/sc_orient"][:].tolist(), "bytes_read": int(nbytes),
                          "lat_range": [float(np.nanmin(lat)), float(np.nanmax(lat))]} | meta_extra
            print(prod, json.dumps(meta[prod]))
    np.savez_compressed(OUT / "footprints.npz", **out)
    (OUT / "footprints.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
