"""Varga spot values, invariants, deities, registry and chart integration.

Spot values are derived by hand from the BPHS ch.6 rules (research note
docs/research/03_vargas_dasha_dignity.md §1.2-1.3); each derivation is in the
comment.  Sign indices: 0 Ar 1 Ta 2 Ge 3 Cn 4 Le 5 Vi 6 Li 7 Sc 8 Sg 9 Cp 10 Aq 11 Pi.
"""

from __future__ import annotations

import math
import random
from datetime import datetime
from fractions import Fraction

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import Body
from quick_astro_engine.vargas import (
    D60_DEITIES,
    DASHAVARGA,
    DIVISIONS,
    SAPTAVARGA,
    SHADVARGA,
    SHODASHAVARGA,
    VARGA_NAMES,
    VARGA_REGISTRY,
    DeityNature,
    VargaConvention,
    VargaRule,
    conventions_for,
    d30_lord,
    d60_deity,
    get_rule,
    register_varga,
    varga_chart,
    varga_charts,
    varga_position,
    varga_sign,
)

C = VargaConvention
Ar, Ta, Ge, Cn, Le, Vi, Li, Sc, Sg, Cp, Aq, Pi = range(12)


def sign(lon: float, n: int, conv: VargaConvention | None = None) -> int:
    return varga_position(lon, n, conv)[0]


# --- BPHS spot values -----------------------------------------------------------

BPHS_SPOTS = [
    # (division, D1 sign, degree, expected varga sign)  derivation
    (1, Sc, 17.5, Sc),  # D1 is the sign itself
    (2, Ar, 10.0, Le),  # odd sign, first 15 deg -> Sun's hora (Leo)
    (2, Ta, 5.0, Cn),  # even sign, first half -> Moon's hora (Cancer)
    (2, Ta, 20.0, Le),  # even sign, second half -> Leo
    (3, Ta, 15.0, Vi),  # k = 1 -> 5th from Taurus = Virgo
    (3, Pi, 25.0, Sc),  # k = 2 -> 9th from Pisces = Scorpio
    (4, Ge, 20.0, Sg),  # k = floor(20/7.5) = 2 -> 7th from Gemini = Sagittarius
    (7, Ar, 29.0, Li),  # odd, k = floor(29*7/30) = 6 -> Aries + 6 = Libra
    (7, Ta, 5.0, Sg),  # even, k = 1 -> from 7th (Scorpio) + 1 = Sagittarius
    (9, Le, 15.0, Le),  # fixed: start 9th from Leo = Aries; k = 4 -> Leo
    (9, Ge, 1.0, Li),  # dual: start 5th from Gemini = Libra; k = 0
    (9, Cn, 29.0, Pi),  # movable: start Cancer; k = 8 -> Pisces
    (10, Cn, 7.0, Ta),  # even: start 9th from Cancer = Pisces; k = 2 -> Taurus
    (10, Le, 29.9, Ta),  # odd: start Leo; k = 9 -> Leo + 9 = Taurus
    (12, Vi, 29.0, Le),  # k = 11 -> Virgo + 11 = Leo
    (16, Ta, 3.0, Vi),  # fixed: start Leo; k = floor(3/1.875) = 1 -> Virgo
    (16, Pi, 29.0, Pi),  # dual: start Sagittarius; k = floor(29/1.875) = 15 -> Sg + 15 = Pisces
    (20, Ge, 10.0, Aq),  # dual: start Leo; k = floor(10/1.5) = 6 -> Aquarius
    (20, Sc, 0.5, Sg),  # fixed: start Sagittarius; k = 0
    (24, Ar, 2.0, Vi),  # odd: start Leo; k = floor(2/1.25) = 1 -> Virgo
    (24, Ta, 2.0, Le),  # even: start Cancer; k = 1 -> Leo
    (27, Cn, 10.0, Li),  # water: start Capricorn; k = 9 -> Cp + 9 = Libra
    (27, Ta, 29.5, Vi),  # earth: start Cancer; k = floor(26.55) = 26 -> Cn + 26 = Virgo
    (30, Ar, 7.0, Aq),  # odd 5-10: Saturn -> Aquarius
    (30, Ar, 18.0, Ge),  # odd 18-25: Mercury -> Gemini
    (30, Ta, 7.0, Vi),  # even 5-12: Mercury -> Virgo
    (30, Ta, 12.0, Pi),  # even 12-20: Jupiter -> Pisces (edge)
    (30, Cn, 27.0, Sc),  # even 25-30: Mars -> Scorpio
    (40, Ta, 1.0, Sc),  # even: start Libra; k = floor(1/0.75) = 1 -> Scorpio
    (40, Aq, 29.9, Cn),  # odd: start Aries; k = 39 -> Ar + 39 = Cancer
    (45, Sg, 1.0, Cp),  # dual: start Sagittarius; k = floor(1/(2/3)) = 1 -> Capricorn
    (45, Ta, 10.0, Sc),  # fixed: start Leo; k = 15 -> Le + 15 = Scorpio
    (60, Ge, 12.25, Ge),  # k = floor(2*12.25) = 24 -> Gemini + 24 = Gemini
    (60, Cn, 0.2, Cn),  # k = 0 -> the sign itself
    (60, Ar, 29.9, Pi),  # k = 59 -> Aries + 59 = Pisces
]


