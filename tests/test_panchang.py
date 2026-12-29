"""Panchangam: sunrise, the five limbs and a full Chennai day."""

from __future__ import annotations

import itertools
import math
from datetime import UTC, date, datetime, timedelta

import pytest

from quick_astro_engine.panchang import (
    HorizonDip,
    KaranaOrder,
    PanchangSettings,
    SunNeverRisesOrSetsError,
    SunriseDefinition,
    karana_names,
    panchangam,
)
from quick_astro_engine.panchang.elements import karana_number, tithi_number, yoga_number
from quick_astro_engine.panchang.names import tithi_names
from quick_astro_engine.panchang.sky import Sky
from quick_astro_engine.sidereal.ayanamsa import Ayanamsa

CHENNAI = {"latitude": 13.0827, "longitude": 80.2707, "timezone": "Asia/Kolkata"}
ONE_S = timedelta(seconds=1)


@pytest.fixture(scope="module")
def backend():
    from quick_astro_engine.astronomy.skyfield_backend import get_backend

    return get_backend()


@pytest.fixture(scope="module")
def day(backend):
    """Saturday 13 April 2024, Chennai: the Mesha sankranti falls after sunset."""
    return panchangam(date(2024, 4, 13), **CHENNAI, backend=backend)


@pytest.fixture(scope="module")
def sky(backend):
    return Sky(backend, Ayanamsa.LAHIRI)


# -- pure mappings ------------------------------------------------------------------


def test_index_functions_at_exact_boundaries():
    assert tithi_number(0.0) == 1
    assert tithi_number(12.0) == 2
    assert tithi_number(179.999) == 15
    assert tithi_number(180.0) == 16
    assert tithi_number(359.999999) == 30
    assert karana_number(0.0) == 1
    assert karana_number(6.0) == 2
    assert karana_number(354.0) == 60
    assert yoga_number(0.0) == 1
    assert yoga_number(360.0 * 26 / 27) == 27  # exact boundary multiplies first
    assert yoga_number(359.9999) == 27


def test_tithi_names():
    assert tithi_names(1) == ("Pratipada", "Prathamai")
    assert tithi_names(15) == ("Purnima", "Pournami")
    assert tithi_names(16) == ("Pratipada", "Prathamai")
    assert tithi_names(30) == ("Amavasya", "Amavasai")
    with pytest.raises(ValueError):
        tithi_names(0)


def test_karana_names_sequence():
    # 1 Kimstughna; 2..57 Bava..Vishti x 8; 58 Shakuni, 59 Chatushpada, 60 Naga.
    assert karana_names(1)[0] == "Kimstughna"
    assert [karana_names(n)[0] for n in range(2, 9)] == [
        "Bava",
        "Balava",
        "Kaulava",
        "Taitila",
        "Gara",
        "Vanija",
        "Vishti",
    ]
    assert karana_names(57)[0] == "Vishti"  # 56 movable = 8 full cycles
    assert [karana_names(n)[0] for n in (58, 59, 60)] == ["Shakuni", "Chatushpada", "Naga"]
    literal = KaranaOrder.SURYA_SIDDHANTA_LITERAL
    assert [karana_names(n, literal)[0] for n in (58, 59, 60)] == ["Shakuni", "Naga", "Chatushpada"]
    names_all = [karana_names(n)[0] for n in range(1, 61)]
    assert names_all.count("Bava") == 8
    with pytest.raises(ValueError):
        karana_names(61)


# -- sunrise --------------------------------------------------------------------------


def test_sunrise_is_on_the_civil_date_and_ordered(day):
    assert day.local(day.sunrise).date() == date(2024, 4, 13)
    assert day.local(day.next_sunrise).date() == date(2024, 4, 14)
    assert day.sunrise < day.sunset < day.next_sunrise
    # Chennai in mid-April: day ~12 h 17 min (declination ~ +9.5 deg at 13 N).
    assert timedelta(hours=12, minutes=5) < day.day_length < timedelta(hours=12, minutes=30)


def test_sunrise_definitions_order_and_size(backend):
    """Refraction and the upper limb make the Sun 'rise' earlier.

    (A) At 13 N in April the Sun climbs ~ cos(13) * cos(9.5) * 15'/min of hour
    angle ~ 14.4'/min, so -34' -> ~2.4 min earlier, -50' -> ~3.5 min earlier.
    """
    d = date(2024, 4, 13)
    times = {
        s: panchangam(d, **CHENNAI, settings=PanchangSettings(sunrise=s), backend=backend).sunrise
        for s in SunriseDefinition
    }
    centre = times[SunriseDefinition.DISC_CENTRE_NO_REFRACTION]
    refr = (centre - times[SunriseDefinition.CENTRE_REFRACTED]).total_seconds() / 60
    limb = (centre - times[SunriseDefinition.UPPER_LIMB_REFRACTED]).total_seconds() / 60
    assert 2.2 < refr < 2.6
    assert 3.3 < limb < 3.8


