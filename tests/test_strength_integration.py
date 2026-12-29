"""Strength layer end to end through rasi_chart and the Skyfield backend."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import Body
from quick_astro_engine.settings import Settings
from quick_astro_engine.sidereal.ayanamsa import Ayanamsa
from quick_astro_engine.strength import (
    BhavaBasis,
    KendradiBasis,
    MeanElements,
    StrengthProfile,
    StrengthSettings,
    SunriseDefinition,
    bhava_bala,
    shadbala,
    strength_inputs,
)
from quick_astro_engine.strength.tables import SHADBALA_PLANETS

SU, MO, MA, ME, JU, VE, SA = SHADBALA_PLANETS
CHENNAI = BirthData(datetime(1990, 4, 12, 9, 30), 13.0827, 80.2707, timezone="Asia/Kolkata")
# Inputs of B.V. Raman's worked example in *Graha and Bhava Balas* (16 Oct
# 1918, 2:22:16 pm IST, 13 N, 77 E 35), as cited in R4 §0.
RAMAN_EXAMPLE = BirthData(
    datetime(1918, 10, 16, 14, 22, 16), 13.0, 77 + 35 / 60, utc_offset_hours=5.5
)


def test_inputs_are_consistent():
    inp = strength_inputs(CHENNAI)
    utc = CHENNAI.to_utc()
    assert inp.is_day
    assert inp.sunrise_utc < utc < inp.sunset_utc
    assert 11.5 < inp.day_length_hours < 13.0  # April at 13 N
    assert inp.weekday == 4  # 12 Apr 1990 was a Thursday
    assert inp.ahargana % 7 == inp.weekday
    # Apparent time from midnight is within the equation of time (< 17 min)
    # of local mean time: 09:30 IST = 04:00 UT; LMT = 04:00 + 80.2707/15 h.
    lmt = 4.0 + 80.2707 / 15.0
    assert abs(inp.hours_from_midnight - lmt) < 17 / 60
    # Upper limb + refraction rises earlier than the disc centre (~4 min at 13 N).
    upper = strength_inputs(
        CHENNAI, strength_settings=StrengthSettings(sunrise=SunriseDefinition.UPPER_LIMB_REFRACTION)
    )
    lead = inp.sunrise_utc - upper.sunrise_utc
    assert timedelta(minutes=2) < lead < timedelta(minutes=6)


def test_night_birth_vedic_day():
    # 02:00 IST on 13 Apr 1990 still belongs to the Vedic Thursday.
    night = BirthData(datetime(1990, 4, 13, 2, 0), 13.0827, 80.2707, timezone="Asia/Kolkata")
    inp = strength_inputs(night)
    assert not inp.is_day and inp.weekday == 4
    assert 17 < inp.hours_since_sunrise < 21


@pytest.mark.parametrize("profile", list(StrengthProfile))
def test_shadbala_structure_sums_and_ranges(profile):
    ss = StrengthSettings(profile=profile)
    r = shadbala(CHENNAI, strength_settings=ss)
    assert set(r.planets) == set(SHADBALA_PLANETS)
    assert r.settings is ss
    for p in r.planets.values():
        s, k = p.sthana, p.kala
        assert s.total == pytest.approx(
            s.uchcha + s.saptavargaja + s.ojayugmarasyamsa + s.kendradi + s.drekkana
        )
        assert k.total == pytest.approx(
            k.nathonnatha
            + k.paksha
            + k.tribhaga
            + k.abda
            + k.masa
            + k.vara
            + k.hora
            + k.ayana
            + k.yuddha
        )
        assert p.total_virupas == pytest.approx(
            s.total + p.dig + k.total + p.cheshta + p.naisargika + p.drik
        )
        assert 0 <= s.uchcha <= 60 and 0 <= p.dig <= 60 and 0 <= p.cheshta <= 60
        assert 0 <= k.nathonnatha <= 60
        assert -10 < k.ayana_raw < 70  # true declination can push the Moon past 60
        assert 2 < p.total_rupas < 15
    assert sum(p.kala.hora for p in r.planets.values()) == 60
    assert r.planets[JU].kala.tribhaga == 60.0


def test_determinism_and_chart_reuse():
    chart = rasi_chart(CHENNAI)
    a = shadbala(CHENNAI)
    b = shadbala(CHENNAI, chart=chart)
    assert a == b
    assert bhava_bala(CHENNAI) == bhava_bala(CHENNAI, chart=chart)


def test_options_run_through_the_pipeline():
    for ss in (
        StrengthSettings(kendradi_basis=KendradiBasis.SRIPATI),
        StrengthSettings(mean_elements=MeanElements.SURYA_SIDDHANTA),
        StrengthSettings(bhava_basis=BhavaBasis.SRIPATI),
    ):
        r = bhava_bala(CHENNAI, strength_settings=ss)
        assert len(r.houses) == 12
        assert all(h.total_virupas == pytest.approx(h.adhipati + h.dig + h.drishti + h.occupation + h.day_night)
                   for h in r.houses.values())  # fmt: skip


def test_raman_example_time_lords_and_houses():
    # Hand derivations for 16 Oct 1918, 14:22:16 IST, Bangalore area:
    # * Vara: a Wednesday -> Mercury.
    # * Abda/Masa: SS ahargana rule -> Saturn / Mercury (tests/test_strength_cheshta.py).
    # * Hora: sunrise ~06:07 IST -> 8.25 h elapsed -> 9th hora from Mercury
    #   (Me, Mo, Sa, Ju, Ma, Su, Ve, Me, Mo) -> Moon.
    # * Tribhaga: day ~06:07-18:00, birth in the last third -> Saturn.
    r = shadbala(RAMAN_EXAMPLE, Settings(ayanamsa=Ayanamsa.RAMAN))
    lords = r.time_lords
    assert (lords.vara, lords.abda, lords.masa, lords.hora, lords.tribhaga) == (ME, SA, ME, MO, SA)
    assert r.is_day
    # Lagna Capricorn: Sun and Mercury in Libra (10th) -> 60; Moon (Aquarius),
    # Mars (Scorpio), Saturn (Leo) in panapharas -> 30; Jupiter (Gemini) and
    # Venus (Virgo) in apoklimas -> 15.
    kendradi = [r.planets[b].sthana.kendradi for b in SHADBALA_PLANETS]
    assert kendradi == [60, 30, 30, 60, 15, 15, 30]
    # Mercury is in Libra with the Sun -> malefic; Moon waxing -> benefic.
    assert r.benefics[ME] is False and r.benefics[MO] is True


@pytest.mark.filterwarnings("ignore::UserWarning")
def test_polar_birth_raises():
    polar = BirthData(datetime(2020, 6, 21, 12, 0), 78.2, 15.6, utc_offset_hours=2)
    with pytest.raises(ValueError, match="polar"):
        shadbala(polar)


def test_results_record_settings():
    ss = StrengthSettings(profile=StrengthProfile.BPHS, sun_required_rupas=5.0)
    r = bhava_bala(CHENNAI, strength_settings=ss)
    assert r.settings is ss and r.shadbala.settings is ss
    assert r.shadbala.planets[SU].required_rupas == 5.0
    assert Body.RAHU not in r.shadbala.planets
