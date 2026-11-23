# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26"]
# ///
"""Download the ICESat-2 project's time-stamped RGT KMLs for one cycle and pack them into cache/rgt/rgts.npz.

Source page: https://icesat-2.gsfc.nasa.gov/science/specs ("Time Specific Orbits"): one KML per RGT,
with a date/time stamp about every 420 km (~1 min). Cycle 19 (21 Mar - 20 Jun 2023) is the cycle of
the talk's demo granule. HEADs the file first and refuses anything over MAX_BYTES.

    uv run scripts/fetch_rgt.py            (no Earthdata login needed)

Output: cache/rgt/rgts.npz with the time-stamped points (rgt, lon, lat, t = UTC seconds since 1970,
ascending) and each KML's dense track line (line_rgt, line_lon, line_lat, line_ascending; vertices every
~7 km, starting at the ascending equator crossing), plus cache/rgt/provenance.json.
"""
import io
import json
import re
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cache" / "rgt"
OUT.mkdir(parents=True, exist_ok=True)
PAGE = "https://icesat-2.gsfc.nasa.gov/science/specs"
URL = "https://icesat-2.gsfc.nasa.gov/sites/default/files/page_files/IS2_RGTs_cycle19_date_time.zip"
MAX_BYTES = 300e6
UA = {"User-Agent": "icesat2-structure-figures/1.0"}


def download(url, dest):
    head = urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=UA), timeout=60)
    size = int(head.headers["Content-Length"])
    print(f"{url}: {size/1e6:.1f} MB, Last-Modified {head.headers.get('Last-Modified')}")
    if size > MAX_BYTES:
        raise SystemExit(f"refusing: {size/1e6:.0f} MB > {MAX_BYTES/1e6:.0f} MB")
    for attempt in range(20):
        have = dest.stat().st_size if dest.exists() else 0
        if have >= size:
            break
        req = urllib.request.Request(url, headers=UA | {"Range": f"bytes={have}-"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r, open(dest, "ab") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
        except Exception as e:  # flaky server: resume from where we are
            print("  retry", attempt, type(e).__name__, f"{dest.stat().st_size/1e6:.1f} MB so far")
            time.sleep(2)
    assert dest.stat().st_size == size, "incomplete download"
    return size, head.headers.get("Last-Modified")


COORD = re.compile(r"<coordinates>\s*([^<]+?)\s*</coordinates>", re.S)
PLACEMARK = re.compile(r"<Placemark[^>]*>(.*?)</Placemark>", re.S)
STAMP = re.compile(r"(\d{1,2}-[A-Za-z]{3}-\d{4})\s+(\d{2}:\d{2}:\d{2})")


def parse_kml(text):
    """Return list of (lon, lat, t_unix or nan) for the time-stamped points of one RGT KML."""
    pts = []
    for pm in PLACEMARK.findall(text):
        c = COORD.search(pm)
        if not c:
            continue
        xyz = [tuple(map(float, s.split(",")[:2])) for s in c.group(1).split()]
        if len(xyz) != 1:
            continue  # a LineString: skip, we keep the stamped points
        m = STAMP.search(pm)
        t = np.nan
        if m:
            t = datetime.strptime(" ".join(m.groups()), "%d-%b-%Y %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
        pts.append((xyz[0][0], xyz[0][1], t))
    return pts


def main():
    dest = OUT / Path(URL).name
    size, modified = download(URL, dest)
    rgt, lon, lat, t, line_rgt, line_lon, line_lat = [], [], [], [], [], [], []
    with zipfile.ZipFile(dest) as z:
        names = sorted(n for n in z.namelist() if n.endswith(".kml"))
        for n in names:
            k = int(re.search(r"RGT_(\d{4})", n).group(1))
            text = z.read(n).decode("utf-8", "replace")
            pts = parse_kml(text)
            for x, y, tt in pts:
                rgt.append(k); lon.append(x); lat.append(y); t.append(tt)
            # the dense track line, if the KML carries one
            for pm in PLACEMARK.findall(text):
                c = COORD.search(pm)
                if c:
                    xy = [tuple(map(float, s.split(",")[:2])) for s in c.group(1).split()]
                    if len(xy) > 1:
                        for x, y in xy:
                            line_rgt.append(k); line_lon.append(x); line_lat.append(y)
    rgt, lon, lat, t = map(np.asarray, (rgt, lon, lat, t))
    # ascending = latitude increasing along the time-ordered points of each RGT
    asc = np.zeros(rgt.size, bool)
    for k in np.unique(rgt):
        i = np.flatnonzero(rgt == k)
        i = i[np.argsort(t[i])]
        d = np.gradient(lat[i])
        asc[i] = d > 0
    # the dense line starts at the ascending equator crossing; ascending = latitude increasing along it
    line_rgt, line_lon, line_lat = np.asarray(line_rgt, np.int16), np.asarray(line_lon), np.asarray(line_lat)
    line_asc = np.zeros(line_rgt.size, bool)
    for k in np.unique(line_rgt):
        i = np.flatnonzero(line_rgt == k)
        line_asc[i] = np.gradient(line_lat[i]) > 0
    np.savez_compressed(OUT / "rgts.npz", rgt=rgt.astype(np.int16), lon=lon, lat=lat, t=t, ascending=asc,
                        line_rgt=line_rgt, line_lon=line_lon.astype(np.float32),
                        line_lat=line_lat.astype(np.float32), line_ascending=line_asc)
    prov = dict(page=PAGE, url=URL, file=dest.name, bytes=size, last_modified=modified,
                cycle=19, cycle_dates="21 Mar 2023 - 20 Jun 2023 (per the specs page)",
                n_kml=len(names), n_rgts=int(np.unique(rgt).size), n_points=int(rgt.size),
                n_line_vertices=len(line_rgt),
                note="Project KMLs are predicted RGT locations: 'correct to within a few minutes in time and better than 100m'.")
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=1))
    print(json.dumps(prov, indent=1))


if __name__ == "__main__":
    main()
