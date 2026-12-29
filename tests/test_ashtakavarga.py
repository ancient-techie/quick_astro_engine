"""Ashtakavarga: totals invariants, variant cells, prastara, reductions, pindas.

Tables: docs/research/04_strength_ashtakavarga_yogas.md §3 (BPHS-S 66-69,
Phaladeepika XXII).  Expected values are hand-derived in comments.
"""

from __future__ import annotations

import random
from datetime import datetime

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import Body
from quick_astro_engine.strength import (
    AshtakavargaTable,
    EkadhipatyaOccupants,
    EkadhipatyaRule,
    StrengthSettings,
    VirgoGunakara,
    ashtakavarga,
    ashtakavarga_from_signs,
    bav_table,
    ekadhipatya_shodhana,
    trikona_shodhana,
)
from quick_astro_engine.strength.ashtakavarga import BAV_TOTALS, CONTRIBUTORS, LAGNA
from quick_astro_engine.strength.tables import SHADBALA_PLANETS

SU, MO, MA, ME, JU, VE, SA = SHADBALA_PLANETS
TOTALS = {SU: 48, MO: 49, MA: 39, ME: 54, JU: 56, VE: 52, SA: 39}


def _random_charts(n=200, seed=1):
    rng = random.Random(seed)
    for _ in range(n):
        yield {b: rng.randrange(12) for b in SHADBALA_PLANETS}, rng.randrange(12)


def test_bav_totals_constant():
    assert BAV_TOTALS == TOTALS
    for t in AshtakavargaTable:
        for p, rows in bav_table(t).items():
            assert set(rows) == set(CONTRIBUTORS)
            assert sum(len(h) for h in rows.values()) == TOTALS[p]


@pytest.mark.parametrize("table", list(AshtakavargaTable))
def test_sav_337_for_any_chart(table):
    ss = StrengthSettings(ashtakavarga_table=table)
    for signs, lagna in _random_charts():
        r = ashtakavarga_from_signs(signs, lagna, ss)
        assert r.sav_total == 337 == sum(r.sav)
        for p, bav in r.bav.items():
            assert bav.total == TOTALS[p] == sum(bav.bindus)
            assert all(0 <= x <= 8 for x in bav.bindus)
            # Prastara rows sum to the bindus and to the row length.
            for c, row in bav.prastara.items():
                assert sum(row) == len(bav_table(table)[p][c])
            for s in range(12):
                assert sum(bav.prastara[c][s] for c in CONTRIBUTORS) == bav.bindus[s]


def test_variant_tables_differ_only_in_moon_and_venus_cells():
    a, b = bav_table(AshtakavargaTable.A_RAMAN), bav_table(AshtakavargaTable.B_BPHS)
    diff = {(p, c) for p in a for c in a[p] if a[p][c] != b[p][c]}
    assert diff == {(MO, "Moon"), (MO, "Mars"), (MO, "Jupiter"), (VE, "Mars")}
    assert 9 in b[MO]["Moon"] and 9 not in a[MO]["Moon"]
    assert 9 in a[MO]["Mars"] and 9 not in b[MO]["Mars"]
    assert 12 in a[MO]["Jupiter"] and 2 in b[MO]["Jupiter"]
    assert 5 in a[VE]["Mars"] and 4 in b[VE]["Mars"]
    # Same totals, different cells for some chart.
    signs = dict.fromkeys(SHADBALA_PLANETS, 0) | {MA: 1}
    ra = ashtakavarga_from_signs(
        signs, 0, StrengthSettings(ashtakavarga_table=AshtakavargaTable.A_RAMAN)
    )
    rb = ashtakavarga_from_signs(
        signs, 0, StrengthSettings(ashtakavarga_table=AshtakavargaTable.B_BPHS)
    )
    assert ra.bav[MO].total == rb.bav[MO].total == 49
    assert ra.bav[MO].bindus != rb.bav[MO].bindus
    assert ra.bav[VE].bindus != rb.bav[VE].bindus
    assert ra.bav[SU].bindus == rb.bav[SU].bindus


