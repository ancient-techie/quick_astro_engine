"""Bhava Bala (BPHS-S 27.26-31; R4 §2): components at constructed positions."""

from __future__ import annotations

import pytest

from quick_astro_engine.constants import Body
from quick_astro_engine.strength import (
    BhavaBasis,
    BhavaDigMethod,
    DrikMode,
    StrengthSettings,
    bhava_bala_from_inputs,
    make_inputs,
    shadbala_from_inputs,
)
from quick_astro_engine.strength.bhava_bala import (
    PRISHTODAYA,
    SEERSHODAYA,
    UBHAYODAYA,
    bhava_dig_bala,
    bhava_points,
    day_night_bala,
    house_of,
)
from quick_astro_engine.strength.tables import SHADBALA_PLANETS

SU, MO, MA, ME, JU, VE, SA = SHADBALA_PLANETS
BASE = {SU: 100.0, MO: 200.0, MA: 300.0, ME: 110.0, JU: 50.0, VE: 140.0, SA: 250.0}


def test_rising_groups_partition_signs():
    assert SEERSHODAYA | PRISHTODAYA | UBHAYODAYA == frozenset(range(12))
    assert not (SEERSHODAYA & PRISHTODAYA)


@pytest.mark.parametrize(
    ("madhya", "asc", "mc", "expected"),
    [
        # Nara sign (Gemini 15): reference = descendant; madhya at the Asc -> 60.
        (75.0, 75.0, 345.0, 60.0),
        # Sagittarius 10 is nara as well; at the Dsc -> 0.
        (250.0, 70.0, 340.0, 0.0),
        # Keeta (Cancer 15): reference = Asc; madhya at the Dsc -> 60.
        (105.0, 285.0, 195.0, 60.0),
        # Chatushpada (Aries 15): reference = nadir; at the MC -> 60.
        (15.0, 105.0, 15.0, 60.0),
        # Sagittarius 20 is chatushpada: 90 deg from the nadir -> 30.
        (260.0, 350.0, 170.0, 30.0),
        # Jalachara (Pisces 15): reference = MC; at the nadir (IC) -> 60.
        (345.0, 75.0, 165.0, 60.0),
        # Capricorn 20 is jalachara, Capricorn 10 chatushpada.
        (290.0, 20.0, 110.0, 60.0),
        (280.0, 10.0, 100.0, 0.0),  # at its own reference point (nadir 280)
    ],
)
def test_bhava_dig_bphs(madhya, asc, mc, expected):
    assert bhava_dig_bala(madhya, 1, asc, mc) == pytest.approx(expected)


def test_bhava_dig_raman_steps():
    m = BhavaDigMethod.RAMAN_HOUSE_STEPS
    # Scorpio (keeta) strongest in the 7th; 60 - 10 x distance.
    assert bhava_dig_bala(225.0, 7, 0, 0, m) == 60.0
    assert bhava_dig_bala(225.0, 1, 0, 0, m) == 0.0
    assert bhava_dig_bala(225.0, 9, 0, 0, m) == 40.0
    # Cancer is jalachara here (strongest in the 4th), unlike BPHS.
    assert bhava_dig_bala(105.0, 4, 0, 0, m) == 60.0
    assert bhava_dig_bala(105.0, 3, 0, 0, m) == 50.0
    # Gemini (nara) strongest in the 1st; Leo (chatushpada) in the 10th.
    assert bhava_dig_bala(75.0, 12, 0, 0, m) == 50.0
    assert bhava_dig_bala(135.0, 10, 0, 0, m) == 60.0


def test_day_night_bala():
    assert day_night_bala(2, True, False) == 15.0  # Gemini seershodaya, day
    assert day_night_bala(2, False, False) == 0.0
    assert day_night_bala(0, False, False) == 15.0  # Aries prishtodaya, night
    assert day_night_bala(11, True, False) == 0.0  # Pisces only at twilight
    assert day_night_bala(11, True, True) == 15.0
    assert day_night_bala(2, True, True) == 0.0


