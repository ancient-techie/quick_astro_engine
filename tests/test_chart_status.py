"""Combustion, conjunction, planetary war and retrograde passthrough.

Orbs: Surya Siddhanta 9.6-9.8 (research note docs/research/03_vargas_dasha_dignity.md §6).
"""

from __future__ import annotations

from datetime import datetime

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.chart.status import (
    COMBUSTION_ORBS_DIRECT,
    COMBUSTION_ORBS_RETROGRADE,
    CombustionOptions,
    ConjunctionMode,
    ConjunctionOptions,
    MoonCombustion,
    chart_status,
    combustion_orb,
    conjunct,
    is_combust,
    planetary_wars,
    retrograde_flags,
    separation,
)
from quick_astro_engine.constants import Body

Su, Mo, Ma, Me, Ju, Ve, Sa = (
    Body.SUN, Body.MOON, Body.MARS, Body.MERCURY, Body.JUPITER, Body.VENUS, Body.SATURN,
)  # fmt: skip


def test_orb_table():
    assert COMBUSTION_ORBS_DIRECT == {Mo: 12, Ma: 17, Me: 14, Ju: 11, Ve: 10, Sa: 15}
    assert COMBUSTION_ORBS_RETROGRADE == {Me: 12, Ve: 8}
    assert combustion_orb(Me, retrograde=True) == 12
    assert combustion_orb(Ve, retrograde=True) == 8
    assert combustion_orb(Ma, retrograde=True) == 17  # no reduced orb for Mars
    assert combustion_orb(Me, True, CombustionOptions(use_retrograde_orbs=False)) == 14
    for b in (Su, Body.RAHU, Body.KETU, Body.URANUS):
        assert combustion_orb(b) is None
    assert combustion_orb(Mo, options=CombustionOptions(moon=MoonCombustion.NEVER)) is None


def test_combustion_edges():
    # Inclusive at the orb, measured across 0 deg.
    assert is_combust(Ju, 11.0, 0.0).combust
    assert not is_combust(Ju, 11.0 + 1e-9, 0.0).combust
    c = is_combust(Sa, 355.0, 7.0)
    assert c.separation_deg == pytest.approx(12.0) and c.combust and c.orb_deg == 15
    assert is_combust(Me, 13.0, 0.0).combust
    assert not is_combust(Me, 13.0, 0.0, retrograde=True).combust
    assert is_combust(Ve, 9.0, 0.0).combust and not is_combust(Ve, 9.0, 0.0, True).combust
    assert not is_combust(Su, 0.0, 0.0).combust


def test_separation():
    assert separation(359.0, 1.0) == pytest.approx(2.0)
    assert separation(0.0, 180.0) == 180.0
    assert separation(10.0, 250.0) == pytest.approx(120.0)


def test_conjunction_modes():
    # Same sign far apart: conjunct by sign only.
    c = conjunct(Ma, 1.0, Sa, 29.0)
    assert c.conjunct and c.same_sign and c.separation_deg == pytest.approx(28.0)
    # Across a sign boundary 1 deg apart: not by sign, yes by orb.
    assert not conjunct(Ma, 29.5, Sa, 30.5).conjunct
    o = ConjunctionOptions(mode=ConjunctionMode.ORB, orb_deg=5.0)
    assert conjunct(Ma, 29.5, Sa, 30.5, o).conjunct
    assert not conjunct(Ma, 1.0, Sa, 29.0, o).conjunct
    # Deeptamsa: Sun 15, Moon 12 -> mean 13.5.
    d = ConjunctionOptions(mode=ConjunctionMode.DEEPTAMSA)
    assert conjunct(Su, 0.0, Mo, 13.5, d).conjunct
    assert not conjunct(Su, 0.0, Mo, 13.6, d).conjunct
    assert not conjunct(Su, 0.0, Body.RAHU, 1.0, d).conjunct


def test_planetary_war():
    lons = {Su: 100.0, Ma: 100.5, Ve: 101.4, Ju: 200.0, Sa: 201.0, Mo: 100.2}
    wars = planetary_wars(lons, {Ma: 1.0, Ve: -2.0})
    pairs = {(w.first, w.second) for w in wars}
    # Ma-Ve 0.9 deg, Ju-Sa exactly 1.0 (inclusive); Sun and Moon never.
    assert pairs == {(Ma, Ve), (Ju, Sa)}
    mv = next(w for w in wars if w.first is Ma)
    assert mv.first_latitude == 1.0 and mv.second_latitude == -2.0
    assert "UNVERIFIED" in mv.source_status


@pytest.fixture(scope="module")
def chart():
    try:
        return rasi_chart(
            BirthData(datetime(1990, 7, 15, 10, 30), 13.0827, 80.2707, "Asia/Kolkata")
        )
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


def test_chart_status(chart):
    st = chart_status(chart)
    assert set(st.grahas) == set(chart.grahas)
    sun = chart.grahas[Su].sidereal.longitude
    for b, g in chart.grahas.items():
        s = st.grahas[b]
        assert s.retrograde == g.retrograde
        exp = is_combust(b, g.sidereal.longitude, sun, g.retrograde)
        assert s.combustion == exp
        for other in s.conjunct_with:
            assert chart.grahas[other].sidereal.sign_index == g.sidereal.sign_index
    # Every same-sign pair is reported once.
    n_pairs = sum(
        1
        for i, p in enumerate(chart.grahas)
        for q in list(chart.grahas)[i + 1 :]
        if chart.grahas[p].sidereal.sign_index == chart.grahas[q].sidereal.sign_index
    )
    assert len(st.conjunctions) == n_pairs
    assert retrograde_flags(chart) == {b: g.retrograde for b, g in chart.grahas.items()}
    # Mean nodes always move backwards.
    assert st.grahas[Body.RAHU].retrograde
