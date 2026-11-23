# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""CMR metadata for every ATL03 v007 granule (regions 01-14) of one orbit: RGT 0338, cycle 19.

Public CMR, no login.   uv run scripts/fetch_cmr_orbit.py
Output: cache/cmr/orbit_ATL03_033819.json
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

CMR = "https://cmr.earthdata.nasa.gov/search"
OUT = Path(__file__).resolve().parent.parent / "cache" / "cmr"
OUT.mkdir(parents=True, exist_ok=True)
RGT, CYCLE = "0338", "19"


def get(url, tries=5):
    req = urllib.request.Request(url, headers={"User-Agent": "icesat2-structure-figures/0.1"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def main():
    colls = json.loads((OUT / "collections.json").read_text())
    c = [r for r in colls["ATL03"] if r["provider"] == "NSIDC_CPRD"][-1]
    q = urllib.parse.urlencode({
        "collection_concept_id": c["concept_id"],
        "readable_granule_name": f"ATL03_*_{RGT}{CYCLE}??_{c['version']}_*",
        "options[readable_granule_name][pattern]": "true",
        "page_size": 100})
    items = get(f"{CMR}/granules.umm_json?{q}")["items"]
    grans = [{"name": it["umm"]["GranuleUR"],
              "spatial": it["umm"].get("SpatialExtent"),
              "temporal": it["umm"].get("TemporalExtent"),
              "size_mb": sum(a.get("Size", 0) for a in it["umm"].get("DataGranule", {}).get("ArchiveAndDistributionInformation", []))}
             for it in items]
    grans.sort(key=lambda g: g["name"])
    (OUT / f"orbit_ATL03_{RGT}{CYCLE}.json").write_text(json.dumps({"collection": c, "rgt": RGT, "cycle": CYCLE, "granules": grans}))
    for g in grans:
        print(g["name"], g["temporal"]["RangeDateTime"]["BeginningDateTime"], f"{g['size_mb']:.0f} MB")
    print(len(grans), "granules")


if __name__ == "__main__":
    main()
