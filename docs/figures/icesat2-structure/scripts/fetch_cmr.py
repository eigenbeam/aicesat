"""Fetch CMR metadata used by the figures (public, no auth).

Writes to ../cache/cmr/:
  collections.json  - current version + ProcessingLevel for each ATL product
  aoi_<product>.json - granules returned by a bbox+temporal search over the Greenland AOI
Run: uv run python scripts/fetch_cmr.py
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

CMR = "https://cmr.earthdata.nasa.gov/search"
OUT = Path(__file__).resolve().parent.parent / "cache" / "cmr"
OUT.mkdir(parents=True, exist_ok=True)

PRODUCTS = ["ATL01", "ATL02", "ATL03", "ATL04", "ATL06", "ATL07", "ATL08", "ATL09", "ATL10",
            "ATL11", "ATL12", "ATL13", "ATL14", "ATL15", "ATL16", "ATL17", "ATL19", "ATL20",
            "ATL21", "ATL22", "ATL23", "ATL24"]
# ~10 x 10 km box on the Jakobshavn Isbrae margin, W Greenland (lon_min, lat_min, lon_max, lat_max)
AOI = (-49.75, 69.10, -49.50, 69.19)
TEMPORAL = "2023-01-01T00:00:00Z,2023-12-31T23:59:59Z"
AOI_PRODUCTS = ["ATL03", "ATL06", "ATL07", "ATL08", "ATL10", "ATL12", "ATL13", "ATL24"]


def get(url, tries=5):
    import time
    req = urllib.request.Request(url, headers={"User-Agent": "icesat2-structure-figures/0.1"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def collections():
    out = {}
    for p in PRODUCTS:
        q = urllib.parse.urlencode({"short_name": p, "page_size": 50})
        items = get(f"{CMR}/collections.umm_json?{q}")["items"]
        rows = []
        for it in items:
            u = it["umm"]
            rows.append({
                "version": u.get("Version"),
                "provider": it["meta"].get("provider-id"),
                "level": (u.get("ProcessingLevel") or {}).get("Id"),
                "title": u.get("EntryTitle"),
                "concept_id": it["meta"]["concept-id"],
            })
        out[p] = sorted(rows, key=lambda r: r["version"] or "")
    (OUT / "collections.json").write_text(json.dumps(out, indent=1))
    return out


def latest(colls, p):
    rows = [r for r in colls[p] if r["provider"] == "NSIDC_CPRD"] or colls[p]
    return rows[-1] if rows else None


def aoi_search(colls):
    for p in AOI_PRODUCTS:
        c = latest(colls, p)
        if not c:
            continue
        grans, page = [], 1
        while True:
            q = urllib.parse.urlencode({
                "collection_concept_id": c["concept_id"],
                "bounding_box": ",".join(map(str, AOI)),
                "temporal": TEMPORAL, "page_size": 200, "page_num": page})
            items = get(f"{CMR}/granules.umm_json?{q}")["items"]
            grans += [{"name": it["umm"]["GranuleUR"],
                       "spatial": it["umm"].get("SpatialExtent"),
                       "temporal": it["umm"].get("TemporalExtent"),
                       "size_mb": sum(a.get("Size", 0) for a in it["umm"].get("DataGranule", {}).get("ArchiveAndDistributionInformation", []))}
                      for it in items]
            if len(items) < 200:
                break
            page += 1
        (OUT / f"aoi_{p}.json").write_text(json.dumps({"collection": c, "aoi": AOI, "temporal": TEMPORAL, "granules": grans}))
        print(p, c["version"], len(grans), "granules")


if __name__ == "__main__":
    colls = collections()
    for p in PRODUCTS:
        c = latest(colls, p)
        print(p, c and (c["version"], c["provider"], c["level"], c["title"]))
    aoi_search(colls)
