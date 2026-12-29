"""Shadbala components: hand-derived values at constructed positions.

Expected values come from the formulas of BPHS-S ch.27 as restated in
docs/research/04_strength_ashtakavarga_yogas.md (R4); each derivation is in a
comment.  No ephemeris is needed (inputs are built with ``make_inputs``).
"""

from __future__ import annotations

import math

import pytest

from quick_astro_engine.constants import Body
from quick_astro_engine.strength import (
    AyanaObliquity,
    DeclinationMethod,
    DrekkanaOrder,
    DrikMode,
    HoraMethod,
    LuminaryCheshta,
    MercuryNature,
    MoolatrikonaInVargas,
    SaptavargajaSeries,
    StrengthProfile,
    StrengthSettings,
    YuddhaAmount,
    YuddhaWinner,
    make_inputs,
    shadbala_from_inputs,
)
from quick_astro_engine.strength.inputs import declination
from quick_astro_engine.strength.shadbala import (
    ayana_bala,
    ayana_obliquity,
    benefic_flags,
    dig_bala,
    drekkana_bala,
    drishti_pinda,
    ishta_kashta,
    kendradi_bala,
    nathonnatha_bala,
    ojayugmarasyamsa_bala,
    paksha_bala,
    saptavargaja_bala,
    time_lords,
    tribhaga_bala,
    uchcha_bala,
    varga_dignity,
)
from quick_astro_engine.strength.tables import (
    DISC_DIAMETER_ARCSEC,
    NAISARGIKA_VIRUPAS,
    SHADBALA_PLANETS,
    Dignity7,
)

SU, MO, MA, ME, JU, VE, SA = SHADBALA_PLANETS

# A spread-out reference chart (sidereal longitudes) used by several tests.
BASE = {SU: 100.0, MO: 200.0, MA: 300.0, ME: 110.0, JU: 50.0, VE: 140.0, SA: 250.0}


# --- Uchcha -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("body", "exalt"),
    [(SU, 10.0), (MO, 33.0), (MA, 298.0), (ME, 165.0), (JU, 95.0), (VE, 357.0), (SA, 200.0)],
)
def test_uchcha_exact_points(body, exalt):
    # Deep exaltation (BPHS ch.3) -> 180 deg from debilitation -> 180/3 = 60.
    assert uchcha_bala(body, exalt) == pytest.approx(60.0)
    # Deep debilitation = exaltation + 180 -> 0.
    assert uchcha_bala(body, exalt + 180.0) == pytest.approx(0.0)
    # 90 deg from either point -> 30, on both sides.
    assert uchcha_bala(body, exalt + 90.0) == pytest.approx(30.0)
    assert uchcha_bala(body, exalt - 90.0) == pytest.approx(30.0)


def test_uchcha_rejects_nodes():
    with pytest.raises(ValueError):
        uchcha_bala(Body.RAHU, 10.0)


# --- Saptavargaja ---------------------------------------------------------------


def test_saptavargaja_hand_derived_sun_in_leo():
    # Sun at Leo 0.5 deg (120.5), Mars in Gemini (11th from Leo -> temporary
    # friend; natural friend of the Sun -> great friend).  BPHS vargas:
    # D1 Leo, inside MT range 0-20 -> MT 45
    # D2 odd sign, first half -> Leo (Sun's hora) -> own 30
    # D3 first decanate -> Leo -> own 30
    # D7 odd sign, first part -> Leo -> own 30
    # D9 fire sign starts from Aries -> Aries (Mars) -> great friend
    # D12 from the sign itself -> Leo -> own 30
    # D30 odd sign 0-5 deg -> Aries (Mars) -> great friend
    pos = dict(BASE, **{SU: 120.5, MA: 70.0})
    total, grades = saptavargaja_bala(SU, pos, SaptavargajaSeries.RAMAN)
    assert grades == {
        1: Dignity7.MOOLATRIKONA,
        2: Dignity7.OWN_SIGN,
        3: Dignity7.OWN_SIGN,
        7: Dignity7.OWN_SIGN,
        9: Dignity7.GREAT_FRIEND,
        12: Dignity7.OWN_SIGN,
        30: Dignity7.GREAT_FRIEND,
    }
    assert total == pytest.approx(45 + 4 * 30 + 2 * 22.5)  # 210
    total_bphs, _ = saptavargaja_bala(SU, pos, SaptavargajaSeries.BPHS)
    assert total_bphs == pytest.approx(45 + 4 * 30 + 2 * 20)  # 205


