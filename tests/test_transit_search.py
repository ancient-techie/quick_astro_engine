"""Transit search: ingresses, stations, crossings, sign periods.

Expected properties come from the definitions (an ingress is where the
sidereal longitude crosses k*30 deg, etc.) and are checked by evaluating the
engine's own sidereal longitude 1 s either side of each event, plus a
brute-force scan for completeness.  Two published figures are used with
generous tolerances (see comments).
"""

from __future__ import annotations

import itertools
import math
from datetime import UTC, datetime, timedelta

import pytest

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import NAVAGRAHA, Body
from quick_astro_engine.settings import NodeType, Settings
from quick_astro_engine.sidereal.ayanamsa import Ayanamsa
from quick_astro_engine.transit import (
    IngressKind,
    StationFrame,
    StationKind,
    division_index,
    division_name,
    division_periods,
    find_ingresses,
    find_longitude_crossings,
    find_natal_conjunctions,
    find_stations,
    sidereal_longitude,
)
from quick_astro_engine.transit.search import _refine, _wrap180

ONE_S = timedelta(seconds=1)
TRUE_NODES = Settings(node_type=NodeType.TRUE)


def utc(*a: int) -> datetime:
    return datetime(*a, tzinfo=UTC)


def _check_ingress_edges(ingresses, settings=None):
    for ing in ingresses:
        before = sidereal_longitude(ing.body, ing.moment_utc - ONE_S, settings)
        after = sidereal_longitude(ing.body, ing.moment_utc + ONE_S, settings)
        assert division_index(before, ing.kind) == ing.from_index, ing
        assert division_index(after, ing.kind) == ing.to_index, ing
        step = 1 if not ing.retrograde else -1
        n = {IngressKind.SIGN: 12, IngressKind.NAKSHATRA: 27, IngressKind.PADA: 108}[ing.kind]
        assert ing.to_index == (ing.from_index + step) % n
        assert ing.to_name == division_name(ing.kind, ing.to_index)


# --- pure helpers -------------------------------------------------------------


def test_wrap180_range():
    for x in (-720.0, -540.0, -180.0, -179.9, 0.0, 179.9, 180.0, 359.0, 541.0):
        y = _wrap180(x)
        assert -180.0 < y <= 180.0
        assert math.isclose((x - y) % 360.0, 0.0, abs_tol=1e-9) or math.isclose(
            (x - y) % 360.0, 360.0, abs_tol=1e-9
        )


def test_refine_finds_roots_to_tolerance():
    tol = 1e-9
    for root in (0.1234567, 2.5, 4.999):

        def f(x, r0=root):
            return (x - r0) ** 3 + 0.01 * (x - r0)

        r = _refine(f, 0.0, 5.0, f(0.0), f(5.0), tol)
        assert abs(r - root) <= tol
    with pytest.raises(ValueError):
        _refine(lambda x: 1.0, 0.0, 1.0, 1.0, 1.0, tol)


def test_division_index_edges():
    # Exact boundaries belong to the upper division (multiply before dividing).
    assert division_index(30.0, IngressKind.SIGN) == 1
    assert division_index(29.999999, IngressKind.SIGN) == 0
    assert division_index(360.0 / 27.0 * 13, IngressKind.NAKSHATRA) == 13
    assert division_index(359.9999999, IngressKind.PADA) == 107
    assert division_name(IngressKind.PADA, 5) == "Bharani 2"


def test_input_validation():
    with pytest.raises(ValueError):
        find_ingresses(Body.SUN, datetime(2025, 1, 1), utc(2025, 2, 1))
    with pytest.raises(ValueError):
        find_ingresses(Body.SUN, utc(2025, 2, 1), utc(2025, 1, 1))


# --- consistency with the chart ------------------------------------------------


