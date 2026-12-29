"""Mean elements, Surya Siddhanta ahargana and Cheshta Bala.

Expected values: hand derivations (comments) and physical checks against the
JPL ephemeris (mean vs true Sun; Mars at opposition; Venus at inferior
conjunction).
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.constants import Body
from quick_astro_engine.sidereal.ayanamsa import general_precession_arcsec
from quick_astro_engine.strength import CheshtaMethod, MeanElements, StrengthSettings, make_inputs
from quick_astro_engine.strength.mean_elements import (
    KALI_EPOCH_JDN,
    MODERN_MEAN_LONGITUDE,
    SS_AHARGANA_AT_KALI,
    abda_weekday,
    masa_weekday,
    modern_mean_daily_motion,
    modern_mean_longitude,
    ss_ahargana,
    ss_mean_longitude,
)
from quick_astro_engine.strength.shadbala import cheshta_kendra, shadbala_from_inputs, speed_cheshta
from quick_astro_engine.strength.tables import SHADBALA_PLANETS

SU, MO, MA, ME, JU, VE, SA = SHADBALA_PLANETS
JDN_OFFSET = 1721425

#: Simon et al. (1994) A&A 282, 663, Table: mean longitude referred to the
#: J2000 ecliptic and equinox, (arcsec, arcsec per Julian century).  An
#: independent transcription used only to check MODERN_MEAN_LONGITUDE.
SIMON_J2000 = {
    ME: (908103.25986, 538101628.68898),
    VE: (655127.28305, 210664136.43355),
    SU: (361679.22059, 129597742.27580),  # Earth-Moon barycentre
    MA: (1279559.78866, 68905077.59284),
    JU: (123665.34212, 10925660.42861),
    SA: (180278.89694, 4399609.65932),
}


@pytest.mark.parametrize("body", list(MODERN_MEAN_LONGITUDE))
def test_modern_means_match_simon_plus_precession(body):
    # Of-date mean longitude = J2000-frame mean longitude + general precession
    # p_A (IAU 2006).  Agreement to 0.003 deg over +-2 centuries checks the
    # Meeus Table 31.A transcription.
    l0, l1 = SIMON_J2000[body]
    for t in (-2.0, -1.0, 0.0, 0.5, 1.0, 2.0):
        jd = 2451545.0 + 36525.0 * t
        simon = (l0 + l1 * t + general_precession_arcsec(jd)) / 3600.0
        if body is SU:
            simon += 180.0
        diff = (modern_mean_longitude(body, jd) - simon + 180.0) % 360.0 - 180.0
        assert abs(diff) < 0.003


@pytest.mark.parametrize(
    "when", ["1950-03-21", "1987-07-04", "2000-01-01", "2024-10-02", "2040-12-25"]
)
def test_mean_sun_within_equation_of_centre_of_true_sun(when):
    be = get_backend()
    dt = datetime.fromisoformat(when).replace(hour=12, tzinfo=UTC)
    true = be.body(dt, Body.SUN).longitude
    mean = modern_mean_longitude(SU, be.jd_tt(dt))
    # Equation of centre <= 1.92 deg, plus aberration and nutation (< 0.011 deg).
    assert abs((true - mean + 180.0) % 360.0 - 180.0) < 1.95


def test_mean_daily_motions():
    assert modern_mean_daily_motion(SU) == pytest.approx(0.98565, abs=1e-5)
    assert modern_mean_daily_motion(MA) == pytest.approx(0.52407, abs=1e-5)


def test_ss_ahargana_weekdays():
    # SS 1.45-47: 1,955,880,000 years x 1,577,917,828 / 4,320,000 days.
    assert SS_AHARGANA_AT_KALI == 714_402_296_627
    # Day 0 is a Sunday, so the Kali epoch day (18 Feb 3102 BCE) must be a Friday.
    assert ss_ahargana(KALI_EPOCH_JDN) % 7 == 5
    # 2000-01-01 was a Saturday; 1918-10-16 a Wednesday.
    assert ss_ahargana(date(2000, 1, 1).toordinal() + JDN_OFFSET) % 7 == 6
    assert ss_ahargana(date(1918, 10, 16).toordinal() + JDN_OFFSET) % 7 == 3


def test_abda_masa_raman_example_date():
    # 16 Oct 1918: JDN 2421883 -> A = 714,402,296,627 + (2421883 - 588466)
    # = 714,404,130,044.  Year start = 360 x floor(A/360) = 714,404,129,760,
    # which is 6 mod 7 -> Saturday -> Saturn.  Month start = 30 x floor(A/30)
    # = 714,404,130,030, 3 mod 7 -> Wednesday -> Mercury.
    a = ss_ahargana(2421883)
    assert a == 714_404_130_044
    assert abda_weekday(a) == 6
    assert masa_weekday(a) == 3


def test_abda_masa_step_rules():
    # (M) Each 360-day year shifts the weekday by 3, each 30-day month by 2.
    a = 360 * 1_984_455_916
    for k in range(10):
        assert abda_weekday(a + 360 * k) == (abda_weekday(a) + 3 * k) % 7
        assert masa_weekday(a + 30 * k) == (masa_weekday(a) + 2 * k) % 7
    # Constant inside a year / month.
    assert abda_weekday(a) == abda_weekday(a + 359)
    assert masa_weekday(a) == masa_weekday(a + 29)


def test_ss_mean_longitudes_zero_at_kali():
    # Every revolution count x 0.75 is an integer, so all mean planets are at
    # 0 deg at the Kali epoch (and 452.75 Mahayugas after the start of motion).
    from quick_astro_engine.strength.mean_elements import KALI_EPOCH_JD_UT

    for b in SHADBALA_PLANETS:
        lon = ss_mean_longitude(b, KALI_EPOCH_JD_UT)
        assert min(lon, 360.0 - lon) < 1e-6
    # One sidereal year of the SS Sun later it is back at 0.
    year = 1_577_917_828 / 4_320_000
    lon = ss_mean_longitude(SU, KALI_EPOCH_JD_UT + year)
    assert min(lon, 360.0 - lon) < 1e-6


def _j2000_inputs(**lons):
    pos = {b: 0.0 for b in SHADBALA_PLANETS} | lons
    return make_inputs(pos, ascendant=0.0, ayanamsa=0.0, jd_tt=2451545.0)


def test_cheshta_kendra_hand_values():
    # At J2000 (T = 0): mean Sun = 100.466457 + 180 = 280.466457;
    # Mars mean = 355.433275; Venus heliocentric mean = 181.979801.
    # Mars with true = mean: kendra = 355.433275 - 280.466457 = 74.966818.
    k = cheshta_kendra(MA, _j2000_inputs(**{MA: 355.433275}))
    assert k.kendra == pytest.approx(74.966818, abs=1e-6)
    assert k.kendra / 3.0 == pytest.approx(24.988939, abs=1e-6)
    # Venus at the mean Sun: kendra = 280.466457 - 181.979801 = 98.486656.
    k = cheshta_kendra(VE, _j2000_inputs(**{VE: 280.466457}))
    assert k.kendra == pytest.approx(98.486656, abs=1e-6)
    assert k.seeghrochcha == pytest.approx(181.979801, abs=1e-6)
    assert k.mean_longitude == pytest.approx(280.466457, abs=1e-6)


def test_cheshta_kendra_wrap_and_fold():
    # S = 280.466457, M = 355.433275, T = 5.433275: circular mean 0.433275;
    # arc(280.466457, 0.433275) = 79.966818 (not 100.03 from a naive mean).
    k = cheshta_kendra(MA, _j2000_inputs(**{MA: 5.433275}))
    assert k.kendra == pytest.approx(79.966818, abs=1e-6)
    assert 0.0 <= k.kendra <= 180.0


def test_cheshta_requires_tara_graha():
    with pytest.raises(ValueError):
        cheshta_kendra(SU, _j2000_inputs())
    with pytest.raises(ValueError):
        speed_cheshta(MO, 13.0)


def test_speed_heuristic():
    v = modern_mean_daily_motion(MA)
    assert speed_cheshta(MA, -v) == pytest.approx(60.0)
    assert speed_cheshta(MA, 0.0) == pytest.approx(30.0)
    assert speed_cheshta(MA, v) == pytest.approx(0.0)
    assert speed_cheshta(MA, 3 * v) == 0.0  # clipped
    # Mercury and Venus use the Sun's mean geocentric motion.
    assert speed_cheshta(VE, 0.0) == pytest.approx(30.0)
    inp = make_inputs({b: 10.0 * i for i, b in enumerate(SHADBALA_PLANETS)}, ascendant=0.0,
                      speed={MA: 0.0})  # fmt: skip
    r = shadbala_from_inputs(inp, StrengthSettings(cheshta_method=CheshtaMethod.SPEED_HEURISTIC))
    assert r.planets[MA].cheshta == pytest.approx(30.0)
    assert r.planets[MA].cheshta_kendra is None


def _chart_cheshta(when: datetime, body: Body, elements=MeanElements.MODERN) -> float:
    be = get_backend()
    eo = be.earth_orientation(when)
    pos = {b: be.body(when, b) for b in SHADBALA_PLANETS}
    inp = make_inputs(
        {b: p.longitude for b, p in pos.items()}, ascendant=0.0, ayanamsa=0.0, jd_tt=eo.jd_tt
    )
    return cheshta_kendra(body, inp, elements).kendra / 3.0


def test_mars_opposition_and_venus_inferior_conjunction():
    # Mars opposition 2003-08-28 and Venus inferior conjunction (transit)
    # 2004-06-08: the cheshta-kendra is near 180 (retrograde, maximum).  Mars's
    # orbit eccentricity lets mean and true differ by up to ~10 deg -> > 55.
    assert _chart_cheshta(datetime(2003, 8, 28, 18, tzinfo=UTC), MA) > 55.0
    assert _chart_cheshta(datetime(2004, 6, 8, 8, tzinfo=UTC), VE) > 58.0
    # Near superior conjunction (Mars 2002-08-10) the kendra is near 0.
    assert _chart_cheshta(datetime(2002, 8, 10, tzinfo=UTC), MA) < 6.0