def test_saptavargaja_temporary_relation_from_d1():
    # Same Sun, Mars moved to Aquarius (7th from Leo -> temporary enemy):
    # natural friend + temporary enemy = neutral in D9 and D30.
    pos = dict(BASE, **{SU: 120.5, MA: 310.0})
    assert varga_dignity(SU, 9, pos) is Dignity7.NEUTRAL
    total, _ = saptavargaja_bala(SU, pos)
    assert total == pytest.approx(45 + 4 * 30 + 2 * 7.5)


def test_moolatrikona_degree_range_versus_sign():
    # Sun at Leo 25 deg: outside the BPHS MT range (0-20) -> own sign in D1 by
    # default; the whole-sign variants give MT.
    pos = dict(BASE, **{SU: 145.0})
    assert varga_dignity(SU, 1, pos) is Dignity7.OWN_SIGN
    by_sign = MoolatrikonaInVargas.D1_ONLY_BY_SIGN
    assert varga_dignity(SU, 1, pos, by_sign) is Dignity7.MOOLATRIKONA
    all_v = MoolatrikonaInVargas.ALL_VARGAS_BY_SIGN
    assert varga_dignity(SU, 1, pos, all_v) is Dignity7.MOOLATRIKONA
    # Moon at Taurus 1 deg is exalted, not MT (range 3-30); it is scored by its
    # relation with Venus: natural neutral; Venus at 140 (Leo) is the 4th from
    # Taurus -> temporary friend -> friend.
    pos = dict(BASE, **{MO: 31.0})
    assert varga_dignity(MO, 1, pos) is Dignity7.FRIEND


def test_saptavargaja_range():
    for b in SHADBALA_PLANETS:
        for series in SaptavargajaSeries:
            total, grades = saptavargaja_bala(b, BASE, series)
            assert len(grades) == 7
            assert 7 * 1.875 <= total <= 45 + 6 * 30


# --- Ojayugmarasyamsa, Kendradi, Drekkana ---------------------------------------


def test_ojayugmarasyamsa():
    # Aries 1 deg: odd rasi, navamsa Aries (odd).
    assert ojayugmarasyamsa_bala(SU, 1.0) == 30.0
    assert ojayugmarasyamsa_bala(MO, 1.0) == 0.0
    # Taurus 1 deg: even rasi, navamsa Capricorn (earth signs start from
    # Capricorn) - even.
    assert ojayugmarasyamsa_bala(VE, 31.0) == 30.0
    assert ojayugmarasyamsa_bala(SA, 31.0) == 0.0
    # Aries 4 deg: odd rasi, navamsa Taurus (even) -> 15 for both groups.
    assert ojayugmarasyamsa_bala(JU, 4.0) == 15.0
    assert ojayugmarasyamsa_bala(MO, 4.0) == 15.0


def test_kendradi():
    assert [kendradi_bala(h) for h in range(1, 13)] == [60, 30, 15] * 4
    with pytest.raises(ValueError):
        kendradi_bala(0)