@pytest.mark.parametrize("n, s, d, exp", BPHS_SPOTS)
def test_bphs_spot_values(n, s, d, exp):
    assert sign(30.0 * s + d, n) == exp


def test_every_bphs_division_has_spot_values():
    assert {row[0] for row in BPHS_SPOTS} == set(DIVISIONS)


# --- variant spot values -----------------------------------------------------------

VARIANT_SPOTS = [
    (2, C.PARIVRITTI, Ta, 20.0, Cn),  # 2*1 + 1 = 3
    (2, C.SOMANATHA, Ar, 20.0, Ta),  # research example: Aries -> (Ar, Ta)
    (2, C.SOMANATHA, Ta, 2.0, Pi),  # Taurus -> (Pi, Aq)
    (2, C.SOMANATHA, Ge, 16.0, Cn),  # Gemini -> (Ge, Cn)
    (2, C.SOMANATHA, Cn, 16.0, Sg),  # Cancer -> (Cp, Sg)
    (2, C.PARIVRITTI_EVEN_REVERSE, Ta, 2.0, Cn),  # even: 2 + (1 - 0) = 3
    (3, C.JAGANNATHA, Ta, 0.0, Cp),  # research example Taurus -> Cp, Ta, Vi
    (3, C.JAGANNATHA, Ta, 10.0, Ta),
    (3, C.JAGANNATHA, Ta, 20.0, Vi),
    (3, C.PARIVRITTI, Ge, 25.0, Sg),  # 3*2 + 2 = 8
    (7, C.EVEN_BACKWARD, Ta, 5.0, Li),  # 7th from Taurus = Scorpio, 1 back = Libra
    (7, C.EVEN_ENDS_IN_SEVENTH, Ta, 29.0, Sc),  # Taurus - 6 = Scorpio (the 7th)
    (9, C.PARIVRITTI_EVEN_REVERSE, Ta, 0.5, Vi),  # even, k=0: 9*1 + (9-1-0) = 17 -> Virgo
    (10, C.EVEN_BACKWARD, Cn, 7.0, Cp),  # Pisces - 2 = Capricorn
    (12, C.EVEN_BACKWARD, Ta, 0.5, Ta),  # even, k = 0: the sign itself
    (12, C.EVEN_BACKWARD, Ta, 5.5, Pi),  # even, k = 2: Taurus - 2 = Pisces
    (24, C.EVEN_BACKWARD, Ta, 2.0, Ge),  # PVR: Cancer, Gemini, Taurus ...
    (24, C.EVEN_BACKWARD, Ta, 29.9, Le),  # k = 23: Cancer - 23 = Leo
    (24, C.DOUBLE_REVERSE, Ta, 2.0, Vi),  # every sign from Leo: k = 1 -> Virgo
    (30, C.CYCLIC_FROM_SIGN, Ge, 7.5, Cp),  # k = 7: Gemini + 7 = Capricorn
    (60, C.PARIVRITTI, Ta, 0.2, Ar),  # 60*1 + 0 = 0 mod 12
    (60, C.EVEN_BACKWARD, Ta, 1.2, Pi),  # even, k = floor(2.4) = 2: Taurus - 2 = Pisces
]