def test_sunrise_definition_matches_skyfield_horizon(backend, day):
    sky_events = backend.sun_events(
        day.sunrise - timedelta(hours=1),
        day.sunrise + timedelta(hours=1),
        CHENNAI["latitude"],
        CHENNAI["longitude"],
        horizon_degrees=0.0,
    )
    assert abs((sky_events[0][0] - day.sunrise).total_seconds()) < 0.5


def test_horizon_dip_makes_sunrise_earlier(backend):
    d = date(2024, 4, 13)
    flat = panchangam(d, **CHENNAI, elevation_m=1000.0, backend=backend)
    dip = panchangam(
        d,
        **CHENNAI,
        elevation_m=1000.0,
        settings=PanchangSettings(horizon_dip=HorizonDip.GEOMETRIC),
        backend=backend,
    )
    # Dip at 1000 m ~ 1.015 deg -> about 4 min earlier at ~14.4'/min.
    early = (flat.sunrise - dip.sunrise).total_seconds() / 60
    assert 3.8 < early < 4.8


def test_utc_offset_equals_iana_zone(backend):
    a = panchangam(date(2024, 4, 13), 13.0827, 80.2707, timezone="Asia/Kolkata", backend=backend)
    b = panchangam(date(2024, 4, 13), 13.0827, 80.2707, utc_offset_hours=5.5, backend=backend)
    assert a.sunrise == b.sunrise
    assert a.tithis == b.tithis


def test_zone_arguments_validated():
    with pytest.raises(ValueError):
        panchangam(date(2024, 4, 13), 13.0, 80.0)
    with pytest.raises(ValueError):
        panchangam(date(2024, 4, 13), 13.0, 80.0, timezone="Asia/Kolkata", utc_offset_hours=5.5)
    with pytest.raises(ValueError):
        panchangam(date(2024, 4, 13), 95.0, 80.0, timezone="Asia/Kolkata")


@pytest.mark.parametrize("when", [date(2024, 12, 21), date(2024, 6, 21)])
def test_polar_day_and_night_raise(backend, when):
    # Tromso 69.65 N: polar night around the December solstice, midnight sun in June.
    with pytest.raises(SunNeverRisesOrSetsError):
        panchangam(when, 69.6492, 18.9553, timezone="Europe/Oslo", backend=backend)


def test_high_latitude_normal_day_works(backend):
    p = panchangam(date(2024, 3, 20), 69.6492, 18.9553, timezone="Europe/Oslo", backend=backend)
    assert p.sunrise < p.sunset < p.next_sunrise


# -- limbs: boundaries are exact ----------------------------------------------------------


def _check_spans(spans, index_at, parts, day):
    assert spans[0].start <= day.sunrise < spans[0].end
    assert spans[-1].start < day.next_sunrise <= spans[-1].end
    for a, b in itertools.pairwise(spans):
        assert a.end == b.start
    for s in spans:
        # The function value crosses the boundary within 1 s of each instant.
        assert index_at(s.start + ONE_S) == s.number
        assert index_at(s.start - ONE_S) == (s.number - 2) % parts + 1
        assert index_at(s.end - ONE_S) == s.number
        assert index_at(s.end + ONE_S) == s.number % parts + 1


def test_tithi_boundaries_exact(day, sky):
    _check_spans(day.tithis, lambda t: tithi_number(sky.elongation(t)), 30, day)


def test_karana_boundaries_exact(day, sky):
    _check_spans(day.karanas, lambda t: karana_number(sky.elongation(t)), 60, day)


def test_nakshatra_boundaries_exact(day, sky):
    _check_spans(day.nakshatras, lambda t: math.floor(sky.moon_sidereal(t) * 27 / 360) + 1, 27, day)


def test_yoga_boundaries_exact(day, sky):
    _check_spans(day.yogas, lambda t: yoga_number(sky.yoga_sum(t)), 27, day)


