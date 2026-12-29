"""Unit tests for the dasha engine (pure maths, no ephemeris).

Expected values are hand-derived from the Vimshottari rules in
docs/research/03_vargas_dasha_dignity.md section 2 (BPHS 46.12-16, PVR ch. 16);
the derivations are in the comments.
"""

from __future__ import annotations

import itertools
import math
from datetime import UTC, datetime, timedelta, timezone
from fractions import Fraction

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.constants import VIMSHOTTARI_ORDER, Body
from quick_astro_engine.dasha import (
    ASHTOTTARI_PARAMETERS,
    LEVEL_NAMES,
    VIMSHOTTARI,
    VIMSHOTTARI_PARAMETERS,
    YOGINI_PARAMETERS,
    DashaSettings,
    YearLength,
    sensitivity_from_moon,
    to_birth_timezone,
    vimshottari_from_moon,
)

BIRTH = datetime(2000, 1, 1, 0, 0, tzinfo=UTC)
YEARS = {
    Body.KETU: 7,
    Body.VENUS: 20,
    Body.SUN: 6,
    Body.MOON: 10,
    Body.MARS: 7,
    Body.RAHU: 18,
    Body.JUPITER: 16,
    Body.SATURN: 19,
    Body.MERCURY: 17,
}
US = timedelta(microseconds=1)


def days(x) -> timedelta:
    """Exact Fraction/int days -> timedelta rounded to the microsecond."""
    return timedelta(microseconds=round(Fraction(x) * 86_400_000_000))


# --- parameters --------------------------------------------------------------


def test_parameter_tables():
    # BPHS 46.12-16: Ke 7, Ve 20, Su 6, Mo 10, Ma 7, Ra 18, Ju 16, Sa 19, Me 17.
    assert dict(VIMSHOTTARI_PARAMETERS.years) == YEARS
    assert VIMSHOTTARI_PARAMETERS.total_years == 120
    assert VIMSHOTTARI.total_years == Fraction(120)
    assert VIMSHOTTARI.sequence == VIMSHOTTARI_ORDER
    # BPHS 46.17-22 (R3 2.6): 6+15+8+17+10+19+12+21 = 108, no Ketu.
    assert ASHTOTTARI_PARAMETERS.total_years == 108
    assert Body.KETU not in ASHTOTTARI_PARAMETERS.sequence
    # Yogini 1+2+...+8 = 36 (UNVERIFIED table, flagged as such).
    assert YOGINI_PARAMETERS.total_years == 36
    assert not YOGINI_PARAMETERS.verified
    assert YOGINI_PARAMETERS.names is not None and len(set(YOGINI_PARAMETERS.names.values())) == 8


# --- starting point and balance ----------------------------------------------


def test_hand_example_moon_10_aries():
    # Moon 10 deg 00' Aries: 10 * 27 / 360 = 0.75 -> Ashwini (0), lord Ketu,
    # fraction traversed 0.75.  Balance = 7 * (1 - 0.75) = 1.75 years
    # = 1.75 * 365.25 = 639.1875 days after 2000-01-01 00:00 UTC
    # = 2001-10-01 04:30 UTC (366 days of 2000 + 273 days to 1 Oct, + 4.5 h).
    tl = vimshottari_from_moon(10.0, BIRTH)
    assert tl.nakshatra_index == 0 and tl.nakshatra == "Ashwini"
    assert tl.birth_lord is Body.KETU
    assert tl.fraction_elapsed == Fraction(3, 4)
    assert tl.balance_years == Fraction(7, 4)
    assert tl.balance_days == Fraction("639.1875")
    assert tl.mahadashas[0].end == datetime(2001, 10, 1, 4, 30, tzinfo=UTC)
    assert tl.balance == timedelta(days=639, hours=4, minutes=30)
    # Notional start: 7 * 0.75 = 5.25 y = 1917.5625 d before birth.  1994-10-01
    # 00:00 is 1918 d before (1826 d to 1999-10-01 incl. 1996-02-29, + 92 d),
    # so the start is 0.4375 d = 10 h 30 m later: 1994-10-01 10:30 UTC.
    assert tl.cycle_start == datetime(1994, 10, 1, 10, 30, tzinfo=UTC)
    assert tl.mahadashas[0].start == tl.cycle_start
    assert tl.mahadashas[0].start_years == Fraction(-21, 4)
    # Next: Venus 20 y -> ends 21.75 y after birth = 7944.1875 d.
    venus = tl.mahadashas[1]
    assert venus.lord is Body.VENUS
    assert venus.end - BIRTH == days(Fraction("21.75") * Fraction("365.25"))


