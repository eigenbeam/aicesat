# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib>=3.8", "numpy>=1.26", "pyproj>=3.6"]
# ///
"""Build the whole deck in talk order: numbered PNG + SVG per figure, a full PDF and the 10-minute PDF.

The DECK table below is the only place figure numbers are assigned. Figure modules
(figs_*.py) build figures from cached data (cache/, filled by the fetch_*.py scripts)
and hand them over with common.save(fig, slug, tag, step).

Run:  uv run scripts/make_figures.py            (skips figure modules that don't exist yet)
      uv run scripts/make_figures.py --strict   (fails instead)
"""
import importlib
import sys
import traceback

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

import common
from common import OUT

# (number, step or None, "module:function", in the 10-minute cut: True / False / set of steps)
# step None: the function names its own steps (a, b, ...) or makes a single figure.
DECK = [
    # A. processing levels
    ("01", None, "figs_core:fig01_level3", True),
    ("02", None, "figs_core:fig02_levels", True),
    ("03", None, "figs_struct:derivation", False),
    # B. orbit and beams
    ("04", None, "figs_orbit:rgt_global", False),
    ("05", None, "figs_orbit:rgt_polar", False),
    ("06", None, "figs_struct:beams", False),
    # C. naming and file structure
    ("07", None, "figs_struct:filenames", False),
    ("08", None, "figs_struct:hierarchy", False),
    ("09", "a", "figs_orbit:regions_on_orbit", False),
    ("09", "b", "figs_core:fig03_filename", True),
    # D. issues
    ("10", None, "figs_atl03:photon_cloud", False),
    ("11", None, "figs_struct:segments", {"h"}),
    ("12", None, "figs_repeat:repeat_passes", False),
    ("13", None, "figs_repeat:segment_overlap", False),
    ("14", None, "figs_atl03:sparse_arrays", False),
    ("15", None, "figs_struct:three_hops", False),
    ("16", None, "figs_atl03:granule_footprints", False),
    ("17", None, "figs_core:fig05_extents", True),
    ("18", None, "figs_orbit:polar_density", False),
    # E. consequences for search
    ("19", None, "figs_core:fig06_aoi_map", {"a"}),
    ("20", None, "figs_core:fig07_counts", True),
    ("21", None, "figs_core:fig08c_granules_with_rows", True),
    ("22", None, "figs_core:fig08a_rows_in_granule", True),
    ("23", None, "figs_core:fig08b_position_vs_row", True),
    ("24", None, "figs_core:fig08d_slice_to_space_time", True),
    ("25", None, "figs_core:fig08e_chunk_footprints", True),
    ("26", None, "figs_core:fig08f_sort_order", True),
    ("27", "a", "figs_core:fig09_summary", True),
    ("27", "b", "figs_struct:summary_full", False),
    ("28", None, "figs_struct:index_bridge", False),
]

FULL_PDF = "icesat2_structure_full.pdf"
SHORT_PDF = "icesat2_structure_10min.pdf"


def main(strict=False):
    OUT.mkdir(exist_ok=True)
    written, short, missing = [], [], []
    with PdfPages(OUT / FULL_PDF) as full, PdfPages(OUT / SHORT_PDF) as cut:
        for num, fixed_step, ref, tenmin in DECK:
            mod_name, fn_name = ref.split(":")
            try:
                fn = getattr(importlib.import_module(mod_name), fn_name)
            except (ModuleNotFoundError, AttributeError) as e:
                if strict:
                    raise
                missing.append(f"{num} {ref} ({e})")
                continue

            def sink(fig, slug, step, num=num, fixed_step=fixed_step, tenmin=tenmin):
                step = fixed_step or step
                name = f"fig{num}{step}_{slug}"
                fig.savefig(OUT / f"{name}.png", dpi=120)
                fig.savefig(OUT / f"{name}.svg")
                full.savefig(fig)
                if tenmin is True or (tenmin and step in tenmin):
                    cut.savefig(fig)
                    short.append(name)
                written.append(name)
                plt.close(fig)

            common.set_sink(sink)
            try:
                fn()
            except Exception:
                if strict:
                    raise
                traceback.print_exc()
                missing.append(f"{num} {ref} (raised)")
    # remove figures from earlier numberings
    keep = {f"{n}.{ext}" for n in written for ext in ("png", "svg")} | {FULL_PDF, SHORT_PDF}
    stale = [p for p in OUT.iterdir() if p.is_file() and p.suffix in (".png", ".svg", ".pdf") and p.name not in keep]
    for p in stale:
        p.unlink()
    print(f"wrote {len(written)} figures; 10-minute cut has {len(short)} pages")
    print("  10-min:", " ".join(n.split("_")[0] for n in short))
    if stale:
        print("removed stale:", ", ".join(p.name for p in stale))
    if missing:
        print("NOT BUILT:\n  " + "\n  ".join(missing))


if __name__ == "__main__":
    main(strict="--strict" in sys.argv)
