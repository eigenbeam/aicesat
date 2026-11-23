# Speaker notes: ICESat-2 data organization and why search is hard

Two PDFs in `out/`, one figure per page:
- `icesat2_structure_full.pdf`: the whole deck, 28 figures in talk order, with build steps (a, b, …). Allow 40–45 minutes.
- `icesat2_structure_10min.pdf`: the 10-minute cut, 14 pages: 01, 02, 09b, 11h, 17, 19a, 20, 21, 22, 23, 24, 25, 26, 27a. To cut further, drop 02, 11h and 23.

Numbers on every figure are traced in `SOURCES.md`. The deck runs:
- A. levels (01–03)
- B. orbit and beams (04–06)
- C. naming and files (07–09)
- D. issues (10–18)
- E. what they do to search (19–28)

# A. Processing levels

## 01. Two meanings of "Level 3" (`fig01`)
- Left: NASA's generic EOSDIS definition. Level 3 = "variables mapped on uniform space-time grid scales".
- Right: ICESat-2's L3A. Geophysical values (heights, freeboard, water level) sit along each of the 6 beam tracks, with no grid.
- Point at the beam pairs: strong beams (orange) and weak beams (blue). This drawing is a schematic; spacing isn't to scale.
- Takeaway: if you hear "L3" and assume "gridded", you'll design the wrong search.

## 02. Product levels, and what CMR records (`fig02`)
- L1: ATL02 is L1B. ATL01 has no CMR collection at all, so I can't give you a machine-readable level for it.
- ATL03 (photons) is L2A. The surface products (06 land ice, 07 sea ice, 08 land/vegetation, 09 atmosphere, 10 freeboard, 12 ocean, 13 inland water, 24 bathymetry) are L3A, all along-track.
- L3B is mostly gridded (blue), but ATL11 and ATL22 are L3B and still along-track. ATL11 is "posted every 60 m" along the reference pair tracks. So L3B isn't the same as gridded either.
- Point at the red column: CMR's machine-readable `ProcessingLevel` is just "3" for both L3A and L3B. The A/B only appears in the title text.
- Takeaway: you can't filter for "along-track vs gridded" using the level metadata.

## 03. Where each product comes from (`fig03a–c`)
- a: ATL03 photons feed every surface product directly: land ice (06), vegetation (08), inland water (13), bathymetry (24), ocean (12), sea ice (07). ATL10 freeboard is built from ATL07, not from photons.
- b: upstream, ATL01 → ATL02 → ATL03 and the atmosphere chain (ATL04 → ATL09). The purple "09" badges mark products that also read ATL09 (cloud/atmosphere). ATL24 v003 dropped its ATL09 dependency. The dotted arrow: ATL12 takes ATL07's bright-lead heights.
- c: L3B on the right. ATL11 (from 06) and ATL22 (from 13) are still along-track; 14/15, 16/17, 19/23 and 20/21 are gridded.
- Every edge comes from that product's own NSIDC user guide ("derived from …" / "inputs").
- Takeaway: every product in scope is one or two steps from the same photons, but each is cut and filtered its own way. That's why the rest of the talk is per product.

# B. Orbit and beams

## 04. One orbit, one day, one cycle (`fig04a–c`, real)
- a: one RGT is one orbit. It starts at the equator going north (orange, ascending), turns at 88°N, comes down the other side of the globe (blue, descending), turns at 88°S and comes back up. Point at the AOI on the northbound leg over west Greenland.
- b: one day is about 15 orbits. Each one crosses the equator ~23.6° (~2,600 km) further west, because Earth turns under the orbit.
- c: one week drawn here. Over the full 91-day cycle, 1,387 RGTs fill the gaps until neighbours are ~29 km apart at the equator. Then the pattern repeats.
- These are the project's *predicted* RGTs (KMLs), not data. The RGT is an imaginary line the observatory points at; the six beams sit around it (slide 06).
- Takeaway: the natural key is (RGT, cycle). Space is a consequence of it, not an index into it.

## 05. Near the pole, orbits crowd together (`fig05a–b`, real)
- a: the same 15 RGTs of one day, seen from above the North Pole. At low latitude they're 2,600 km apart; up here every orbit passes within a few hundred km of every other.
- b: all 1,387 RGTs of one cycle. They converge on a ring at 88°N; inside it there's no data at all.
- Zoom: the tracks are tangent to the 88° circle, so the densest coverage is just outside the hole.
- Point at the AOI (Jakobshavn, 69°N): per unit area it gets ~2.8× the track length of an equatorial box (slide 18 has the numbers).
- Takeaway: "how many passes cover my box" depends strongly on latitude, so search result sizes do too.