@pytest.mark.parametrize(
    ("body", "deg", "raman", "bphs"),
    [
        (SU, 5.0, 15, 15),  # 1st decanate male in both orders
        (MO, 25.0, 15, 0),  # 3rd: female (Raman) / neuter (BPHS)
        (MO, 15.0, 0, 15),  # 2nd: neuter (Raman) / female (BPHS)
        (ME, 15.0, 15, 0),
        (SA, 25.0, 0, 15),
        (MA, 10.0, 0, 0),  # exactly 10 deg -> 2nd decanate
        (JU, 9.999, 15, 15),
    ],
)
def test_drekkana(body, deg, raman, bphs):
    assert drekkana_bala(body, 30.0 + deg, DrekkanaOrder.MALE_NEUTER_FEMALE) == raman
    assert drekkana_bala(body, 30.0 + deg, DrekkanaOrder.MALE_FEMALE_NEUTER) == bphs


# --- Dig ----------------------------------------------------------------------


def test_dig_bala_powerful_points():
    asc, mc = 100.0, 10.0  # IC 190, Dsc 280
    # Sun/Mars strongest at the MC, Jupiter/Mercury at the Asc, Moon/Venus at
    # the IC, Saturn at the Dsc: 60.  Zero 180 deg away.
    for b, best in ((SU, mc), (MA, mc), (JU, asc), (ME, asc), (MO, 190.0), (VE, 190.0)):
        assert dig_bala(b, best, asc, mc) == pytest.approx(60.0)
        assert dig_bala(b, best + 180.0, asc, mc) == pytest.approx(0.0)
    assert dig_bala(SA, 280.0, asc, mc) == pytest.approx(60.0)
    assert dig_bala(SA, asc, asc, mc) == pytest.approx(0.0)
    # Fold: 30 deg either side of the zero point -> 10.
    assert dig_bala(SA, asc + 30.0, asc, mc) == pytest.approx(10.0)
    assert dig_bala(SA, asc - 30.0, asc, mc) == pytest.approx(10.0)


# --- Kala ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("hours", "night", "day"),
    [(0.0, 60.0, 0.0), (12.0, 0.0, 60.0), (6.0, 30.0, 30.0), (18.0, 30.0, 30.0), (3.0, 45.0, 15.0)],
)
def test_nathonnatha(hours, night, day):
    # u = ghatis from midnight folded to 0..30 (1 h = 2.5 ghatis); Nata = 30 - u.
    for b in (MO, MA, SA):
        assert nathonnatha_bala(b, hours) == pytest.approx(night)
    for b in (SU, JU, VE):
        assert nathonnatha_bala(b, hours) == pytest.approx(day)
    assert nathonnatha_bala(ME, hours) == 60.0


def test_paksha():
    # Full Moon: e = 180 -> benefics 60, malefics 0; the Moon (always e/3) 60.
    assert paksha_bala(JU, 0.0, 180.0, True) == pytest.approx(60.0)
    assert paksha_bala(SU, 0.0, 180.0, False) == pytest.approx(0.0)
    assert paksha_bala(MO, 0.0, 180.0, False) == pytest.approx(60.0)
    # Waning Moon at 270 from the Sun: folded e = 90 -> 30 either way.
    assert paksha_bala(MO, 10.0, 280.0, True) == pytest.approx(30.0)
    for e in (0.0, 37.0, 120.0, 359.0):
        assert paksha_bala(VE, 0.0, e, True) + paksha_bala(SA, 0.0, e, False) == pytest.approx(60)


def test_benefic_flags():
    pos = dict(BASE)  # Moon 100 deg ahead of the Sun: waxing
    f = benefic_flags(pos)
    assert f[MO] and f[JU] and f[VE] and not f[SU] and not f[MA] and not f[SA]
    # Mercury at 110 shares Cancer with the Sun (100) -> malefic by association.
    assert f[ME] is False
    assert benefic_flags(pos, MercuryNature.ALWAYS_BENEFIC)[ME] is True
    # Mercury alone in a sign with Rahu: malefic only when nodes count.
    pos2 = dict(BASE, **{ME: 170.0, Body.RAHU: 175.0, Body.KETU: 355.0})
    assert benefic_flags(pos2)[ME] is False
    assert benefic_flags(pos2, MercuryNature.ASSOCIATION_NO_NODES)[ME] is True
    # Waning Moon (Moon 200 deg ahead) is malefic.
    assert benefic_flags(dict(BASE, **{MO: 300.0}))[MO] is False


