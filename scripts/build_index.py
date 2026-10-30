"""Offline index pre-build (spec §6.1): index every ATL03 granule touching an area and time window, uncapped, in parallel.
Run ahead of time so no query ever waits on an index build. Idempotent: current-schema index files are skipped.
usage: uv run scripts/build_index.py [--region NAME | --bbox W S E N] [--window START END] [--workers 8]
"""
import argparse, json, logging, sys, time

if __name__ == "__main__":  # guard: index workers are spawned processes that re-import this file
    from aicesat import coverage, index, regions
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    for noisy in ("fsspec", "urllib3", "earthaccess"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", default=None, choices=list(regions.REGIONS))
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("W", "S", "E", "N"))
    ap.add_argument("--window", nargs=2, metavar=("START", "END"), default=None)
    ap.add_argument("--workers", type=int, default=index.INDEX_WORKERS)
    a = ap.parse_args()
    log = logging.getLogger("build_index")
    bbox = regions.resolve_bbox(a.region, tuple(a.bbox) if a.bbox else None)
    window = tuple(a.window) if a.window else regions.DEFAULT_ATL03_WINDOW
    from aicesat import planner
    fine = planner.coverage_cells(bbox)                  # the ground this build claims, at the claim resolution
    ring = planner.search_polygon(fine)                  # densified convex hull of that ground -> the CMR shape
    cells = planner.filter_cells(index.ATL03_INDEX_DIR, fine, index.H3_RES)  # partition keys rows are filtered to: this ground + the claim
    from aicesat import build
    # GranuleRefs, not earthaccess objects, cross into the (spawned) workers: four strings per granule.
    granules = [build.granule_ref(g) for g in coverage.search(coverage.ATL03_SHORT_NAME, coverage.ATL03_VERSION, bbox, window, polygon=ring)]
    t0 = time.time()
    # ADDRESSING cells for the row filter (rows are keyed at index.H3_RES); the CLAIM stays at `fine` below.
    # Passing `fine` here matched nothing whenever the claim resolution differed from H3_RES, i.e. on any
    # bbox small enough to claim finer than res 6 — every granule indexed 0 rows and reported success.
    # Which ground is genuinely NEW? Rows are filtered to `cells`, so a granule indexed for a smaller area holds nothing
    # outside it; `needed` makes ensure_index rebuild exactly the granules that cannot prove they cover the added ring,
    # and nothing on a same-area re-run (build_atl06 does the same).
    needed = index.unclaimed_cells(index.ATL03_INDEX_DIR, fine)
    out = index.ensure_index(granules, workers=a.workers, cells=cells, needed=needed)
    # Roll the index down to its coverage manifest NOW, as build_atl06 does: the query path names the granule files it
    # needs through the manifest, and without this the first request after a build pays the whole-directory rebuild.
    rollup = coverage.build_manifest("ATL03")
    # The query path refuses an area whose index has no manifest covering it (planner._ensure).
    if out["failed"]:
        log.warning("NOT claiming coverage: %d granule(s) did not index; re-run to finish", len(out["failed"]))
        cov = {"cells": index.manifest_cells(index.ATL03_INDEX_DIR)}
    else:
        cov = index.write_build_manifest(index.ATL03_INDEX_DIR, bbox, index.H3_RES, window, len(granules), cells=fine)
    print(json.dumps({"bbox": list(bbox), "claim_cells_compacted": len(cov["cells"]), "search_vertices": len(ring), "window": list(window), "granules": len(granules), "new_ground_cells": len(needed), **out,
                      "manifest": rollup, "wall_seconds": round(time.time() - t0, 1)}, indent=1))
    if out["failed"]:
        print(f"\n{len(out['failed'])} granule(s) did not index; re-run this command to retry just those.", file=sys.stderr)
        sys.exit(1)
