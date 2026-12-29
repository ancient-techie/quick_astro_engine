"""Sade Sati, Ashtama and Kantaka Shani windows versus the Saturn ingress list.

Every window edge must be either the range edge or a Saturn sign ingress
found by ``find_ingresses``; phases follow the house from the Moon sign.
"""

from __future__ import annotations

import itertools
from datetime import UTC, datetime

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.chart.signs import house_from
from quick_astro_engine.constants import Body
from quick_astro_engine.transit import (
    KantakaHouses,
    SadeSatiPhase,
    find_ingresses,
    saturn_transits,
    saturn_transits_for_chart,
)

START = datetime(2019, 1, 1, tzinfo=UTC)
END = datetime(2031, 1, 1, tzinfo=UTC)
AQUARIUS, VIRGO = 10, 5


@pytest.fixture(scope="module")
def ingresses():
    return find_ingresses(Body.SATURN, START, END)


@pytest.fixture(scope="module")
def aquarius():
    return saturn_transits(AQUARIUS, START, END)


@pytest.fixture(scope="module")
def virgo():
    return saturn_transits(VIRGO, START, END)


def _first(ingresses, to_index, retrograde=False):
    return next(i for i in ingresses if i.to_index == to_index and i.retrograde == retrograde)


def test_spans_tile_range(aquarius, ingresses):
    sp = aquarius.spans
    assert sp[0].start_utc == START and sp[-1].end_utc == END
    for a, b in itertools.pairwise(sp):
        assert a.end_utc == b.start_utc
    assert [s.start_utc for s in sp[1:]] == [i.moment_utc for i in ingresses]
    for s in sp:
        assert s.house_from_moon == house_from(AQUARIUS, s.sign_index)


def test_sade_sati_aquarius_moon(aquarius, ingresses):
    # Moon in Aquarius: Sade Sati = Saturn in Capricorn (12th), Aquarius (1st),
    # Pisces (2nd).  Saturn entered Capricorn on 2020-01-24, dipped back from
    # Aquarius into Capricorn in 2022 (retrograde), and left Pisces for
    # Aries in 2027 (then re-entered Pisces retrograde, a second window).
    windows = aquarius.sade_sati
    assert len(windows) == 2
    w = windows[0]
    assert w.start_utc == _first(ingresses, 9).moment_utc  # into Capricorn
    assert w.end_utc == _first(ingresses, 0).moment_utc  # first entry into Aries
    assert w.phases == (
        SadeSatiPhase.RISING,
        SadeSatiPhase.PEAK,
        SadeSatiPhase.RISING,  # retrograde back into Capricorn in 2022
        SadeSatiPhase.PEAK,
        SadeSatiPhase.SETTING,
    )
    assert w.spans[2].entered_retrograde is True
    assert not w.starts_before_range and not w.ends_after_range
    w2 = windows[1]  # retrograde Aries -> Pisces until direct Pisces -> Aries
    assert w2.start_utc == _first(ingresses, 11, retrograde=True).moment_utc
    assert w2.phases == (SadeSatiPhase.SETTING,)
    # Each window is 12th/1st/2nd only, and spans in a window are contiguous.
    for win in windows:
        assert {s.house_from_moon for s in win.spans} <= {12, 1, 2}


def test_ashtama_virgo_moon(virgo, ingresses):
    # Moon in Virgo: 8th = Aries.  Saturn in Aries 2027-06 to 2027-10 (then
    # retrograde to Pisces), again 2028-02 to 2029-08, and again after the
    # retrograde re-entry from Taurus in 2029-10 until 2030-04.
    aries_in = [i for i in ingresses if i.to_index == 0]
    aries_out = [i for i in ingresses if i.from_index == 0]
    assert [p.start_utc for p in virgo.ashtama] == [i.moment_utc for i in aries_in]
    # The third stay ends 2030-04 (into Taurus), inside the range.
    assert [p.end_utc for p in virgo.ashtama] == [i.moment_utc for i in aries_out]
    assert not virgo.ashtama[-1].ends_after_range
    assert len(virgo.ashtama) == 3
    for p in virgo.ashtama:
        assert p.kind == "ashtama"
        assert all(s.house_from_moon == 8 for s in p.spans)


def test_kantaka_virgo_moon(virgo):
    # 4th/7th/10th from Virgo: Sagittarius, Pisces, Gemini.  In 2019-2031
    # Saturn is in Sagittarius until 2020-01 and in Pisces 2025-2028.
    assert virgo.kantaka_houses is KantakaHouses.FOUR_SEVEN_TEN
    houses = [p.spans[0].house_from_moon for p in virgo.kantaka]
    assert set(houses) == {4, 7}
    assert virgo.kantaka[0].starts_before_range
    for p in virgo.kantaka:
        assert p.kind == "kantaka"
        assert len({s.house_from_moon for s in p.spans}) == 1


def test_kantaka_all_kendras_adds_first_house():
    r = saturn_transits(AQUARIUS, START, END, kantaka_houses=KantakaHouses.ALL_KENDRAS)
    assert 1 in {p.spans[0].house_from_moon for p in r.kantaka}
    r2 = saturn_transits(AQUARIUS, START, END)
    assert 1 not in {p.spans[0].house_from_moon for p in r2.kantaka}


def test_from_chart_uses_moon_sign():
    birth = BirthData(datetime(1990, 5, 17, 10, 30), 13.08, 80.27, timezone="Asia/Kolkata")
    chart = rasi_chart(birth)
    r = saturn_transits_for_chart(chart, START, datetime(2022, 1, 1, tzinfo=UTC))
    assert r.moon_sign_index == chart.grahas[Body.MOON].sidereal.sign_index
    assert r.settings == chart.settings


def test_invalid_moon_sign():
    with pytest.raises(ValueError):
        saturn_transits(12, START, END)
