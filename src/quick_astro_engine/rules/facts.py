"""Chart facts: everything the yoga rules look at, computed once per chart.

Research note docs/research/04_strength_ashtakavarga_yogas.md §5 item 1 and the
shared definitions at the top of §4.  The facts are built either from a
:class:`~quick_astro_engine.chart.rasi.RasiChart` (:func:`chart_facts`) or
from bare sidereal longitudes (:func:`facts_from_positions`, used by tests and
by callers that already hold positions).

Conventions (T), all options of :class:`FactsOptions` unless stated:

* **Houses are counted by sign** (whole signs from the reference point), as
  the research note prescribes for yogas, whatever house system the chart
  itself was cast with.
* **Conjunction** = same sign by default (docs/10 row 17); see
  :class:`~quick_astro_engine.chart.status.ConjunctionOptions`.
* **Aspect** = Parashari graha drishti, full aspects only (7th; Mars 4/8,
  Jupiter 5/9, Saturn 3/10), BPHS 26.3-4 via :mod:`..chart.aspects`; nodes cast
  none by default (docs/10 row 15).
* **Combustion**: Surya Siddhanta orbs (docs/10 row 16) via :mod:`..chart.status`.
* **Dignity** via :mod:`..chart.dignity`, temporary relation from the D1 signs.
* **Natural benefics** (research note §4): Jupiter, Venus, Mercury
  "unafflicted", waxing Moon.  Waxing = Moon-Sun elongation in [0, 180) deg,
  i.e. tithi 1-15 (the PyJHora convention named in the note; other
  elongation thresholds exist and are not implemented).  Mercury: see
  :class:`MercuryNature`.  Natural malefics are the other navagrahas.
* Only the nine grahas are used; outer planets are ignored.
* The D9 (navamsa, BPHS rule) sign of every graha is computed by default for
  rules that look at varga dignity.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import TYPE_CHECKING

from ..chart.aspects import NodeAspects, aspects_sign
from ..chart.dignity import DignityOptions, DignityResult, classify_dignity
from ..chart.signs import house_from, sign_at_house, sign_lord
from ..chart.status import (
    CombustionOptions,
    ConjunctionOptions,
    conjunct,
    is_combust,
)
from ..constants import NAVAGRAHA, Body
from ..vargas.chart import varga_position

if TYPE_CHECKING:
    from ..chart.rasi import RasiChart


class MercuryNature(str, Enum):
    """(T) When Mercury counts as a natural benefic (research note §4)."""

    #: Default.  Benefic unless in the same sign as a natural malefic (Sun,
    #: Mars, Saturn, Rahu, Ketu or a waning Moon): the note's "Mercury
    #: (unafflicted)".  Same sign is used whatever the conjunction option.
    ASSOCIATION = "association"
    ALWAYS_BENEFIC = "always_benefic"


@dataclass(frozen=True, slots=True)
class FactsOptions:
    """Every (T) choice that changes a fact the rules look at."""

    conjunction: ConjunctionOptions = field(default_factory=ConjunctionOptions)
    combustion: CombustionOptions = field(default_factory=CombustionOptions)
    dignity: DignityOptions = field(default_factory=DignityOptions)
    node_aspects: NodeAspects = NodeAspects.NONE
    mercury_nature: MercuryNature = MercuryNature.ASSOCIATION
    #: Divisional charts whose signs are computed (BPHS conventions).
    varga_divisions: tuple[int, ...] = (9,)


def _sign(lon: float) -> int:
    return min(int((lon % 360.0) * 12 // 360), 11)


@dataclass(frozen=True, slots=True)
class ChartFacts:
    """Immutable facts about one chart, shared by every rule evaluation."""

    lagna_sign: int
    longitudes: Mapping[Body, float]
    signs: Mapping[Body, int]
    retrograde: Mapping[Body, bool]
    combust: Mapping[Body, bool]
    dignities: Mapping[Body, DignityResult]
    #: Whole-sign lords of houses 1..12 from the Lagna.
    house_lords: Mapping[int, Body]
    #: ``full_aspects[p]`` = grahas fully aspected by ``p`` (graha drishti).
    full_aspects: Mapping[Body, frozenset[Body]]
    conjunctions: frozenset[frozenset[Body]]
    natural_benefics: frozenset[Body]
    natural_malefics: frozenset[Body]
    waxing_moon: bool
    #: ``varga_signs[division][body]`` (BPHS conventions); D1 is not repeated here.
    varga_signs: Mapping[int, Mapping[Body, int]]
    options: FactsOptions
    origin: str  # "rasi_chart" or "positions"

    # --- derived lookups ---------------------------------------------------

    @property
    def bodies(self) -> tuple[Body, ...]:
        return tuple(self.signs)

    def sign_of(self, body: Body) -> int:
        return self.signs[body]

    def house_from_sign(self, ref_sign: int, body: Body) -> int:
        """(M) Whole-sign house of ``body`` counted from ``ref_sign`` (1..12)."""
        return house_from(ref_sign, self.signs[body])

    def house_of(self, body: Body) -> int:
        """(M) Whole-sign house of ``body`` from the Lagna."""
        return house_from(self.lagna_sign, self.signs[body])

    def lord_of_house(self, house: int, ref_sign: int | None = None) -> Body:
        """(T) Lord of the ``house``-th sign from ``ref_sign`` (default Lagna)."""
        ref = self.lagna_sign if ref_sign is None else ref_sign
        return sign_lord(sign_at_house(ref, house))

    def houses_owned(self, body: Body, ref_sign: int | None = None) -> tuple[int, ...]:
        return tuple(h for h in range(1, 13) if self.lord_of_house(h, ref_sign) is body)

    def aspects(self, by: Body, to: Body) -> bool:
        return to in self.full_aspects.get(by, frozenset())

    def aspects_house(self, by: Body, house: int, ref_sign: int | None = None) -> bool:
        ref = self.lagna_sign if ref_sign is None else ref_sign
        return aspects_sign(
            by, self.signs[by], sign_at_house(ref, house), self.options.node_aspects
        )

    def is_conjunct(self, a: Body, b: Body) -> bool:
        return a is not b and frozenset((a, b)) in self.conjunctions


def _build(
    lagna_sign: int,
    longitudes: Mapping[Body, float],
    retrograde: Mapping[Body, bool],
    options: FactsOptions,
    origin: str,
) -> ChartFacts:
    if not 0 <= lagna_sign <= 11:
        raise ValueError(f"lagna sign must be 0..11, got {lagna_sign}")
    missing = [b.value for b in NAVAGRAHA if b not in longitudes]
    if missing:
        raise ValueError(f"positions missing for {', '.join(missing)}")
    lons = {b: float(longitudes[b]) % 360.0 for b in NAVAGRAHA}
    signs = {b: _sign(lon) for b, lon in lons.items()}
    retro = {b: bool(retrograde.get(b, False)) for b in NAVAGRAHA}
    sun = lons[Body.SUN]
    comb = {b: is_combust(b, lons[b], sun, retro[b], options.combustion).combust for b in NAVAGRAHA}
    dign = {
        b: classify_dignity(
            b,
            signs[b],
            lons[b] - 30.0 * signs[b],
            signs[sign_lord(signs[b])],
            options.dignity,
        )
        for b in NAVAGRAHA
    }
    lords = {h: sign_lord(sign_at_house(lagna_sign, h)) for h in range(1, 13)}
    full = {
        p: frozenset(
            q
            for q in NAVAGRAHA
            if q is not p and aspects_sign(p, signs[p], signs[q], options.node_aspects)
        )
        for p in NAVAGRAHA
    }
    conjs = frozenset(
        frozenset((p, q))
        for i, p in enumerate(NAVAGRAHA)
        for q in NAVAGRAHA[i + 1 :]
        if conjunct(p, lons[p], q, lons[q], options.conjunction).conjunct
    )
    waxing = (lons[Body.MOON] - sun) % 360.0 < 180.0
    malefic = {Body.SUN, Body.MARS, Body.SATURN, Body.RAHU, Body.KETU}
    if not waxing:
        malefic.add(Body.MOON)
    benefic = {Body.JUPITER, Body.VENUS}
    if waxing:
        benefic.add(Body.MOON)
    mercury_afflicted = any(signs[m] == signs[Body.MERCURY] for m in malefic)
    if options.mercury_nature is MercuryNature.ALWAYS_BENEFIC or not mercury_afflicted:
        benefic.add(Body.MERCURY)
    else:
        malefic.add(Body.MERCURY)
    vargas = {
        n: MappingProxyType({b: varga_position(lons[b], n)[0] for b in NAVAGRAHA})
        for n in options.varga_divisions
        if n != 1
    }
    return ChartFacts(
        lagna_sign=lagna_sign,
        longitudes=MappingProxyType(lons),
        signs=MappingProxyType(signs),
        retrograde=MappingProxyType(retro),
        combust=MappingProxyType(comb),
        dignities=MappingProxyType(dign),
        house_lords=MappingProxyType(lords),
        full_aspects=MappingProxyType(full),
        conjunctions=conjs,
        natural_benefics=frozenset(benefic),
        natural_malefics=frozenset(malefic),
        waxing_moon=waxing,
        varga_signs=MappingProxyType(vargas),
        options=options,
        origin=origin,
    )


def facts_from_positions(
    lagna_sign: int,
    longitudes: Mapping[Body, float],
    retrograde: Mapping[Body, bool] | None = None,
    options: FactsOptions | None = None,
) -> ChartFacts:
    """(T) Facts from sidereal longitudes of the nine grahas and a Lagna sign.

    ``Ketu`` may be omitted; it is then placed opposite ``Rahu``.  Missing
    retrograde flags default to False, except that Rahu and Ketu default to
    True (mean nodes always move backwards).
    """
    lons = dict(longitudes)
    if Body.KETU not in lons and Body.RAHU in lons:
        lons[Body.KETU] = (lons[Body.RAHU] + 180.0) % 360.0
    retro = {Body.RAHU: True, Body.KETU: True}
    retro.update(retrograde or {})
    return _build(lagna_sign, lons, retro, options or FactsOptions(), "positions")


def facts_from_signs(
    lagna_sign: int,
    signs: Mapping[Body, int | tuple[int, float]],
    retrograde: Mapping[Body, bool] | None = None,
    options: FactsOptions | None = None,
    default_degree: float = 15.0,
) -> ChartFacts:
    """(M) Facts from sign placements, for synthetic charts (tests, what-if).

    Each value is a sign index (placed at ``default_degree`` inside the sign)
    or ``(sign index, degree in sign)``.  Ketu may be omitted (opposite Rahu).
    Degrees matter for combustion, conjunction orbs and moolatrikona ranges.
    """
    lons: dict[Body, float] = {}
    for body, value in signs.items():
        sign, deg = value if isinstance(value, tuple) else (value, default_degree)
        if not 0 <= sign <= 11 or not 0.0 <= deg < 30.0:
            raise ValueError(f"bad placement for {body.value}: {value!r}")
        lons[body] = 30.0 * sign + deg
    return facts_from_positions(lagna_sign, lons, retrograde, options)


def chart_facts(chart: RasiChart, options: FactsOptions | None = None) -> ChartFacts:
    """(T) Facts for a D1 chart (whole-sign houses from its Lagna; see module doc)."""
    lons = {b: g.sidereal.longitude for b, g in chart.grahas.items() if b in NAVAGRAHA}
    retro = {b: g.retrograde for b, g in chart.grahas.items() if b in NAVAGRAHA}
    return _build(chart.lagna.sign_index, lons, retro, options or FactsOptions(), "rasi_chart")


__all__ = [
    "ChartFacts",
    "FactsOptions",
    "MercuryNature",
    "chart_facts",
    "facts_from_positions",
    "facts_from_signs",
]