@pytest.mark.parametrize("n, conv, s, d, exp", VARIANT_SPOTS)
def test_variant_spot_values(n, conv, s, d, exp):
    assert sign(30.0 * s + d, n, conv) == exp


# --- invariants ---------------------------------------------------------------------


def _random_longitudes(count: int = 4000) -> list[float]:
    rng = random.Random(20261229)
    return [rng.uniform(0.0, 360.0) for _ in range(count)]


def test_d9_equals_floor_l_times_108_over_360():
    # Research note §1.2: BPHS navamsa = cyclic from Aries (exact rational floor).
    for lon in _random_longitudes():
        exp = math.floor(Fraction(lon) * 108 / 360) % 12
        assert sign(lon, 9) == exp


def test_d27_equals_floor_l_times_324_over_360():
    for lon in _random_longitudes():
        assert sign(lon, 27) == math.floor(Fraction(lon) * 324 / 360) % 12


def test_d9_and_d27_bphs_equal_parivritti():
    for lon in _random_longitudes(1000):
        assert sign(lon, 9) == sign(lon, 9, C.PARIVRITTI)
        assert sign(lon, 27) == sign(lon, 27, C.PARIVRITTI)


def test_d60_parivritti_is_from_aries():
    for lon in _random_longitudes(1000):
        assert sign(lon, 60, C.PARIVRITTI) == math.floor(Fraction(lon) * 2) % 12