## 06. Six beams, and what a yaw flip does (`fig06a–d` schematic, `fig06e` real)
- a: three pairs ≈ 3.3 km apart, the two beams of a pair ≈ 90 m apart, and the left spot ≈ 2.5 km ahead of the right. The RGT runs through pair 2. The within-pair gap is drawn wider than scale.
- b: each pair has one strong and one weak beam, energy ≈ 4 : 1.
- c: the names gt1l … gt3r describe position on the ground, left to right. In the forward orientation (`sc_orient` = 1) the left beams are weak.
- d: after a yaw flip (`sc_orient` = 0, backward) the names stay put but the left beams become strong, and the spot numbers reverse. The guide says flips happen about twice a year; the first was 28 Dec 2018. Our two example passes straddle one: 2023-01-11 is forward, 2023-04-12 is backward.
- e: the real tracks at the box: pairs 3.28 km apart, beams 90–94 m apart within each pair.
- Takeaway: "the strong beam" is gt1l in one granule and gt1r in the next. Code that hard-codes beam names reads the weak beam for months at a time.

# C. Naming and file structure

## 07. Same pass, eight filenames (`fig07`, real)
- The real filenames of the 2023-01-11 pass for all eight products. Colours mark the same fields in each.
- ATL03/06/08/24: region 03 of 14. ATL24 appends its own version after ATL03's (`007_01_003_01`).
- ATL07/ATL10: a `-01` hemisphere tag, a start time 15 minutes earlier, and region always 01 (half an orbit per file).
- ATL12/ATL13: start almost two hours earlier, on RGT 0337. The RGT field is the first of the four orbits in the file, and region is "not used, always 01". ATL12 is also on revision 02.
- Takeaway: parsing `ttttccss` the same way for every product gives you wrong answers for four of the eight.

## 08. Inside one granule file (`fig08a–e`, real layout)
- a–b: one ATL06 granule (RGT 0338, cycle 18, region 03), with six beam groups gt1l … gt3r plus orbit_info, ancillary_data and METADATA.
- c: inside gt1l, three groups: land_ice_segments, segment_quality, residual_histogram.
- d: land_ice_segments holds 1-D arrays of 97,122 rows each, stored in 10,000-row chunks. One row = one segment where ATL06 found a valid height.
- e: the same `gt1l/…` level in each product holds different things: photons (ATL03 heights, 6.5 M rows), 20 m segments (ATL03 geolocation), 40 m segments (06), 100 m (08), ~150-photon segments (07), 400–7,000 m segments (12). ATL13 and ATL24 put their arrays directly under gt1l.
- If asked: groups even differ by beam. In the 2023-01-11 ATL07 granule, gt1l (weak) has only sea_ice_segments, while gt2r (strong) also has sea_ice_segments_10m and dda_surface_segments.
- Takeaway: there's no common schema below the beam group. A reader has to know each product's layout.

## 09a. One orbit = 14 ATL03 granules (`fig09a`, real)
- The real CMR polygons of all 14 ATL03 granules for RGT 0338, cycle 19 (one orbit, 2023-04-12). The number on each is the `ss` in the filename's `ttttccss`.
- Regions follow fixed latitude bands from the user guide: equator, 27°, 59.5°, 80° in the north; 27°, 50°, 79° in the south. 04 and 11 are the polar turns, so they look stretched on this map.
- Our AOI sits in region 03 (59.5°→80°N, northbound). The same spot on a southbound pass would be in region 05.
- Sizes vary 312 MB to 4.9 GB per granule, so "one granule" isn't a unit of work either.
- Takeaway: `ss` is a slice of an orbit (thousands of km), not a spatial tile and not the `segment_id` (next build).

## 09b. Filename: region ≠ segment_id ≠ product segment (`fig09b`)
- Walk the filename left to right: start time, RGT (1 of 1,387), cycle (91 days), region (1 of 14), version and revision.
- The last two digits of `ttttccss` are the **granule region**: one of 14 latitude bands. That's thousands of km.
- `segment_id` (ATL03 geolocation) is something else: ~20 m steps along the RGT, "fixed to the RGT in predetermined locations".
- Product segments are a third thing, and they differ per product (slide 11).
- Takeaway: three different along-track units with similar names and very different scales.

