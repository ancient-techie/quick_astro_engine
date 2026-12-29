"""Graha drishti: sign-based aspects (BPHS 26.3-4) and sphuta drishti virupas.

Virupa expectations are hand evaluations of the piecewise curve in
docs/research/03_vargas_dasha_dignity.md §4.2 (BPHS 26.6-12, Raman tabulation).
"""

from __future__ import annotations

from datetime import datetime
from fractions import Fraction

import pytest

from quick_astro_engine.chart.aspects import (
    NodeAspects,
    SphutaDrishtiMode,
    aspect_matrix,
    aspect_matrix_from_positions,
    aspects_sign,
    full_aspect_houses,
    house_aspect_strength,
    sphuta_drishti,
)
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import Body

Su, Mo, Ma, Me, Ju, Ve, Sa, Ra, Ke = (
    Body.SUN, Body.MOON, Body.MARS, Body.MERCURY, Body.JUPITER, Body.VENUS, Body.SATURN,
    Body.RAHU, Body.KETU,
)  # fmt: skip

# --- sign-based ---------------------------------------------------------------------


def test_full_aspects():
    for b in (Su, Mo, Me, Ve):
        assert full_aspect_houses(b) == {7}
    assert full_aspect_houses(Ma) == {4, 7, 8}
    assert full_aspect_houses(Ju) == {5, 7, 9}
    assert full_aspect_houses(Sa) == {3, 7, 10}
    assert full_aspect_houses(Ra) == frozenset() and full_aspect_houses(Ke) == frozenset()
    assert full_aspect_houses(Ra, NodeAspects.SEVENTH) == {7}
    assert full_aspect_houses(Ke, NodeAspects.FIFTH_SEVENTH_NINTH) == {5, 7, 9}


def test_partial_strengths():
    # BPHS 26.3: 3/10 quarter, 5/9 half, 4/8 three quarters, 7 full.
    exp = {3: Fraction(1, 4), 10: Fraction(1, 4), 5: Fraction(1, 2), 9: Fraction(1, 2),
           4: Fraction(3, 4), 8: Fraction(3, 4), 7: Fraction(1)}  # fmt: skip
    for h in range(1, 13):
        assert house_aspect_strength(Su, h) == exp.get(h, 0)
    # Specials raise their pair to full.
    assert house_aspect_strength(Ma, 4) == 1 and house_aspect_strength(Ma, 5) == Fraction(1, 2)
    assert house_aspect_strength(Ju, 9) == 1 and house_aspect_strength(Ju, 3) == Fraction(1, 4)
    assert house_aspect_strength(Sa, 10) == 1 and house_aspect_strength(Sa, 8) == Fraction(3, 4)
    assert house_aspect_strength(Ra, 7) == 0
    assert house_aspect_strength(Ra, 7, NodeAspects.SEVENTH) == 1
    with pytest.raises(ValueError):
        house_aspect_strength(Su, 13)


def test_aspects_sign():
    # Saturn in Aries aspects Gemini (3rd), Libra (7th), Capricorn (10th).
    hits = {s for s in range(12) if aspects_sign(Sa, 0, s)}
    assert hits == {2, 6, 9}
    # Mars in Pisces aspects Gemini (4th), Virgo (7th), Libra (8th).
    assert {s for s in range(12) if aspects_sign(Ma, 11, s)} == {2, 5, 6}


# --- sphuta drishti -----------------------------------------------------------------


@pytest.mark.parametrize(
    "a, v",
    [
        (0, 0), (29.99, 0), (30, 0), (45, 7.5), (60, 15), (75, 30), (90, 45),
        (105, 37.5), (120, 30), (135, 15), (150, 0), (165, 30), (180, 60),
        (210, 45), (240, 30), (270, 15), (299.99, 0.005), (300, 0), (330, 0),
    ],
)  # fmt: skip
def test_base_curve_values(a, v):
    # Sun has no special aspect: the bare BPHS curve.
    assert sphuta_drishti(100.0, 100.0 + a, Su) == pytest.approx(v)


def test_base_curve_continuous_at_breakpoints():
    for x in (30, 60, 90, 120, 150, 180, 300):
        left = sphuta_drishti(0.0, x - 1e-9, Mo)
        right = sphuta_drishti(0.0, x, Mo)
        assert left == pytest.approx(right, abs=1e-6)


