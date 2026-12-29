"""Dignity tables and classification (BPHS 3.49-58).

Expected values come from docs/research/03_vargas_dasha_dignity.md §3
(BPHS ch.3) or are derived by hand (comments).
"""

from __future__ import annotations

from datetime import datetime

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.dignity import (
    DignityOptions,
    DignityState,
    MoolatrikonaBasis,
    chart_dignities,
    classify_dignity,
    debilitation_point,
    dignities_from_signs,
    dignity_at,
    exaltation_point,
)
from quick_astro_engine.chart.dignity_tables import (
    MOOLATRIKONA_BPHS,
    OWN_SIGNS,
    MercuryMoolatrikona,
    MoonMoolatrikona,
    NodeDignity,
    VenusMoolatrikona,
    moolatrikona_ranges,
)
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.chart.relations import CompoundRelation
from quick_astro_engine.chart.signs import SEVEN_PLANETS, SIGN_LORDS, owned_signs
from quick_astro_engine.constants import Body

S = DignityState
Su, Mo, Ma, Me, Ju, Ve, Sa = SEVEN_PLANETS
Ar, Ta, Ge, Cn, Le, Vi, Li, Sc, Sg, Cp, Aq, Pi = range(12)

# --- tables vs research note --------------------------------------------------


def test_deep_exaltation_longitudes():
    # Research note §3.1: absolute deep exaltation [10, 33, 298, 165, 95, 357, 200].
    got = [exaltation_point(b).longitude for b in SEVEN_PLANETS]
    assert got == [10, 33, 298, 165, 95, 357, 200]


def test_debilitation_is_exaltation_plus_180():
    for b in SEVEN_PLANETS:
        assert debilitation_point(b).longitude == (exaltation_point(b).longitude + 180) % 360
    assert [debilitation_point(b).sign for b in SEVEN_PLANETS] == [Li, Sc, Cn, Pi, Cp, Vi, Ar]


def test_moolatrikona_bphs_ranges():
    exp = {
        Su: (Le, 0, 20), Mo: (Ta, 3, 30), Ma: (Ar, 0, 12), Me: (Vi, 15, 20),
        Ju: (Sg, 0, 10), Ve: (Li, 0, 15), Sa: (Aq, 0, 20),
    }  # fmt: skip
    for b, (s, a, e) in exp.items():
        r = MOOLATRIKONA_BPHS[b]
        assert (r.sign, r.start, r.end) == (s, a, e)


def test_moolatrikona_variants():
    t = moolatrikona_ranges(
        MoonMoolatrikona.FROM_4_TO_20, MercuryMoolatrikona.FROM_16_TO_20,
        VenusMoolatrikona.FROM_0_TO_5,
    )  # fmt: skip
    assert (t[Mo].start, t[Mo].end) == (4, 20)
    assert (t[Me].start, t[Me].end) == (16, 20)
    assert (t[Ve].start, t[Ve].end) == (0, 5)
    assert moolatrikona_ranges() == MOOLATRIKONA_BPHS


def test_own_signs_match_sign_lords():
    for b in SEVEN_PLANETS:
        assert OWN_SIGNS[b] == owned_signs(b)
    assert SIGN_LORDS == (Ma, Ve, Me, Mo, Su, Me, Ve, Ma, Ju, Sa, Sa, Ju)


def test_every_moolatrikona_sign_is_own_or_exaltation():
    for b, r in MOOLATRIKONA_BPHS.items():
        assert r.sign in OWN_SIGNS[b] or r.sign == exaltation_point(b).sign


# --- classification -------------------------------------------------------------