def test_bhava_points_whole_sign_and_sripati():
    madhya, starts = bhava_points(47.0, 310.0, BhavaBasis.WHOLE_SIGN)
    assert starts[0] == 30.0 and madhya[0] == 45.0 and madhya[11] == 15.0
    madhya, starts = bhava_points(47.0, 310.0, BhavaBasis.SRIPATI)
    # Sripati madhyas of 1, 4, 7, 10 are the Asc, IC, Dsc, MC.
    assert madhya[0] == pytest.approx(47.0) and madhya[9] == pytest.approx(310.0)
    assert madhya[3] == pytest.approx(130.0) and madhya[6] == pytest.approx(227.0)
    assert house_of(47.0, starts) == 1 and house_of(310.0, starts) == 10


def _inputs(**kw):
    return make_inputs(kw.pop("pos", BASE), ascendant=kw.pop("ascendant", 15.0), **kw)


@pytest.mark.parametrize("basis", list(BhavaBasis))
def test_bhava_bala_sums_and_lords(basis):
    ss = StrengthSettings(bhava_basis=basis)
    inp = _inputs()
    sb = shadbala_from_inputs(inp, ss)
    r = bhava_bala_from_inputs(inp, ss, sb)
    assert sorted(r.houses) == list(range(1, 13))
    occupants = [b for h in r.houses.values() for b in h.occupants]
    assert sorted(occupants, key=lambda b: b.value) == sorted(
        SHADBALA_PLANETS, key=lambda b: b.value
    )
    for h in r.houses.values():
        assert h.adhipati == sb.planets[h.lord].total_virupas
        parts = h.adhipati + h.dig + h.drishti + h.occupation + h.day_night
        assert h.total_virupas == pytest.approx(parts)
        assert h.total_rupas == pytest.approx(parts / 60.0)
        assert 0.0 <= h.dig <= 60.0
        assert h.day_night in (0.0, 15.0)
        expected_occ = sum(
            {JU: 60, ME: 60, SA: -60, MA: -60, SU: -60}.get(b, 0) for b in h.occupants
        )
        assert h.occupation == expected_occ


def test_whole_sign_occupation_and_additions_switch():
    # Lagna Aries (15): Jupiter at 50 (Taurus) is in house 2; Sun and Mercury
    # in Cancer (house 4): -60 + 60 = 0.
    inp = _inputs()
    r = bhava_bala_from_inputs(inp)
    assert r.houses[2].occupants == (JU,) and r.houses[2].occupation == 60.0
    assert set(r.houses[4].occupants) == {SU, ME} and r.houses[4].occupation == 0.0
    assert r.houses[1].madhya == 15.0 and r.houses[1].lord is Body.MARS
    off = bhava_bala_from_inputs(inp, StrengthSettings(bhava_additions=False))
    for h in off.houses.values():
        assert h.occupation == 0.0 and h.day_night == 0.0
    # Day birth: +15 for seershodaya signs only.
    for h in r.houses.values():
        assert h.day_night == (15.0 if h.sign_index in SEERSHODAYA else 0.0)
    night = bhava_bala_from_inputs(_inputs(is_day=False))
    for h in night.houses.values():
        assert h.day_night == (15.0 if h.sign_index in PRISHTODAYA else 0.0)
    # Twilight window: Pisces gets the +15 instead.
    tw = bhava_bala_from_inputs(
        _inputs(minutes_from_sun_event=10.0), StrengthSettings(twilight_minutes=24.0)
    )
    for h in tw.houses.values():
        assert h.day_night == (15.0 if h.sign_index == 11 else 0.0)


def test_bhava_drishti_single_aspect():
    # Every planet at 15 (in the 1st's madhya sign, a = 0 for the 1st) except
    # Jupiter at 195: it aspects the 1st madhya (15) at a = 180 -> 60.
    pos = dict.fromkeys(SHADBALA_PLANETS, 15.0) | {JU: 195.0}
    r = bhava_bala_from_inputs(_inputs(pos=pos), StrengthSettings(drik_mode=DrikMode.QUARTER_ALL))
    assert r.houses[1].drishti == pytest.approx(15.0)
    r = bhava_bala_from_inputs(
        _inputs(pos=pos), StrengthSettings(drik_mode=DrikMode.FULL_JUPITER_MERCURY)
    )
    assert r.houses[1].drishti == pytest.approx(60.0)