def test_sun_bav_hand_derived():
    # All contributors and the lagna in Aries: bindus in sign s = number of
    # rows of the Sun's table that contain house s+1.
    # h1: Su Ma Sa = 3; h2: 3; h3: Mo Me Lg = 3; h4: Su Ma Sa Lg = 4;
    # h5: Me Ju = 2; h6: Mo Me Ju Ve Lg = 5; h7: Su Ma Sa Ve = 4; h8: 3;
    # h9: Su Ma Sa Me Ju = 5; h10: Su Ma Sa Mo Me Lg = 6;
    # h11: Su Ma Sa Mo Me Ju Lg = 7; h12: Me Ve Lg = 3.   Sum 48.
    r = ashtakavarga_from_signs(dict.fromkeys(SHADBALA_PLANETS, 0), 0)
    assert r.bav[SU].bindus == (3, 3, 3, 4, 2, 5, 4, 3, 5, 6, 7, 3)
    # Moving everything by one sign rotates the BAV by one sign.
    r2 = ashtakavarga_from_signs(dict.fromkeys(SHADBALA_PLANETS, 1), 1)
    assert r2.bav[SU].bindus == (3,) + (3, 3, 3, 4, 2, 5, 4, 3, 5, 6, 7)
    assert r.bav[SU].prastara[LAGNA][2] == 1  # 3rd from the lagna


def test_trikona_shodhana_rules():
    # Fire trikona (Ar, Le, Sg) = indices 0, 4, 8.
    v = [0] * 12
    v[0], v[4], v[8] = 3, 5, 4  # subtract the minimum 3
    v[1], v[5], v[9] = 2, 2, 2  # all equal -> 0
    v[2], v[6], v[10] = 0, 4, 1  # a zero -> unchanged
    v[3], v[7], v[11] = 1, 6, 1  # minimum 1
    out = trikona_shodhana(tuple(v))
    assert (out[0], out[4], out[8]) == (0, 2, 1)
    assert (out[1], out[5], out[9]) == (0, 0, 0)
    assert (out[2], out[6], out[10]) == (0, 4, 1)
    assert (out[3], out[7], out[11]) == (0, 5, 0)


@pytest.mark.parametrize(
    ("aries", "scorpio", "occupied", "rule", "expected"),
    [
        (0, 3, set(), EkadhipatyaRule.SET_EQUAL, (0, 3)),  # a zero: no change
        (2, 3, {0, 7}, EkadhipatyaRule.SET_EQUAL, (2, 3)),  # both occupied
        (3, 3, set(), EkadhipatyaRule.SET_EQUAL, (0, 0)),  # neither, equal
        (2, 5, set(), EkadhipatyaRule.SET_EQUAL, (2, 2)),  # neither, unequal
        (2, 5, {7}, EkadhipatyaRule.SET_EQUAL, (0, 5)),  # empty < occupied
        (5, 5, {7}, EkadhipatyaRule.SET_EQUAL, (0, 5)),  # empty = occupied
        (5, 2, {7}, EkadhipatyaRule.SET_EQUAL, (2, 2)),  # empty > occupied: equal
        (5, 2, {7}, EkadhipatyaRule.SUBTRACT, (3, 2)),  # empty > occupied: 5 - 2
    ],
)
def test_ekadhipatya_rules(aries, scorpio, occupied, rule, expected):
    v = [1] * 12
    v[0], v[7] = aries, scorpio
    out = ekadhipatya_shodhana(tuple(v), frozenset(occupied), rule)
    assert (out[0], out[7]) == expected
    # Cancer (3) and Leo (4) are exempt.
    assert out[3] == out[4] == 1