@pytest.mark.parametrize(
    "body, sign, deg, state",
    [
        (Su, Ar, 10.0, S.DEEP_EXALTATION),  # exact point
        (Su, Ar, 10.9, S.DEEP_EXALTATION),  # within the 1 deg orb
        (Su, Ar, 12.0, S.EXALTED),
        (Su, Li, 10.0, S.DEEP_DEBILITATION),
        (Su, Li, 25.0, S.DEBILITATED),
        (Su, Le, 19.99, S.MOOLATRIKONA),
        (Su, Le, 20.0, S.OWN_SIGN),  # half-open MT range [0, 20)
        (Mo, Ta, 0.5, S.EXALTED),  # [0,3) exalted, 2.5 deg from the point
        (Mo, Ta, 2.5, S.DEEP_EXALTATION),
        (Mo, Ta, 3.0, S.MOOLATRIKONA),  # research note §3.2: [3,30) MT
        (Mo, Ta, 29.9, S.MOOLATRIKONA),
        (Mo, Cn, 12.0, S.OWN_SIGN),
        (Mo, Sc, 3.0, S.DEEP_DEBILITATION),
        (Ma, Ar, 11.99, S.MOOLATRIKONA),
        (Ma, Ar, 12.0, S.OWN_SIGN),
        (Ma, Sc, 1.0, S.OWN_SIGN),
        (Ma, Cp, 28.0, S.DEEP_EXALTATION),
        (Me, Vi, 5.0, S.EXALTED),  # [0,15) exalted
        (Me, Vi, 14.5, S.DEEP_EXALTATION),
        (Me, Vi, 15.0, S.MOOLATRIKONA),  # [15,20) MT
        (Me, Vi, 20.0, S.OWN_SIGN),  # [20,30) own
        (Me, Ge, 3.0, S.OWN_SIGN),
        (Me, Pi, 15.0, S.DEEP_DEBILITATION),
        (Ju, Sg, 9.99, S.MOOLATRIKONA),
        (Ju, Sg, 10.0, S.OWN_SIGN),
        (Ju, Cn, 20.0, S.EXALTED),
        (Ju, Cp, 5.0, S.DEEP_DEBILITATION),
        (Ve, Li, 14.0, S.MOOLATRIKONA),
        (Ve, Li, 15.0, S.OWN_SIGN),
        (Ve, Pi, 27.0, S.DEEP_EXALTATION),
        (Ve, Vi, 1.0, S.DEBILITATED),
        (Sa, Aq, 19.0, S.MOOLATRIKONA),
        (Sa, Cp, 19.0, S.OWN_SIGN),
        (Sa, Li, 20.5, S.DEEP_EXALTATION),
        (Sa, Ar, 20.0, S.DEEP_DEBILITATION),
    ],
)
def test_dignity_states(body, sign, deg, state):
    assert classify_dignity(body, sign, deg).state is state


def test_deep_orb_option():
    assert classify_dignity(Su, Ar, 10.5, options=DignityOptions(deep_orb_deg=0.0)).state is (
        S.EXALTED
    )
    assert classify_dignity(Su, Ar, 10.0, options=DignityOptions(deep_orb_deg=0.0)).state is (
        S.DEEP_EXALTATION
    )
    r = classify_dignity(Su, Ar, 13.0)
    assert r.distance_from_deep_exaltation == pytest.approx(3.0)
    assert classify_dignity(Su, Li, 10.0).distance_from_deep_exaltation == pytest.approx(180.0)


def test_moolatrikona_variant_options():
    o = DignityOptions(moon_moolatrikona=MoonMoolatrikona.FROM_4_TO_20)
    # [0, 4) is now the exaltation portion; 3.5 is 0.5 deg from the deep point.
    assert classify_dignity(Mo, Ta, 3.5, options=o).state is S.DEEP_EXALTATION
    assert classify_dignity(Mo, Ta, 0.5, options=o).state is S.EXALTED
    assert classify_dignity(Mo, Ta, 10.0, options=o).state is S.MOOLATRIKONA
    # Taurus 20-30 is not the Moon's own sign: falls back to exalted.
    assert classify_dignity(Mo, Ta, 25.0, options=o).state is S.EXALTED
    o = DignityOptions(mercury_moolatrikona=MercuryMoolatrikona.FROM_16_TO_20)
    assert classify_dignity(Me, Vi, 15.5, options=o).state is S.DEEP_EXALTATION
    assert classify_dignity(Me, Vi, 16.0, options=o).state is S.MOOLATRIKONA
    o = DignityOptions(venus_moolatrikona=VenusMoolatrikona.FROM_0_TO_5)
    assert classify_dignity(Ve, Li, 6.0, options=o).state is S.OWN_SIGN


def test_whole_sign_moolatrikona_basis():
    o = DignityOptions(moolatrikona_basis=MoolatrikonaBasis.WHOLE_SIGN)
    assert classify_dignity(Su, Le, 25.0, options=o).state is S.MOOLATRIKONA
    # Moon in Taurus: exaltation sign outranks the MT sign when judged by sign.
    assert classify_dignity(Mo, Ta, 20.0, options=o).state is S.EXALTED


def test_sign_only_mode():
    r = classify_dignity(Su, Ar)
    assert r.state is S.EXALTED and r.distance_from_deep_exaltation is None
    assert classify_dignity(Su, Le).state is S.MOOLATRIKONA
    assert classify_dignity(Ma, Sc).state is S.OWN_SIGN


