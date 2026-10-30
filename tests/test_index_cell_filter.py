"""The row filter must be at the resolution the rows are keyed at, or it matches nothing.

Regression: scripts/build_index.py passed the CLAIM cells to the ATL03 granule builder. Those equal the addressing
cells only when the claim resolution happens to equal index.H3_RES, which is true for a large region and false for a
small one — a ~5 km bbox claims at res 9 while ATL03 addresses at res 6. Membership in cells_filter is exact, with no
ancestry walk, so every granule of a tight-box build matched zero rows and reported success: "0 (chunk,cell) rows,
0 beams" for all 42 granules, an index that claimed coverage and held nothing.

The other three collections already passed addressing cells. This pins the invariant for all of them.
"""
import math

import h3
import pytest

from aicesat import index, planner

TIGHT = (86.90, 27.88, 86.95, 27.92)      # Imja Tsho: small enough to claim finer than it addresses
WIDE = (-52.0, 62.0, -44.0, 70.0)         # large enough that claim res == addressing res


def test_a_small_bbox_claims_finer_than_it_addresses():
    """The premise. Without this asymmetry the bug is invisible, which is why it survived."""
    fine = planner.coverage_cells(TIGHT)
    claim_res = {h3.get_resolution(h3.int_to_str(int(c))) for c in fine}
    assert claim_res == {9}
    assert index.H3_RES == 6
    assert claim_res != {index.H3_RES}


def test_a_large_bbox_hides_the_bug():
    """Why it was never noticed: for a big region the two sets coincide exactly."""
    fine = planner.coverage_cells(WIDE)
    assert {h3.get_resolution(h3.int_to_str(int(c))) for c in fine} == {index.H3_RES}
    assert set(index.cells_filter(fine, index.H3_RES)) == {int(c) for c in fine}


def test_claim_cells_are_refused_for_a_small_bbox():
    fine = planner.coverage_cells(TIGHT)
    with pytest.raises(ValueError, match="nothing could match"):
        index.cells_filter(fine, index.H3_RES)


def test_addressing_cells_are_accepted():
    fine = planner.coverage_cells(TIGHT)
    addr = planner.addressing_cells(fine, index.H3_RES)
    got = index.cells_filter(addr, index.H3_RES)
    assert got and len(got) == len(addr)


def test_no_res_argument_keeps_the_old_permissive_behaviour():
    """Callers that do not say what resolution their rows use are not policed."""
    fine = planner.coverage_cells(TIGHT)
    assert len(index.cells_filter(fine)) == len(fine)


def test_none_still_means_index_everything():
    assert index.cells_filter(None, index.H3_RES) is None


def test_the_build_script_passes_addressing_cells_not_claim_cells():
    """The fix itself. Reading the source is crude, but the alternative is a full network build."""
    import pathlib
    src = pathlib.Path(__file__).parent.parent / "scripts" / "build_index.py"
    t = src.read_text()
    assert "cells = planner.filter_cells(index.ATL03_INDEX_DIR, fine, index.H3_RES)" in t   # addressing res, + the claim
    assert "ensure_index(granules, workers=a.workers, cells=cells, needed=needed)" in t
    assert "ensure_index(granules, workers=a.workers, cells=fine)" not in t
    assert "cells=fine)" in t, "the CLAIM must still be written at the claim resolution"


def test_a_rectangle_round_the_whole_globe_fills_its_whole_area():
    """h3 reads a >=180 deg edge the short way round: the >80N cap filled as 79 res-5 cells, a sliver of the ~14k
    it holds, and a build over it would have claimed the cap while indexing almost none of it."""
    cap = planner.cells_for_bbox((-180, 80, 180, 90), res=5)
    halves = set(planner.cells_for_bbox((-180, 80, 0, 90), res=5)) | set(planner.cells_for_bbox((0, 80, 180, 90), res=5))
    assert len(cap) > 14000 and set(cap) == halves
    area = len(cap) * h3.average_hexagon_area(5, unit="km^2")
    true = 2 * math.pi * 6371.0 ** 2 * (1 - math.sin(math.radians(80)))
    assert abs(area / true - 1) < 0.1, f"{area:.3g} km2 vs the cap's {true:.3g}"


def test_a_narrow_rectangle_is_filled_in_one_go():
    b = (-74, 59, -10, 84)
    assert planner.cells_for_bbox(b, res=4) == sorted(set(planner.cells_for_bbox((-74, 59, -42, 84), res=4))
                                                      | set(planner.cells_for_bbox((-42, 59, -10, 84), res=4)))