def test_shodhya_pinda_hand_derived():
    # Sun's BAV with everything in Aries (see test above) reduced:
    # trikona: fire (0,4,8) = 3,2,5 -> 1,0,3; earth (1,5,9) = 3,5,6 -> 0,2,3;
    # air (2,6,10) = 3,4,7 -> 0,1,4; water (3,7,11) = 4,3,3 -> 1,0,0.
    # ekadhipatya (only Aries occupied): Ar/Sc 1/0 -> zero, no change;
    # Ge/Vi 0/2 no change; Sg/Pi 3/0 no change; Ta/Li 0/1 no change;
    # Cp/Aq 3/4 neither occupied, unequal -> both 3.
    r = ashtakavarga_from_signs(dict.fromkeys(SHADBALA_PLANETS, 0), 0)
    sun = r.bav[SU]
    assert sun.trikona_reduced == (1, 0, 0, 1, 0, 2, 1, 0, 3, 3, 4, 0)
    assert sun.ekadhipatya_reduced == (1, 0, 0, 1, 0, 2, 1, 0, 3, 3, 3, 0)
    # Rasi pinda with gunakaras 7 10 8 4 10 5 7 8 9 5 11 12:
    # 1*7 + 1*4 + 2*5 + 1*7 + 3*9 + 3*5 + 3*11 = 103.
    assert sun.rasi_pinda == 103
    # Graha pinda: every graha in Aries (1 bindu) x (5+5+8+5+10+7+5 = 45) = 45.
    assert sun.graha_pinda == 45
    assert sun.shodhya_pinda == 148
    # Virgo multiplier 6 (PVR): +2 bindus in Virgo -> +2.
    r6 = ashtakavarga_from_signs(
        dict.fromkeys(SHADBALA_PLANETS, 0), 0, StrengthSettings(virgo_gunakara=VirgoGunakara.PVR_6)
    )
    assert r6.bav[SU].rasi_pinda == 105


def test_ekadhipatya_occupant_variants():
    signs = dict.fromkeys(SHADBALA_PLANETS, 0)
    nodes = {Body.RAHU: 10, Body.KETU: 4}
    base = ashtakavarga_from_signs(signs, 9, StrengthSettings(), nodes)
    with_nodes = ashtakavarga_from_signs(
        signs,
        9,
        StrengthSettings(ekadhipatya_occupants=EkadhipatyaOccupants.GRAHAS_AND_NODES),
        nodes,
    )
    # Rahu in Aquarius makes the Cp/Aq pair one-occupied in the variant.
    assert base.bav[SU].ekadhipatya_reduced != with_nodes.bav[SU].ekadhipatya_reduced
    with pytest.raises(ValueError):
        ashtakavarga_from_signs(
            signs, 9, StrengthSettings(ekadhipatya_occupants=EkadhipatyaOccupants.GRAHAS_AND_NODES)
        )


def test_invalid_signs():
    with pytest.raises(ValueError):
        ashtakavarga_from_signs(dict.fromkeys(SHADBALA_PLANETS, 12), 0)
    with pytest.raises(ValueError):
        ashtakavarga_from_signs(dict.fromkeys(SHADBALA_PLANETS, 0), -1)


def test_ashtakavarga_from_rasi_chart():
    birth = BirthData(datetime(1990, 4, 12, 9, 30), 13.0827, 80.2707, timezone="Asia/Kolkata")
    chart = rasi_chart(birth)
    for t in AshtakavargaTable:
        r = ashtakavarga(chart, StrengthSettings(ashtakavarga_table=t))
        assert r.sav_total == 337
        assert r.signs[LAGNA] == chart.lagna.sign_index
        assert r.signs["Moon"] == chart.grahas[Body.MOON].sidereal.sign_index
        assert sum(r.sav_trikona_reduced) <= 337
        assert all(x >= 0 for x in r.sav_ekadhipatya_reduced)
    assert ashtakavarga(chart) == ashtakavarga(chart)  # deterministic


