"""Choghadiya (panchang/choghadiya.py).

Expected sequences: docs/research/02_ayanamsa_panchangam_houses.md sec. 6.1 (DRIK-CH):
day-first and night-first columns of the weekday table and the Sunday night order.
"""

from __future__ import annotations

import itertools
from datetime import UTC, date, datetime, timedelta

import pytest

from quick_astro_engine.constants import Body
from quick_astro_engine.panchang import PanchangSettings, SunriseDefinition, panchangam
from quick_astro_engine.panchang import choghadiya as ch
from quick_astro_engine.panchang.muhurta import WEEKDAY_LORDS

C = ch.Choghadiya
CHENNAI = (13.0827, 80.2707)

#: Research note 02 sec. 6.1, weekday table: (day first, night first), Sun..Sat.
FIRSTS = [
    (C.UDVEG, C.SHUBH),
    (C.AMRIT, C.CHAR),
    (C.ROG, C.KAAL),
    (C.LABH, C.UDVEG),
    (C.SHUBH, C.AMRIT),
    (C.CHAR, C.ROG),
    (C.KAAL, C.LABH),
]


@pytest.fixture(scope="module")
def backend():
    from quick_astro_engine.astronomy.skyfield_backend import get_backend

    return get_backend()


# -- tables ------------------------------------------------------------------------------


@pytest.mark.parametrize("weekday", range(7))
def test_first_segments_match_research_table(weekday):
    day_first, night_first = FIRSTS[weekday]
    assert ch.day_sequence(weekday)[0] is day_first
    assert ch.night_sequence(weekday)[0] is night_first


def test_sunday_sequences_verbatim():
    assert ch.day_sequence(0) == (
        C.UDVEG, C.CHAR, C.LABH, C.AMRIT, C.KAAL, C.SHUBH, C.ROG, C.UDVEG,
    )  # fmt: skip
    assert ch.night_sequence(0) == (
        C.SHUBH, C.AMRIT, C.CHAR, C.ROG, C.KAAL, C.LABH, C.UDVEG, C.SHUBH,
    )  # fmt: skip


@pytest.mark.parametrize("weekday", range(7))
def test_eighth_repeats_first_and_seven_distinct(weekday):
    for seq in (ch.day_sequence(weekday), ch.night_sequence(weekday)):
        assert len(seq) == 8
        assert seq[7] is seq[0]
        assert len(set(seq[:7])) == 7


@pytest.mark.parametrize("weekday", range(7))
def test_planetary_pattern(weekday):
    # Day: first lord = weekday lord, then weekday index + 5 (mod 7) each step, i.e. the
    # descending hora order Sun, Venus, Mercury, Moon, Saturn, Jupiter, Mars.
    # Night: first lord = lord of the 5th weekday (index + 4), then + 4 each step.
    # The 8th repeats the 1st, so the step 7th -> 8th also fits (-2 = +5, -3 = +4 mod 7).
    idx = {lord: i for i, lord in enumerate(WEEKDAY_LORDS)}
    day = [idx[ch.CHOGHADIYA_LORD[c]] for c in ch.day_sequence(weekday)]
    night = [idx[ch.CHOGHADIYA_LORD[c]] for c in ch.night_sequence(weekday)]
    assert day[0] == weekday
    assert night[0] == (weekday + 4) % 7
    assert all((b - a) % 7 == 5 for a, b in itertools.pairwise(day))
    assert all((b - a) % 7 == 4 for a, b in itertools.pairwise(night))


def test_lords_and_natures():
    assert ch.CHOGHADIYA_LORD[C.UDVEG] is Body.SUN
    assert ch.CHOGHADIYA_LORD[C.ROG] is Body.MARS
    good = {c for c, n in ch.CHOGHADIYA_NATURE.items() if n is ch.ChoghadiyaNature.GOOD}
    bad = {c for c, n in ch.CHOGHADIYA_NATURE.items() if n is ch.ChoghadiyaNature.BAD}
    assert good == {C.AMRIT, C.SHUBH, C.LABH}
    assert bad == {C.UDVEG, C.KAAL, C.ROG}
    assert ch.CHOGHADIYA_NATURE[C.CHAR] is ch.ChoghadiyaNature.NEUTRAL


# -- synthetic times ------------------------------------------------------------------------