@pytest.mark.parametrize("settings", [Settings(), TRUE_NODES, Settings(ayanamsa=Ayanamsa.RAMAN)])
def test_sidereal_longitude_matches_rasi_chart(settings):
    birth = BirthData(datetime(1990, 5, 17, 10, 30), 13.08, 80.27, timezone="Asia/Kolkata")
    chart = rasi_chart(birth, settings)
    for body in NAVAGRAHA:
        lon = sidereal_longitude(body, chart.moment_utc, settings)
        assert abs(_wrap180(lon - chart.grahas[body].sidereal.longitude)) < 1e-9


# --- ingresses -----------------------------------------------------------------


def test_saturn_sign_ingresses_2020_2030():
    ings = find_ingresses(Body.SATURN, utc(2020, 1, 1), utc(2030, 1, 1))
    _check_ingress_edges(ings)
    # Saturn (29.5 yr period) passes through ~4 signs in 10 years, with
    # retrograde re-entries: at least one ingress is retrograde.
    assert len(ings) >= 4
    assert any(i.retrograde for i in ings)
    assert [i.moment_utc for i in ings] == sorted(i.moment_utc for i in ings)
    # Retrograde re-entries alternate with direct ingresses into the next sign.
    for a, b in itertools.pairwise(ings):
        assert b.from_index == a.to_index


def test_saturn_into_pisces_2025_published():
    # Indian almanacs (Lahiri) give Saturn's entry into Meena on 29 March 2025
    # at about 21:45 IST (16:15 UT).  Tolerance 10 min covers almanac rounding.
    ings = find_ingresses(Body.SATURN, utc(2025, 3, 1), utc(2025, 5, 1))
    pisces = [i for i in ings if i.to_index == 11 and not i.retrograde]
    assert len(pisces) == 1
    assert abs(pisces[0].moment_utc - utc(2025, 3, 29, 16, 15)) < timedelta(minutes=10)


def test_moon_nakshatra_ingresses_one_month():
    ings = find_ingresses(Body.MOON, utc(2025, 1, 1), utc(2025, 1, 31), IngressKind.NAKSHATRA)
    _check_ingress_edges(ings)
    # Moon: 30 days / (27.32 d / 27) = 29.6 -> 29 or 30 ingresses, all direct.
    assert len(ings) in (29, 30)
    assert not any(i.retrograde for i in ings)
    for a, b in itertools.pairwise(ings):
        # 13 deg 20' at 11.8..15.4 deg/day: 20.8 to 27.1 hours apart.
        gap = (b.moment_utc - a.moment_utc).total_seconds() / 3600
        assert 20.0 < gap < 28.0


def test_mean_node_ingresses_always_retrograde():
    ings = find_ingresses(Body.RAHU, utc(2000, 1, 1), utc(2020, 1, 1))
    _check_ingress_edges(ings)
    assert ings and all(i.retrograde for i in ings)
    # Mean node: 360 deg / 6798.4 d -> 566.5 days per sign (+- a little for
    # the ayanamsa rate, which slightly speeds up the sidereal motion).
    for a, b in itertools.pairwise(ings):
        assert 555.0 < (b.moment_utc - a.moment_utc).days < 570.0
    # Ketu is always opposite Rahu: same instants, signs 6 apart.
    ketu = find_ingresses(Body.KETU, utc(2000, 1, 1), utc(2020, 1, 1))
    assert len(ketu) == len(ings)
    for r, k in zip(ings, ketu, strict=True):
        assert abs(r.moment_utc - k.moment_utc) < ONE_S
        assert k.to_index == (r.to_index + 6) % 12


def test_true_node_ingresses_match_brute_force():
    start, end = utc(2025, 4, 1), utc(2025, 7, 1)
    ings = find_ingresses(Body.RAHU, start, end, IngressKind.NAKSHATRA, TRUE_NODES)
    _check_ingress_edges(ings, TRUE_NODES)
    # Brute force: index changes on a 3-hour grid.
    changes = 0
    t, prev = start, None
    while t <= end:
        idx = division_index(sidereal_longitude(Body.RAHU, t, TRUE_NODES), IngressKind.NAKSHATRA)
        if prev is not None and idx != prev:
            changes += 1
        prev, t = idx, t + timedelta(hours=3)
    # The grid can only miss pairs of crossings closer than 3 h, so the
    # search finds at least as many and the parity agrees.
    assert len(ings) >= changes
    assert (len(ings) - changes) % 2 == 0


