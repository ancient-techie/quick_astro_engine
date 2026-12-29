"""Graha drishti (planetary aspects).

Two layers (research note docs/research/03_vargas_dasha_dignity.md §4):

* **House-based (sign) drishti** (T), BPHS 26.3-4: every graha fully aspects
  the 7th; Mars also the 4th and 8th, Jupiter the 5th and 9th, Saturn the 3rd
  and 10th.  Partial strengths for all grahas: 3rd/10th 1/4, 5th/9th 1/2,
  4th/8th 3/4, 7th full; a special aspect raises its pair to full.
* **Sphuta (degree) drishti** in virupas (M/T), BPHS 26.6-12 as tabulated by
  B.V. Raman: a piecewise-linear function of the angular distance
  ``a = (aspected - aspecting) mod 360``.

Rahu/Ketu: no graha drishti by default (BPHS ch.26 covers Sun..Saturn only;
PVR Ch.10 gives no node aspects).  Variants are options and UNVERIFIED.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from typing import TYPE_CHECKING

from ..constants import Body
from .signs import house_from

if TYPE_CHECKING:
    from .rasi import RasiChart


class NodeAspects(str, Enum):
    """(T) House-based aspects cast by Rahu and Ketu (research note §4.1)."""

    NONE = "none"  # default: BPHS ch.26 and PVR Ch.10 give none
    SEVENTH = "seventh"  # 7th only (UNVERIFIED attribution)
    FIFTH_SEVENTH_NINTH = "fifth_seventh_ninth"  # Jupiter-like; popular, UNVERIFIED


class SphutaDrishtiMode(str, Enum):
    """(T) How the special aspects of Mars, Jupiter, Saturn enter the virupa curve."""

    #: Default.  B.V. Raman's tabulation as given in research note §4.2: a
    #: constant is *added* to the base curve inside the special-aspect
    #: segments (Saturn +45 on [60,90) and [270,300); Mars +15 on [90,120) and
    #: [210,240); Jupiter +30 on [120,150) and [240,270)), so each special
    #: aspect is exactly 60 virupas at its angle.  Note: on Saturn's [60,90)
    #: segment the base curve rises (15 -> 45), so the add-on gives ``a``
    #: virupas, i.e. up to 90, more than a full aspect.  The research note's
    #: "0..60" claim does not hold there; whether Raman caps this is
    #: UNVERIFIED (Raman's book not yet consulted directly).
    RAMAN_ADDON = "raman_addon"
    #: BPHS-literal reading of 26.9-10 for Saturn's 3rd-house aspect: the curve
    #: is *replaced* by 2(a-30) on [30,60) and 60-(a-60)/2 on [60,90).  The
    #: Mars and Jupiter slokas (26.11-12) are OCR-ambiguous (UNVERIFIED), so
    #: this mode keeps the Raman add-on for Mars, Jupiter and Saturn's 10th.
    BPHS_LITERAL = "bphs_literal"


#: (T) Extra full-strength aspects (houses counted from the planet), BPHS 26.4.
SPECIAL_ASPECTS: dict[Body, frozenset[int]] = {
    Body.MARS: frozenset({4, 8}),
    Body.JUPITER: frozenset({5, 9}),
    Body.SATURN: frozenset({3, 10}),
}

_NODE_HOUSES = {
    NodeAspects.NONE: frozenset(),
    NodeAspects.SEVENTH: frozenset({7}),
    NodeAspects.FIFTH_SEVENTH_NINTH: frozenset({5, 7, 9}),
}

#: (T) Partial aspect strengths for every graha, BPHS 26.3 ("increases by a quarter").
PARTIAL_ASPECT_STRENGTH: dict[int, Fraction] = {
    3: Fraction(1, 4),
    10: Fraction(1, 4),
    5: Fraction(1, 2),
    9: Fraction(1, 2),
    4: Fraction(3, 4),
    8: Fraction(3, 4),
    7: Fraction(1),
}

_NODES = (Body.RAHU, Body.KETU)


def full_aspect_houses(body: Body, node_aspects: NodeAspects = NodeAspects.NONE) -> frozenset[int]:
    """(T) Houses (counted from the planet, 1..12) that ``body`` aspects fully."""
    if body in _NODES:
        return _NODE_HOUSES[node_aspects]
    if body in (Body.URANUS, Body.NEPTUNE, Body.PLUTO):
        return frozenset()
    return frozenset({7}) | SPECIAL_ASPECTS.get(body, frozenset())


def house_aspect_strength(
    body: Body, house: int, node_aspects: NodeAspects = NodeAspects.NONE
) -> Fraction:
    """(T) Sign-based aspect strength (0..1) of ``body`` on the ``house``-th sign from it.

    Full aspects (7th and the specials) are 1; the remaining partial aspects
    follow BPHS 26.3.  Nodes have only the aspects of the chosen
    :class:`NodeAspects` variant, at full strength, and no partial ones.
    """
    if not 1 <= house <= 12:
        raise ValueError(f"house must be 1..12, got {house}")
    full = full_aspect_houses(body, node_aspects)
    if house in full:
        return Fraction(1)
    if body in _NODES or body in (Body.URANUS, Body.NEPTUNE, Body.PLUTO):
        return Fraction(0)
    return PARTIAL_ASPECT_STRENGTH.get(house, Fraction(0))


def aspects_sign(
    body: Body, from_sign: int, to_sign: int, node_aspects: NodeAspects = NodeAspects.NONE
) -> bool:
    """(T) True if ``body`` in ``from_sign`` fully aspects ``to_sign``."""
    return house_from(from_sign, to_sign) in full_aspect_houses(body, node_aspects)


def _base_virupa(a: float) -> float:
    # BPHS 26.6-8 as tabulated by Raman (research note §4.2).  Continuous:
    # 0 at 30, 15 at 60, 45 at 90, 30 at 120, 0 at 150, 60 at 180, 0 at 300.
    if a < 30.0:
        return 0.0
    if a < 60.0:
        return (a - 30.0) / 2.0
    if a < 90.0:
        return a - 45.0
    if a < 120.0:
        return (120.0 - a) / 2.0 + 30.0
    if a < 150.0:
        return 150.0 - a
    if a < 180.0:
        return (a - 150.0) * 2.0
    if a < 300.0:
        return (300.0 - a) / 2.0  # BPHS 26.6: "> 6 signs: subtract from 10 signs, halve"
    return 0.0


def sphuta_drishti(
    aspecting_longitude: float,
    aspected_longitude: float,
    body: Body,
    mode: SphutaDrishtiMode = SphutaDrishtiMode.RAMAN_ADDON,
) -> float:
    """(M/T) Aspect value in virupas cast by ``body``.

    0..60, except Saturn on [60, 90) in the default RAMAN_ADDON mode (up to
    90; see :class:`SphutaDrishtiMode`).

    Pure function of the angular distance ``a = (aspected - aspecting) mod
    360`` and the aspecting planet.  Rahu, Ketu and outer planets cast no
    sphuta drishti (0).  See :class:`SphutaDrishtiMode` for the special aspects.
    """
    if body in _NODES or body in (Body.URANUS, Body.NEPTUNE, Body.PLUTO):
        return 0.0
    a = (aspected_longitude - aspecting_longitude) % 360.0
    v = _base_virupa(a)
    if body is Body.SATURN:
        if mode is SphutaDrishtiMode.BPHS_LITERAL and 30.0 <= a < 60.0:
            v = 2.0 * (a - 30.0)
        elif mode is SphutaDrishtiMode.BPHS_LITERAL and 60.0 <= a < 90.0:
            v = 60.0 - (a - 60.0) / 2.0
        elif 60.0 <= a < 90.0 or 270.0 <= a < 300.0:
            v += 45.0
    elif body is Body.MARS and (90.0 <= a < 120.0 or 210.0 <= a < 240.0):
        v += 15.0
    elif body is Body.JUPITER and (120.0 <= a < 150.0 or 240.0 <= a < 270.0):
        v += 30.0
    return v


@dataclass(frozen=True, slots=True)
class AspectEntry:
    """Aspect of one graha (``aspecting``) on another (``aspected``)."""

    aspecting: Body
    aspected: Body
    house: int  # sign of the aspected counted from the aspecting (1..12)
    full: bool  # full sign-based aspect (7th or special)
    house_strength: Fraction  # sign-based strength 0..1 incl. partial aspects
    virupas: float  # sphuta drishti (see sphuta_drishti)


@dataclass(frozen=True, slots=True)
class AspectMatrix:
    """All pairwise aspects among a chart's grahas, plus houses aspected."""

    entries: dict[tuple[Body, Body], AspectEntry]
    #: Houses (1..12 from the lagna) each graha fully aspects.
    houses_aspected: dict[Body, frozenset[int]]
    node_aspects: NodeAspects
    mode: SphutaDrishtiMode

    def get(self, aspecting: Body, aspected: Body) -> AspectEntry:
        return self.entries[(aspecting, aspected)]

    def aspected_by(self, aspected: Body, full_only: bool = True) -> tuple[Body, ...]:
        return tuple(
            e.aspecting
            for (_, q), e in self.entries.items()
            if q is aspected and (e.full or not full_only)
        )