def test_hand_example_pushya_half():
    # Moon 100 deg (10 deg Cancer): 100 * 27 / 360 = 7.5 -> Pushya (7),
    # lord VIMSHOTTARI_ORDER[7] = Saturn, half traversed -> balance 9.5 y.
    tl = vimshottari_from_moon(100.0, BIRTH)
    assert (tl.nakshatra, tl.birth_lord) == ("Pushya", Body.SATURN)
    assert tl.balance_years == Fraction(19, 2)
    assert [m.lord for m in tl.mahadashas] == [
        Body.SATURN,
        Body.MERCURY,
        Body.KETU,
        Body.VENUS,
        Body.SUN,
        Body.MOON,
        Body.MARS,
        Body.RAHU,
        Body.JUPITER,
    ]


@pytest.mark.parametrize("nak", range(27))
def test_balance_at_nakshatra_start_is_full_period(nak):
    # Exactly on the start of a nakshatra (exact rational 40/3 * n): f = 0.
    lon = Fraction(40, 3) * nak
    tl = vimshottari_from_moon(lon, BIRTH)
    lord = VIMSHOTTARI_ORDER[nak % 9]
    assert tl.nakshatra_index == nak
    assert tl.birth_lord is lord
    assert tl.fraction_elapsed == 0
    assert tl.balance_years == YEARS[lord]
    assert tl.cycle_start == BIRTH


def test_balance_at_nakshatra_end_tends_to_zero():
    # The largest double below 40/3 is still in Ashwini (half-open spans);
    # the balance is a few 1e-15 years, i.e. far below a microsecond.
    lon = math.nextafter(40 / 3, 0.0)
    tl = vimshottari_from_moon(lon, BIRTH)
    assert tl.birth_lord is Body.KETU
    assert 0 < tl.balance_years < Fraction(1, 10**12)
    assert tl.mahadashas[0].end == BIRTH
    # The double nearest 40/3 is slightly above it -> Bharani, Venus, almost 20 y.
    tl2 = vimshottari_from_moon(40 / 3, BIRTH)
    assert tl2.birth_lord is Body.VENUS
    assert Fraction(20) - Fraction(1, 10**12) < tl2.balance_years <= 20


@pytest.mark.parametrize(
    "lon, nak, lord, balance",
    [
        (0.0, 0, Body.KETU, Fraction(7)),
        (360.0, 0, Body.KETU, Fraction(7)),
        # -10 deg = 350 deg: 350 * 27 / 360 = 26.25 -> Revati, Mercury, 17 * 0.75.
        (-10.0, 26, Body.MERCURY, Fraction(51, 4)),
        # 200 deg: 15.0 -> start of Vishakha (index 15), Jupiter, full 16 y.
        (200.0, 15, Body.JUPITER, Fraction(16)),
        # 300 deg: 22.5 -> Dhanishta (22), Mars, 7 * 0.5.
        (300.0, 22, Body.MARS, Fraction(7, 2)),
    ],
)
def test_starting_points(lon, nak, lord, balance):
    tl = vimshottari_from_moon(lon, BIRTH)
    assert (tl.nakshatra_index, tl.birth_lord, tl.balance_years) == (nak, lord, balance)


# --- invariants ----------------------------------------------------------------


@pytest.mark.parametrize("lon", [0.0, 10.0, 47.123456789, 200.5, 359.999])
def test_mahadashas_cover_exactly_120_years(lon):
    tl = vimshottari_from_moon(lon, BIRTH)
    mds = tl.mahadashas
    assert len(mds) == 9
    assert sum(m.length_years for m in mds) == 120
    assert mds[-1].end_years - mds[0].start_years == 120
    assert [m.lord for m in mds] == list(VIMSHOTTARI.rotation(tl.birth_lord))
    for a, b in itertools.pairwise(mds):
        assert a.end == b.start and a.end_years == b.start_years
    for m in mds:
        assert m.length_years == YEARS[m.lord]
        # end - start = years x 365.25 days, up to one microsecond of rounding.
        assert abs(m.duration - days(m.length_years * Fraction("365.25"))) <= US
    # Birth lies inside the first mahadasha (half-open).
    assert mds[0].start <= BIRTH < mds[0].end or tl.balance_years < Fraction(1, 10**9)