# D. Issues

## 10. Photons are intermittent: the surface comes and goes (`fig10a–c`, real)
- 54 km of one beam pair from the demo pass (2023-04-12, RGT 0338, cycle 19), near 79°N on the NW Greenland ice sheet. gt1l is the strong beam that day, gt1r the weak one (the spacecraft was flying "backward").
- a: every photon the instrument sent down. Point at the left: the ice surface is a clear line. Then point at the blocks jumping around. The instrument only downlinks a narrow height band (30 m to ~1.5 km tall), and here the band keeps landing where the surface isn't.
- b: coloured by ATL03's own signal confidence (the land-ice column of `signal_conf_ph`).
  - Only 2.9% of the strong beam's photons and 0.5% of the weak beam's are signal, and most of that is "low".
  - Light grey = photons ATL03 didn't evaluate at all. Mostly that's because their band doesn't come within 30 m of the reference DEM.
- c: black dots are ATL06 rows. They exist only where there's signal: nothing for 36.6 km, even where the band does sit at surface height (30–40 km).
- Probably cloud; I didn't confirm it (that would need ATL09). The purple line at 1,600 m is flagged as possible TEP (transmitter echo path): an instrument artifact, not a surface.
- Takeaway: "no data here" is decided photon by photon. You can't predict it from the orbit, and the products above ATL03 just have no rows there.

## 11. Each product cuts the track differently (`fig11a–h`; 10-min deck uses 11h)
- One product per build, on one 200 m stretch of track.
- ATL03: ~20 m geolocation segments. They can be a bit more or less than 20 m; they average 20.04 m at our latitude (slide 15).
- ATL06: 40 m segments every 20 m, so neighbours overlap by 50%.
- ATL08: 100 m segments, plus 20 m values (added in v5).
- ATL07: segment length is whatever distance holds ~150 signal photons, up to 150 m. The row here is real: over bright sea ice they're 13–19 m long, with centres every ~8 m, so they overlap too. ATL10: freeboard on a subset of ATL07 segments, plus leads (dark blue) for the reference surface. That row is illustrative.
- ATL13: ≥ ~100 signal photons (75 on rivers), ~30 m to several hundred m. ATL12: one segment is 400–7,000 m (enough for 8,000 photons) with 10 m bins inside, so it runs far off this axis. ATL24: classified photons, no segments at all.
- Takeaway: joining products means per-product segment logic. There's no shared row key, and lengths span four orders of magnitude.

## 12a. Same RGT, 20 passes: where the beams land (`fig12a`, real)
- RGT 0338 over our Greenland box, every pass from 2019 to 2026 that was pointed at the RGT and has rows in the box: 20 passes, coloured by year.
- Left: a 300 m map window. Two bundles of lines, gt2l and gt2r, about 90 m apart on either side of the RGT (dashed). Each bundle is a set of passes that never quite repeat.
- Right: each pass's median cross-track distance from the RGT (`y_atc`). The centre pair stays inside a 16 m band; the outer pairs (gt1, gt3) wander over 39–55 m.
- `segment_id` is the same in every pass, because it's fixed to the RGT. So the same row key means "same along-track position", not "same spot on the ground".
- Takeaway: repeat passes are tens of metres apart across track. Any change detection or cross-pass join needs a cross-track model, not a key match.

## 12b. Pointing moves the whole pattern by kilometres (`fig12b`, real)
- Same variable, `y_atc` per beam per pass, now in km. Left: Greenland (RGT 0338). Right: Karakoram, Baltoro Glacier, 36°N (RGT 1011).
- Grey band: before 1 April 2019 the observatory wasn't pointed at the RGTs at all. At both sites the early passes sit 0.8–1.5 km off.
- Red dotted line: from 1 August 2019 the mission deliberately points off the RGT over land at lower latitudes, to build up vegetation coverage. In Karakoram most passes after that are kilometres off, up to +8.8 km for all six beams in May 2021, and then a pass lands back on the RGT.
- Greenland stays on the RGT (polar regions get repeat-track pointing), with one exception: 20 July 2019, −3.8 km, just after the June–July 2019 safe hold. I haven't confirmed why.
- Some passes have no rows near the site at all (Greenland cycle 1; Karakoram cycles 17 and 19). They may have pointed off the ice or hit cloud; I didn't check.
- Takeaway: "same RGT" can mean the same track within metres, or a track up to ~9 km away. The RGT number alone doesn't tell you where the data is.

