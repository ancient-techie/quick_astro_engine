"""Star-based and custom ayanamsas (chart/ayanamsa.py)."""

from datetime import UTC, datetime

import pytest

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.astronomy.stars import SPICA
from quick_astro_engine.chart.ayanamsa import resolve
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import Body
from quick_astro_engine.settings import Settings
from quick_astro_engine.sidereal.ayanamsa import MODELS, Ayanamsa, AyanamsaModel

BIRTH = BirthData(datetime(1990, 5, 1, 10, 30), 13.08, 80.27, timezone="Asia/Kolkata")


@pytest.fixture(scope="module")
def be():
    return get_backend()


def test_true_chitra_puts_spica_at_180(be):
    for year in (1900, 1950, 2000, 2050):
        jd = be.jd_tt(datetime(year, 6, 1, tzinfo=UTC))
        model = resolve(Ayanamsa.TRUE_CHITRA, be)
        spica = be.star_longitude_jd_tt(jd, SPICA)
        assert (spica - model.true(jd, 0.0)) % 360 == pytest.approx(180.0, abs=1e-9)


def test_true_chitra_close_to_lahiri(be):
    # Lahiri was defined to put Spica near 180 deg, but its 1956 value did not
    # place Spica exactly there and the star has proper motion, so the two
    # differ by about 1 arcminute in 1900-2100 (-57" in 1900, -66" in 2100;
    # True Chitra itself matches Swiss Ephemeris to 0.01").
    for year in (1900, 2000, 2100):
        when = datetime(year, 1, 1, tzinfo=UTC)
        eo = be.earth_orientation(when)
        chitra = resolve(Ayanamsa.TRUE_CHITRA, be).true(eo.jd_tt, eo.nutation_longitude)
        lahiri = MODELS[Ayanamsa.LAHIRI].true(eo.jd_tt, eo.nutation_longitude)
        assert 45 < (lahiri - chitra) * 3600 < 75


def test_mean_is_true_minus_nutation(be):
    jd = 2451545.0
    m = resolve(Ayanamsa.TRUE_PUSHYA, be)
    assert m.true(jd, 0) - m.mean(jd) == pytest.approx(be.nutation_longitude_jd_tt(jd))


def test_star_based_chart(be):
    c = rasi_chart(BIRTH, Settings(ayanamsa=Ayanamsa.TRUE_CHITRA), be)
    lahiri = rasi_chart(BIRTH, Settings(), be)
    assert abs(c.ayanamsa_deg - lahiri.ayanamsa_deg) * 3600 < 75
    assert c.grahas[Body.MOON].sidereal.sign == lahiri.grahas[Body.MOON].sidereal.sign


def test_custom_model_accepted_everywhere(be):
    lahiri = MODELS[Ayanamsa.LAHIRI]
    custom = AyanamsaModel("mine", "Lahiri copy", lahiri.epoch_jd_tt, lahiri.value_deg, "test")
    a = rasi_chart(BIRTH, Settings(ayanamsa=custom), be)
    b = rasi_chart(BIRTH, Settings(), be)
    assert a.ayanamsa_deg == pytest.approx(b.ayanamsa_deg, abs=1e-12)
    shifted = AyanamsaModel(
        "plus1", "Lahiri + 1 deg", lahiri.epoch_jd_tt, lahiri.value_deg + 1, "test"
    )
    c = rasi_chart(BIRTH, Settings(ayanamsa=shifted), be)
    assert c.ayanamsa_deg - b.ayanamsa_deg == pytest.approx(1.0, abs=1e-12)
