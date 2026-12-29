"""Batch (vectorised) API: every element must equal the scalar API.

The scalar methods are the reference: these tests only check that asking for
many instants at once gives the same answers as asking one at a time, plus
self-consistency of the new moonrise/moonset search.
"""

from __future__ import annotations

import itertools
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.chart.batch import ascendants, heliocentric_positions, sidereal_positions
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import NAVAGRAHA, Body
from quick_astro_engine.settings import NodeType, Settings
from quick_astro_engine.sidereal.ayanamsa import Ayanamsa


def _arcsec(a, b):
    return np.abs((np.asarray(a) - np.asarray(b) + 180.0) % 360.0 - 180.0) * 3600.0


@pytest.fixture(scope="module")
def be():
    return get_backend()


# Instants either side of 1972 (UT1 before, UTC after) and of a leap second.
MOMENTS = [
    datetime(1900, 3, 1, 6, 30, tzinfo=UTC),
    datetime(1947, 8, 14, 18, 30, tzinfo=UTC),
    datetime(1971, 12, 31, 23, 59, tzinfo=UTC),
    datetime(1972, 1, 1, 0, 1, tzinfo=UTC),
    datetime(2016, 12, 31, 23, 59, tzinfo=UTC),
    datetime(2017, 1, 1, 0, 1, tzinfo=UTC),
    datetime(2026, 12, 30, 5, 0, tzinfo=UTC),
    datetime(2099, 6, 15, 12, 0, tzinfo=UTC),
] + [datetime(1950, 1, 1, tzinfo=UTC) + timedelta(days=917.3 * i) for i in range(30)]


def test_jd_tt_from_utc_jd_equals_scalar(be):
    jd = be.jd_tt_from_utc_jd([be.utc_jd(m) for m in MOMENTS])
    for i, m in enumerate(MOMENTS):
        assert abs(jd[i] - be.jd_tt(m)) * 86_400.0 < 1e-4


@pytest.mark.parametrize("fast", [True, False])
def test_bodies_at_equals_scalar(be, fast):
    jd = be.jd_tt_from_utc_jd([be.utc_jd(m) for m in MOMENTS])
    for body in (Body.SUN, Body.MOON, Body.MERCURY, Body.SATURN):
        arr = be.bodies_at(jd, body, fast_nutation=fast)
        for i, m in enumerate(MOMENTS):
            one = be.body(m, body)
            # IAU 2000B (sparse arrays) differs from 2000A by a few mas.
            assert _arcsec(arr.longitude[i], one.longitude) < (0.01 if fast else 1e-4)
            assert abs(arr.longitude_speed[i] - one.longitude_speed) < 1e-7


@pytest.mark.parametrize("true_node", [False, True])
def test_lunar_nodes_at_equals_scalar(be, true_node):
    jd = be.jd_tt_from_utc_jd([be.utc_jd(m) for m in MOMENTS])
    arr = be.lunar_nodes_at(jd, true_node)
    for i, m in enumerate(MOMENTS):
        one = be.lunar_node(m, true_node)
        assert _arcsec(arr.longitude[i], one.longitude) < 0.01
        assert abs(arr.longitude_speed[i] - one.longitude_speed) < 1e-6


def test_earth_orientation_at_equals_scalar(be):
    jd = be.jd_tt_from_utc_jd([be.utc_jd(m) for m in MOMENTS])
    eo = be.earth_orientation_at(jd, fast_nutation=False)
    for i, m in enumerate(MOMENTS):
        one = be.earth_orientation(m)
        assert abs(eo.gast_hours[i] - one.gast_hours) * 3600.0 < 1e-4
        assert abs(eo.true_obliquity[i] - one.true_obliquity) * 3600.0 < 1e-4


def test_dense_nutation_interpolation_is_below_a_milliarcsecond(be):
    jd = be.jd_tt_from_utc_jd(be.utc_jd(datetime(2026, 1, 1, tzinfo=UTC)) + np.arange(2000) / 48)
    fast = be.earth_orientation_at(jd, fast_nutation=True)
    full = be.earth_orientation_at(jd, fast_nutation=False)
    assert np.max(np.abs(fast.nutation_longitude - full.nutation_longitude)) * 3600 < 0.001
    assert np.max(np.abs(fast.nutation_obliquity - full.nutation_obliquity)) * 3600 < 0.001


