# ICESat-2 data organization: talk figures

Figures for a talk to technical colleagues: how ICESat-2 granules (ATL03, 06, 07, 08, 10, 12, 13, 24) are organized in space, and why that makes area search hard. Greenland AOI, v007 products (ATL24 v003).

- `out/icesat2_structure_full.pdf`: 28 figures in talk order, 57 pages with build steps (40–45 min).
- `out/icesat2_structure_10min.pdf`: the 10-minute cut, 14 pages.
- `SPEAKER_NOTES.md`: 3–6 bullets per figure, plus the 10-minute running order.
- `SOURCES.md`: every number on a figure, traced to a user guide, data dictionary or measured file. It ends with the list of what is **not verified** and where the data disagreed with the original brief. Read that list before quoting a number.

## Rebuild

The figures are drawn only from `cache/`, which is gitignored (~350 MB). To rebuild from a cold checkout, fill it first (run from this directory):

| Step | Script | Auth | Size | Fills |
|---|---|---|---|---|
| 1 | `scripts/fetch_cmr.py` | none | small | `cache/cmr/` (granule metadata; most later steps read it) |
| 2 | `scripts/fetch_cmr_orbit.py` | none | small | `cache/cmr/orbit_ATL03_033819.json` |
| 3 | `scripts/fetch_rgt.py` | none | 148 MB download | `cache/rgt/rgts.npz` |
| 4 | `scripts/fetch_atl06_rows.py`, `fetch_atl06_time.py` | EDL | not recorded (selective reads) | `cache/atl06/` |
| 5 | `scripts/probe_structure.py` | EDL | metadata + 400 ATL07 rows | `cache/structure/` |
| 6 | `scripts/fetch_atl03_window.py` | EDL | ~14 MB (cap 150 MB) | `cache/atl03/` |
| 7 | `scripts/fetch_atl08_presence.py`, `fetch_footprints.py` | EDL | ~5 MB | `cache/atl08/`, `cache/footprints/` |
| 8 | `scripts/fetch_repeat.py`, then `--site=baltoro` | EDL | ~330 MB together | `cache/repeat/` |

- **EDL steps** read the token from the environment: `EARTHDATA_TOKEN="$(cat ~/.edl/token.prod)" uv run scripts/<script>.py`. `fetch_repeat.py --dry-run` lists the granules without reading them.
- **Coastlines** are not fetched by a script: put Natural Earth v5.1.2 `ne_50m_coastline.geojson` and `ne_110m_coastline.geojson` from `https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/` in `cache/ne/`.
- The **user guides** behind `SOURCES.md` are listed there by URL; `cache/docs/` only holds local copies.

Then build:

    uv run scripts/make_figures.py --strict

This writes `out/fig<NN><step>_<slug>.png/.svg` (1920×1080) and both PDFs, and deletes figures left over from an earlier numbering. The PNG and SVG files are gitignored; they are regenerated from `cache/`.

## Changing the deck

- **Numbering and the 10-minute cut** are set only in the `DECK` table in `scripts/make_figures.py`. Renumber there, then update the figure numbers in `SPEAKER_NOTES.md` and `SOURCES.md` by hand.
- Figure functions live in `scripts/figs_*.py` and hand each page to `common.save(fig, slug, tag, step)`. Run one module on its own (`uv run scripts/figs_struct.py`) to get previews in `cache/preview/` without touching `out/`.
- **Style** (in `scripts/common.py`): 16×9 in at 120 dpi, Okabe-Ito palette, text ≥ 18 pt. The bottom-right tag on each figure says whether it is real data or a schematic.

## Traps when reusing these numbers

- `segment_id` steps are 20.04 m, not 20 m, so `segment_id × 20` drifts ~17 km by 69°N. Use `segment_dist_x` or `x_atc`.
- `y_atc`: the attribute says positive is right of the track, but the data are positive to the left.
- Strong beams follow `orbit_info/sc_orient`: 0 (backward) means the left beams are strong, 1 (forward) the right, 2 is a transition. Never hard-code `gt*r` as strong.
- ATL07 height segments overlap: centres ~8 m apart, each 13–19 m long.
- `earthaccess.open` reads in 4 MB blocks. For small reads of chunked arrays that overfetches badly (~20× the chunk bytes in `fetch_repeat.py`, which therefore issues its own 64 KB range requests). Even so, HDF5 metadata reads pushed that fetch past its 300 MB cap: enforce a cap on bytes actually transferred, not on chunk sizes.
