"""Ashtakoota (36 points) and Tamil 10 Porutham.

Hand-worked pairs: every expected value is derived in the comments from the
tables in ``quick_astro_engine.transit.matching`` (themselves UNVERIFIED
except where rule-derived; see that module's docstring).

Moon longitudes used (sidereal):
  5.0   Aries 5 deg, Ashwini pada 2 (5 / 3.333 -> pada 2)
  45.0  Taurus 15 deg, Rohini (45*27/360 = 3.375 -> index 3) pada 2
  41.0  Taurus, Rohini pada 1 (41 - 40 = 1 < 3.333)
  48.0  Taurus, Rohini pada 3 (8 / 3.333 = 2.4)
  15.0  Aries, Bharani (1.125 -> index 1)
  215.0 Scorpio 5 deg, Anuradha (16.125 -> index 16)
  28.0  Aries, Krittika (2.1 -> index 2)
  350.0 Pisces, Revati (26.25 -> index 26)
"""

from __future__ import annotations

import random
from datetime import datetime

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.chart.signs import SEVEN_PLANETS
from quick_astro_engine.constants import Body
from quick_astro_engine.settings import Settings
from quick_astro_engine.sidereal.ayanamsa import Ayanamsa
from quick_astro_engine.transit import (
    AshtakootaOptions,
    GanaTable,
    PariharaMode,
    PoruthamOptions,
    ashtakoota,
    moon_facts,
    porutham,
)
from quick_astro_engine.transit.matching import (
    ENEMY_YONIS,
    GANA_BY_NAKSHATRA,
    VEDHA_GROUPS,
    YONI_BY_NAKSHATRA,
    YONI_POINTS,
    Gana,
    Nadi,
    Rajju,
    VashyaGroup,
    Yoni,
    graha_maitri_points,
    is_vedha,
    nadi_of,
    rajju_of,
    star_count,
    tara_number,
    vashya_group,
)

POINTS = {
    "varna": 1,
    "vashya": 2,
    "tara": 3,
    "yoni": 4,
    "graha_maitri": 5,
    "gana": 6,
    "bhakoot": 7,
    "nadi": 8,
}


def pts(result) -> dict[str, float]:
    return {k.name: k.points for k in result.kootas}


# --- tables ---------------------------------------------------------------------


def test_table_invariants():
    # Yoni: 13 animals twice, mongoose once (Uttara Ashadha) = 27.
    counts = {y: YONI_BY_NAKSHATRA.count(y) for y in Yoni}
    assert counts.pop(Yoni.MONGOOSE) == 1 and set(counts.values()) == {2}
    # Yoni matrix symmetric, diagonal 4, seven bitter-enemy pairs.
    for a in Yoni:
        assert YONI_POINTS[a][a] == 4
        for b in Yoni:
            assert YONI_POINTS[a][b] == YONI_POINTS[b][a]
    assert ENEMY_YONIS == {
        frozenset(p)
        for p in (
            (Yoni.HORSE, Yoni.BUFFALO),
            (Yoni.ELEPHANT, Yoni.LION),
            (Yoni.SHEEP, Yoni.MONKEY),
            (Yoni.SERPENT, Yoni.MONGOOSE),
            (Yoni.DOG, Yoni.DEER),
            (Yoni.CAT, Yoni.RAT),
            (Yoni.COW, Yoni.TIGER),
        )
    }
    # Gana: 9 stars each.
    assert all(GANA_BY_NAKSHATRA.count(g) == 9 for g in Gana)
    # Nadi: 9 each; Ashwini Adi, Bharani Madhya, Krittika Antya, Rohini Antya.
    nadis = [nadi_of(i) for i in range(27)]
    assert all(nadis.count(n) == 9 for n in Nadi)
    assert nadis[:6] == [Nadi.ADI, Nadi.MADHYA, Nadi.ANTYA, Nadi.ANTYA, Nadi.MADHYA, Nadi.ADI]
    # Rajju: Siro has 3 stars (Mrigashira, Chitra, Dhanishta), the others 6.
    rajjus = [rajju_of(i) for i in range(27)]
    assert [i for i, r in enumerate(rajjus) if r is Rajju.SIRO] == [4, 13, 22]
    assert all(rajjus.count(r) == 6 for r in Rajju if r is not Rajju.SIRO)
    # Vedha groups partition the 27 stars.
    allstars = [s for g in VEDHA_GROUPS for s in g]
    assert sorted(allstars) == list(range(27))