def _check_children(parent):
    kids = parent.sub_periods()
    assert len(kids) == 9
    assert kids[0].lord is parent.lord  # first sub-period = parent's lord
    assert [k.lord for k in kids] == list(VIMSHOTTARI.rotation(parent.lord))
    assert sum(k.length_years for k in kids) == parent.length_years  # exact
    assert kids[0].start == parent.start and kids[0].start_years == parent.start_years
    assert kids[-1].end == parent.end and kids[-1].end_years == parent.end_years
    for a, b in itertools.pairwise(kids):
        assert a.end == b.start and a.end_years == b.start_years
    for k in kids:
        assert k.level == parent.level + 1
        assert k.lords == parent.lords + (k.lord,)
        # child = parent x years / 120 (R3 2.3)
        assert k.length_years == parent.length_years * YEARS[k.lord] / 120
        assert k.start < k.end
    return kids


def test_children_sum_and_contiguity_three_levels_whole_cycle():
    tl = vimshottari_from_moon(123.456789, BIRTH)
    count = 0
    for md in tl.mahadashas:
        for ad in _check_children(md):
            _check_children(ad)
            count += 9
    assert count == 729


def test_children_to_five_levels_one_mahadasha():
    tl = vimshottari_from_moon(287.654321, BIRTH)
    md = tl.mahadashas[3]

    def rec(p):
        if p.level == 5:
            assert p.sub_periods() == ()  # default settings stop at Prana
            return 1
        return sum(rec(c) for c in _check_children(p))

    assert rec(md) == 9**4
    assert LEVEL_NAMES[:5] == (
        "Mahadasha",
        "Antardasha",
        "Pratyantardasha",
        "Sookshma",
        "Prana",
    )


def test_venus_venus_antardasha_is_3y_4m():
    # PVR ch. 16: Venus-Venus AD = 20 x 20 / 120 = 10/3 y = 3 y 4 m.
    tl = vimshottari_from_moon(Fraction(40, 3), BIRTH)  # Bharani start: Venus MD
    vv = tl.mahadashas[0].sub_periods()[0]
    assert vv.label == "Venus-Venus" and vv.level_name == "Antardasha"
    assert vv.length_years == Fraction(10, 3)
    # Venus-Sun = 20 x 6 / 120 = 1 y.
    assert tl.mahadashas[0].sub_periods()[1].length_years == 1
    # Venus-Venus-Venus pratyantar = 10/3 x 20/120 = 5/9 y.
    assert vv.sub_periods()[0].length_years == Fraction(5, 9)


def test_level_six_deha_optional():
    tl = vimshottari_from_moon(55.0, BIRTH, DashaSettings(levels=6))
    chain = tl.at(datetime(2010, 6, 1, tzinfo=UTC), depth=6)
    assert [p.level for p in chain] == [1, 2, 3, 4, 5, 6]
    assert chain[-1].level_name == "Deha"
    assert sum(c.length_years for c in chain[-2].sub_periods()) == chain[-2].length_years


# --- at() ----------------------------------------------------------------------


def test_at_chain_and_exact_boundaries():
    tl = vimshottari_from_moon(10.0, BIRTH)
    chain = tl.at(BIRTH, depth=5)
    assert [p.level for p in chain] == [1, 2, 3, 4, 5]
    assert chain[0].lord is Body.KETU
    for parent, child in itertools.pairwise(chain):
        assert child in parent.sub_periods()
        assert child.start <= BIRTH < child.end
    venus = tl.mahadashas[1]
    # Exact boundary belongs to the period that starts there (half-open).
    assert tl.at(venus.start, depth=3) == (
        venus,
        venus.sub_periods()[0],
        venus.sub_periods()[0].sub_periods()[0],
    )
    assert tl.at(venus.start - US, depth=1)[0].lord is Body.KETU
    # Inner boundaries: every antardasha start inside Venus.
    for ad in venus.sub_periods():
        assert tl.at(ad.start, depth=2)[1] == ad
        assert tl.at(ad.end - US, depth=2)[1] == ad
        for pd in ad.sub_periods():
            assert tl.at(pd.start, depth=3)[2] == pd
    # The notional start of the first MD (before birth) is valid; before it is not.
    assert tl.at(tl.cycle_start, depth=1)[0] == tl.mahadashas[0]
    with pytest.raises(ValueError):
        tl.at(tl.cycle_start - US)


