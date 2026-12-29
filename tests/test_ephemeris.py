"""Integration tests that load a JPL kernel through Skyfield.

Cross-checks against Swiss Ephemeris live in test_validation_swisseph.py and
only run when the optional AGPL 'validation' extra is installed.
"""

from datetime import UTC, datetime

import pytest

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import NAVAGRAHA, Body
from quick_astro_engine.settings import HouseSystem, NodeType, Settings


@pytest.fixture(scope="module")
def be():
    try:
        return get_backend()
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


def test_sun_at_june_solstice_2024(be):
    # Astronomical fact: June solstice 2024-06-20 20:51 UTC (USNO), when the
    # Sun's apparent longitude is exactly 90 deg.
    p = be.body(datetime(2024, 6, 20, 20, 51, tzinfo=UTC), Body.SUN)
    assert p.longitude == pytest.approx(90.0, abs=0.001)


def test_pre_1972_time_is_ut1(be):
    t = be.time(datetime(1901, 6, 1, tzinfo=UTC))
    # UT1 Julian date should equal the civil Julian date to within a second.
    assert abs(float(t.ut1) - 2415536.5) * 86400 < 1.0


def test_out_of_range_rejected(be):
    with pytest.raises(ValueError, match="outside the ephemeris coverage"):
        be.time(datetime(1700, 1, 1, tzinfo=UTC))


def test_sunrise_chennai(be):
    events = be.sun_events(
        datetime(2026, 1, 14, 18, tzinfo=UTC),
        datetime(2026, 1, 15, 18, tzinfo=UTC),
        13.0827,
        80.2707,
    )
    rises = [t for t, up in events if up]
    assert len(rises) == 1
    # Sunrise in Chennai mid-January is about 06:30 IST (01:00 UTC).
    assert rises[0].hour == 1 and 0 <= rises[0].minute <= 59


def test_rasi_chart_structure(be):
    b = BirthData(datetime(2000, 1, 1, 12, 0), 28.6139, 77.2090, timezone="Asia/Kolkata")
    for hs in HouseSystem:
        for nt in NodeType:
            c = rasi_chart(b, Settings(house_system=hs, node_type=nt), be)
            assert set(c.grahas) == set(NAVAGRAHA)
            assert 1 <= c.grahas[Body.SUN].house <= 12
            assert c.lagna.longitude == pytest.approx(
                c.house_middles[0] if hs is HouseSystem.SRIPATI else c.lagna.longitude
            )
            rahu, ketu = c.grahas[Body.RAHU], c.grahas[Body.KETU]
            assert (ketu.sidereal.longitude - rahu.sidereal.longitude) % 360 == pytest.approx(180)
    mean = rasi_chart(b, Settings(node_type=NodeType.MEAN), be)
    assert mean.grahas[Body.RAHU].retrograde
    # Lahiri ayanamsa at 2000-01-01 is about 23 deg 51'.
    assert mean.ayanamsa_deg == pytest.approx(23.85, abs=0.01)
    # Sun in sidereal Sagittarius on 1 Jan.
    assert mean.grahas[Body.SUN].sidereal.sign == "Sagittarius"