@pytest.mark.parametrize(
    "settings",
    [Settings(), Settings(node_type=NodeType.TRUE), Settings(ayanamsa=Ayanamsa.TRUE_CHITRA)],
)
def test_sidereal_positions_and_ascendants_equal_rasi_chart(be, settings):
    local = [datetime(1900, 5, 3, 7, 11) + timedelta(days=3653.3 * i) for i in range(20)]
    utc_jd = [be.utc_jd(t.replace(tzinfo=UTC)) for t in local]
    arr = sidereal_positions(utc_jd, NAVAGRAHA, settings)
    lagna = ascendants(utc_jd, 13.0827, 80.2707, settings)
    for i, t in enumerate(local):
        chart = rasi_chart(BirthData(t, 13.0827, 80.2707, utc_offset_hours=0.0), settings)
        for body, g in chart.grahas.items():
            assert _arcsec(arr[body].longitude[i], g.sidereal.longitude) < 0.01
            assert abs(arr[body].speed[i] - g.speed) < 1e-6
        assert _arcsec(lagna[i], chart.lagna.longitude) < 0.01


def test_heliocentric_positions_are_plausible(be):
    utc_jd = be.utc_jd(datetime(2026, 1, 1, tzinfo=UTC)) + np.arange(0, 3650, 30)
    out = heliocentric_positions(utc_jd)
    # (A) mean distances: Mercury 0.387 AU ... Saturn 9.54 AU, e < 0.21.
    for body, (lo, hi) in {
        Body.MERCURY: (0.30, 0.47),
        Body.VENUS: (0.71, 0.73),
        Body.MARS: (1.38, 1.67),
        Body.JUPITER: (4.9, 5.5),
        Body.SATURN: (9.0, 10.1),
    }.items():
        assert lo < out[body].distance_au.min() and out[body].distance_au.max() < hi
        # seen from the Sun a planet never moves backwards
        assert (out[body].longitude_speed > 0).all()


@pytest.mark.parametrize("ecliptic_point", [False, True])
@pytest.mark.parametrize("place", [(13.0827, 80.2707), (51.5074, -0.1278), (-33.87, 151.21)])
def test_moon_events_alternate_and_sit_on_the_horizon(be, ecliptic_point, place):
    lat, lon = place
    start = datetime(2026, 12, 1, tzinfo=UTC)
    events = be.moon_events(
        start, start + timedelta(days=30), lat, lon, ecliptic_point=ecliptic_point
    )
    # about one rise and one set a day (the Moon skips a day of each a month)
    rises = [t for t, up in events if up]
    sets = [t for t, up in events if not up]
    assert 27 <= len(rises) <= 31 and 27 <= len(sets) <= 31
    kinds = [up for _, up in events]
    assert all(a != b for a, b in itertools.pairwise(kinds))
    if ecliptic_point:
        jd = [be.utc_jd(t) for t, _ in events]
        alt = be._ecliptic_point_altitude(np.array(jd), lat, lon)
        # (M) the moon's ecliptic point moves < 0.3 deg/min in altitude: 0.02 deg ~ 4 s
        assert np.max(np.abs(alt)) < 0.02


def test_ecliptic_point_moonrise_differs_from_the_apparent_one(be):
    """The point on the ecliptic is not the Moon: its latitude (up to 5 deg)
    and parallax (~1 deg) shift the rise by many minutes on most days."""
    start = datetime(2026, 12, 1, tzinfo=UTC)
    a = [t for t, up in be.moon_events(start, start + timedelta(days=10), 13.08, 80.27) if up]
    b = [
        t
        for t, up in be.moon_events(
            start, start + timedelta(days=10), 13.08, 80.27, ecliptic_point=True
        )
        if up
    ]
    gaps = [min(abs((x - y).total_seconds()) for y in b) for x in a]
    assert max(gaps) > 300


def test_panchangam_with_interpolated_sky_matches_the_exact_sky():
    """InterpolatedSky (the default with this backend) against Sky."""
    import dataclasses

    from quick_astro_engine.panchang import core
    from quick_astro_engine.panchang.core import panchangam
    from quick_astro_engine.panchang.sky import InterpolatedSky, Sky

    worst = 0.0

    def walk(a, b):
        nonlocal worst
        if isinstance(a, datetime):
            worst = max(worst, abs((a - b).total_seconds()))
        elif dataclasses.is_dataclass(a) and not isinstance(a, type):
            for f in dataclasses.fields(a):
                if f.name != "settings":
                    walk(getattr(a, f.name), getattr(b, f.name))
        elif isinstance(a, (tuple, list)):
            assert len(a) == len(b)
            for x, y in zip(a, b):
                walk(x, y)
        elif isinstance(a, float):
            assert abs(a - b) < 1e-6
        else:
            assert a == b

    try:
        for lat, lon, tz, day in [
            (13.0827, 80.2707, "Asia/Kolkata", datetime(2026, 12, 28).date()),
            (51.5074, -0.1278, "Europe/London", datetime(1950, 6, 14).date()),
        ]:
            for i in range(3):
                core.InterpolatedSky = InterpolatedSky
                fast = panchangam(day + timedelta(days=i), lat, lon, tz)
                core.InterpolatedSky = Sky
                exact = panchangam(day + timedelta(days=i), lat, lon, tz)
                walk(fast, exact)
    finally:
        core.InterpolatedSky = InterpolatedSky
    assert worst < 0.05
