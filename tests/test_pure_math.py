"""Unit tests for functions that need no ephemeris."""

from datetime import datetime

import pytest

from quick_astro_engine.astronomy import houses
from quick_astro_engine.astronomy.lunar_nodes import mean_node_longitude, true_node_from_state
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.constants import Body
from quick_astro_engine.sidereal.ayanamsa import MODELS, Ayanamsa, general_precession_arcsec
from quick_astro_engine.sidereal.nakshatra import placement

# --- nakshatra / sign boundaries ------------------------------------------


@pytest.mark.parametrize(
    "lon, sign, nak, pada, lord",
    [
        (0.0, "Aries", "Ashwini", 1, Body.KETU),
        (3.333333, "Aries", "Ashwini", 1, Body.KETU),
        (3.3333334, "Aries", "Ashwini", 2, Body.KETU),
        (13.3333334, "Aries", "Bharani", 1, Body.VENUS),
        (29.9999999, "Aries", "Krittika", 1, Body.SUN),
        (30.0, "Taurus", "Krittika", 2, Body.SUN),
        (180.0, "Libra", "Chitra", 3, Body.MARS),  # Spica's nominal Lahiri position
        (359.9999999999, "Pisces", "Revati", 4, Body.MERCURY),
        (360.0, "Aries", "Ashwini", 1, Body.KETU),
    ],
)
def test_placement_boundaries(lon, sign, nak, pada, lord):
    p = placement(lon)
    assert (p.sign, p.nakshatra, p.pada, p.nakshatra_lord) == (sign, nak, pada, lord)


# --- houses -----------------------------------------------------------------


def test_ascendant_equator_aries_culminating():
    # When 0 deg Aries is on the meridian at the equator, 0 deg Cancer rises.
    assert houses.ascendant(0.0, 23.44, 0.0) == pytest.approx(90.0, abs=1e-9)
    assert houses.midheaven(0.0, 23.44) == pytest.approx(0.0, abs=1e-9)


def test_ascendant_is_90_from_mc_at_equator_solstitial_points():
    assert houses.ascendant(90.0, 23.44, 0.0) == pytest.approx(180.0, abs=1e-9)
    assert houses.midheaven(90.0, 23.44) == pytest.approx(90.0, abs=1e-9)


def test_porphyry_cusps_trisect_quadrants():
    cusps = houses.porphyry_cusps(100.0, 10.0)
    assert cusps[0] == 100.0 and cusps[3] == 190.0 and cusps[6] == 280.0 and cusps[9] == 10.0
    assert cusps[1] == pytest.approx(130.0) and cusps[2] == pytest.approx(160.0)


def test_whole_sign_and_equal():
    assert houses.whole_sign_cusps(47.3)[:2] == [30.0, 60.0]
    assert houses.equal_cusps(47.3)[1] == pytest.approx(77.3)


def test_polar_latitudes():
    with pytest.warns(houses.PolarAscendantWarning):
        houses.ascendant(100.0, 23.44, 70.0)
    with pytest.raises(ValueError, match="polar"):
        houses.placidus_cusps(100.0, 23.44, 70.0)


def test_placidus_angles_and_symmetry():
    cusps = houses.placidus_cusps(123.0, 23.44, 45.0)
    assert cusps[0] == pytest.approx(houses.ascendant(123.0, 23.44, 45.0))
    assert cusps[9] == pytest.approx(houses.midheaven(123.0, 23.44))
    for i in range(6):
        assert (cusps[i + 6] - cusps[i]) % 360 == pytest.approx(180.0)
    # At the equator Placidus equals Porphyry only for the angles, but the
    # houses must still be in zodiacal order.
    eq = houses.placidus_cusps(10.0, 23.44, 0.0)
    gaps = [(eq[(i + 1) % 12] - eq[i]) % 360 for i in range(12)]
    assert all(0 < g < 60 for g in gaps) and sum(gaps) == pytest.approx(360.0)


def test_ascendant_rejects_pole():
    with pytest.raises(ValueError):
        houses.ascendant(0.0, 23.44, 90.0)