# (T) BPHS, R. Santhanam translation, ch. 66: for each house counted from a
# contributor, the contributors that give a karana (no bindu).  Moon: vv. 20-22,
# Venus: vv. 35-38.  The bindu table must be exactly the complement.
_KARANA_MOON = {
    1: {"Lagna", "Sun", "Mars", "Saturn", "Venus"},
    2: {"Lagna", "Mercury", "Sun", "Moon", "Saturn", "Venus"},
    3: {"Jupiter"},
    4: {"Sun", "Saturn", "Moon", "Lagna", "Mars"},
    5: {"Lagna", "Moon", "Jupiter", "Sun"},
    6: {"Venus", "Mercury", "Jupiter"},
    7: {"Mars", "Lagna", "Saturn"},
    8: {"Mars", "Lagna", "Saturn", "Venus", "Moon"},
    9: {"Lagna", "Sun", "Mars", "Saturn", "Mercury", "Jupiter"},
    10: {"Saturn"},
    11: set(),
    12: {"Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"},
}
_KARANA_VENUS = {
    1: {"Sun", "Mars", "Mercury", "Jupiter", "Saturn"},
    2: {"Sun", "Mars", "Mercury", "Jupiter", "Saturn"},
    3: {"Jupiter", "Sun"},
    4: {"Sun", "Mercury", "Jupiter"},
    5: {"Sun", "Mars"},
    6: {"Venus", "Sun", "Moon", "Saturn", "Lagna", "Jupiter"},
    7: {"Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"},
    8: {"Mars", "Mercury"},
    9: {"Sun"},
    10: {"Lagna", "Mars", "Mercury", "Moon", "Sun"},
    11: set(),
    12: {"Lagna", "Saturn", "Mercury", "Venus", "Jupiter"},
}


@pytest.mark.parametrize(
    "planet, karana, total", [("Moon", _KARANA_MOON, 47), ("Venus", _KARANA_VENUS, 44)]
)
def test_table_b_is_complement_of_bphs_karana_lists(planet, karana, total):
    from quick_astro_engine.constants import Body
    from quick_astro_engine.strength.ashtakavarga import bav_table
    from quick_astro_engine.strength.settings import AshtakavargaTable

    assert sum(len(v) for v in karana.values()) == total  # 96 - BAV total
    table = bav_table(AshtakavargaTable.B_BPHS)[Body(planet)]
    for contributor, houses in table.items():
        expected = {h for h in range(1, 13) if contributor not in karana[h]}
        assert set(houses) == expected, (planet, contributor)


# BPHS ch. 66 (Santhanam): number of contributors giving a karana in each
# house for Mars (vv. 23-27), Jupiter (vv. 32-34) and Saturn (vv. 39-42).
# Mars 1st and 8th are illegible in the scanned text; 5 each follows from the
# total 57 = 96 - 39 and is marked as derived.
_KARANA_COUNTS = {
    "Mars": {1: 5, 2: 7, 3: 4, 4: 6, 5: 6, 6: 2, 7: 6, 8: 5, 9: 7, 10: 3, 11: 0, 12: 6},
    "Jupiter": {1: 3, 2: 1, 3: 5, 4: 3, 5: 3, 6: 4, 7: 3, 8: 5, 9: 3, 10: 2, 11: 1, 12: 7},
    "Saturn": {1: 6, 2: 7, 3: 4, 4: 6, 5: 5, 6: 1, 7: 7, 8: 6, 9: 7, 10: 4, 11: 0, 12: 4},
}


@pytest.mark.parametrize("planet", sorted(_KARANA_COUNTS))
def test_bav_matches_bphs_karana_counts(planet):
    from quick_astro_engine.constants import Body
    from quick_astro_engine.strength.ashtakavarga import bav_table

    table = bav_table()[Body(planet)]
    for house, karanas in _KARANA_COUNTS[planet].items():
        bindus = sum(house in houses for houses in table.values())
        assert 8 - bindus == karanas, (planet, house)