@pytest.mark.parametrize(
    "body, peaks",
    [(Sa, (60, 270)), (Ma, (90, 210)), (Ju, (120, 240))],
)
def test_special_aspects_peak_at_60(body, peaks):
    # Raman add-on: Saturn +45, Mars +15, Jupiter +30 in their segments.
    for a in peaks:
        assert sphuta_drishti(0.0, float(a), body) == pytest.approx(60.0)


def test_special_addon_values():
    assert sphuta_drishti(0, 75, Sa) == pytest.approx(30 + 45)  # base a-45 = 30
    assert sphuta_drishti(0, 105, Ma) == pytest.approx(37.5 + 15)
    assert sphuta_drishti(0, 135, Ju) == pytest.approx(15 + 30)
    assert sphuta_drishti(0, 285, Sa) == pytest.approx(7.5 + 45)  # (300-285)/2 + 45
    # Outside their segments the specials follow the base curve.
    assert sphuta_drishti(0, 45, Ma) == pytest.approx(7.5)


def test_bphs_literal_saturn():
    m = SphutaDrishtiMode.BPHS_LITERAL
    # [30,60): 2(a-30); [60,90): 60 - (a-60)/2
    for a, v in ((30, 0), (45, 30), (59.99, 59.98), (60, 60), (75, 52.5), (89.99, 45.005)):
        assert sphuta_drishti(0, a, Sa, m) == pytest.approx(v)
    assert sphuta_drishti(0, 90, Sa, m) == pytest.approx(45)  # continuous into base
    # Mars, Jupiter and Saturn's 10th keep the add-on (UNVERIFIED literal text).
    assert sphuta_drishti(0, 90, Ma, m) == pytest.approx(60)
    assert sphuta_drishti(0, 270, Sa, m) == pytest.approx(60)


def test_range_and_nodes():
    for body in (Su, Mo, Ma, Me, Ju, Ve, Sa):
        for mode in SphutaDrishtiMode:
            for i in range(3600):
                a = i / 10.0
                v = sphuta_drishti(0.0, a, body, mode)
                if body is Sa and mode is SphutaDrishtiMode.RAMAN_ADDON and 60 <= a < 90:
                    # Research-note formula: base (a - 45) + 45 = a, i.e. 60..90.
                    # Exceeds a full aspect; flagged in chart/aspects.py.
                    assert v == pytest.approx(a)
                else:
                    assert 0.0 <= v <= 60.0 + 1e-12
    assert sphuta_drishti(0, 180, Ra) == 0 and sphuta_drishti(0, 180, Ke) == 0


def test_wraparound():
    assert sphuta_drishti(350.0, 170.0, Su) == pytest.approx(60.0)


# --- matrix -------------------------------------------------------------------------


def test_matrix_from_positions():
    lons = {Sa: 5.0, Mo: 65.0, Ju: 125.0, Su: 185.0}
    m = aspect_matrix_from_positions(lons, lagna_sign=0)
    e = m.get(Sa, Mo)
    assert e.house == 3 and e.full and e.virupas == pytest.approx(60.0)
    assert m.get(Su, Sa).house == 7 and m.get(Su, Sa).full
    assert m.get(Mo, Sa).house == 11 and not m.get(Mo, Sa).full
    assert m.houses_aspected[Sa] == {3, 7, 10}  # lagna Aries, Saturn in Aries
    # Jupiter in Leo (house 5): 5th, 7th, 9th from Leo = Sg, Aq, Ar = houses 9, 11, 1
    assert m.houses_aspected[Ju] == {9, 11, 1}
    assert set(m.aspected_by(Mo)) == {Sa}
    assert len(m.entries) == 4 * 3


@pytest.fixture(scope="module")
def chart():
    try:
        return rasi_chart(
            BirthData(datetime(1990, 7, 15, 10, 30), 13.0827, 80.2707, "Asia/Kolkata")
        )
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


def test_chart_matrix(chart):
    m = aspect_matrix(chart)
    n = len(chart.grahas)
    assert len(m.entries) == n * (n - 1)
    for (p, q), e in m.entries.items():
        h = (chart.grahas[q].sidereal.sign_index - chart.grahas[p].sidereal.sign_index) % 12 + 1
        assert e.house == h
        assert e.full == (h in full_aspect_houses(p))
        assert e.virupas == sphuta_drishti(
            chart.grahas[p].sidereal.longitude, chart.grahas[q].sidereal.longitude, p
        )
    assert m.houses_aspected[Ra] == frozenset()
