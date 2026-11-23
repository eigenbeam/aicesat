# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["earthaccess>=0.18", "h5py>=3.12", "numpy>=1.26"]
# ///
"""Read one along-track window of ATL03 photons (one beam pair) from the demo pass.

Finds the photon index range from gtx/geolocation/{segment_id, ph_index_beg, segment_ph_cnt},
measures the compressed bytes of every HDF5 chunk the read will touch, refuses to read more
than CAP_MB, then reads only that range of gtx/heights/{h_ph, lat_ph, lon_ph, delta_time,
dist_ph_along, signal_conf_ph}.

    EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/fetch_atl03_window.py
Output: ../cache/atl03/<granule>_window.npz (+ _window.json with attributes and byte counts)
"""
import json
import sys
from pathlib import Path

import earthaccess
import h5py
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cache" / "atl03"
OUT.mkdir(parents=True, exist_ok=True)
NAME = "ATL03_20230412120800_03381903_007_01.h5"
BEAMS = ["gt1l", "gt1r"]
SEG0, SEG1 = 438_300, 441_000  # segment_id window: spans ATL06's 36.6 km gap near the north end
CAP_MB = 150
PH_VARS = ["h_ph", "lat_ph", "lon_ph", "delta_time", "dist_ph_along", "signal_conf_ph"]


def chunk_bytes(ds, p0, p1):
    """Compressed bytes of the chunks covering rows [p0, p1) of a chunked dataset."""
    c = ds.chunks[0]
    tot = 0
    for k in range(p0 // c, (p1 - 1) // c + 1):
        coord = (k * c,) + (0,) * (ds.ndim - 1)
        tot += ds.id.get_chunk_info_by_coord(coord).size
    return tot


def attrs(obj, keys=("long_name", "description", "flag_meanings", "flag_values", "units", "contentType")):
    out = {}
    for k in keys:
        if k in obj.attrs:
            v = obj.attrs[k]
            out[k] = v.decode() if isinstance(v, bytes) else (v.tolist() if hasattr(v, "tolist") else v)
    return out


def main():
    earthaccess.login(strategy="environment")
    res = earthaccess.search_data(short_name="ATL03", version="007", provider="NSIDC_CPRD", granule_name=NAME)
    assert len(res) == 1, len(res)
    meta = {"name": NAME, "seg_window": [SEG0, SEG1], "beams": {}}
    out = {}
    with h5py.File(earthaccess.open(res)[0], "r") as h:
        out["sc_orient"] = h["orbit_info/sc_orient"][:]
        meta["sc_orient_attrs"] = attrs(h["orbit_info/sc_orient"])
        plan, total = {}, 0
        for b in BEAMS:
            g = h[b]
            meta["beams"][b] = {"group_attrs": attrs(g, ("atlas_beam_type", "atlas_spot_number", "atlas_pce",
                                                         "groundtrack_id", "sc_orientation", "Description"))}
            seg = g["geolocation/segment_id"][:]
            beg = g["geolocation/ph_index_beg"][:]
            cnt = g["geolocation/segment_ph_cnt"][:]
            dx = g["geolocation/segment_dist_x"][:]
            sel = np.flatnonzero((seg >= SEG0) & (seg < SEG1))
            has = sel[cnt[sel] > 0]
            p0 = int(beg[has[0]] - 1)  # ph_index_beg is 1-based
            p1 = int(beg[has[-1]] - 1 + cnt[has[-1]])
            nb = {v: chunk_bytes(g[f"heights/{v}"], p0, p1) for v in PH_VARS}
            plan[b] = (p0, p1, sel)
            total += sum(nb.values())
            meta["beams"][b].update(photon_range=[p0, p1], n_photons=p1 - p0, chunk_bytes=nb,
                                    chunks=g["heights/h_ph"].chunks, compression=g["heights/h_ph"].compression,
                                    geoloc_bytes=int(sum(g[f"geolocation/{v}"].id.get_storage_size()
                                                         for v in ("segment_id", "ph_index_beg", "segment_ph_cnt",
                                                                   "segment_dist_x"))))
            meta["attrs"] = {v: attrs(g[f"heights/{v}"]) for v in PH_VARS} | {
                "segment_dist_x": attrs(g["geolocation/segment_dist_x"]),
                "segment_id": attrs(g["geolocation/segment_id"]), "ds_surf_type": attrs(h["ds_surf_type"])}
            out[f"{b}_seg"], out[f"{b}_beg"], out[f"{b}_cnt"], out[f"{b}_dx"] = seg[sel], beg[sel], cnt[sel], dx[sel]
            print(b, meta["beams"][b]["group_attrs"], "photons", p1 - p0, "chunk MB",
                  {k: round(v / 1e6, 2) for k, v in nb.items()})
        meta["photon_chunk_bytes_total"] = int(total)
        geo = sum(meta["beams"][b]["geoloc_bytes"] for b in BEAMS)
        meta["geoloc_bytes_total"] = int(geo)
        print(f"photon chunks to read: {total/1e6:.1f} MB; geolocation arrays read: {geo/1e6:.1f} MB")
        if (total + geo) / 1e6 > CAP_MB:
            sys.exit(f"over the {CAP_MB} MB cap; not reading photons")
        for b, (p0, p1, sel) in plan.items():
            for v in PH_VARS:
                out[f"{b}_{v}"] = h[f"{b}/heights/{v}"][p0:p1]
    out["meta"] = np.array(json.dumps(meta))
    np.savez_compressed(OUT / f"{NAME}_window.npz", **out)
    (OUT / f"{NAME}_window.json").write_text(json.dumps(meta, indent=1, default=str))
    print("wrote", OUT / f"{NAME}_window.npz")


if __name__ == "__main__":
    main()