## 13. Overlap along track and across it (`fig13`, real)
- Top: one pass (gt2l, April 2020). Each bar is one ATL06 segment, 40 m long, with centres 20 m apart. So every point on the ground sits in two segments. The two lanes are only there to make the overlap visible.
- Bottom, true scale: that pass and the next cycle's (July 2020), each an ~11 m wide track. Their centres are 6 m apart, so the footprints partly overlap. Other pairs of passes are up to 16 m apart and don't overlap (fig 12a).
- The segment IDs line up exactly across passes (same `segment_id`, same `x_atc`). The cross-track position doesn't.
- Takeaway: neighbouring rows aren't independent samples, and repeat passes are neither the same ground nor clearly separate ground. Gridding or binning has to decide how to count overlap.

## 14. Rows exist only where each product found something (`fig14`, real)
- The same granule pass, end to end (59.5°N → 80°N). One strip per beam per product, x = `segment_id`. Blue: a row with a value. Red: a row whose value is a fill value. White: no row.
- ATL06 has a row at 94–96% of its 20 m posts. ATL08 covers 87–93% of the track. The gaps are in different places for different products and beams.
- Point at the red in the weak beams (gt1r, gt2r, gt3r): up to 4,240 rows that exist but hold fill. ATL06 keeps a row for a beam pair if *either* beam has a valid height, so the weak beam gets a row with nothing in it.
- ATL08 has zero fill values: it simply has no row where it found no terrain. A few ATL08 rows also cover fewer than five 20 m segments.
- Takeaway: "row present" and "valid value" are different questions, and the answer differs by product and beam. Neither is in the search metadata.

## 15. Finding the rows for a box takes three hops (`fig15a–c`, real numbers)
- Hop 1: box → RGT 0338 and a `segment_id` range, from the public RGT line alone.
  - Dividing distance from the equator by 20 m gives 385,330–385,840. The file actually has 384,493–385,037: ~17 km off.
  - ATL03's own `segment_dist_x` explains it: segments average 20.04 m here, so the error grows with distance from the equator.
  - Hop 1 works without opening a file, but it needs the real segment lengths (or a margin), not 20 m arithmetic.
- Hop 2: (RGT, cycle) → granule, from CMR or the filename. No file opened.
- Hop 3: `segment_id` → row, per beam. This needs the file, because rows exist only where data was found (slide 14). Here: rows 49,126 / 50,280 / 50,557 for pairs 1 / 2 / 3. ATL06's `segment_quality` group, or reading lat/lon, gives it.
- Takeaway: the 1-D reference is (nearly) arithmetic. What's missing is the content-dependent last hop, and anything that maps lon/lat straight to (granule, beam, row).

## 16. One region granule vs one hemispheric granule (`fig16`, real)
- Same pass as slide 17 (2023-01-11, RGT 0338). Blue: the ATL03 granule for region 03, 59.5°–80°N over Greenland. Its polygon (band) and its data (line) match: 99.6% of its 20 m segments have photons.
- Purple: the ATL07-01 granule. CMR describes it with 5 polygons running from 27°N in the Atlantic, over the pole, to 27°N on the far side. ATL10-01 has exactly the same polygons.
- The actual sea-ice rows (purple line, orange for ATL10) only exist from 81.7°N, over 88°N, down to 71.3°N. Most of the polygon has no rows at all, including the stretch that runs over our AOI.
- The polygon over Greenland is literally the ATL03 region-03 polygon reused. So an AOI search on the ice sheet returns this sea-ice granule (slide 20).
- Detail if asked: the ATL07 filename says 16:12:45, but CMR's time range starts at 16:34, when the first sea-ice row appears.
- Takeaway: a granule's polygon describes the orbit segment it was cut from, not where the product has rows.

## 17. Same pass, a different granule per product (`fig17`, real CMR metadata)
- One real pass over the Greenland box (RGT 0338, 2023-01-11). Each bar is the latitude span of the granule that holds that pass.
- ATL03/06/08/24 granules: one region, 59.5°–80°N, about 5 minutes of data.
- ATL07/ATL10: a hemispheric half-orbit granule, 27°–88°N.
- ATL12/ATL13: one granule runs pole to pole (14:38–20:55 UTC: four full orbits, per the ATL12 guide), and its filename says RGT **0337**, not 0338.
- Takeaway: "same RGT + cycle" doesn't mean the same area across products, and the RGT in a filename can be where the granule *starts*.