def aspect_matrix_from_positions(
    longitudes: Mapping[Body, float],
    lagna_sign: int,
    node_aspects: NodeAspects = NodeAspects.NONE,
    mode: SphutaDrishtiMode = SphutaDrishtiMode.RAMAN_ADDON,
) -> AspectMatrix:
    """(T) Aspect matrix from sidereal longitudes and the lagna sign."""
    signs = {b: min(int((lon % 360.0) * 12 // 360), 11) for b, lon in longitudes.items()}
    entries = {}
    for p, lp in longitudes.items():
        for q, lq in longitudes.items():
            if p is q:
                continue
            h = house_from(signs[p], signs[q])
            entries[(p, q)] = AspectEntry(
                aspecting=p,
                aspected=q,
                house=h,
                full=h in full_aspect_houses(p, node_aspects),
                house_strength=house_aspect_strength(p, h, node_aspects),
                virupas=sphuta_drishti(lp, lq, p, mode),
            )
    houses_aspected = {
        p: frozenset(
            house_from(lagna_sign, (signs[p] + h - 1) % 12)
            for h in full_aspect_houses(p, node_aspects)
        )
        for p in longitudes
    }
    return AspectMatrix(entries, houses_aspected, node_aspects, mode)


def aspect_matrix(
    chart: RasiChart,
    node_aspects: NodeAspects = NodeAspects.NONE,
    mode: SphutaDrishtiMode = SphutaDrishtiMode.RAMAN_ADDON,
) -> AspectMatrix:
    """(T) Aspect matrix for all grahas of a D1 chart (whole-sign houses from lagna)."""
    return aspect_matrix_from_positions(
        {b: g.sidereal.longitude for b, g in chart.grahas.items()},
        chart.lagna.sign_index,
        node_aspects,
        mode,
    )