def test_graha_maitri_matches_printed_table():
    # The commonly printed 7x7 Graha Maitri table (Sun..Saturn); the engine
    # derives it from BPHS 3.55 relations + the points mapping.
    su, mo, ma, me, ju, ve, sa = SEVEN_PLANETS
    printed = {
        su: (5, 5, 5, 4, 5, 0, 0),
        mo: (5, 5, 4, 1, 4, 0.5, 0.5),
        ma: (5, 4, 5, 0.5, 5, 3, 0.5),
        me: (4, 1, 0.5, 5, 0.5, 5, 4),
        ju: (5, 4, 5, 0.5, 5, 0.5, 3),
        ve: (0, 0.5, 3, 5, 0.5, 5, 5),
        sa: (0, 0.5, 0.5, 4, 3, 5, 5),
    }
    for a, row in printed.items():
        for b, v in zip(SEVEN_PLANETS, row, strict=True):
            assert graha_maitri_points(a, b) == v, (a, b)


def test_counts_and_taras():
    assert star_count(0, 0) == 1 and star_count(0, 26) == 27 and star_count(26, 0) == 2
    assert tara_number(0, 3) == 4  # count 4 -> Kshema
    assert tara_number(3, 0) == 7  # count 25 -> 25 mod 9 = 7, Naidhana
    assert tara_number(0, 9) == 1  # count 10 -> 1
    assert tara_number(0, 8) == 9  # count 9 -> 9


def test_vashya_halves():
    assert vashya_group(240.0 + 14.999) is VashyaGroup.MANAVA  # Sagittarius 1st half
    assert vashya_group(255.0) is VashyaGroup.CHATUSHPADA  # Sagittarius 2nd half starts
    assert vashya_group(270.0) is VashyaGroup.CHATUSHPADA  # Capricorn 1st half
    assert vashya_group(285.0) is VashyaGroup.JALACHARA
    assert vashya_group(120.0) is VashyaGroup.VANACHARA  # Leo
    assert vashya_group(210.0) is VashyaGroup.KEETA  # Scorpio


def test_vedha_pairs():
    assert is_vedha(0, 17) and is_vedha(17, 0)  # Ashwini - Jyeshtha
    assert is_vedha(4, 22) and is_vedha(13, 4)  # Mrigashira - Dhanishta - Chitra
    assert not is_vedha(4, 4) and not is_vedha(0, 3)


# --- Ashtakoota: hand-worked pairs --------------------------------------------


def test_pair_a_ashwini_bride_rohini_groom():
    # Bride Aries/Ashwini: Kshatriya, Chatushpada, Horse, Deva, Adi, lord Mars.
    # Groom Taurus/Rohini: Vaishya, Chatushpada, Serpent, Manushya, Antya, lord Venus.
    # Varna: groom Vaishya(2) < bride Kshatriya(3) -> 0
    # Vashya: Chatushpada/Chatushpada -> 2
    # Tara: bride->groom count 4 (Kshema, good) 1.5; groom->bride count 25 ->
    #       tara 7 (Naidhana, bad) 0 -> 1.5
    # Yoni: horse-serpent -> 3
    # Maitri: Mars and Venus neutral both ways -> 3
    # Gana: groom Manushya, bride Deva -> 5 (both tables)
    # Bhakoot: Taurus is 2nd from Aries -> 2/12 -> 0
    # Nadi: Adi vs Antya -> 8
    # Total 0+2+1.5+3+3+5+0+8 = 22.5
    r = ashtakoota(5.0, 45.0)
    assert pts(r) == {
        "varna": 0,
        "vashya": 2,
        "tara": 1.5,
        "yoni": 3,
        "graha_maitri": 3,
        "gana": 5,
        "bhakoot": 0,
        "nadi": 8,
    }
    assert r.total == 22.5 and r.max_total == 36
    assert r.koota("bhakoot").dosha and not r.koota("bhakoot").cancelled
    assert r.bride.nakshatra == "Ashwini" and r.groom.nakshatra == "Rohini"