@pytest.mark.parametrize(
    ("is_day", "frac", "lord"),
    [
        (True, 0.0, ME),
        (True, 0.3333, ME),
        (True, 1 / 3, SU),  # exact boundary belongs to the next third
        (True, 0.5, SU),
        (True, 0.99, SA),
        (False, 0.1, MO),
        (False, 0.5, VE),
        (False, 0.9, MA),
    ],
)
def test_tribhaga(is_day, frac, lord):
    for b in SHADBALA_PLANETS:
        expected = 60.0 if b in (lord, JU) else 0.0
        assert tribhaga_bala(b, is_day, frac) == expected


def test_time_lords_equal_and_unequal_horas():
    # Sunday (weekday 0): horas Sun, Venus, Mercury, Moon, Saturn, Jupiter,
    # Mars, Sun, ...
    inp = make_inputs(BASE, ascendant=0.0, weekday=0, hours_since_sunrise=0.5)
    assert time_lords(inp, HoraMethod.EQUAL_HOURS).hora is SU
    inp = make_inputs(BASE, ascendant=0.0, weekday=0, hours_since_sunrise=1.0)
    assert time_lords(inp, HoraMethod.EQUAL_HOURS).hora is VE  # 2nd hora starts at 1 h
    inp = make_inputs(BASE, ascendant=0.0, weekday=0, hours_since_sunrise=7.5)
    assert time_lords(inp, HoraMethod.EQUAL_HOURS).hora is SU  # 8th hora
    # Unequal: a 10-hour day; 0.55 of the day elapsed -> 12 x 0.55 = 6.6 ->
    # 7th hora (index 6) -> Mars.
    inp = make_inputs(BASE, ascendant=0.0, weekday=0, is_day=True, day_fraction=0.55)
    assert time_lords(inp, HoraMethod.UNEQUAL).hora is MA
    # Night, 0.0 of the night elapsed: 13th hora (index 12) -> 12 mod 7 = 5 -> Jupiter.
    inp = make_inputs(BASE, ascendant=0.0, weekday=0, is_day=False, day_fraction=0.0)
    assert time_lords(inp, HoraMethod.UNEQUAL).hora is JU
    # Wednesday's first hora is Mercury, Saturday's is Saturn.
    for wd, lord in ((3, ME), (6, SA)):
        inp = make_inputs(BASE, ascendant=0.0, weekday=wd, hours_since_sunrise=0.1)
        assert time_lords(inp, HoraMethod.EQUAL_HOURS).hora is lord


def test_declination_and_ayana():
    # (M) delta = epsilon at lambda 90, -epsilon at 270, 0 at the equinoxes.
    assert declination(90.0, 0.0, 23.44) == pytest.approx(23.44)
    assert declination(270.0, 0.0, 23.44) == pytest.approx(-23.44)
    assert declination(0.0, 0.0, 23.44) == pytest.approx(0.0)
    assert declination(0.0, 5.0, 23.44) == pytest.approx(5.0 * math.cos(math.radians(23.44)), 1e-3)
    # Ayana = 60 (E + s) / 2E: 30 at delta 0 for every planet.
    for b in SHADBALA_PLANETS:
        assert ayana_bala(b, 0.0) == pytest.approx(30.0)
    # Raman (24 + delta) x 1.25: Sun at +24 -> 60; Moon/Saturn reversed.
    assert ayana_bala(SU, 24.0) == pytest.approx(60.0)
    assert ayana_bala(SA, 24.0) == pytest.approx(0.0)
    assert ayana_bala(MO, -24.0) == pytest.approx(60.0)
    assert ayana_bala(ME, -10.0) == ayana_bala(ME, 10.0) == pytest.approx((24 + 10) * 1.25)
    assert ayana_bala(JU, 12.0, 24.0) == pytest.approx(45.0)
    assert ayana_obliquity(AyanaObliquity.RAMAN_24, 23.44) == 24.0
    assert ayana_obliquity(AyanaObliquity.BPHS_23_27, 23.44) == pytest.approx(23.45)
    assert ayana_obliquity(AyanaObliquity.TRUE, 23.44) == 23.44


