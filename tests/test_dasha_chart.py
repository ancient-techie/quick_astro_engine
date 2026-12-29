"""Integration tests: Vimshottari dasha through rasi_chart and the ephemeris."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from fractions import Fraction

import pytest

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import VIMSHOTTARI_ORDER, Body
from quick_astro_engine.dasha import (
    DashaSettings,
    YearLength,
    to_birth_timezone,
    vimshottari,
    vimshottari_from_moon,
    vimshottari_sensitivity,
)
from quick_astro_engine.settings import Settings
from quick_astro_engine.sidereal.ayanamsa import Ayanamsa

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
BIRTH = BirthData(datetime(2000, 1, 1, 12, 0), 28.6139, 77.2090, timezone="Asia/Kolkata")


@pytest.fixture(scope="module")
def be():
    try:
        return get_backend()
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


@pytest.fixture(scope="module")
def chart(be):
    return rasi_chart(BIRTH, backend=be)


def test_vimshottari_from_chart(chart):
    tl = vimshottari(chart)
    moon = chart.grahas[Body.MOON].sidereal
    # Lord and nakshatra agree with the chart's own placement.
    assert tl.nakshatra_index == moon.nakshatra_index
    assert tl.birth_lord is moon.nakshatra_lord is VIMSHOTTARI_ORDER[moon.nakshatra_index % 9]
    # Balance = (1 - fraction traversed) x lord years (R3 2.2).
    lord_years = YEARS[tl.birth_lord]
    assert float(tl.balance_years) == pytest.approx(
        lord_years * (1 - moon.fraction_traversed), abs=1e-12
    )
    assert float(tl.fraction_elapsed) == pytest.approx(moon.fraction_traversed, abs=1e-14)
    # Provenance.
    assert tl.birth_utc == chart.moment_utc == datetime(2000, 1, 1, 6, 30, tzinfo=UTC)
    assert tl.chart_settings == chart.settings
    assert tl.ephemeris == chart.ephemeris
    assert tl.settings == DashaSettings()
    # Same result as the pure function with the same longitude.
    pure = vimshottari_from_moon(moon.longitude, chart.moment_utc)
    assert pure.mahadashas == tl.mahadashas
    # Birth is inside the first mahadasha, whose end = birth + balance x 365.25 d.
    md0 = tl.mahadashas[0]
    assert md0.start <= tl.birth_utc < md0.end
    exact = tl.balance_years * Fraction("365.25") * 86_400_000_000
    assert md0.end - tl.birth_utc == timedelta(microseconds=round(exact))
    chain = tl.at(tl.birth_utc, depth=5)
    assert chain[0] == md0 and len(chain) == 5
    assert to_birth_timezone(md0.end, BIRTH).utcoffset() == timedelta(hours=5, minutes=30)


def test_ayanamsa_changes_dates_but_not_structure(be):
    a = vimshottari(rasi_chart(BIRTH, Settings(ayanamsa=Ayanamsa.LAHIRI), be))
    b = vimshottari(rasi_chart(BIRTH, Settings(ayanamsa=Ayanamsa.FAGAN_BRADLEY), be))
    # Fagan-Bradley is ~0.88 deg larger than Lahiri; the Moon moves back by
    # that much, so either the lord changes or the first boundary moves.
    assert a.chart_settings.ayanamsa is Ayanamsa.LAHIRI
    assert b.chart_settings.ayanamsa is Ayanamsa.FAGAN_BRADLEY
    assert (a.birth_lord, a.mahadashas[0].end) != (b.birth_lord, b.mahadashas[0].end)
    for tl in (a, b):
        assert sum(m.length_years for m in tl.mahadashas) == 120


def test_year_length_through_chart(chart):
    jul = vimshottari(chart)
    sav = vimshottari(chart, DashaSettings(YearLength.SAVANA_360))
    # Same exact year offsets, different day counts.
    assert [m.end_years for m in jul.mahadashas] == [m.end_years for m in sav.mahadashas]
    d_jul = (jul.mahadashas[-1].end - jul.birth_utc) / timedelta(days=1)
    d_sav = (sav.mahadashas[-1].end - sav.birth_utc) / timedelta(days=1)
    assert d_sav / d_jul == pytest.approx(360 / 365.25, rel=1e-12)


def test_sensitivity_through_chart(chart, be):
    s = vimshottari_sensitivity(chart)
    moon = chart.grahas[Body.MOON]
    assert 11.5 < s.moon_speed_deg_per_day == moon.speed < 15.6
    # R3 2.5: |shift| ~ years x 365.25 x speed / 800' per minute; always < 0.
    assert s.days_per_birth_minute < 0
    lord_years = YEARS[s.birth_lord]
    approx = lord_years * 365.25 * moon.speed / (40 / 3) / 1440
    assert -s.days_per_birth_minute == pytest.approx(approx, rel=0.01)
    # Check against a real re-computation one minute later (lord unchanged
    # because the Moon is more than a minute from a nakshatra edge).
    assert s.minutes_to_next_lord > 1 and s.minutes_to_previous_lord > 1
    later = BirthData(datetime(2000, 1, 1, 12, 1), 28.6139, 77.2090, timezone="Asia/Kolkata")
    tl0 = vimshottari(chart)
    tl1 = vimshottari(rasi_chart(later, backend=be))
    shift = (tl1.mahadashas[0].end - tl0.mahadashas[0].end) / timedelta(days=1)
    assert shift == pytest.approx(s.days_per_birth_minute, rel=0.01)