def test_pair_a_roles_swapped_is_asymmetric():
    # Groom Ashwini (Kshatriya, Deva), bride Rohini (Vaishya, Manushya):
    # Varna: groom 3 >= bride 2 -> 1; Gana directional [Deva groom][Manushya
    # bride] = 6; Bhakoot 12/2 -> 0; others as pair A.  Total
    # 1+2+1.5+3+3+6+0+8 = 24.5.
    r = ashtakoota(45.0, 5.0)
    assert pts(r)["varna"] == 1 and pts(r)["gana"] == 6
    assert r.total == 24.5
    # With the symmetric Gana table Deva-Manushya is 5 either way: 23.5.
    r2 = ashtakoota(45.0, 5.0, AshtakootaOptions(gana_table=GanaTable.SYMMETRIC))
    assert pts(r2)["gana"] == 5 and r2.total == 23.5


def test_pair_b_same_star_nadi_dosha_and_exception():
    # Both Rohini (Taurus), padas 1 and 3.
    # Varna 1, Vashya 2, Tara: count 1 -> Janma both ways -> 3, Yoni same 4,
    # Maitri Venus-Venus 5, Gana Manushya-Manushya 6, Bhakoot 1/1 -> 7,
    # Nadi Antya-Antya -> 0 (dosha).  Total 28.
    r = ashtakoota(41.0, 48.0)
    assert r.total == 28 and r.koota("nadi").dosha
    assert not r.koota("nadi").cancelled  # parihara OFF by default
    # REPORT: same star, different padas -> cancelled, points unchanged.
    rep = ashtakoota(41.0, 48.0, AshtakootaOptions(parihara=PariharaMode.REPORT))
    assert rep.koota("nadi").cancelled and rep.total == 28
    assert rep.koota("nadi").cancellation_reason == "same star, different padas"
    # RESTORE awards the full 8.
    res = ashtakoota(41.0, 48.0, AshtakootaOptions(parihara=PariharaMode.RESTORE))
    assert res.koota("nadi").points == 8 and res.koota("nadi").raw_points == 0
    assert res.total == 36
    # Exception switched off: no cancellation even in RESTORE mode.
    off = ashtakoota(
        41.0, 48.0, AshtakootaOptions(parihara=PariharaMode.RESTORE, nadi_exception=False)
    )
    assert off.total == 28


def test_pair_c_bharani_anuradha_bhakoot_same_lord():
    # Bride Aries/Bharani: Kshatriya, Chatushpada, Elephant, Manushya, Madhya.
    # Groom Scorpio/Anuradha: Brahmin, Keeta, Deer, Deva, Madhya.
    # Varna: groom 4 >= 3 -> 1; Vashya [Keeta][Chatushpada] = 1;
    # Tara: bride->groom count 16 -> tara 7 bad; groom->bride count 13 ->
    #       tara 4 good -> 1.5; Yoni elephant-deer -> 2; Maitri Mars-Mars 5;
    # Gana [Deva groom][Manushya bride] = 6; Bhakoot: Scorpio 8th from Aries
    # -> 6/8 -> 0; Nadi Madhya-Madhya -> 0.  Total 16.5.
    r = ashtakoota(15.0, 215.0)
    assert pts(r) == {
        "varna": 1,
        "vashya": 1,
        "tara": 1.5,
        "yoni": 2,
        "graha_maitri": 5,
        "gana": 6,
        "bhakoot": 0,
        "nadi": 0,
    }
    assert r.total == 16.5
    # Bhakoot exception (same lord, Mars) restores 7; Nadi has no exception
    # here (different stars and signs).  RESTORE total 23.5.
    res = ashtakoota(15.0, 215.0, AshtakootaOptions(parihara=PariharaMode.RESTORE))
    assert res.koota("bhakoot").cancellation_reason == "same Moon-sign lord"
    assert not res.koota("nadi").cancelled
    assert res.total == 23.5


def test_pair_d_gana_and_bhakoot_exceptions():
    # Bride Aries/Krittika (Rakshasa, lord Mars); groom Pisces/Revati (Deva,
    # lord Jupiter).  Gana [Deva groom][Rakshasa bride] = 0 (dosha); Maitri
    # Mars-Jupiter friends both ways = 5 >= 4 -> Gana exception.  Bhakoot:
    # Pisces is 12th from Aries -> 2/12 dosha; lords mutual friends ->
    # Bhakoot exception.
    r = ashtakoota(28.0, 350.0, AshtakootaOptions(parihara=PariharaMode.REPORT))
    assert r.koota("gana").points == 0 and r.koota("gana").cancelled
    assert r.koota("bhakoot").cancelled
    assert r.koota("bhakoot").cancellation_reason == "Moon-sign lords are mutual friends"
    # Symmetric table: Deva-Rakshasa = 1, so no Gana dosha at all.
    s = ashtakoota(28.0, 350.0, AshtakootaOptions(gana_table=GanaTable.SYMMETRIC))
    assert s.koota("gana").points == 1 and not s.koota("gana").dosha