def test_compound_relation_with_lord():
    # Sun in Taurus (lord Venus).  Sun -> Venus naturally enemy.
    # Venus in Gemini = 2nd from Taurus -> temporary friend -> compound neutral.
    r = classify_dignity(Su, Ta, 5.0, lord_sign=Ge)
    assert r.compound_relation_to_lord is CompoundRelation.NEUTRAL and r.state is S.NEUTRAL
    # Venus in Libra = 6th from Taurus -> temporary enemy -> great enemy.
    assert classify_dignity(Su, Ta, 5.0, lord_sign=Li).state is S.GREAT_ENEMY
    # Jupiter in Aries (lord Mars, natural friend); Mars in Cancer = 4th -> great friend.
    assert classify_dignity(Ju, Ar, 1.0, lord_sign=Cn).state is S.GREAT_FRIEND
    # Moon in Aries: the Moon's natural view of Mars is neutral; Mars also in
    # Aries = 1st from the Moon -> temporary enemy -> compound enemy.
    assert classify_dignity(Mo, Ar, 1.0, lord_sign=Ar).state is S.ENEMY
    # Without the lord's position only the natural relation is used.
    r = classify_dignity(Su, Ta, 5.0)
    assert r.state is S.ENEMY and r.compound_relation_to_lord is None


def test_flags_independent_of_state():
    r = classify_dignity(Mo, Ta, 10.0)
    assert r.state is S.MOOLATRIKONA and r.exalted_sign and r.moolatrikona and not r.own_sign
    r = classify_dignity(Me, Vi, 25.0)
    assert r.state is S.OWN_SIGN and r.exalted_sign and r.own_sign and not r.moolatrikona


def test_nodes():
    assert classify_dignity(Body.RAHU, Ta, 10.0).state is S.NOT_APPLICABLE
    a = DignityOptions(node_dignity=NodeDignity.TAURUS_SCORPIO)
    assert classify_dignity(Body.RAHU, Ta, 10.0, options=a).state is S.EXALTED
    assert classify_dignity(Body.RAHU, Sc, 10.0, options=a).state is S.DEBILITATED
    assert classify_dignity(Body.KETU, Sc, 10.0, options=a).state is S.EXALTED
    assert classify_dignity(Body.KETU, Ge, 10.0, options=a).state is S.NOT_APPLICABLE
    b = DignityOptions(node_dignity=NodeDignity.GEMINI_SAGITTARIUS)
    assert classify_dignity(Body.RAHU, Ge, 3.0, options=b).state is S.EXALTED
    assert classify_dignity(Body.KETU, Ge, 3.0, options=b).state is S.DEBILITATED
    assert classify_dignity(Body.PLUTO, Ar, 1.0).state is S.NOT_APPLICABLE


def test_invalid_input():
    with pytest.raises(ValueError):
        classify_dignity(Su, 12, 1.0)
    with pytest.raises(ValueError):
        classify_dignity(Su, 0, 30.0)


def test_dignities_from_signs_uses_given_positions():
    signs = {Su: Ta, Ve: Li, Mo: Cn}
    d = dignities_from_signs(signs)
    assert d[Su].state is S.GREAT_ENEMY  # as in test_compound_relation_with_lord
    assert d[Ve].state is S.MOOLATRIKONA  # by sign (no degree given)
    assert d[Mo].state is S.OWN_SIGN


# --- integration ----------------------------------------------------------------


@pytest.fixture(scope="module")
def chart():
    try:
        return rasi_chart(
            BirthData(datetime(1990, 7, 15, 10, 30), 13.0827, 80.2707, "Asia/Kolkata")
        )
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


def test_chart_dignities_consistent(chart):
    d = chart_dignities(chart)
    assert set(d) == set(chart.grahas)
    for b, r in d.items():
        sid = chart.grahas[b].sidereal
        lord = SIGN_LORDS[sid.sign_index]
        direct = classify_dignity(
            b, sid.sign_index, sid.degree_in_sign, chart.grahas[lord].sidereal.sign_index
        )
        assert r.state is direct.state
    assert d[Body.RAHU].state is S.NOT_APPLICABLE


def test_dignity_at_other_longitude(chart):
    # Transit-style query: Sun at 10 deg sidereal is deep exaltation regardless of chart.
    assert dignity_at(chart, Su, 10.0).state is S.DEEP_EXALTATION