def test_padas_tile_the_nakshatras(day, sky):
    padas = day.padas
    assert padas[0].start <= day.sunrise < padas[0].end
    assert padas[-1].end >= day.next_sunrise
    for a, b in itertools.pairwise(padas):
        assert a.end == b.start
    for p in padas:
        mid = p.start + (p.end - p.start) / 2
        q = math.floor(sky.moon_sidereal(mid) * 108 / 360)
        assert (q // 4 + 1, q % 4 + 1) == (p.nakshatra, p.pada)
    for nak in day.nakshatras:
        inside = [p for p in padas if p.nakshatra == nak.number]
        if inside and inside[0].pada == 1:
            assert inside[0].start == nak.start


def test_moon_at_sunrise_matches_first_nakshatra(day):
    assert day.moon_at_sunrise.nakshatra_index + 1 == day.nakshatra.number
    assert day.tithi.number == tithi_number(
        (day.moon_at_sunrise.longitude - day.sun_at_sunrise.longitude) % 360
    )


# -- kshaya / vriddhi ------------------------------------------------------------------


def test_kshaya_tithi_day(backend, sky):
    """Chennai, Sunday 14 Jan 2024: Shukla Chaturthi (4) begins after sunrise and
    ends before the next sunrise, so it never rules a day (kshaya).

    Derivation: tithi at this sunrise is 3 and at the next sunrise 5 (checked
    below from the elongation itself), so tithi 4 lies wholly inside the day.
    """
    p = panchangam(date(2024, 1, 14), **CHENNAI, backend=backend)
    assert tithi_number(sky.elongation(p.sunrise)) == 3
    assert tithi_number(sky.elongation(p.next_sunrise)) == 5
    assert [t.number for t in p.tithis] == [3, 4, 5]
    assert [t.kshaya for t in p.tithis] == [False, True, False]
    assert p.tithis[1].paksha == "Shukla"


def test_vriddhi_tithi_day(backend, sky):
    """Chennai, 29 Jan 2024: Krishna Chaturthi (19) is current at both sunrises."""
    p = panchangam(date(2024, 1, 29), **CHENNAI, backend=backend)
    assert [t.number for t in p.tithis] == [19]
    assert p.tithis[0].vriddhi
    assert tithi_number(sky.elongation(p.next_sunrise)) == 19


# -- invariants ---------------------------------------------------------------------------


def test_two_karanas_per_tithi(day):
    for t in day.tithis:
        halves = [k for k in day.karanas if t.start <= k.start < t.end]
        ends = {k.end for k in day.karanas}
        if t.start >= day.karanas[0].start:
            assert t.start in {k.start for k in day.karanas}
        if t.end <= day.karanas[-1].end:
            assert t.end in ends
        for k in halves:
            assert k.number in (2 * t.number - 1, 2 * t.number)


def test_tithi_and_karana_independent_of_ayanamsa(backend, day):
    other = panchangam(
        date(2024, 4, 13),
        **CHENNAI,
        settings=PanchangSettings(ayanamsa=Ayanamsa.FAGAN_BRADLEY),
        backend=backend,
    )
    for a, b in zip(day.tithis, other.tithis, strict=True):
        assert a.number == b.number
        assert abs((a.start - b.start).total_seconds()) < 0.1
        assert abs((a.end - b.end).total_seconds()) < 0.1
    assert [k.number for k in day.karanas] == [k.number for k in other.karanas]
    # Nakshatra boundaries move: Fagan-Bradley is ~0.88 deg larger than Lahiri.
    assert abs((day.nakshatras[0].end - other.nakshatras[0].end).total_seconds()) > 3600


def test_yoga_uses_sidereal_sum(sky, backend):
    t = datetime(2024, 4, 13, 6, tzinfo=UTC)
    sun, moon, aya = sky.state(t)
    expected = yoga_number(((sun - aya) % 360 + (moon - aya) % 360) % 360)
    assert yoga_number(sky.yoga_sum(t)) == expected
    # The ayanamsa enters twice: a different model shifts the sum by 2 x difference.
    other = Sky(backend, Ayanamsa.RAMAN)
    _, _, aya2 = other.state(t)
    shift = (sky.yoga_sum(t) - other.yoga_sum(t)) % 360
    assert shift == pytest.approx((2 * (aya2 - aya)) % 360, abs=1e-9)


def test_settings_recorded(day):
    assert day.settings == PanchangSettings()
    assert day.ephemeris == "skyfield"


# -- full day integration --------------------------------------------------------------------


def test_full_day_chennai(day):
    L = day.local
    # Vara from the civil date: 13 April 2024 was a Saturday.
    assert day.vara.name == "Saturday"
    assert day.vara.tamil == "Sani"
    # Sunrise near 06:00 IST (hand derivation): 80.27 E lies 2.23 deg west of the
    # 82.5 E zone meridian, so local mean noon is 12:08.9 IST; the equation of
    # time in mid-April is ~+0.5 min, so apparent noon ~12:08.4; half of a
    # 12 h 17 min day is 6 h 08.5 min, giving sunrise ~06:00 IST.
    sr = L(day.sunrise)
    assert (sr.hour, sr.minute) in {(5, 59), (6, 0), (6, 1), (6, 2)}
    # Five limbs are complete and named in both scripts.
    for spans in (day.tithis, day.nakshatras, day.yogas, day.karanas):
        assert spans and all(s.name and s.tamil for s in spans)
    assert day.tithi.paksha == "Shukla"  # waxing: new moon was 8 April 2024
    # Kalams on Saturday: Rahu 3rd, Yamagandam 6th, Kuligai 1st eighth.
    eighth = day.day_length / 8
    assert abs((day.rahu_kalam.start - (day.sunrise + 2 * eighth)).total_seconds()) < 1e-3
    assert abs((day.yamagandam.start - (day.sunrise + 5 * eighth)).total_seconds()) < 1e-3
    assert day.kuligai.start == day.sunrise
    assert len(day.horas) == 24
    assert day.horas[0].lord.value == "Saturn"
    assert day.abhijit.start < day.sunrise + day.day_length / 2 < day.abhijit.end
    assert day.durmuhurtam and day.varjyam
    assert day.notes  # unverified items are listed in every result
