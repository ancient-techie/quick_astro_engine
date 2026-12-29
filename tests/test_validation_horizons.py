"""Cross-check against JPL Horizons (no third-party code involved).

Fixture: tests/fixtures/horizons.json, 1,400 geocentric apparent positions
(Sun, Moon, Mercury-Saturn at 200 instants, 1850-2150) from the JPL Horizons
API, quantity 31, captured 2026-12-29 (scripts/capture_horizons_fixtures.py
documents the query; it was run through a browser because the build sandbox
cannot reach JPL).

Horizons refers ecliptic-of-date coordinates to the IAU 1976/1980
precession-nutation models; Skyfield uses IAU 2006/2000A.  That shifts every
body at an instant by the same small angle (up to 0.37" in 1850, 0.10" in
1970-2030).  So the test checks:

* absolute agreement within 0.5", and
* agreement within 0.1" after removing that common frame offset (measured
  using the Sun).  The largest residuals are Jupiter (0.07") and Saturn
  (0.05"), from using system barycentres (docs/06_ephemeris_data.md).
"""

import json
from pathlib import Path

import pytest

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.constants import Body

FIXTURE = Path(__file__).parent / "fixtures" / "horizons.json"
TOL_ABS = 0.5  # arcsec
TOL_RESIDUAL = 0.1  # arcsec, after removing the common frame offset

pytestmark = pytest.mark.skipif(not FIXTURE.exists(), reason="Horizons fixture not captured yet")


def _dlon(a: float, b: float) -> float:
    return ((a - b + 540.0) % 360.0 - 180.0) * 3600.0


def test_positions_match_horizons():
    be = get_backend()
    lo, hi = be.coverage_jd_tdb
    diffs: dict[tuple[str, float], float] = {}
    for rec in json.loads(FIXTURE.read_text())["records"]:
        if not lo <= rec["jd_tt"] <= hi:
            continue  # e.g. DE421 in a quick dev setup covers less
        pos = be.body_jd_tt(rec["jd_tt"], Body(rec["body"]))
        dlon = _dlon(pos.longitude, rec["lon"])
        dlat = (pos.latitude - rec["lat"]) * 3600.0
        assert abs(dlon) < TOL_ABS and abs(dlat) < TOL_ABS, rec
        diffs[(rec["body"], rec["jd_tt"])] = dlon
    assert diffs
    for (body, jd), dlon in diffs.items():
        frame = diffs.get(("Sun", jd))
        if frame is not None:
            assert abs(dlon - frame) < TOL_RESIDUAL, (body, jd, dlon - frame)
