"""Transit positions relative to a natal chart, Gochara with Vedha, Ashtakavarga transit.

Vedha cases are hand-built from GOCHARA_VEDHA (Phaladeepika ch. 26 as
tabulated, UNVERIFIED); each expected value is derived in a comment.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.chart.signs import house_from
from quick_astro_engine.constants import NAVAGRAHA, Body
from quick_astro_engine.settings import NodeType, Settings
from quick_astro_engine.strength import ashtakavarga
from quick_astro_engine.transit import (
    GOCHARA_VEDHA,
    ashtakavarga_transit,
    gochara,
    gochara_from_houses,
    sidereal_longitude,
    transit_positions,
)
from quick_astro_engine.transit.gochara import VEDHA_EXEMPT_PAIRS

WHEN = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def natal():
    birth = BirthData(datetime(1990, 5, 17, 10, 30), 13.08, 80.27, timezone="Asia/Kolkata")
    return rasi_chart(birth)


def test_transit_positions_houses(natal):
    snap = transit_positions(natal, WHEN)
    assert set(snap.positions) == set(NAVAGRAHA)
    assert snap.natal_moon_sign == natal.grahas[Body.MOON].sidereal.sign_index
    assert snap.settings == natal.settings
    for body, p in snap.positions.items():
        assert p.house_from_lagna == house_from(natal.lagna.sign_index, p.sidereal.sign_index)
        assert p.house_from_moon == house_from(snap.natal_moon_sign, p.sidereal.sign_index)
        assert abs(p.sidereal.longitude - sidereal_longitude(body, WHEN)) < 1e-9
        assert p.retrograde == (p.speed < 0)
    assert snap.positions[Body.RAHU].retrograde
    k = (snap.positions[Body.RAHU].sidereal.longitude + 180.0) % 360.0
    assert abs(snap.positions[Body.KETU].sidereal.longitude - k) < 1e-9


def test_transit_positions_true_nodes_override(natal):
    st = Settings(node_type=NodeType.TRUE)
    snap = transit_positions(natal, WHEN, settings=st)
    assert snap.settings == st
    assert (
        abs(snap.positions[Body.RAHU].sidereal.longitude - sidereal_longitude(Body.RAHU, WHEN, st))
        < 1e-9
    )


def test_naive_moment_rejected(natal):
    with pytest.raises(ValueError):
        transit_positions(natal, datetime(2026, 1, 1))


def test_vedha_table_shape():
    for table in GOCHARA_VEDHA.values():
        for good, vedha in table.items():
            assert 1 <= good <= 12 and 1 <= vedha <= 12
            assert good != vedha
        assert len(set(table.values())) == len(table)  # one vedha point per good house


def test_sun_in_third_obstructed_by_mars_in_ninth():
    # Sun good in 3, Vedha house 9; Mars there obstructs.
    e = gochara_from_houses({Body.SUN: 3, Body.MARS: 9})[Body.SUN]
    assert e.favourable and e.vedha_house == 9
    assert e.obstructed_by == (Body.MARS,)
    assert not e.net_favourable


def test_sun_saturn_exempt():
    # Saturn in the Sun's Vedha house 9 does not obstruct (father-son).
    assert frozenset({Body.SUN, Body.SATURN}) in VEDHA_EXEMPT_PAIRS
    e = gochara_from_houses({Body.SUN: 3, Body.SATURN: 9})[Body.SUN]
    assert e.obstructed_by == () and e.net_favourable


def test_moon_mercury_exempt():
    # Moon good in 1 with Vedha 5: Mercury in 5 is exempt, Jupiter is not.
    e = gochara_from_houses({Body.MOON: 1, Body.MERCURY: 5})[Body.MOON]
    assert e.net_favourable
    e = gochara_from_houses({Body.MOON: 1, Body.JUPITER: 5})[Body.MOON]
    assert e.obstructed_by == (Body.JUPITER,)


def test_unfavourable_and_vipareeta():
    # Jupiter in 12 is not a good house for Jupiter; 12 is the Vedha point of
    # its good house 2, so a planet in 2 (Venus) relieves it.
    e = gochara_from_houses({Body.JUPITER: 12, Body.VENUS: 2})[Body.JUPITER]
    assert not e.favourable and e.vedha_house is None
    assert e.relieved_by == (Body.VENUS,)
    assert not e.net_favourable


def test_nodes_obstruct_only_when_asked():
    houses = {Body.SATURN: 3, Body.RAHU: 12}
    assert gochara_from_houses(houses)[Body.SATURN].net_favourable
    e = gochara_from_houses(houses, NAVAGRAHA)[Body.SATURN]
    assert e.obstructed_by == (Body.RAHU,)


def test_invalid_house():
    with pytest.raises(ValueError):
        gochara_from_houses({Body.SUN: 13})


def test_gochara_on_chart(natal):
    g = gochara(natal, WHEN)
    for body, e in g.entries.items():
        assert e.house_from_moon == g.snapshot.positions[body].house_from_moon
        assert e.favourable == (e.house_from_moon in GOCHARA_VEDHA[body])
        assert e.net_favourable == (e.favourable and not e.obstructed_by)


def test_ashtakavarga_transit(natal):
    av = ashtakavarga(natal)
    snap = transit_positions(natal, WHEN)
    res = ashtakavarga_transit(natal, WHEN)
    for body, r in res.items():
        s = snap.positions[body].sidereal.sign_index
        assert r.sign_index == s
        assert r.sav_bindus == av.sav[s]
        if body in (Body.RAHU, Body.KETU):
            assert r.bav_bindus is None
        else:
            assert r.bav_bindus == av.bav[body].bindus[s]
            assert 0 <= r.bav_bindus <= 8