def test_at_beyond_first_cycle_and_input_checks():
    tl = vimshottari_from_moon(10.0, BIRTH)
    end = tl.mahadashas[-1].end
    nxt = tl.at(end, depth=1)[0]
    assert nxt.lord is Body.KETU and nxt.start == end
    assert nxt.start_years - tl.mahadashas[0].start_years == 120
    assert tl.mahadasha(9) == nxt
    assert tl.mahadasha(18).start_years - tl.mahadashas[0].start_years == 240
    with pytest.raises(ValueError):
        tl.at(datetime(2010, 1, 1))  # naive
    with pytest.raises(ValueError):
        tl.at(BIRTH, depth=0)
    with pytest.raises(ValueError):
        tl.at(BIRTH, depth=6)  # deeper than settings.levels
    # Any timezone is accepted and means the same instant.
    ist = timezone(timedelta(hours=5, minutes=30))
    assert tl.at(datetime(2030, 1, 1, 5, 30, tzinfo=ist)) == tl.at(datetime(2030, 1, 1, tzinfo=UTC))


def test_periods_iteration():
    tl = vimshottari_from_moon(222.2, BIRTH)
    ads = list(tl.periods(level=2))
    assert len(ads) == 81
    assert ads[0].start == tl.cycle_start and ads[-1].end == tl.mahadashas[-1].end
    for a, b in itertools.pairwise(ads):
        assert a.end == b.start
    lo = datetime(2020, 1, 1, tzinfo=UTC)
    hi = datetime(2025, 1, 1, tzinfo=UTC)
    window = list(tl.periods(level=3, start=lo, end=hi))
    assert window[0].start <= lo < window[0].end
    assert window[-1].start < hi <= window[-1].end
    assert window[0] == tl.at(lo, depth=3)[2]
    assert list(tl) == list(tl.mahadashas)
    later = list(tl.periods(1, start=tl.mahadashas[-1].end, end=tl.mahadashas[-1].end + days(1)))
    assert len(later) == 1 and later[0].lord is tl.birth_lord


# --- year length ---------------------------------------------------------------


@pytest.mark.parametrize(
    "year_length, ydays",
    [
        (YearLength.JULIAN_365_25, Fraction("365.25")),
        (YearLength.GREGORIAN_365_2425, Fraction("365.2425")),
        (YearLength.TROPICAL_365_2422, Fraction("365.2422")),
        (YearLength.SIDEREAL_365_25636, Fraction("365.25636")),
        (YearLength.SAVANA_360, Fraction(360)),
    ],
)
def test_year_length_scales_every_boundary(year_length, ydays):
    s = DashaSettings(year_length=year_length)
    assert s.year_days == ydays
    tl = vimshottari_from_moon(77.7, BIRTH, s)
    assert tl.settings is s
    for md in tl.mahadashas:
        assert md.end - BIRTH == days(md.end_years * ydays)
        assert md.length_days == md.length_years * ydays
    ad = tl.mahadashas[2].sub_periods()[4]
    assert ad.start - BIRTH == days(ad.start_years * ydays)


def test_savana_vs_julian_differ_by_630_days_over_cycle():
    # R3 2.4: 120 x (365.25 - 360) = 630 days over a full cycle.
    a = vimshottari_from_moon(Fraction(40, 3), BIRTH)
    b = vimshottari_from_moon(Fraction(40, 3), BIRTH, DashaSettings(YearLength.SAVANA_360))
    assert a.mahadashas[-1].end - b.mahadashas[-1].end == timedelta(days=630)


def test_custom_year_length_and_validation():
    s = DashaSettings(YearLength.CUSTOM, custom_year_days=365.24219)
    assert s.year_days == Fraction("365.24219")  # float read via its decimal repr
    tl = vimshottari_from_moon(Fraction(40, 3), BIRTH, s)
    assert tl.mahadashas[0].end - BIRTH == days(20 * Fraction("365.24219"))
    with pytest.raises(ValueError):
        DashaSettings(YearLength.CUSTOM)
    with pytest.raises(ValueError):
        DashaSettings(YearLength.CUSTOM, custom_year_days=0)
    with pytest.raises(ValueError):
        DashaSettings(custom_year_days=Fraction(360))
    with pytest.raises(ValueError):
        DashaSettings(levels=0)
    with pytest.raises(ValueError):
        DashaSettings(levels=7)
    assert DashaSettings().year_length is YearLength.JULIAN_365_25  # documented default


def test_levels_setting_limits_generation():
    tl = vimshottari_from_moon(10.0, BIRTH, DashaSettings(levels=2))
    ad = tl.mahadashas[0].sub_periods()[0]
    assert ad.sub_periods() == ()
    assert len(tl.at(BIRTH, depth=2)) == 2


