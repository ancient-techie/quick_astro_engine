"""Cross-check against Swiss Ephemeris (optional, dev-only, AGPL-3.0).

pyswisseph is never imported by the engine.  Without SE data files it runs
its Moshier semi-analytic theory, which is less precise than JPL DE for the
Moon, so tolerances below reflect *Moshier's* error, not ours.  Asc/MC are
compared at UT1 because Swiss Ephemeris treats UTC as UT1.

Tolerances (arcseconds) are the acceptance criteria in
docs/11_validation_strategy.md.
"""

import random
from datetime import UTC, datetime, timedelta

import pytest

swe = pytest.importorskip("swisseph")

from quick_astro_engine.astronomy import houses
from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.constants import Body
from quick_astro_engine.sidereal.ayanamsa import MODELS, Ayanamsa

pytestmark = pytest.mark.validation

FLAGS = swe.FLG_MOSEPH | swe.FLG_SPEED
SE_IDS = {
    Body.SUN: swe.SUN,
    Body.MOON: swe.MOON,
    Body.MERCURY: swe.MERCURY,
    Body.VENUS: swe.VENUS,
    Body.MARS: swe.MARS,
    Body.JUPITER: swe.JUPITER,
    Body.SATURN: swe.SATURN,
}
TOL_LON = {Body.MOON: 5.0}  # arcsec; others below
TOL_LON_DEFAULT = 1.5


def _diff(a: float, b: float) -> float:
    return ((a - b + 540.0) % 360.0 - 180.0) * 3600.0


def _samples(n=150, seed=7):
    rng = random.Random(seed)
    start = datetime(1901, 1, 1, tzinfo=UTC)
    for _ in range(n):
        yield start + timedelta(days=rng.uniform(0, 149 * 365)), rng


@pytest.fixture(scope="module")
def be():
    return get_backend()


def test_planet_longitudes(be):
    for when, _ in _samples():
        jd_ut1 = float(be.time(when).ut1)
        for body, sid in SE_IDS.items():
            ours = be.body(when, body).longitude
            theirs = swe.calc_ut(jd_ut1, sid, FLAGS)[0][0]
            assert abs(_diff(ours, theirs)) < TOL_LON.get(body, TOL_LON_DEFAULT), (body, when)


def test_mean_node_and_lahiri(be):
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    for when, _ in _samples():
        jd_ut1 = float(be.time(when).ut1)
        node = be.lunar_node(when, true_node=False).longitude
        assert abs(_diff(node, swe.calc_ut(jd_ut1, swe.MEAN_NODE, FLAGS)[0][0])) < 0.5
        eo = be.earth_orientation(when)
        ours = MODELS[Ayanamsa.LAHIRI].true(eo.jd_tt, eo.nutation_longitude)
        theirs = swe.get_ayanamsa_ex_ut(jd_ut1, FLAGS)[1]
        assert abs((ours - theirs) * 3600) < 0.01


def test_ascendant_and_mc(be):
    for when, rng in _samples():
        lat, lon = rng.uniform(-60, 60), rng.uniform(-180, 180)
        eo = be.earth_orientation(when)
        ramc = houses.ramc_degrees(eo.gast_hours, lon)
        asc = houses.ascendant(ramc, eo.true_obliquity, lat)
        mc = houses.midheaven(ramc, eo.true_obliquity)
        _, ascmc = swe.houses_ex(eo.jd_ut1, lat, lon, b"O", FLAGS)
        assert abs(_diff(asc, ascmc[0])) < 5.0
        assert abs(_diff(mc, ascmc[1])) < 5.0


def test_placidus_matches_swisseph():
    rng = random.Random(11)
    for _ in range(500):
        ramc, lat, eps = rng.uniform(0, 360), rng.uniform(-60, 60), rng.uniform(23.0, 24.0)
        ours = houses.placidus_cusps(ramc, eps, lat)
        cusps, _ = swe.houses_armc(ramc, lat, eps, b"P")
        for a, b in zip(ours, cusps):
            assert abs(_diff(a, b)) < 0.01, (ramc, lat)  # arcsec


def test_polar_ascendant_eastern_rule_matches_swisseph():
    rng = random.Random(12)
    for _ in range(300):
        ramc = rng.uniform(0, 360)
        lat = rng.choice([-1, 1]) * rng.uniform(67.0, 80.0)
        with pytest.warns(houses.PolarAscendantWarning):
            ours = houses.ascendant(ramc, 23.44, lat)
        _, ascmc = swe.houses_armc(ramc, lat, 23.44, b"O")
        assert abs(_diff(ours, ascmc[0])) < 0.001, (ramc, lat)


def test_star_based_ayanamsas_match_swisseph(be):
    from quick_astro_engine.chart.ayanamsa import resolve

    for ours_key, se_mode in (
        (Ayanamsa.TRUE_CHITRA, swe.SIDM_TRUE_CITRA),
        (Ayanamsa.TRUE_PUSHYA, swe.SIDM_TRUE_PUSHYA),
    ):
        swe.set_sid_mode(se_mode)
        model = resolve(ours_key, be)
        for when, _ in _samples(40, seed=9):
            eo = be.earth_orientation(when)
            ours = model.true(eo.jd_tt, eo.nutation_longitude)
            theirs = swe.get_ayanamsa_ex_ut(eo.jd_ut1, FLAGS)[1]
            assert abs(_diff(ours, theirs)) < 0.1, (ours_key, when)