def test_mercury_nakshatra_ingresses_match_brute_force():
    start, end = utc(2025, 2, 15), utc(2025, 5, 1)  # spans a retrograde loop
    ings = find_ingresses(Body.MERCURY, start, end, IngressKind.NAKSHATRA)
    _check_ingress_edges(ings)
    grid = []
    t = start
    while t <= end:
        grid.append((t, division_index(sidereal_longitude(Body.MERCURY, t), IngressKind.NAKSHATRA)))
        t += timedelta(hours=6)
    brute = [b for a, b in itertools.pairwise(grid) if a[1] != b[1]]
    assert len(brute) == len(ings)
    for (t1, _), ing in zip(brute, ings, strict=True):
        assert timedelta(0) <= t1 - ing.moment_utc <= timedelta(hours=6)
    assert any(i.retrograde for i in ings)


def test_pada_ingresses_sun():
    ings = find_ingresses(Body.SUN, utc(2025, 1, 1), utc(2025, 2, 1), IngressKind.PADA)
    _check_ingress_edges(ings)
    # 31 days * ~1.02 deg/day / 3 deg 20' = ~9.5 padas
    assert len(ings) in (9, 10)


def test_ayanamsa_changes_ingress_time():
    a = find_ingresses(Body.SUN, utc(2025, 4, 1), utc(2025, 5, 1))
    b = find_ingresses(
        Body.SUN, utc(2025, 4, 1), utc(2025, 5, 1), settings=Settings(ayanamsa=Ayanamsa.RAMAN)
    )
    # Raman's ayanamsa is ~1.45 deg smaller, so the Sun reaches sidereal 0
    # Aries ~1.4 days earlier.
    assert len(a) == len(b) == 1
    d = (a[0].moment_utc - b[0].moment_utc).total_seconds() / 86400
    assert 1.2 < d < 1.7


# --- stations ------------------------------------------------------------------


def _speed(body: Body, t: datetime, frame: StationFrame) -> float:
    be = get_backend()
    h = timedelta(minutes=5)
    if frame is StationFrame.SIDEREAL:
        lon1, lon2 = sidereal_longitude(body, t - h), sidereal_longitude(body, t + h)
    else:
        lon1, lon2 = be.body(t - h, body).longitude, be.body(t + h, body).longitude
    return _wrap180(lon2 - lon1) / (10 / 1440)


@pytest.mark.parametrize("frame", list(StationFrame))
def test_mercury_stations_2025(frame):
    st = find_stations(Body.MERCURY, utc(2025, 1, 1), utc(2026, 1, 1), frame=frame)
    # Mercury retrogrades three times a year: 6 stations, alternating.
    assert len(st) == 6
    kinds = [s.kind for s in st]
    assert kinds == [StationKind.RETROGRADE, StationKind.DIRECT] * 3
    for s in st:
        before, after = (
            _speed(Body.MERCURY, s.moment_utc - timedelta(hours=2), frame),
            _speed(Body.MERCURY, s.moment_utc + timedelta(hours=2), frame),
        )
        if s.kind is StationKind.RETROGRADE:
            assert before > 0 > after
        else:
            assert before < 0 < after


def test_mercury_station_published():
    # Mercury stationary retrograde 2025 Mar 15 06:46 UT (published ephemeris
    # calendars of planetary phenomena); tolerance 5 min.
    st = find_stations(Body.MERCURY, utc(2025, 3, 1), utc(2025, 4, 1))
    assert st[0].kind is StationKind.RETROGRADE
    assert abs(st[0].moment_utc - utc(2025, 3, 15, 6, 46)) < timedelta(minutes=5)


