"""Eclipses (astronomy/eclipses.py): shadow geometry by hand, then published eclipses.

Reference values are NASA's eclipse canons (Espenak & Meeus, Five Millennium
Canon of Solar / Lunar Eclipses, NASA TP-2006-214141 and TP-2009-214172; the
2021-2025 entries are also on https://eclipse.gsfc.nasa.gov).  Times there are
TD; the expected UT below is TD minus Delta T (~69-74 s), and the tolerances
(2-3 min) cover the Delta T and enlargement-model differences.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from quick_astro_engine.astronomy import eclipses as ec

RE = ec.EARTH_EQUATORIAL_RADIUS_KM
AU = ec.AU_KM


@pytest.fixture(scope="module")
def backend():
    from quick_astro_engine.astronomy.skyfield_backend import get_backend

    return get_backend()


def utc(y: int, m: int, d: int, hh: int = 0, mm: int = 0, ss: int = 0) -> datetime:
    return datetime(y, m, d, hh, mm, ss, tzinfo=UTC)


# -- geometry by hand -------------------------------------------------------------------


def test_axis_distance_matches_hand_derivation():
    # Sun S = (-A, 0, 0), Moon M = (-d, 0, h).  Distance of the origin from the line SM:
    # |S x M| / |M - S| = A h / sqrt((A - d)^2 + h^2); positive z -> gamma > 0 (north).
    a, d, h = AU, 384_400.0, 0.4 * RE
    g = ec.shadow_geometry(np.array([-a, 0.0, 0.0]), np.array([-d, 0.0, h]))
    expected = a * h / math.sqrt((a - d) ** 2 + h * h) / RE
    assert g.gamma == pytest.approx(expected, rel=1e-12)
    assert g.gamma > 0.4  # slightly larger than h / R because the cone diverges toward Earth
    g_south = ec.shadow_geometry(np.array([-a, 0.0, 0.0]), np.array([-d, 0.0, -h]))
    assert g_south.gamma == pytest.approx(-expected, rel=1e-12)


def test_umbral_sign_total_near_perigee_annular_near_apogee():
    # Umbral vertex lies L = r_m / tan f2 = r_m (A - d) / (r_s - r_m) ~ 373 000 km behind
    # the Moon.  Earth's centre closer than that -> umbra reaches the fundamental plane
    # (Besselian L2 < 0, total); farther -> antumbra (L2 > 0, annular).
    sun = np.array([-AU, 0.0, 0.0])
    near = ec.shadow_geometry(sun, np.array([-360_000.0, 0.0, 0.0]))
    far = ec.shadow_geometry(sun, np.array([-405_000.0, 0.0, 0.0]))
    assert near.l2 < 0 < far.l2
    rm, rs = ec.K_UMBRAL * RE, ec.SUN_RADIUS_KM
    # L2 = (z tan f2 - r_m) / R with z = d and tan f2 = (r_s - r_m) / (A - d).
    expected = (360_000.0 * (rs - rm) / (AU - 360_000.0) - rm) / RE
    assert near.l2 == pytest.approx(expected, rel=1e-9)
    assert near.l1 == pytest.approx(0.5433 - near.l2, abs=0.03)  # Meeus' 1.5433 + u
    # On the axis, Moon/Sun apparent diameter ratio > 1 for the total case.
    assert near.surface_diameter_ratio > 1.0 > far.surface_diameter_ratio


def test_classification_thresholds():
    base = {"l1": 0.54, "tan_f2": 0.0046, "surface_diameter_ratio": 1.03}
    total = ec.ShadowGeometry(gamma=0.3, l2=-0.01, **base)
    assert ec.classify_solar(total)[:2] == (ec.SolarEclipseKind.TOTAL, True)
    annular = ec.ShadowGeometry(gamma=0.3, l2=0.01, **base)
    assert ec.classify_solar(annular)[:2] == (ec.SolarEclipseKind.ANNULAR, True)
    # 0 < u < omega = 0.0046 sqrt(1 - 0.09) = 0.00439 -> hybrid (Meeus ch. 54).
    hybrid = ec.ShadowGeometry(gamma=0.3, l2=0.004, **base)
    assert ec.classify_solar(hybrid)[0] is ec.SolarEclipseKind.HYBRID
    # Non-central total: 0.9972 <= |gamma| < 0.9972 + |u|.
    nc = ec.ShadowGeometry(gamma=-1.0, l2=-0.01, **{**base, "surface_diameter_ratio": None})
    assert ec.classify_solar(nc)[:2] == (ec.SolarEclipseKind.TOTAL, False)
    partial = ec.ShadowGeometry(gamma=1.2, l2=0.01, **{**base, "surface_diameter_ratio": None})
    kind, central, mag = ec.classify_solar(partial)
    assert (kind, central) == (ec.SolarEclipseKind.PARTIAL, False)
    assert mag == pytest.approx((0.54 - 0.2) / 0.55)
    # Exactly at the penumbral limit |gamma| = 1 + L1: no eclipse.
    edge = ec.ShadowGeometry(gamma=1.54, l2=0.01, **{**base, "surface_diameter_ratio": None})
    assert ec.classify_solar(edge) is None


def test_golden_section_minimum():
    x = ec._golden_min(lambda t: (t - 0.3) ** 2, -1.0, 2.0, 1e-9)
    assert x == pytest.approx(0.3, abs=1e-8)


# -- published solar eclipses --------------------------------------------------------------


@pytest.mark.parametrize(
    ("start", "kind", "greatest_ut", "gamma", "mag"),
    [
        # 2024 Apr 08: TD 18:18:29, gamma 0.3431, magnitude 1.0566 (total).
        (utc(2024, 4, 1), ec.SolarEclipseKind.TOTAL, utc(2024, 4, 8, 18, 17, 20), 0.3431, 1.0566),
        # 2024 Oct 02: annular, gamma -0.3509, magnitude 0.9326.
        (utc(2024, 9, 28), ec.SolarEclipseKind.ANNULAR, utc(2024, 10, 2, 18, 45), -0.3509, 0.9326),
        # 2023 Apr 20: hybrid, gamma -0.3952, magnitude 1.0132.
        (utc(2023, 4, 15), ec.SolarEclipseKind.HYBRID, utc(2023, 4, 20, 4, 16), -0.3952, 1.0132),
        # 2021 Dec 04: total near the pole, gamma -0.9526, magnitude 1.0367.
        (utc(2021, 11, 30), ec.SolarEclipseKind.TOTAL, utc(2021, 12, 4, 7, 33), -0.9526, 1.0367),
        # 2022 Oct 25: partial, gamma 1.0701, magnitude 0.8619 (Meeus' formula: +-0.01).
        (utc(2022, 10, 20), ec.SolarEclipseKind.PARTIAL, utc(2022, 10, 25, 11, 0), 1.0701, 0.8619),
    ],
)
def test_solar_eclipses_against_nasa(backend, start, kind, greatest_ut, gamma, mag):
    found = ec.solar_eclipses(start, start + timedelta(days=10), backend)
    assert len(found) == 1
    e = found[0]
    assert e.kind is kind
    assert e.central is (kind is not ec.SolarEclipseKind.PARTIAL)
    assert abs(e.instant - greatest_ut) < timedelta(minutes=2)
    assert e.instant.tzinfo is not None
    assert e.gamma == pytest.approx(gamma, abs=0.002)
    tol = 0.01 if kind is ec.SolarEclipseKind.PARTIAL else 0.002
    assert e.magnitude == pytest.approx(mag, abs=tol)
    assert abs(e.instant - e.new_moon) < timedelta(hours=2)


def test_no_solar_eclipse_at_ordinary_new_moon(backend):
    # 2024-06-06 new moon: the Moon is ~4 deg from the node; NASA lists no eclipse.
    assert ec.solar_eclipses(utc(2024, 6, 1), utc(2024, 6, 12), backend) == ()


def test_solar_eclipse_counts_per_year(backend):
    # 2 to 5 solar eclipses every year (Meeus ch. 54).  2024: Apr 8 total, Oct 2 annular.
    # 2011 had four partial eclipses (Jan 4, Jun 1, Jul 1, Nov 25).
    y2024 = ec.solar_eclipses(utc(2024, 1, 1), utc(2025, 1, 1), backend)
    assert [e.instant.date().isoformat() for e in y2024] == ["2024-04-08", "2024-10-02"]
    y2011 = ec.solar_eclipses(utc(2011, 1, 1), utc(2012, 1, 1), backend)
    assert [(e.instant.month, e.instant.day) for e in y2011] == [(1, 4), (6, 1), (7, 1), (11, 25)]
    assert all(e.kind is ec.SolarEclipseKind.PARTIAL for e in y2011)


# -- lunar eclipses ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("when", "kind", "umbral"),
    [
        (utc(2025, 3, 14, 6, 59), ec.LunarEclipseKind.TOTAL, 1.1784),
        (utc(2022, 11, 8, 10, 59), ec.LunarEclipseKind.TOTAL, 1.3589),
        (utc(2024, 9, 18, 2, 44), ec.LunarEclipseKind.PARTIAL, 0.0848),
        (utc(2024, 3, 25, 7, 13), ec.LunarEclipseKind.PENUMBRAL, -0.1322),
    ],
)
def test_lunar_eclipses_against_nasa(backend, when, kind, umbral):
    found = ec.lunar_eclipses(when - timedelta(days=3), when + timedelta(days=3), backend)
    assert len(found) == 1
    e = found[0]
    assert e.kind is kind
    assert abs(e.instant - when) < timedelta(minutes=3)
    # Danjon (Skyfield) vs Chauvenet (NASA) shadow enlargement: ~0.01 in magnitude.
    assert e.umbral_magnitude == pytest.approx(umbral, abs=0.015)
    assert e.penumbral_magnitude > e.umbral_magnitude
    assert e.umbra_radius_deg < e.penumbra_radius_deg


def test_lunar_eclipse_kind_consistent_with_geometry(backend):
    for e in ec.lunar_eclipses(utc(2021, 1, 1), utc(2026, 1, 1), backend):
        total = e.closest_approach_deg < e.umbra_radius_deg - e.moon_radius_deg
        partial = e.closest_approach_deg < e.umbra_radius_deg + e.moon_radius_deg
        expected = (
            ec.LunarEclipseKind.TOTAL
            if total
            else ec.LunarEclipseKind.PARTIAL
            if partial
            else ec.LunarEclipseKind.PENUMBRAL
        )
        assert e.kind is expected
        assert (e.umbral_magnitude >= 1.0) == (e.kind is ec.LunarEclipseKind.TOTAL)


def test_lunar_eclipse_counts_per_year(backend):
    # 2 to 5 lunar eclipses a year (Meeus).  2025: total Mar 14 and Sep 7.
    y = ec.lunar_eclipses(utc(2025, 1, 1), utc(2026, 1, 1), backend)
    assert [(e.instant.month, e.instant.day) for e in y] == [(3, 14), (9, 7)]
    assert all(e.kind is ec.LunarEclipseKind.TOTAL for e in y)


def test_requires_skyfield_backend():
    class Fake:
        name = "fake"

        def time(self, moment):  # pragma: no cover - not reached
            return moment

    with pytest.raises(TypeError):
        ec.lunar_eclipses(utc(2024, 1, 1), utc(2024, 2, 1), Fake())
