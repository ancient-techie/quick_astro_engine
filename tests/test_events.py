"""Tests for astronomy/events.py: generic root finding, lunar phases, Sun rise/set."""

from __future__ import annotations

import itertools
import math
from datetime import UTC, datetime, timedelta

import pytest

from quick_astro_engine.astronomy import events as ev

T0 = datetime(2024, 1, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def backend():
    from quick_astro_engine.astronomy.skyfield_backend import get_backend

    return get_backend()


def linear_angle(rate_deg_per_day: float, offset: float = 0.0):
    """Synthetic angle f(t) = offset + rate * days since T0 (mod 360)."""

    def f(t: datetime) -> float:
        return (offset + rate_deg_per_day * (t - T0).total_seconds() / 86400.0) % 360.0

    return f


def at_days(days: float) -> datetime:
    return T0 + timedelta(days=days)


# -- pure maths -----------------------------------------------------------------


def test_wrap180():
    assert ev.wrap180(190.0) == -170.0
    assert ev.wrap180(-190.0) == 170.0
    assert ev.wrap180(180.0) == -180.0
    assert ev.wrap180(0.0) == 0.0


def test_refine_finds_root_of_smooth_function():
    root = ev._refine(lambda x: x**3 - 2.0, 0.0, 2.0, -2.0, 6.0, 1e-9)
    assert root == pytest.approx(2 ** (1 / 3), abs=1e-8)


def test_refine_requires_bracket():
    with pytest.raises(ValueError):
        ev._refine(lambda x: x, 1.0, 2.0, 1.0, 2.0, 1e-6)


def test_find_crossings_linear_with_wrap():
    # 13 deg/day starting at 350: hits 0 deg after 10/13 d and again 360/13 d later.
    f = linear_angle(13.0, 350.0)
    found = ev.find_crossings(f, T0, at_days(40), 0.0)
    expected = [10 / 13, 10 / 13 + 360 / 13]
    assert len(found) == 2
    for c, days in zip(found, expected, strict=True):
        assert abs((c.instant - at_days(days)).total_seconds()) < 0.1
        assert c.increasing


def test_find_crossings_decreasing():
    f = linear_angle(-1.0, 5.0)  # retrograde: 5 -> 0 after 5 days
    (c,) = ev.find_crossings(f, T0, at_days(10), 0.0, step=timedelta(days=1))
    assert not c.increasing
    assert abs((c.instant - at_days(5)).total_seconds()) < 0.1


def test_find_boundaries_increasing_and_indices():
    f = linear_angle(12.0, 5.0)  # tithi-like: boundaries every 12 deg = every day
    bs = ev.find_boundaries(f, T0, at_days(3), 12.0)
    # f = 5 + 12 d crosses 12, 24, 36 at d = 7/12, 19/12, 31/12.
    assert [round((b.instant - T0).total_seconds() / 86400 * 12) for b in bs] == [7, 19, 31]
    assert [(b.index_before, b.index_after) for b in bs] == [(0, 1), (1, 2), (2, 3)]


def test_find_boundaries_wraps_index_modulo_parts():
    f = linear_angle(12.0, 355.0)
    (b,) = ev.find_boundaries(f, T0, at_days(0.5), 12.0)
    assert (b.index_before, b.index_after) == (29, 0)
    assert abs((b.instant - at_days(5 / 12)).total_seconds()) < 0.1


def test_find_boundaries_decreasing():
    f = linear_angle(-2.0, 31.0)
    (b,) = ev.find_boundaries(f, T0, at_days(1), 30.0)
    assert (b.index_before, b.index_after) == (1, 0)
    assert abs((b.instant - at_days(0.5)).total_seconds()) < 0.1


def test_find_boundaries_rejects_bad_span():
    with pytest.raises(ValueError):
        ev.find_boundaries(linear_angle(1.0), T0, at_days(1), 7.0)


def test_previous_and_next_crossing():
    f = linear_angle(13.0, 100.0)
    prev = ev.previous_crossing(f, at_days(2), 110.0, rate_deg_per_day=12.0)
    nxt = ev.next_crossing(f, at_days(2), 130.0, rate_deg_per_day=14.0)
    assert abs((prev - at_days(10 / 13)).total_seconds()) < 0.1
    assert abs((nxt - at_days(30 / 13)).total_seconds()) < 0.1


# -- Moon phases ------------------------------------------------------------------
# Published instants (UT, rounded to the minute) from F. Espenak, NASA GSFC,
# "Phases of the Moon: 2001 to 2100", https://eclipse.gsfc.nasa.gov/phase/phases2001.html
# (the 2024-04-08 new moon is the total solar eclipse; the 2025-03-14 full moon
# is the total lunar eclipse).  Tolerance: 1 min, plus 30 s rounding.

NEW_MOONS = [
    datetime(2024, 1, 11, 11, 57, tzinfo=UTC),
    datetime(2024, 4, 8, 18, 21, tzinfo=UTC),
]
FULL_MOONS = [
    datetime(2024, 1, 25, 17, 54, tzinfo=UTC),
    datetime(2025, 3, 14, 6, 55, tzinfo=UTC),
]


@pytest.mark.parametrize("published", NEW_MOONS)
def test_new_moon_matches_nasa(backend, published):
    found = ev.new_moons(backend, published - timedelta(days=2), published + timedelta(days=2))
    assert len(found) == 1
    assert abs((found[0] - published).total_seconds()) < 90


@pytest.mark.parametrize("published", FULL_MOONS)
def test_full_moon_matches_nasa(backend, published):
    found = ev.full_moons(backend, published - timedelta(days=2), published + timedelta(days=2))
    assert len(found) == 1
    assert abs((found[0] - published).total_seconds()) < 90


def test_previous_and_next_new_moon(backend):
    mid = datetime(2024, 3, 25, tzinfo=UTC)
    prev = ev.previous_new_moon(backend, mid)
    nxt = ev.next_new_moon(backend, mid)
    assert abs((prev - datetime(2024, 3, 10, 9, 0, tzinfo=UTC)).total_seconds()) < 90
    assert abs((nxt - NEW_MOONS[1]).total_seconds()) < 90
    assert ev.elongation(backend, prev) == pytest.approx(0.0, abs=1e-5) or ev.elongation(
        backend, prev
    ) == pytest.approx(360.0, abs=1e-5)


def test_four_full_moons_in_four_lunations(backend):
    start = datetime(2024, 1, 1, tzinfo=UTC)
    fulls = ev.full_moons(backend, start, start + timedelta(days=4 * 29.530589 - 1))
    gaps = [(b - a).total_seconds() / 86400 for a, b in itertools.pairwise(fulls)]
    assert len(fulls) == 4
    # (A) Synodic months range ~29.27-29.83 d (Meeus ch. 49).
    assert all(29.2 < g < 29.9 for g in gaps)


# -- Sun altitude, rise and set -------------------------------------------------------

PLACES = [
    (13.0827, 80.2707),  # Chennai
    (51.4779, -0.0015),  # Greenwich
    (-33.87, 151.21),  # Sydney
    (64.84, -147.72),  # Fairbanks
]


@pytest.mark.parametrize("lat,lon", PLACES)
@pytest.mark.parametrize("horizon", [0.0, -50.0 / 60.0])
def test_altitude_search_agrees_with_skyfield(backend, lat, lon, horizon):
    """Own search (centre, no refraction, topocentric) == Skyfield find_risings/settings.

    Skyfield's almanac uses the topocentric apparent altitude without
    refraction when horizon_degrees is given, so horizon_degrees=0.0 is
    exactly the Hindu "disc centre, no refraction" definition.
    """
    start = datetime(2025, 3, 3, tzinfo=UTC)
    end = start + timedelta(days=1)
    mine = ev.find_altitude_crossings(backend, start, end, lat, lon, horizon)
    sky = backend.sun_events(start, end, lat, lon, horizon_degrees=horizon)
    assert [r for _, r in mine] == [r for _, r in sky]
    for (a, _), (b, _) in zip(mine, sky, strict=True):
        assert abs((a - b).total_seconds()) < 0.5


def test_altitude_at_crossing_is_target(backend):
    start = datetime(2024, 6, 1, tzinfo=UTC)
    for t, _ in ev.find_altitude_crossings(backend, start, start + timedelta(days=1), 13.08, 80.27):
        assert ev.sun_altitude(backend, t, 13.08, 80.27) == pytest.approx(0.0, abs=2e-4)


def test_skyfield_default_horizon_is_upper_limb_refracted(backend):
    start = datetime(2025, 1, 1, tzinfo=UTC)
    end = start + timedelta(days=1)
    default = backend.sun_events(start, end, 13.0827, 80.2707)
    mine = ev.find_altitude_crossings(backend, start, end, 13.0827, 80.2707, -50.0 / 60.0)
    for (a, _), (b, _) in zip(mine, default, strict=True):
        assert abs((a - b).total_seconds()) < 1.0


def test_predict_and_refine_rise_set(backend):
    noon = datetime(2025, 3, 3, 12, tzinfo=UTC) - timedelta(hours=80.2707 / 15)
    rise_guess, set_guess = ev.predict_rise_set(backend, noon, 13.0827, 80.2707)
    rise = ev.refine_altitude_crossing(backend, rise_guess, 13.0827, 80.2707, 0.0, True)
    sset = ev.refine_altitude_crossing(backend, set_guess, 13.0827, 80.2707, 0.0, False)
    grid = ev.find_altitude_crossings(
        backend, noon - timedelta(hours=12), noon + timedelta(hours=12), 13.0827, 80.2707
    )
    assert abs((rise_guess - grid[0][0]).total_seconds()) < 600  # estimate: minutes
    assert abs((rise - grid[0][0]).total_seconds()) < 0.1
    assert abs((sset - grid[1][0]).total_seconds()) < 0.1


def test_predict_rise_set_none_in_polar_night(backend):
    noon = datetime(2024, 12, 21, 11, tzinfo=UTC)
    assert ev.predict_rise_set(backend, noon, 78.22, 15.65) is None  # Longyearbyen


def test_geometric_dip():
    assert ev.geometric_dip_deg(0.0) == 0.0
    # (M) arccos(R/(R+h)) ~ sqrt(2h/R) rad for h << R: 100 m -> 0.3210 deg.
    assert ev.geometric_dip_deg(100.0) == pytest.approx(
        math.degrees(math.sqrt(2 * 100 / ev.EARTH_RADIUS_M)), rel=1e-4
    )