def test_birth_instant_input_checks():
    with pytest.raises(ValueError):
        vimshottari_from_moon(10.0, datetime(2000, 1, 1))
    with pytest.raises(ValueError):
        vimshottari_from_moon(float("nan"), BIRTH)
    ist = timezone(timedelta(hours=5, minutes=30))
    tl = vimshottari_from_moon(10.0, datetime(2000, 1, 1, 5, 30, tzinfo=ist))
    assert tl.birth_utc == BIRTH and tl.birth_utc.tzinfo is UTC


def test_no_drift_far_in_the_future():
    # Boundaries are computed from scratch: the 50th mahadasha (5 cycles + 5)
    # starts exactly 600 + sum of the first five lords' years after the first.
    tl = vimshottari_from_moon(10.0, BIRTH)
    m = tl.mahadasha(50)
    first5 = sum(YEARS[b] for b in VIMSHOTTARI.rotation(Body.KETU)[:5])
    assert m.start_years - tl.mahadashas[0].start_years == 600 + first5
    assert m.start - BIRTH == days(m.start_years * Fraction("365.25"))


# --- sensitivity ---------------------------------------------------------------


def test_sensitivity_matches_r3_table():
    # Moon 15 deg: 15 * 27 / 360 = 1.125 -> Bharani (Venus), f = 0.125.
    # Mean Moon speed 13.176 deg/day (R3 2.5):
    # (1 - 365.25 * 20 * 13.176 / (40/3)) / 1440 = -5.0122 days per minute.
    s = sensitivity_from_moon(15.0, 13.176)
    assert s.birth_lord is Body.VENUS
    expected = (1 - 365.25 * 20 * 13.176 / (40 / 3)) / 1440
    assert s.days_per_birth_minute == pytest.approx(expected, rel=1e-12)
    assert s.days_per_birth_minute == pytest.approx(-5.0, abs=0.05)
    # Per arcminute of Moon longitude: -365.25 * 20 / 800 = -9.13125 days.
    assert s.days_per_moon_arcminute == pytest.approx(-9.13125, rel=1e-12)
    # Remaining arc 0.875 * 40/3 = 11.6667 deg at 13.176 deg/day.
    assert s.minutes_to_next_lord == pytest.approx(0.875 * (40 / 3) / 13.176 * 1440)
    assert s.minutes_to_previous_lord == pytest.approx(0.125 * (40 / 3) / 13.176 * 1440)
    with pytest.raises(ValueError):
        sensitivity_from_moon(15.0, -1.0)


def test_sensitivity_agrees_with_finite_difference():
    # A birth one minute later has the Moon v/1440 deg further on; the first
    # boundary must move by days_per_birth_minute (exact: linear in f).
    lon, v = 100.0, 14.2
    s = sensitivity_from_moon(lon, v)
    a = vimshottari_from_moon(lon, BIRTH)
    b = vimshottari_from_moon(lon + v / 1440, BIRTH + timedelta(minutes=1))
    shift = (b.mahadashas[0].end - a.mahadashas[0].end) / timedelta(days=1)
    assert shift == pytest.approx(s.days_per_birth_minute, rel=1e-6)


# --- time zone helper ----------------------------------------------------------


def test_to_birth_timezone():
    birth = BirthData(datetime(2000, 1, 1, 5, 30), 13.08, 80.27, timezone="Asia/Kolkata")
    tl = vimshottari_from_moon(10.0, birth.to_utc())
    local = to_birth_timezone(tl.mahadashas[0].end, birth)
    # 2001-10-01 04:30 UTC = 10:00 IST.
    assert local.replace(tzinfo=None) == datetime(2001, 10, 1, 10, 0)
    assert local.utcoffset() == timedelta(hours=5, minutes=30)
    fixed = BirthData(datetime(2000, 1, 1), 0.0, 0.0, utc_offset_hours=-3.5)
    assert to_birth_timezone(BIRTH, fixed).utcoffset() == timedelta(hours=-3.5)
    lmt = BirthData(datetime(2000, 1, 1), 0.0, 90.0, lmt=True)
    assert to_birth_timezone(BIRTH, lmt).utcoffset() == timedelta(hours=6)
    assert to_birth_timezone(BIRTH, "Asia/Kolkata").hour == 5
    with pytest.raises(ValueError):
        to_birth_timezone(datetime(2000, 1, 1), birth)