# --- Naisargika, Drik, Ishta ---------------------------------------------------


def test_naisargika_constants():
    # BPHS-S 27.14: 60 k / 7.
    expected = {SU: 60.0, MO: 51.428571, VE: 42.857143, JU: 34.285714, ME: 25.714286,
                MA: 17.142857, SA: 8.571429}  # fmt: skip
    for b, v in expected.items():
        assert NAISARGIKA_VIRUPAS[b] == pytest.approx(v, abs=1e-6)


def test_drik_single_aspect():
    # Venus at 100; Sun, Moon, Mars, Mercury, Saturn conjunct it (a = 0 -> 0);
    # Jupiter opposite (a = 180 -> full 60 virupas).
    pos = {b: 100.0 for b in SHADBALA_PLANETS}
    pos[JU] = 280.0
    flags = benefic_flags(pos)
    assert drishti_pinda(VE, pos, flags, drik_mode=DrikMode.QUARTER_ALL) == pytest.approx(15.0)
    assert drishti_pinda(VE, pos, flags, drik_mode=DrikMode.FULL_JUPITER_MERCURY) == 60.0
    # Saturn opposite instead: a malefic -> -60/4 in both modes.
    pos[JU], pos[SA] = 100.0, 280.0
    for mode in DrikMode:
        assert drishti_pinda(VE, pos, flags, drik_mode=mode) == pytest.approx(-15.0)


def test_ishta_kashta():
    assert ishta_kashta(60.0, 60.0) == (60.0, 0.0)
    assert ishta_kashta(0.0, 45.0) == (0.0, pytest.approx(math.sqrt(60 * 15)))
    assert ishta_kashta(15.0, 60.0) == (pytest.approx(30.0), 0.0)


# --- settings and assembly -------------------------------------------------------


def test_profile_resolution_and_overrides():
    raman = StrengthSettings()
    assert raman.profile is StrengthProfile.RAMAN
    assert raman.saptavargaja_series is SaptavargajaSeries.RAMAN
    assert raman.drekkana_order is DrekkanaOrder.MALE_NEUTER_FEMALE
    assert raman.ayana_obliquity is AyanaObliquity.RAMAN_24
    assert raman.declination is DeclinationMethod.ECLIPTIC_POINT
    assert raman.yuddha_amount is YuddhaAmount.RAMAN
    assert raman.luminary_cheshta is LuminaryCheshta.RAMAN_DOUBLED_IN_KALA
    assert raman.drik_mode is DrikMode.QUARTER_ALL
    assert raman.sun_required_rupas == 6.5
    bphs = StrengthSettings(profile=StrengthProfile.BPHS)
    assert bphs.saptavargaja_series is SaptavargajaSeries.BPHS
    assert bphs.drekkana_order is DrekkanaOrder.MALE_FEMALE_NEUTER
    assert bphs.ayana_obliquity is AyanaObliquity.TRUE
    assert bphs.declination is DeclinationMethod.TRUE
    assert bphs.luminary_cheshta is LuminaryCheshta.BPHS_IN_CHESHTA
    mixed = StrengthSettings(
        profile=StrengthProfile.BPHS, drekkana_order=DrekkanaOrder.MALE_NEUTER_FEMALE
    )
    assert mixed.drekkana_order is DrekkanaOrder.MALE_NEUTER_FEMALE
    with pytest.raises(ValueError):
        StrengthSettings(sun_required_rupas=0)


