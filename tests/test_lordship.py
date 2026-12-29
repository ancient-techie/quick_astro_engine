"""House lordship, groups, marakas and functional nature.

Reference data for functional nature: the per-lagna lists of BPHS 34.19-44
(archive.org djvu text, "Santhanam additions" edition) as tabulated in
docs/research/03_vargas_dasha_dignity.md §5.3.  They are *test data only*; the
engine computes functional nature algorithmically (chart/lordship.py).
"""

from __future__ import annotations

from datetime import datetime

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.lordship import (
    FunctionalNature,
    FunctionalNatureOptions,
    HouseGroup,
    HouseLordBasis,
    chart_house_lords,
    functional_nature,
    functional_natures,
    house_groups,
    house_lord,
    houses_owned,
    maraka_lords,
    maraka_planets,
    whole_sign_house_lords,
    yogakarakas,
)
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.chart.signs import SEVEN_PLANETS, SIGN_LORDS
from quick_astro_engine.constants import Body
from quick_astro_engine.settings import HouseSystem, Settings

Su, Mo, Ma, Me, Ju, Ve, Sa = SEVEN_PLANETS
B, M, N = FunctionalNature.BENEFIC, FunctionalNature.MALEFIC, FunctionalNature.NEUTRAL
Ar, Ta, Ge, Cn, Le, Vi, Li, Sc, Sg, Cp, Aq, Pi = range(12)


def test_whole_sign_lords_aries():
    assert whole_sign_house_lords(Ar) == dict(enumerate(SIGN_LORDS, start=1))
    assert house_lord(Cp, 1) is Sa and house_lord(Cp, 12) is Ju


def test_houses_owned():
    assert houses_owned(Sa, Ta) == (9, 10)
    assert houses_owned(Su, Cp) == (8,)
    assert houses_owned(Body.RAHU, Ar) == ()


def test_house_groups():
    assert house_groups(1) == {HouseGroup.KENDRA, HouseGroup.TRIKONA}
    assert house_groups(6) == {
        HouseGroup.DUSTHANA, HouseGroup.UPACHAYA, HouseGroup.APOKLIMA, HouseGroup.TRISHADAYA,
    }  # fmt: skip
    assert house_groups(7) == {HouseGroup.KENDRA, HouseGroup.MARAKA}
    assert house_groups(2) == {HouseGroup.PANAPHARA, HouseGroup.MARAKA}
    with pytest.raises(ValueError):
        house_groups(0)


def test_maraka_lords():
    assert maraka_lords(Ar) == (Ve,)  # Venus owns both 2 and 7
    assert maraka_lords(Cn) == (Su, Sa)


# --- functional nature ----------------------------------------------------------------

# BPHS 34 per-lagna lists (research note §5.3): (malefic, auspicious, yogakaraka).
# Planets not named in a lagna's lists have no published classification and are
# not compared.  Scorpio's "Sun and Moon" yogakaraka is a combination, not a
# single-planet yogakaraka, so only the malefic/auspicious columns are used.
BPHS_34 = {
    Ar: ({Sa, Me, Ve}, {Ju, Su}),
    Ta: ({Ju, Ve, Mo}, {Sa, Su}),
    Ge: ({Ma, Ju, Su}, {Ve}),
    Cn: ({Ve, Me}, {Ma, Ju, Mo}),
    Le: ({Me, Ve, Sa}, {Ma, Ju, Su}),
    Vi: ({Ma, Ju, Mo}, {Me, Ve}),
    Li: ({Ju, Su, Ma}, {Sa, Me}),
    Sc: ({Ve, Me, Sa}, {Ju, Mo}),
    Sg: ({Ve}, {Ma, Su}),
    Cp: ({Ma, Ju, Mo}, {Ve, Me}),
    Aq: ({Ju, Mo, Ma}, {Ve, Sa}),
    Pi: ({Sa, Ve, Su, Me}, {Ma, Mo}),
}