# --- nodes ------------------------------------------------------------------


def test_mean_node_j2000():
    # Meeus eq. 47.7 constant term at J2000.0.
    assert mean_node_longitude(2451545.0) == pytest.approx(125.0445479, abs=1e-9)


def test_mean_node_regresses_about_19_3_deg_per_year():
    rate = (mean_node_longitude(2451545.0 + 365.25) - mean_node_longitude(2451545.0)) % 360 - 360
    assert rate == pytest.approx(-19.34, abs=0.01)


def test_true_node_circular_orbit():
    # Prograde orbit inclined about the x-axis: ascending node on +x (0 deg).
    assert true_node_from_state((1.0, 0.0, 0.0), (0.0, 0.9, 0.1)) == pytest.approx(0.0)
    # Node on +y (90 deg).
    assert true_node_from_state((0.0, 1.0, 0.0), (-0.9, 0.0, 0.1)) == pytest.approx(90.0)


# --- ayanamsa ---------------------------------------------------------------


def test_lahiri_mean_at_j2000_matches_iae():
    # Indian Astronomical Ephemeris 2019, p. 429: mean ayanamsa
    # 2000 Jan 1 12h TT = 23 deg 51' 25.53".
    value = MODELS[Ayanamsa.LAHIRI].mean(2451545.0)
    assert abs(value - (23 + 51 / 60 + 25.53 / 3600)) * 3600 < 0.01


def test_lahiri_defining_value_1956():
    # ICRC/IAE definition: 23 deg 15' 00.658" (true) on 1956-03-21 0h ET.  The
    # mean value there is that minus the then-adopted nutation (16.77").
    # Modern precession reproduces it to ~0.15" (documented convention gap).
    mean_1956 = MODELS[Ayanamsa.LAHIRI].mean(2435553.5)
    defined_mean = 23 + 15 / 60 + 0.658 / 3600 - 0.004658035
    assert abs(mean_1956 - defined_mean) * 3600 < 0.2


def test_precession_rate():
    yearly = general_precession_arcsec(2451545.0 + 365.25) - general_precession_arcsec(2451545.0)
    assert yearly == pytest.approx(50.288, abs=0.002)


# --- birth time -------------------------------------------------------------


def test_fixed_offset_ist():
    b = BirthData(datetime(1990, 5, 1, 10, 30), 13.08, 80.27, utc_offset_hours=5.5)
    assert b.to_utc().isoformat() == "1990-05-01T05:00:00+00:00"


def test_iana_zone_historical_offset():
    # Kolkata used +05:53:20 (Calcutta time) in 1940 per the IANA database.
    b = BirthData(datetime(1940, 1, 1, 12, 0), 22.57, 88.36, timezone="Asia/Kolkata")
    assert b.to_utc().utcoffset() is not None
    assert b.to_utc().hour == 6


def test_lmt():
    b = BirthData(datetime(1900, 1, 1, 12, 0), 0.0, 90.0, lmt=True)
    assert b.to_utc().hour == 6


def test_dst_gap_rejected_and_overlap_needs_fold():
    with pytest.raises(ValueError, match="does not exist"):
        BirthData(datetime(2021, 3, 14, 2, 30), 40.7, -74.0, timezone="America/New_York").to_utc()
    with pytest.raises(ValueError, match="occurs twice"):
        BirthData(datetime(2021, 11, 7, 1, 30), 40.7, -74.0, timezone="America/New_York").to_utc()
    first = BirthData(
        datetime(2021, 11, 7, 1, 30), 40.7, -74.0, timezone="America/New_York", fold=0
    ).to_utc()
    second = BirthData(
        datetime(2021, 11, 7, 1, 30), 40.7, -74.0, timezone="America/New_York", fold=1
    ).to_utc()
    assert (second - first).total_seconds() == 3600


def test_exactly_one_time_basis():
    with pytest.raises(ValueError):
        BirthData(datetime(2000, 1, 1), 0, 0)
    with pytest.raises(ValueError):
        BirthData(datetime(2000, 1, 1), 0, 0, utc_offset_hours=0, lmt=True)