def _inputs(**kw):
    pos = kw.pop("pos", BASE)
    return make_inputs(pos, ascendant=kw.pop("ascendant", 15.0), **kw)


def test_components_sum_to_totals():
    for profile in StrengthProfile:
        r = shadbala_from_inputs(_inputs(), StrengthSettings(profile=profile))
        for b, p in r.planets.items():
            s, k = p.sthana, p.kala
            assert s.total == pytest.approx(
                s.uchcha + s.saptavargaja + s.ojayugmarasyamsa + s.kendradi + s.drekkana
            )
            assert k.total == pytest.approx(
                k.nathonnatha + k.paksha + k.tribhaga + k.abda + k.masa + k.vara + k.hora
                + k.ayana + k.yuddha
            )  # fmt: skip
            six = s.total + p.dig + k.total + p.cheshta + p.naisargika + p.drik
            assert p.total_virupas == pytest.approx(six)
            assert p.total_rupas == pytest.approx(six / 60.0)
            assert p.ratio == pytest.approx(p.total_rupas / p.required_rupas)
            assert p.naisargika == NAISARGIKA_VIRUPAS[b]


def test_component_ranges():
    r = shadbala_from_inputs(_inputs())
    for b, p in r.planets.items():
        assert 0 <= p.sthana.uchcha <= 60
        assert p.sthana.ojayugmarasyamsa in (0, 15, 30)
        assert p.sthana.kendradi in (15, 30, 60)
        assert p.sthana.drekkana in (0, 15)
        assert 0 <= p.dig <= 60
        assert 0 <= p.kala.nathonnatha <= 60
        assert 0 <= p.kala.paksha <= (120 if b is MO else 60)
        assert p.kala.tribhaga in (0, 60)
        assert p.kala.abda in (0, 15) and p.kala.masa in (0, 30)
        assert p.kala.vara in (0, 45) and p.kala.hora in (0, 60)
        assert 0 <= p.cheshta <= 60
        assert 0 <= p.ishta_phala <= 60 and 0 <= p.kashta_phala <= 60
    lords = r.time_lords
    assert sum(p.kala.abda for p in r.planets.values()) == 15
    assert sum(p.kala.masa for p in r.planets.values()) == 30
    assert sum(p.kala.vara for p in r.planets.values()) == 45
    assert sum(p.kala.hora for p in r.planets.values()) == 60
    assert r.planets[lords.vara].kala.vara == 45


def test_luminary_bookkeeping_keeps_totals():
    # R4 §1.4: Raman doubles the Sun's Ayana and Moon's Paksha in Kala Bala
    # (Cheshta 0); BPHS puts the undoubled values in Cheshta.  Totals agree.
    inp = _inputs()
    a = shadbala_from_inputs(
        inp, StrengthSettings(luminary_cheshta=LuminaryCheshta.RAMAN_DOUBLED_IN_KALA)
    )
    b = shadbala_from_inputs(
        inp, StrengthSettings(luminary_cheshta=LuminaryCheshta.BPHS_IN_CHESHTA)
    )
    for body in (SU, MO):
        assert a.planets[body].total_virupas == pytest.approx(b.planets[body].total_virupas)
        assert a.planets[body].cheshta == 0.0
    assert b.planets[SU].cheshta == pytest.approx(b.planets[SU].kala.ayana)
    assert b.planets[MO].cheshta == pytest.approx(b.planets[MO].kala.paksha)
    assert a.planets[SU].kala.ayana == pytest.approx(2 * b.planets[SU].kala.ayana)
    assert a.planets[MO].kala.paksha == pytest.approx(2 * b.planets[MO].kala.paksha)
    for body in (MA, ME, JU, VE, SA):
        assert a.planets[body].total_virupas == pytest.approx(b.planets[body].total_virupas)