def test_segments_for_exact_boundaries():
    rise = datetime(2024, 1, 7, 0, 0, tzinfo=UTC)
    sset = rise + timedelta(hours=12)  # D = 12 h -> 90 min each
    nrise = sset + timedelta(hours=12, minutes=8)  # N = 12 h 8 min -> 91 min each
    day, night = ch.segments_for(0, rise, sset, nrise)
    assert [s.start - rise for s in day] == [timedelta(minutes=90 * k) for k in range(8)]
    assert all(s.duration == timedelta(minutes=91) for s in night)
    assert day[-1].end == sset and night[0].start == sset and night[-1].end == nrise
    assert [s.number for s in night] == list(range(1, 9))
    assert all(not s.night for s in day) and all(s.night for s in night)


def test_segments_for_rejects_bad_order():
    t = datetime(2024, 1, 7, tzinfo=UTC)
    with pytest.raises(ValueError):
        ch.segments_for(0, t, t, t + timedelta(hours=1))


# -- integration -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def sunday(backend):
    # 7 April 2024 was a Sunday.
    return ch.choghadiya(date(2024, 4, 7), *CHENNAI, timezone="Asia/Kolkata", backend=backend)


def test_sixteen_contiguous_segments(sunday):
    segs = sunday.segments
    assert len(segs) == 16
    assert segs[0].start == sunday.sunrise
    assert segs[-1].end == sunday.next_sunrise
    assert segs[7].end == sunday.sunset == segs[8].start
    for a, b in itertools.pairwise(segs):
        assert a.end == b.start
    d, n = sunday.sunset - sunday.sunrise, sunday.next_sunrise - sunday.sunset
    for s in sunday.day:
        assert abs(s.duration - d / 8) < timedelta(microseconds=2)
    for s in sunday.night:
        assert abs(s.duration - n / 8) < timedelta(microseconds=2)


def test_sunday_starts_with_udveg_and_night_with_shubh(sunday):
    assert sunday.weekday == 0
    assert sunday.day[0].name is C.UDVEG and sunday.day[-1].name is C.UDVEG
    assert sunday.night[0].name is C.SHUBH
    # Night segments after civil midnight still belong to Sunday's Vedic day.
    late = sunday.night[5]
    assert sunday.local(late.start).date() == date(2024, 4, 8)
    assert late.name is ch.night_sequence(0)[5]


def test_same_sun_times_as_panchangam(backend, sunday):
    p = panchangam(date(2024, 4, 7), *CHENNAI, timezone="Asia/Kolkata", backend=backend)
    assert (p.sunrise, p.sunset, p.next_sunrise) == (
        sunday.sunrise,
        sunday.sunset,
        sunday.next_sunrise,
    )


def test_respects_sunrise_setting(backend, sunday):
    s = PanchangSettings(sunrise=SunriseDefinition.UPPER_LIMB_REFRACTED)
    alt = ch.choghadiya(
        date(2024, 4, 7), *CHENNAI, timezone="Asia/Kolkata", settings=s, backend=backend
    )
    # Upper limb with refraction (-50') rises ~3.5 min before the geometric centre (0) at 13 N.
    early = sunday.sunrise - alt.sunrise
    assert timedelta(minutes=2) < early < timedelta(minutes=5)
    assert alt.day[0].start == alt.sunrise
    assert alt.settings is s


def test_at_lookup_and_offset_zone(backend, sunday):
    mid = sunday.day[3].start + timedelta(minutes=1)
    assert sunday.at(mid) is sunday.day[3]
    assert sunday.at(sunday.sunrise - timedelta(seconds=1)) is None
    fixed = ch.choghadiya(date(2024, 4, 7), *CHENNAI, utc_offset_hours=5.5, backend=backend)
    assert fixed.sunrise == sunday.sunrise


def test_monday_day_starts_with_amrit(backend):
    m = ch.choghadiya(date(2024, 4, 8), *CHENNAI, timezone="Asia/Kolkata", backend=backend)
    assert m.weekday == 1
    assert [s.name for s in m.day] == list(ch.day_sequence(1))
    assert m.day[0].name is C.AMRIT and m.night[0].name is C.CHAR


def test_argument_validation():
    with pytest.raises(ValueError):
        ch.choghadiya(date(2024, 4, 7), 95.0, 0.0, timezone="UTC")
    with pytest.raises(ValueError):
        ch.choghadiya(date(2024, 4, 7), 13.0, 80.0)  # no zone