def test_random_pairs_invariants():
    rng = random.Random(7)
    for _ in range(500):
        b, g = rng.uniform(0, 360), rng.uniform(0, 360)
        for opt in (AshtakootaOptions(), AshtakootaOptions(parihara=PariharaMode.RESTORE)):
            r = ashtakoota(b, g, opt)
            assert 0 <= r.total <= 36
            assert r.total == sum(k.points for k in r.kootas)
            assert [k.name for k in r.kootas] == list(POINTS)
            for k in r.kootas:
                assert 0 <= k.points <= k.max_points == POINTS[k.name]
                assert k.raw_points <= k.points
            assert pts(r)["tara"] in (0, 1.5, 3)
        # Kootas that do not depend on roles.
        p1, p2 = pts(ashtakoota(b, g)), pts(ashtakoota(g, b))
        for name in ("vashya", "tara", "yoni", "graha_maitri", "bhakoot", "nadi"):
            assert p1[name] == p2[name], name


def test_identical_moons():
    # Same longitude: Varna 1, Vashya 2, Tara 3, Yoni 4, Maitri 5, Gana 6,
    # Bhakoot 7, Nadi 0 = 28.
    for lon in (5.0, 100.0, 333.0):
        assert ashtakoota(lon, lon).total == 28


def test_chart_inputs_and_ayanamsa_check():
    b = BirthData(datetime(1990, 5, 17, 10, 30), 13.08, 80.27, timezone="Asia/Kolkata")
    g = BirthData(datetime(1987, 11, 2, 6, 15), 9.93, 78.12, timezone="Asia/Kolkata")
    cb, cg = rasi_chart(b), rasi_chart(g)
    r = ashtakoota(cb, cg)
    r2 = ashtakoota(
        cb.grahas[Body.MOON].sidereal.longitude, cg.grahas[Body.MOON].sidereal.longitude
    )
    assert r.total == r2.total
    assert moon_facts(cb) == moon_facts(cb.grahas[Body.MOON].sidereal.longitude)
    with pytest.raises(ValueError):
        ashtakoota(cb, rasi_chart(g, Settings(ayanamsa=Ayanamsa.RAMAN)))
    with pytest.raises(ValueError):
        porutham(cb, rasi_chart(g, Settings(ayanamsa=Ayanamsa.RAMAN)))


# --- Porutham ---------------------------------------------------------------------


def matched(result) -> dict[str, bool]:
    return {i.name: i.matched for i in result.items}


def test_porutham_pair_a():
    # Bride Ashwini/Aries, groom Rohini/Taurus; star count 4, sign count 2.
    # Dina: 4 mod 9 = 4 -> yes.  Gana: Deva bride, Manushya groom -> yes.
    # Mahendra: 4 -> yes.  Stree Deergha: 4 > 13? no.  Yoni: horse-serpent
    # not enemies -> yes.  Rasi: 2 -> no.  Adhipathi: Mars/Venus neutral ->
    # yes.  Vasya: Aries -> {Leo, Scorpio}, Taurus -> {Cancer, Libra} -> no.
    # Rajju: Pada vs Kantha -> yes.  Vedha: not a pair -> yes.  7 of 10.
    r = porutham(5.0, 45.0)
    assert matched(r) == {
        "dina": True,
        "gana": True,
        "mahendra": True,
        "stree_deergha": False,
        "yoni": True,
        "rasi": False,
        "rasi_adhipathi": True,
        "vasya": False,
        "rajju": True,
        "vedha": True,
    }
    assert r.matched_count == 7 and r.essential_matched


def test_porutham_pair_b_same_star():
    # Both Rohini/Taurus: count 1.  Dina 1 mod 9 = 1 -> no; Gana same -> yes;
    # Mahendra no; Stree no; Yoni same -> yes; Rasi count 1 -> yes; Adhipathi
    # same lord -> yes; Vasya Taurus->{Cancer, Libra} -> no; Rajju both
    # Kantha -> no; Vedha same star -> yes.  5 of 10, essential fails.
    r = porutham(41.0, 48.0)
    assert [n for n, ok in matched(r).items() if ok] == [
        "gana",
        "yoni",
        "rasi",
        "rasi_adhipathi",
        "vedha",
    ]
    assert r.matched_count == 5 and not r.essential_matched


