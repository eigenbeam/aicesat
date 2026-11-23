# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["earthaccess>=0.18", "h5py>=3.12", "numpy>=1.26"]
# ///
"""Record the HDF5 group layout of one granule per product (metadata only), plus real ATL07 segment lengths.

For the 2023-01-11 RGT 0338 pass (0337 for ATL12/13) found by fetch_cmr.py, open each granule
remotely and list: top-level groups, and two levels below gt1l with dataset shapes and chunks;
orbit_info/sc_orient with its attributes. For ATL07 also read 400 consecutive
sea_ice_segments/heights/height_segment_length_seg values of the first strong beam.

    EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/probe_structure.py
Output: ../cache/structure/<product>.json, ../cache/structure/atl07_seglen.npz
"""
import json
from pathlib import Path

import earthaccess
import h5py
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cache" / "structure"
OUT.mkdir(parents=True, exist_ok=True)
PRODUCTS = {"ATL03": "007", "ATL06": "007", "ATL07": "007", "ATL08": "007", "ATL10": "007",
            "ATL12": "007", "ATL13": "007", "ATL24": "003"}


def attrs(obj):
    out = {}
    for k, v in obj.attrs.items():
        if isinstance(v, bytes):
            v = v.decode()
        elif isinstance(v, np.ndarray):
            v = v.tolist()
        elif isinstance(v, np.generic):
            v = v.item()
        out[k] = v if isinstance(v, (str, int, float, list)) else str(v)
    return out


def tree(g, depth):
    out = {}
    for k, v in g.items():
        if isinstance(v, h5py.Group):
            out[k + "/"] = tree(v, depth - 1) if depth > 1 else f"<group, {len(v)} members>"
        else:
            out[k] = {"shape": list(v.shape), "chunks": list(v.chunks) if v.chunks else None, "dtype": str(v.dtype)}
    return out


def first_granule(product, version):
    aoi = json.loads((ROOT / "cache" / "cmr" / f"aoi_{product}.json").read_text())
    g = sorted(aoi["granules"], key=lambda g: g["temporal"]["RangeDateTime"]["BeginningDateTime"])[0]
    t0 = g["temporal"]["RangeDateTime"]["BeginningDateTime"]
    t1 = g["temporal"]["RangeDateTime"]["EndingDateTime"]
    lon0, lat0, lon1, lat1 = aoi["aoi"]
    res = earthaccess.search_data(short_name=product, version=version, provider="NSIDC_CPRD",
                                  bounding_box=(lon0, lat0, lon1, lat1), temporal=(t0, t1))
    res = [r for r in res if r["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"] == t0]
    assert res, f"{product}: no granule"
    return res[0]


def main():
    earthaccess.login(strategy="environment")
    for product, version in PRODUCTS.items():
        if (OUT / f"{product}.json").exists():
            continue
        gran = first_granule(product, version)
        name = gran["meta"]["native-id"]
        with h5py.File(earthaccess.open([gran])[0], "r") as h:
            rec = {"granule": name, "top": sorted(h.keys())}
            beam = next((b for b in ("gt1l", "gt1r", "gt2l") if b in h), None)
            rec["beam_probed"] = beam
            rec["beam_tree"] = tree(h[beam], 2) if beam else None
            if "orbit_info/sc_orient" in h:
                d = h["orbit_info/sc_orient"]
                rec["sc_orient"] = {"value": np.atleast_1d(d[()]).tolist(), "attrs": attrs(d)}
            if product == "ATL07" and beam:
                v = int(rec["sc_orient"]["value"][0]) if "sc_orient" in rec else None
                strong = "gt1r" if v == 1 else "gt1l"
                p = f"{strong}/sea_ice_segments"
                n = h[f"{p}/heights/height_segment_length_seg"].shape[0]
                i0 = n // 2
                L = h[f"{p}/heights/height_segment_length_seg"][i0:i0 + 400]
                x = h[f"{p}/seg_dist_x"][i0:i0 + 400]
                np.savez_compressed(OUT / "atl07_seglen.npz", length=L, seg_dist_x=x, beam=strong, granule=name, i0=i0)
                rec["atl07_seglen_attrs"] = attrs(h[f"{p}/heights/height_segment_length_seg"])
        (OUT / f"{product}.json").write_text(json.dumps(rec, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
        print(product, name, rec["top"], beam)


if __name__ == "__main__":
    main()
