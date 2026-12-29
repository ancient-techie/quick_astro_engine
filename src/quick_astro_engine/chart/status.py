"""Planetary status flags: combustion, conjunction, planetary war, retrograde.

Detection only; no strength numbers (those belong to the strength layer).
Research note docs/research/03_vargas_dasha_dignity.md §6-7.

* **Combustion (asta)** (A/T): ecliptic-longitude separation from the Sun
  ``<= orb``.  Orbs from Surya Siddhanta 9.6-9.8 (Burgess 1860): Mars 17,
  Mercury 14 (12 when retrograde), Jupiter 11, Venus 10 (8 when retrograde),
  Saturn 15.  The Moon's 12 deg is a common software value with no classical
  verse located (UNVERIFIED).  SS gives these as kalamsha (time-degrees for
  heliacal visibility); like nearly all software we apply them as ecliptic
  degrees (research note §6 "Conflict").
* **Conjunction** (T): same sign by default (Parashari practice); a fixed orb
  or Tajika deeptamsa (UNVERIFIED values) as options.  The separation in
  degrees is always reported.
* **Graha yuddha** (T): two of Mars, Mercury, Jupiter, Venus, Saturn within
  1 deg of longitude.  Attributed to Surya Siddhanta ch.7; verse not checked
  (UNVERIFIED).  Winner determination is left to the strength layer.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from itertools import combinations
from typing import TYPE_CHECKING

from ..constants import Body

if TYPE_CHECKING:
    from .rasi import RasiChart


def separation(a: float, b: float) -> float:
    """(M) Shortest arc between two longitudes, 0..180 deg."""
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


# --- combustion -------------------------------------------------------------

#: (T) Combustion orbs (deg) for direct motion.  Surya Siddhanta 9.6-9.8.
COMBUSTION_ORBS_DIRECT: dict[Body, float] = {
    Body.MOON: 12.0,  # UNVERIFIED: common software value, no SS verse located
    Body.MARS: 17.0,  # SS 9.6
    Body.MERCURY: 14.0,  # SS 9.8
    Body.JUPITER: 11.0,  # SS 9.6
    Body.VENUS: 10.0,  # SS 9.7
    Body.SATURN: 15.0,  # SS 9.6
}

#: (T) Orbs when retrograde.  SS 9.8 (Mercury: "12 when retrograde");
#: SS 9.7 states Venus by direction of setting/rising, which software maps to
#: retrograde = 8 deg (research note §6).
COMBUSTION_ORBS_RETROGRADE: dict[Body, float] = {
    Body.MERCURY: 12.0,
    Body.VENUS: 8.0,
}


class MoonCombustion(str, Enum):
    """(T) Whether the Moon can be combust."""

    ORB_12 = "orb_12"  # default; 12 deg, UNVERIFIED source
    NEVER = "never"


@dataclass(frozen=True, slots=True)
class CombustionOptions:
    moon: MoonCombustion = MoonCombustion.ORB_12
    use_retrograde_orbs: bool = True  # SS 9.7-9.8 reduced orbs for Mercury/Venus


@dataclass(frozen=True, slots=True)
class Combustion:
    body: Body
    combust: bool
    separation_deg: float  # from the Sun, 0..180
    orb_deg: float | None  # None for bodies that cannot be combust


def combustion_orb(
    body: Body, retrograde: bool = False, options: CombustionOptions | None = None
) -> float | None:
    """(T) Combustion orb for ``body`` or None (Sun, nodes, outer planets)."""
    opts = options or CombustionOptions()
    if body is Body.MOON and opts.moon is MoonCombustion.NEVER:
        return None
    if retrograde and opts.use_retrograde_orbs and body in COMBUSTION_ORBS_RETROGRADE:
        return COMBUSTION_ORBS_RETROGRADE[body]
    return COMBUSTION_ORBS_DIRECT.get(body)


def is_combust(
    body: Body,
    body_longitude: float,
    sun_longitude: float,
    retrograde: bool = False,
    options: CombustionOptions | None = None,
) -> Combustion:
    """(A/T) Combustion test: separation from the Sun ``<=`` the orb."""
    sep = separation(body_longitude, sun_longitude)
    orb = combustion_orb(body, retrograde, options)
    return Combustion(body, orb is not None and sep <= orb, sep, orb)


# --- conjunction ------------------------------------------------------------


class ConjunctionMode(str, Enum):
    """(T) What counts as a conjunction (research note §7)."""

    SAME_SIGN = "same_sign"  # default; Parashari practice
    ORB = "orb"  # fixed orb in degrees
    DEEPTAMSA = "deeptamsa"  # Tajika: mean of the two planets' orbs (UNVERIFIED values)


#: (T) Tajika deeptamsa orbs.  Research note §7: values as listed in PyJHora's
#: Tajika constants, UNVERIFIED against the Tajika Neelakanthi text.
DEEPTAMSA: dict[Body, float] = {
    Body.SUN: 15.0,
    Body.MOON: 12.0,
    Body.MARS: 8.0,
    Body.MERCURY: 7.0,
    Body.JUPITER: 9.0,
    Body.VENUS: 7.0,
    Body.SATURN: 9.0,
}


@dataclass(frozen=True, slots=True)
class ConjunctionOptions:
    mode: ConjunctionMode = ConjunctionMode.SAME_SIGN
    orb_deg: float = 10.0  # used only with ConjunctionMode.ORB (no textual default)


@dataclass(frozen=True, slots=True)
class Conjunction:
    first: Body
    second: Body
    conjunct: bool
    same_sign: bool
    separation_deg: float


def _sign(lon: float) -> int:
    return min(int((lon % 360.0) * 12 // 360), 11)


def conjunct(
    first: Body,
    first_longitude: float,
    second: Body,
    second_longitude: float,
    options: ConjunctionOptions | None = None,
) -> Conjunction:
    """(T) Conjunction test; the degree separation is reported in every mode."""
    opts = options or ConjunctionOptions()
    sep = separation(first_longitude, second_longitude)
    same = _sign(first_longitude) == _sign(second_longitude)
    if opts.mode is ConjunctionMode.SAME_SIGN:
        ok = same
    elif opts.mode is ConjunctionMode.ORB:
        ok = sep <= opts.orb_deg
    else:
        if first in DEEPTAMSA and second in DEEPTAMSA:
            ok = sep <= (DEEPTAMSA[first] + DEEPTAMSA[second]) / 2.0
        else:
            ok = False
    return Conjunction(first, second, ok, same, sep)


# --- planetary war ----------------------------------------------------------

#: (T) Planets that can be in graha yuddha (Sun and Moon excluded).
WAR_PLANETS: tuple[Body, ...] = (Body.MARS, Body.MERCURY, Body.JUPITER, Body.VENUS, Body.SATURN)

#: (T) Maximum longitude separation for planetary war.  Surya Siddhanta ch.7
#: per research note §7; verse not checked (UNVERIFIED).
WAR_ORB_DEG = 1.0


@dataclass(frozen=True, slots=True)
class PlanetaryWar:
    first: Body
    second: Body
    separation_deg: float
    #: Ecliptic latitudes are passed through for the strength layer, which
    #: decides the winner (research note R4 §1.3).
    first_latitude: float
    second_latitude: float
    source_status: str = "UNVERIFIED: Surya Siddhanta ch.7 (1 deg), verse not checked"


def planetary_wars(
    longitudes: Mapping[Body, float],
    latitudes: Mapping[Body, float] | None = None,
    orb_deg: float = WAR_ORB_DEG,
) -> tuple[PlanetaryWar, ...]:
    """(T) All pairs of Mars..Saturn within ``orb_deg`` of each other."""
    lats = latitudes or {}
    out = []
    present = [b for b in WAR_PLANETS if b in longitudes]
    for p, q in combinations(present, 2):
        sep = separation(longitudes[p], longitudes[q])
        if sep <= orb_deg:
            out.append(PlanetaryWar(p, q, sep, lats.get(p, 0.0), lats.get(q, 0.0)))
    return tuple(out)


# --- chart-level summary ----------------------------------------------------


@dataclass(frozen=True, slots=True)
class GrahaStatus:
    body: Body
    retrograde: bool  # passed through from the chart (sign of longitude speed)
    combustion: Combustion
    conjunct_with: tuple[Body, ...]
    at_war_with: tuple[Body, ...]


@dataclass(frozen=True, slots=True)
class ChartStatus:
    grahas: dict[Body, GrahaStatus]
    conjunctions: tuple[Conjunction, ...]  # only pairs that are conjunct
    wars: tuple[PlanetaryWar, ...]
    combustion_options: CombustionOptions = field(default_factory=CombustionOptions)
    conjunction_options: ConjunctionOptions = field(default_factory=ConjunctionOptions)


def retrograde_flags(chart: RasiChart) -> dict[Body, bool]:
    """(A) Retrograde flag of every graha, as computed by the D1 chart."""
    return {b: g.retrograde for b, g in chart.grahas.items()}


def chart_status(
    chart: RasiChart,
    combustion_options: CombustionOptions | None = None,
    conjunction_options: ConjunctionOptions | None = None,
) -> ChartStatus:
    """(A/T) Combustion, conjunctions, planetary wars and retrogression for a chart.

    Uses sidereal longitudes (separations are the same as tropical ones).
    """
    comb_opts = combustion_options or CombustionOptions()
    conj_opts = conjunction_options or ConjunctionOptions()
    lons = {b: g.sidereal.longitude for b, g in chart.grahas.items()}
    lats = {b: g.latitude for b, g in chart.grahas.items()}
    sun = lons[Body.SUN]
    conjs = tuple(
        c
        for p, q in combinations(chart.grahas, 2)
        if (c := conjunct(p, lons[p], q, lons[q], conj_opts)).conjunct
    )
    wars = planetary_wars(lons, lats)
    grahas = {}
    for b, g in chart.grahas.items():
        grahas[b] = GrahaStatus(
            body=b,
            retrograde=g.retrograde,
            combustion=is_combust(b, lons[b], sun, g.retrograde, comb_opts),
            conjunct_with=tuple(
                c.second if c.first is b else c.first for c in conjs if b in (c.first, c.second)
            ),
            at_war_with=tuple(
                w.second if w.first is b else w.first for w in wars if b in (w.first, w.second)
            ),
        )
    return ChartStatus(grahas, conjs, wars, comb_opts, conj_opts)