## 18. Track density grows toward the pole (`fig18a–b`, real)
- a: km of RGT per 100 × 100 km over one 91-day cycle, on a polar grid. ~700 km at the equator, ~2,000 km at the AOI, tens of thousands in the ring just outside 88°.
- b: the same as a curve. Relative to the equator: ×2 at 60°, ×2.8 at our AOI, ×5.9 at 80°, ~×17 at 86°.
- This is RGT centre lines only. Real coverage multiplies by six beams and subtracts clouds and off-pointing.
- So a fixed-size polar box gets several times more granules, rows and crossovers than an equatorial one, and repeat tracks overlap heavily.
- Takeaway: any per-cell index over this data is badly unbalanced by latitude; polar cells hold many times more tracks than equatorial ones.

# E. What this does to search

## 19. CMR's answer for a 10 km box (`fig19a`, `fig19b`, real)
- Search: a ~10 km box on the Jakobshavn margin, all of 2023, ATL06. CMR returns 19 granules.
- a, left: those granules' polygons; 5 RGTs cross the box. a, right: zoomed in, the polygons are narrow strips along the track, a few to ~20 km wide. So the polygons aren't coarse. CMR is roughly right about *where the orbit went*.
- b: the same zoom with every ATL06 row of those 19 granules in black. Some granules' beams go straight through the box; others pass beside it; some have gaps right at the box.
- It can't say whether a beam actually crossed the box, or whether clouds left a gap. You learn that only by reading the file.

## 20. CMR returns every product for an ice-sheet box (`fig20`, real)
- Same box and year, all 8 products: 19–20 granules each, including sea ice, ocean, inland water and bathymetry.
- Grey bars: products whose target surface isn't expected on an ice-sheet margin. I haven't checked these by opening the files (see SOURCES).
- Point at the sizes: 44.6 GB of ATL03 to answer a question about a 10 km box.
- Takeaway: the polygons follow the orbit, not each product's surface mask (slide 16 shows why), so search can't screen out products that have nothing for you.

## 21. Only 9 of 19 granules have rows in the box (`fig21`, real)
- All 19 ATL06 granules CMR returned for 2023, read the same way.
- Grey, "beams miss the box": RGTs 0780 and 1283, in every cycle. The granule polygon touches the box but none of the six beams crosses it. That's a pure geometry false positive.
- Orange, "beams cross it, no rows": the tracks extrapolate through the box but there's no data there, most likely cloud (not confirmed). "No rows near the box": nothing within ±0.5° of latitude, so I can't say whether the beams crossed.
- Even the hits vary: 4 rows (06-05), 18 rows (09-04), up to 3,032. Dark = quality flag 0.
- Takeaway: 10 of 19 returned granules (53%) had nothing in the box, and you only learn that after opening each one.

## 22. Inside one granule: where are the box's rows? (`fig22`, real)
- One of the granules CMR returned (2023-04-12, RGT 0338, cycle 19). Inside it are six beam groups, each a set of 1-D arrays of ~108k rows.
- Point at the red slivers: 3,032 of 648,596 rows (0.47%) are in the box.
- Within a beam pair the arrays line up row-for-row (gt1l and gt1r share offsets), but each pair's slice starts somewhere else: rows 49,126, 50,280, 50,557.
- Nothing in the search metadata tells you those numbers. Finding them meant reading latitude + longitude for every beam: 7.7 MB compressed, to keep 0.47% of the rows.
- Nuance if asked: within a pair the box's rows are one contiguous slice, and in this granule latitude increases monotonically. So a binary search on latitude could cut the read; and ATL06's `segment_quality` group maps `segment_id` → row. Both still mean opening the file and knowing its layout. Neither can be done from search metadata.

## 23. Same place, a different row in each pair (`fig23`, real)
- x: along-track position computed from `segment_id` (20 m steps from the equator crossing). y: row index. Zoomed to ±60 km around the box.
- Dashed line: where rows would be if every 20 m segment had one. Each pair runs ~1,700–3,100 rows below it: rows dropped earlier in the granule (clouds, failed fits).
- At the box (grey band) the three pairs are at rows 49,126 / 50,280 / 50,557. The offset depends on how many rows each pair lost *before* the box. You can't compute it; you can only read it.
- Takeaway: position → row is not arithmetic. It depends on the content of the file.