def test_required_rupas():
    r = shadbala_from_inputs(_inputs())
    req = {b: p.required_rupas for b, p in r.planets.items()}
    assert req == {SU: 6.5, MO: 6.0, MA: 5.0, ME: 7.0, JU: 6.5, VE: 5.5, SA: 5.0}
    r5 = shadbala_from_inputs(_inputs(), StrengthSettings(sun_required_rupas=5.0))
    assert r5.planets[SU].required_rupas == 5.0


def test_yuddha_raman_amount_and_winner():
    # Mars at 300.0, Venus at 300.4: a war (< 1 deg).  Venus has the more
    # northern latitude -> wins.
    pos = dict(BASE, **{VE: 300.4})
    inp = _inputs(pos=pos, latitude={MA: -1.0, VE: 2.0})
    r = shadbala_from_inputs(inp)
    (war,) = r.wars
    assert {war.first, war.second} == {MA, VE}
    assert war.winner is VE

    def tri(p):  # Sthana + Dig + Kala up to Hora (Raman)
        k = p.kala
        return p.sthana.total + p.dig + k.nathonnatha + k.paksha + k.tribhaga + k.abda + k.masa + k.vara + k.hora  # fmt: skip

    expected = abs(tri(r.planets[MA]) - tri(r.planets[VE])) / abs(
        DISC_DIAMETER_ARCSEC[MA] - DISC_DIAMETER_ARCSEC[VE]
    )
    assert war.amount == pytest.approx(expected)
    assert r.planets[VE].kala.yuddha == pytest.approx(expected)
    assert r.planets[MA].kala.yuddha == pytest.approx(-expected)
    # Venus-always-wins keeps Venus the winner even when it is southern.
    inp2 = _inputs(pos=pos, latitude={MA: 2.0, VE: -1.0})
    assert shadbala_from_inputs(inp2).wars[0].winner is MA
    r2 = shadbala_from_inputs(inp2, StrengthSettings(yuddha_winner=YuddhaWinner.VENUS_ALWAYS_WINS))
    assert r2.wars[0].winner is VE
    # Equal latitudes: samagama, no winner, no strength transferred.
    r3 = shadbala_from_inputs(_inputs(pos=pos))
    assert r3.wars[0].winner is None and r3.planets[VE].kala.yuddha == 0.0


def test_yuddha_bphs_amount():
    pos = dict(BASE, **{VE: 300.4})
    inp = _inputs(pos=pos, latitude={MA: -1.0, VE: 2.0})
    base = shadbala_from_inputs(inp, StrengthSettings(yuddha_amount=YuddhaAmount.BPHS))
    war = base.wars[0]
    ma, ve = base.planets[MA], base.planets[VE]
    # Totals before the war differ by exactly the amount transferred, once:
    # (ve - a) - (ma + a) = diff - 2a with a = diff  ->  after = -diff.
    before = (ve.total_virupas - war.amount) - (ma.total_virupas + war.amount)
    assert abs(before) == pytest.approx(war.amount)


def test_no_war_for_sun_moon_or_wide_pairs():
    pos = dict(BASE, **{MO: 100.2, MA: 101.5})  # Sun-Moon close; Mars 1.5 from Sun
    assert shadbala_from_inputs(_inputs(pos=pos)).wars == ()


def test_required_rupas_match_bphs_27_32_33():
    # BPHS 27.32-33 (Santhanam): 390, 360, 300, 420, 390, 330 and 300 virupas
    # for the Sun, Moon, Mars, Mercury, Jupiter, Venus and Saturn.
    from quick_astro_engine.constants import Body
    from quick_astro_engine.strength.tables import REQUIRED_RUPAS

    virupas = [390, 360, 300, 420, 390, 330, 300]
    bodies = [Body.SUN, Body.MOON, Body.MARS, Body.MERCURY, Body.JUPITER, Body.VENUS, Body.SATURN]
    for body, v in zip(bodies, virupas, strict=True):
        assert REQUIRED_RUPAS[body] * 60 == v