def test_porutham_pair_c_vedha():
    # Bride Bharani/Aries, groom Anuradha/Scorpio: count 16, sign count 8.
    # Dina 16 mod 9 = 7 -> no; Gana Manushya bride/Deva groom -> yes;
    # Mahendra 16 -> yes; Stree 16 > 13 -> yes; Yoni elephant-deer -> yes;
    # Rasi 8 -> no; Adhipathi same lord -> yes; Vasya Scorpio in Aries's
    # list -> yes; Rajju both Kati -> no; Vedha Bharani-Anuradha -> no.
    r = porutham(15.0, 215.0)
    assert r.matched_count == 6
    assert not r.item("vedha").matched and not r.item("rajju").matched
    assert r.item("vasya").matched and r.item("stree_deergha").matched


def test_porutham_role_asymmetry_and_options():
    # Swapping roles in pair A: count from Rohini to Ashwini = 25.
    # Dina 25 mod 9 = 7 -> no; Mahendra 25 -> yes; Stree 25 > 13 -> yes;
    # Rasi: Aries is 12th from Taurus -> no.
    r = porutham(45.0, 5.0)
    assert not r.item("dina").matched
    assert r.item("mahendra").matched and r.item("stree_deergha").matched
    assert not r.item("rasi").matched
    # Stree Deergha threshold option: count 4 passes with threshold 3.
    assert (
        porutham(5.0, 45.0, PoruthamOptions(stree_deergha_threshold=3))
        .item("stree_deergha")
        .matched
    )
    # Vasya direction: Aries -> Leo is one-way (Leo's list is {Libra}).
    assert porutham(5.0, 125.0).item("vasya").matched  # groom Leo vashya to bride Aries
    assert porutham(125.0, 5.0).item("vasya").matched  # either direction (default)
    assert (
        not porutham(125.0, 5.0, PoruthamOptions(vasya_either_direction=False))
        .item("vasya")
        .matched
    )


def test_porutham_gana_rakshasa():
    # Krittika (Rakshasa) bride with Revati (Deva) groom -> Gana fails;
    # Krittika with Ashlesha (Rakshasa) -> passes.
    assert not porutham(28.0, 350.0).item("gana").matched
    assert porutham(28.0, 110.0).item("gana").matched  # 110 deg = Ashlesha
    assert GANA_BY_NAKSHATRA[8] is Gana.RAKSHASA


def test_porutham_published_rules():
    from quick_astro_engine.transit.matching import (
        DINA_COUNTS_EXPLICIT,
        MAHENDRA_COUNTS,
        MAHENDRA_COUNTS_WITH_19,
        VASHYA_SIGNS,
        PoruthamOptions,
        porutham,
        rajju_of,
    )

    assert 19 not in MAHENDRA_COUNTS and 19 in MAHENDRA_COUNTS_WITH_19
    assert VASHYA_SIGNS[7] == frozenset({3, 5})  # Scorpio: Cancer, Virgo
    # Rajju groups as published (findyourfate.com, hindutone.com).
    siro = [i for i in range(27) if rajju_of(i).value == "siro"]
    pada = [i for i in range(27) if rajju_of(i).value == "pada"]
    assert siro == [4, 13, 22] and pada == [0, 8, 9, 17, 18, 26]
    # Bride Ashwini (0) -> groom at star count 19 (Mula, 18): Mahendra fails
    # by default, passes with the 19 list.
    b, g = 0.5, 18 * 360 / 27 + 0.5
    assert not porutham(b, g).item("mahendra").matched
    opt = PoruthamOptions(mahendra_counts=MAHENDRA_COUNTS_WITH_19)
    assert porutham(b, g, opt).item("mahendra").matched
    # Count 17 passes the remainder rule but not the explicit Dina list.
    g17 = 16 * 360 / 27 + 0.5
    assert porutham(b, g17).item("dina").matched
    assert (
        not porutham(b, g17, PoruthamOptions(dina_good_counts=DINA_COUNTS_EXPLICIT))
        .item("dina")
        .matched
    )