## 24. One contiguous slice: irregular in space and time (`fig24`, real)
- Top: the whole `gt1l` `h_li` array of 107,300 rows. The black box marks rows 99,000–104,000, one contiguous slice.
- Middle: that slice cut into five equal blocks of 1,000 rows.
- Bottom: where those rows land along the track and in time (`delta_time`). The grey lines connect every 100th row to its position.
- The first four blocks are ~20 km / ~3 s each, one row per 20 m. The fifth block of 1,000 rows covers 83 km and 11.7 s, including a 37 km stretch with no rows at all and many small gaps.
- Be honest about the choice: this is the most gap-rich 5,000-row window in this beam, near the north end of the granule. The median 5,000-row window spans exactly 100 km, so most of the array is regular. The point is that the row numbers don't tell you which kind of slice you have; only the coordinates do.
- Also: 10 rows in this slice exist but hold a fill value for `h_li`, so a row present ≠ a valid measurement.

## 25. What does one chunk cover? (`fig25`, left schematic, right two panels real)
- Left: for gridded data the chunk number *is* the spatial index. Which chunks a box touches is arithmetic on the grid metadata.
- Middle: ATL06 arrays are stored in chunks of 10,000 rows: 11 gzip chunks per beam, read from the file's own layout. Each chunk is nominally 200 km of track; here they run 200–231 km, depending on gaps.
- Right: near the box, the chunk 4/5 boundary falls north of the box for pair 1 and south of it for pairs 2 and 3. So the box's rows are in chunk 4 for one pair and chunk 5 for the others. In another granule the numbers change.
- Takeaway: converting to Zarr, kerchunk or VirtualiZarr makes the *bytes* addressable. None of them records what ground each chunk covers. That footprint has to be computed from the data and stored, per chunk, per beam, per granule and per product.
- Counterpoint if raised: this is true of any along-track or swath L2 product (GEDI, CryoSat-2, MODIS swaths). ICESat-2 makes it worse with six beams, gaps and per-product segments.

## 26. Re-sorting the rows trades one query for another (`fig26`, real)
- The same 7.76 M rows (all 19 granules), in groups of 10,000 rows, laid out two ways.
- Left, along-track order (the files' own chunks): even if every chunk carried a bounding box, the box query must read 112 chunks. They're long strips whose boxes cover the AOI even when their rows don't, so 1.11 M rows are read for 12,224 wanted (91×). The HDF5 files carry no chunk bounding boxes at all, so 91× is the *optimistic* case for this order.
- Right, re-sorted along a Hilbert curve: the groups become compact, and the box query reads 8 groups (6.5×).
- Bottom line: one 200 km pass read in order, which along-track algorithms need (segment fits, pair logic, crossovers), touches 2 groups in along-track order but 14 in Hilbert order. Each of those Hilbert groups mixes 3–12 granules.
- Takeaway: no single sort order serves both kinds of query. Cloud-optimizing this data is a choice about which query pays, or about storing a mapping from one order to the other. That's the new layer beyond "chunk it and write the metadata".
- Caveat: the ratios depend on group size and on how many granules are in the store (here 19 granules, one year, one 10 km box).

## 27. Summary (`fig27a` for the 10-minute cut, `fig27b` in the full deck)
- a: four headline problems. Read left to right: each organizational fact causes a search problem.
- b: the full list, one row per issue slide (10–18). The small numbers on the left are the slide numbers, if someone wants to go back.
- Nuance if asked: the RGT geometry *does* give an approximate `segment_id` range for a box without opening any file (slide 15), and ATL03 carries its own 20 m index inside each file. What's missing is a cross-granule index, plus a fixed segment → row mapping, because rows exist only where data was found.
- Close: an index over this data has to translate between the 1-D along-track reference and 2-D space. That's the problem, not a solution pitch.

## 28. What a spatial index has to bridge (`fig28`, optional)
- Right: the real tracks of the demo granule's left beams over 4 km cells. The cells stand in for any grid or DGGS (H3, S2, a polar grid); the figure doesn't pick one.
- Left: what one cell has to point to: (granule, beam, row range) entries, here two beams of one granule. Multiply by every granule, beam and product, in both directions.
- Point at the slants: a track crosses cells diagonally, so one cell holds many short row ranges, and one row range spans several cells.
- Keep it neutral: this is what has to be stored, not how to store it.