# Differences between the algorithm and the BPHS lists, kept explicit so any
# change shows up.  These are convention differences, not bugs:
#   Cancer Jupiter (6+9) and Capricorn Mercury (6+9): trikona +2 and 6th -2
#     net to neutral; BPHS calls them auspicious (9th lordship dominating).
#   Virgo Mercury (1+10): lagna +1, benefic kendra -1 -> neutral; BPHS auspicious.
#   Libra Mars (2+7): malefic kendra +1 -> benefic; BPHS malefic (double maraka).
#   Capricorn Moon (7): Moon's kendra weight 0 -> neutral; BPHS malefic (maraka).
KNOWN_DIFFERENCES = {(Cn, Ju), (Vi, Me), (Li, Ma), (Cp, Me), (Cp, Mo)}


def test_functional_nature_vs_bphs_34_all_lagnas():
    mismatches = set()
    compared = 0
    for lagna, (malefic, auspicious) in BPHS_34.items():
        for body in malefic | auspicious:
            compared += 1
            exp = M if body in malefic else B
            if functional_nature(body, lagna).nature is not exp:
                mismatches.add((lagna, body))
    assert compared == 59
    assert mismatches == KNOWN_DIFFERENCES  # 54 of 59 listed classifications agree


def test_yogakarakas_exact():
    # Research note §5.3: kendra + trikona lords are exactly these.
    exp = {Ta: (Sa,), Li: (Sa,), Cn: (Ma,), Le: (Ma,), Cp: (Ve,), Aq: (Ve,)}
    for lagna in range(12):
        assert yogakarakas(lagna) == exp.get(lagna, ())


def test_yogakaraka_is_benefic_and_lagna_lord_is_not_yogakaraka():
    r = functional_nature(Sa, Ta)
    assert r.yogakaraka and r.nature is B and r.houses_owned == (9, 10)
    assert not functional_nature(Ma, Ar).yogakaraka  # owns 1 (kendra and trikona) + 8


def test_scores_and_flags():
    # Gemini: Jupiter owns 7 and 10, natural benefic -> -1 -1 = -2, kendradhipati dosha.
    r = functional_nature(Ju, Ge)
    assert r.score == -2 and r.nature is M and r.kendradhipati_dosha and r.maraka
    # Aries: Mars owns 1 (+1) and 8 (-1) -> neutral.
    assert functional_nature(Ma, Ar).nature is N
    # Sagittarius: Moon owns 8 -> -1 by default ...
    assert functional_nature(Mo, Sg).nature is M
    # ... and 0 with the Laghu Parashari exemption.
    o = FunctionalNatureOptions(sun_moon_exempt_from_eighth=True)
    assert functional_nature(Mo, Sg, o).nature is N
    o = FunctionalNatureOptions(lagna_lord_exempt_from_eighth=True)
    assert functional_nature(Ma, Ar, o).nature is B


def test_functional_natures_all_lagnas_shape():
    for lagna in range(12):
        res = functional_natures(lagna)
        assert set(res) == set(SEVEN_PLANETS)
        owned = sorted(h for r in res.values() for h in r.houses_owned)
        assert owned == list(range(1, 13))
    with pytest.raises(ValueError):
        functional_nature(Body.RAHU, Ar)


# --- chart integration ---------------------------------------------------------------


def _chart(system: HouseSystem):
    try:
        return rasi_chart(
            BirthData(datetime(1990, 7, 15, 10, 30), 13.0827, 80.2707, "Asia/Kolkata"),
            Settings(house_system=system),
        )
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


def test_chart_house_lords_whole_sign():
    c = _chart(HouseSystem.WHOLE_SIGN)
    lords = chart_house_lords(c)
    assert {h: hl.lord for h, hl in lords.items()} == whole_sign_house_lords(c.lagna.sign_index)


def test_chart_house_lords_sripati_uses_bhava_madhya():
    c = _chart(HouseSystem.SRIPATI)
    auto = chart_house_lords(c)
    middle = chart_house_lords(c, HouseLordBasis.HOUSE_MIDDLE)
    assert auto == middle
    assert auto[1].sign_index == c.lagna.sign_index  # madhya of house 1 = ascendant
    start = chart_house_lords(c, HouseLordBasis.HOUSE_START)
    for h, hl in start.items():
        assert hl.sign_index == int(c.house_starts[h - 1] // 30)


def test_maraka_planets():
    c = _chart(HouseSystem.WHOLE_SIGN)
    m = maraka_planets(c)
    assert m[: len(maraka_lords(c.lagna.sign_index))] == maraka_lords(c.lagna.sign_index)
    for b, g in c.grahas.items():
        if g.house in (2, 7):
            assert b in m