def test_saturn_station_frames_differ_slightly():
    trop = find_stations(Body.SATURN, utc(2025, 1, 1), utc(2026, 1, 1))
    sid = find_stations(Body.SATURN, utc(2025, 1, 1), utc(2026, 1, 1), frame=StationFrame.SIDEREAL)
    assert len(trop) == len(sid) == 2
    for a, b in zip(trop, sid, strict=True):
        assert a.kind is b.kind
        # ayanamsa rate 3.8e-5 deg/day over Saturn's ~1e-3 deg/day^2 change of
        # speed: up to about a day, but never zero.
        assert timedelta(0) < abs(a.moment_utc - b.moment_utc) < timedelta(days=2)
        # the sidereal station is an extremum of the sidereal longitude
        lon = sidereal_longitude(Body.SATURN, b.moment_utc)
        for dt in (timedelta(hours=-12), timedelta(hours=12)):
            other = sidereal_longitude(Body.SATURN, b.moment_utc + dt)
            if b.kind is StationKind.RETROGRADE:
                assert other <= lon + 1e-9
            else:
                assert other >= lon - 1e-9


def test_no_stations_for_luminaries_and_mean_nodes():
    for body in (Body.SUN, Body.MOON, Body.RAHU, Body.KETU):
        assert find_stations(body, utc(2025, 1, 1), utc(2025, 6, 1)) == ()


def test_true_node_stations_exist():
    st = find_stations(Body.RAHU, utc(2025, 3, 1), utc(2025, 4, 1), TRUE_NODES)
    assert len(st) >= 2
    kinds = [s.kind for s in st]
    assert all(a is not b for a, b in itertools.pairwise(kinds))


# --- crossings -------------------------------------------------------------------


def test_jupiter_conjunctions_with_natal_point():
    natal = 75.0  # Gemini 15 deg
    xs = find_natal_conjunctions(Body.JUPITER, natal, utc(2024, 1, 1), utc(2026, 6, 1))
    # Jupiter passes 15 Gemini once in 2024-25 or three times with a loop.
    assert len(xs) in (1, 3)
    for x in xs:
        d1 = _wrap180(sidereal_longitude(Body.JUPITER, x.moment_utc - ONE_S) - natal)
        d2 = _wrap180(sidereal_longitude(Body.JUPITER, x.moment_utc + ONE_S) - natal)
        assert d1 * d2 <= 0
        assert (d2 < d1) == x.retrograde


def test_moon_oppositions_with_aspect_angle():
    natal = 100.0
    xs = find_natal_conjunctions(Body.MOON, natal, utc(2025, 1, 1), utc(2025, 3, 1), 180.0)
    # once per sidereal month (27.32 d): 59 days hold 2 or 3 passes
    assert len(xs) in (2, 3)
    for a, b in itertools.pairwise(xs):
        assert 26.5 < (b.moment_utc - a.moment_utc).total_seconds() / 86400 < 28.2
    for x in xs:
        assert x.target_longitude == 280.0
        assert abs(_wrap180(sidereal_longitude(Body.MOON, x.moment_utc) - 280.0)) < 2e-4


def test_longitude_crossing_wraps_at_zero():
    xs = find_longitude_crossings(Body.SUN, 360.0, utc(2025, 4, 1), utc(2025, 5, 1))
    ing = find_ingresses(Body.SUN, utc(2025, 4, 1), utc(2025, 5, 1))
    assert len(xs) == 1 and xs[0].target_longitude == 0.0
    assert abs(xs[0].moment_utc - ing[0].moment_utc) < ONE_S


# --- periods ---------------------------------------------------------------------


def test_division_periods_tile_range():
    start, end = utc(2020, 1, 1), utc(2030, 1, 1)
    ps = division_periods(Body.SATURN, start, end)
    assert ps[0].start_utc == start and ps[-1].end_utc == end
    assert ps[0].starts_before_range and ps[-1].ends_after_range
    assert ps[0].entered_retrograde is None
    for a, b in itertools.pairwise(ps):
        assert a.end_utc == b.start_utc
        assert a.index != b.index
        assert not b.starts_before_range
    ings = find_ingresses(Body.SATURN, start, end)
    assert [p.start_utc for p in ps[1:]] == [i.moment_utc for i in ings]
    assert ps[0].index == division_index(sidereal_longitude(Body.SATURN, start), IngressKind.SIGN)
