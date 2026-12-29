"""Cross-check against JPL Horizons fixtures (no third-party code involved).

The fixture is produced by scripts/capture_horizons_fixtures.py on a machine
with internet access and committed to tests/fixtures/horizons.json.  Until
then this test is skipped.

Horizons reduces positions with the IAU 1976/1980 precession-nutation models,
while Skyfield uses IAU 2006/2000A; the difference in ecliptic-of-date
longitude stays well below the 0.2" tolerance used here.
"""

import json
from pathlib import Path

import pytest

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.constants import Body

FIXTURE = Path(__file__).parent / "fixtures" / "horizons.json"
TOL_ARCSEC = 0.2

pytestmark = pytest.mark.skipif(not FIXTURE.exists(), reason="Horizons fixture not captured yet")


def test_positions_match_horizons():
    be = get_backend()
    lo, hi = be.coverage_jd_tdb
    data = json.loads(FIXTURE.read_text())
    checked = 0
    worst = 0.0
    for rec in data["records"]:
        if not lo <= rec["jd_tt"] <= hi:
            continue  # e.g. DE421 in CI covers less than the fixture
        pos = be.body_jd_tt(rec["jd_tt"], Body(rec["body"]))
        dlon = ((pos.longitude - rec["lon"] + 540.0) % 360.0 - 180.0) * 3600.0
        dlat = (pos.latitude - rec["lat"]) * 3600.0
        worst = max(worst, abs(dlon), abs(dlat))
        assert abs(dlon) < TOL_ARCSEC and abs(dlat) < TOL_ARCSEC, rec
        checked += 1
    assert checked > 0
    print(f"checked {checked} positions, worst {worst:.3f} arcsec")