def test_d1_identity():
    for lon in _random_longitudes(1000):
        s, part, deg = varga_position(lon, 1)
        assert s == int(lon // 30) and part == 0 and deg == pytest.approx(lon - 30 * s)


@pytest.mark.parametrize("n", [n for n in DIVISIONS if n not in (1, 30)])
def test_degree_in_varga_sign_is_d_times_n_mod_30(n):
    for lon in _random_longitudes(300):
        d = lon % 30.0
        _, _, deg = varga_position(lon, n)
        assert deg == pytest.approx((d * n) % 30.0, abs=1e-9)


def test_d30_has_no_degree():
    assert varga_position(7.0, 30)[2] is None


# --- D60 deities and D30 lords --------------------------------------------------------


def test_d60_table_shape_and_spot_names():
    assert len(D60_DEITIES) == 60
    assert D60_DEITIES[0] == ("Ghora", DeityNature.MALEFIC)
    assert D60_DEITIES[59] == ("Chandrarekha", DeityNature.BENEFIC)
    # research note §1.5 counts: names repeated in the list
    names = [n for n, _ in D60_DEITIES]
    assert names.count("Kala") == 3 and names.count("Amrita") == 3


def test_d60_deity_odd_and_even_order():
    # Gemini (odd) 12.25 deg -> part 25 -> "Deva" (B)
    d = d60_deity(Ge, 12.25)
    assert (d.part, d.name, d.nature) == (25, "Deva", DeityNature.BENEFIC)
    # Cancer (even) 0.2 deg -> part 1 -> reversed: entry 60 "Chandrarekha"
    d = d60_deity(Cn, 0.2)
    assert (d.part, d.name) == (1, "Chandrarekha")
    # Taurus (even) 29.9 deg -> part 60 -> entry 1 "Ghora"
    assert d60_deity(Ta, 29.9).name == "Ghora"
    assert "UNVERIFIED" in d.source


def test_d30_lords():
    # BPHS 6.27-28: odd Ma 0-5, Sa 5-10, Ju 10-18, Me 18-25, Ve 25-30; even reversed.
    odd = [(0, Body.MARS), (5, Body.SATURN), (10, Body.JUPITER), (18, Body.MERCURY),
           (25, Body.VENUS), (29.99, Body.VENUS)]  # fmt: skip
    even = [(0, Body.VENUS), (5, Body.MERCURY), (12, Body.JUPITER), (20, Body.SATURN),
            (25, Body.MARS), (11.99, Body.MERCURY)]  # fmt: skip
    for d, lord in odd:
        assert d30_lord(Li, d) is lord
    for d, lord in even:
        assert d30_lord(Cp, d) is lord


def test_d30_varga_sign_is_owned_by_part_lord():
    # Odd signs map to the lord's odd sign, even signs to its even sign (PVR Ch.6).
    from quick_astro_engine.chart.signs import sign_lord

    for s in range(12):
        for d in (1, 6, 11, 13, 19, 21, 26):
            vs = varga_position(30 * s + d, 30)[0]
            assert sign_lord(vs) is d30_lord(s, d)
            assert (vs % 2) == (s % 2)


# --- groups and registry ----------------------------------------------------------------


def test_varga_groups():
    assert SHADVARGA == (1, 2, 3, 9, 12, 30)
    assert set(SAPTAVARGA) == set(SHADVARGA) | {7}
    assert set(DASHAVARGA) == set(SAPTAVARGA) | {10, 16, 60}
    assert SHODASHAVARGA == DIVISIONS and len(SHODASHAVARGA) == 16
    assert set(VARGA_NAMES) == set(DIVISIONS)


def test_registry_has_bphs_for_all_and_named_variants():
    for n in DIVISIONS:
        assert (n, C.BPHS) in VARGA_REGISTRY
        assert conventions_for(n)[0] is C.BPHS
        assert not get_rule(n).unverified
    assert C.JAGANNATHA in conventions_for(3)
    assert C.EVEN_BACKWARD in conventions_for(24)
    assert get_rule(24, C.DOUBLE_REVERSE).unverified


def test_unknown_rule_raises():
    with pytest.raises(KeyError, match="available"):
        get_rule(9, C.JAGANNATHA)
    with pytest.raises(ValueError):
        varga_sign(12, 1.0, 9)


def test_register_varga_extension_point():
    rule = VargaRule(5, C.PARIVRITTI, "test D5", "test", True, lambda s, d: ((5 * s) % 12, 0, None))
    register_varga(rule)
    try:
        assert varga_position(31.0, 5, C.PARIVRITTI)[0] == 5
        with pytest.raises(ValueError):
            register_varga(rule)
    finally:
        del VARGA_REGISTRY[(5, C.PARIVRITTI)]


# --- integration through rasi_chart ---------------------------------------------------


@pytest.fixture(scope="module")
def chart():
    try:
        return rasi_chart(
            BirthData(datetime(1990, 7, 15, 10, 30), 13.0827, 80.2707, "Asia/Kolkata")
        )
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


def test_varga_chart_d1_matches_rasi(chart):
    v = varga_chart(chart, 1)
    assert v.lagna.sign_index == chart.lagna.sign_index
    for b, g in chart.grahas.items():
        assert v.grahas[b].sign_index == g.sidereal.sign_index
        assert v.grahas[b].house == (g.sidereal.sign_index - chart.lagna.sign_index) % 12 + 1


def test_varga_chart_navamsa_invariant(chart):
    v = varga_chart(chart, 9)
    for b, g in chart.grahas.items():
        exp = math.floor(Fraction(g.sidereal.longitude) * 108 / 360) % 12
        assert v.grahas[b].sign_index == exp
    assert v.lagna.sign_index == math.floor(Fraction(chart.lagna.longitude) * 108 / 360) % 12
    assert v.lagna.house == 1
    for p in v.grahas.values():
        assert p.house == (p.sign_index - v.lagna.sign_index) % 12 + 1


def test_varga_charts_all_sixteen(chart):
    charts = varga_charts(chart)
    assert set(charts) == set(SHODASHAVARGA)
    d60 = charts[60]
    assert all(p.deity is not None and p.deity_nature is not None for p in d60.grahas.values())
    d30 = charts[30]
    assert all(p.part_lord is not None and p.degree_in_sign is None for p in d30.grahas.values())
    for n, vc in charts.items():
        assert vc.convention is C.BPHS and not vc.unverified
        for b, p in vc.grahas.items():
            assert (p.sign_index, p.part, p.degree_in_sign) == varga_position(
                chart.grahas[b].sidereal.longitude, n
            )


def test_varga_chart_with_convention(chart):
    v = varga_chart(chart, 24, C.EVEN_BACKWARD)
    assert v.convention is C.EVEN_BACKWARD and "PVR" in v.rule_description
