"""Transit positions relative to a natal chart, Gochara and Ashtakavarga transits.

* :func:`transit_positions` (A/M): sidereal positions of the grahas at an
  instant, with the sign-house counted from the natal lagna sign and from the
  natal Moon sign (Gochara is reckoned by whole signs).
* :func:`gochara` (T): favourable houses from the natal Moon with Vedha
  (obstruction) points, after Mantreswara, *Phaladeepika* ch. 26.
* :func:`ashtakavarga_transit` (T): bindus of the transited sign in the
  transiting planet's own BAV and in the SAV of the natal chart (Phaladeepika
  ch. 23-24 / BPHS ch. 70 describe judging transits by these bindus).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from ..astronomy.skyfield_backend import SkyfieldBackend, get_backend
from ..chart.ayanamsa import resolve
from ..chart.rasi import RasiChart
from ..chart.signs import house_from
from ..constants import NAVAGRAHA, Body
from ..settings import NodeType, Settings
from ..sidereal.ayanamsa import tropical_to_sidereal
from ..sidereal.nakshatra import SiderealPlacement, placement
from ..strength.ashtakavarga import ashtakavarga
from ..strength.settings import StrengthSettings
from ..strength.tables import SHADBALA_PLANETS


@dataclass(frozen=True, slots=True)
class TransitPosition:
    body: Body
    sidereal: SiderealPlacement
    speed: float  # apparent tropical longitude speed, deg/day
    retrograde: bool
    house_from_lagna: int  # whole-sign count from the natal lagna sign (1..12)
    house_from_moon: int  # whole-sign count from the natal Moon sign (1..12)


@dataclass(frozen=True, slots=True)
class TransitSnapshot:
    moment_utc: datetime
    settings: Settings
    ayanamsa_deg: float
    natal_lagna_sign: int
    natal_moon_sign: int
    positions: dict[Body, TransitPosition]


def transit_positions(
    natal: RasiChart,
    moment: datetime,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
    bodies: Iterable[Body] = NAVAGRAHA,
) -> TransitSnapshot:
    """(A/M) Positions of the transiting grahas relative to a natal chart.

    ``settings`` defaults to the natal chart's settings, so natal and
    transit longitudes share one ayanamsa and node type.
    """
    if moment.tzinfo is None:
        raise ValueError("moment must be timezone-aware")
    when = moment.astimezone(UTC)
    st = settings or natal.settings
    be = backend or get_backend()
    eo = be.earth_orientation(when)
    ayan = resolve(st.ayanamsa, be).true(eo.jd_tt, eo.nutation_longitude)
    lagna = natal.lagna.sign_index
    moon = natal.grahas[Body.MOON].sidereal.sign_index
    positions: dict[Body, TransitPosition] = {}
    rahu = None
    for body in bodies:
        if body in (Body.RAHU, Body.KETU):
            if rahu is None:
                rahu = be.lunar_node(when, st.node_type is NodeType.TRUE)
            lon = rahu.longitude + (180.0 if body is Body.KETU else 0.0)
            speed = rahu.longitude_speed
        else:
            pos = be.body(when, body)
            lon, speed = pos.longitude, pos.longitude_speed
        pl = placement(tropical_to_sidereal(float(lon), ayan))
        positions[body] = TransitPosition(
            body=body,
            sidereal=pl,
            speed=float(speed),
            retrograde=bool(speed < 0.0),
            house_from_lagna=house_from(lagna, pl.sign_index),
            house_from_moon=house_from(moon, pl.sign_index),
        )
    return TransitSnapshot(when, st, ayan, lagna, moon, positions)


# ---------------------------------------------------------------------------
# Gochara

#: (T) Favourable houses from the natal Moon and their Vedha houses:
#: ``GOCHARA_VEDHA[planet][good_house] = vedha_house``.  A transit through a
#: good house is obstructed when another graha transits its Vedha house.
#: Source: Mantreswara, Phaladeepika ch. 26 (Gocharaphala), as commonly
#: tabulated.  UNVERIFIED: recalled from secondary tabulations; the verses
#: were not checked against a printed translation in this phase, and the
#: Venus pairs (8, 7, 1, 10, 9, 5, 11, 3, 6) vary between tabulations.
#: Rahu/Ketu are given Saturn's row, a later convention (UNVERIFIED).
GOCHARA_VEDHA: dict[Body, dict[int, int]] = {
    Body.SUN: {3: 9, 6: 12, 10: 4, 11: 5},
    Body.MOON: {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    Body.MARS: {3: 12, 6: 9, 11: 5},
    Body.MERCURY: {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    Body.JUPITER: {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    Body.VENUS: {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 3, 12: 6},
    Body.SATURN: {3: 12, 6: 9, 11: 5},
    Body.RAHU: {3: 12, 6: 9, 11: 5},
    Body.KETU: {3: 12, 6: 9, 11: 5},
}

#: (T) Pairs that do not obstruct each other (father and son: Sun-Saturn;
#: Moon-Mercury).  Phaladeepika 26, as commonly cited (UNVERIFIED).
VEDHA_EXEMPT_PAIRS: frozenset[frozenset[Body]] = frozenset(
    {frozenset({Body.SUN, Body.SATURN}), frozenset({Body.MOON, Body.MERCURY})}
)


@dataclass(frozen=True, slots=True)
class GocharaEntry:
    body: Body
    house_from_moon: int
    favourable: bool  # house is in the planet's favourable list
    vedha_house: int | None  # obstructing house for a favourable position
    obstructed_by: tuple[Body, ...]  # grahas in the Vedha house (exemptions applied)
    #: For an unfavourable position that is some good house's Vedha point:
    #: grahas in that good house, which cancel the bad result (vipareeta vedha).
    relieved_by: tuple[Body, ...]
    net_favourable: bool  # favourable and not obstructed


@dataclass(frozen=True, slots=True)
class GocharaResult:
    snapshot: TransitSnapshot
    entries: dict[Body, GocharaEntry]
    obstructors: tuple[Body, ...]


def gochara_from_houses(
    houses_from_moon: Mapping[Body, int],
    obstructors: Iterable[Body] = SHADBALA_PLANETS,
) -> dict[Body, GocharaEntry]:
    """(T) Gochara with Vedha from the transit houses counted from the natal Moon.

    Pure function behind :func:`gochara`.  ``houses_from_moon`` maps each
    transiting graha to its house (1..12) from the natal Moon sign.
    """
    obs = tuple(obstructors)
    by_house: dict[int, list[Body]] = {}
    for b in obs:
        if b in houses_from_moon:
            by_house.setdefault(houses_from_moon[b], []).append(b)

    def blockers(planet: Body, house: int) -> tuple[Body, ...]:
        return tuple(
            q
            for q in by_house.get(house, [])
            if q is not planet and frozenset({planet, q}) not in VEDHA_EXEMPT_PAIRS
        )

    entries = {}
    for body, h in houses_from_moon.items():
        if not 1 <= h <= 12:
            raise ValueError("houses must be 1..12")
        table = GOCHARA_VEDHA.get(body)
        if table is None:
            continue
        good = h in table
        vedha = table.get(h)
        blocked = blockers(body, vedha) if vedha is not None else ()
        relieved: tuple[Body, ...] = ()
        if not good:
            for good_house, v in table.items():
                if v == h:
                    relieved += blockers(body, good_house)
        entries[body] = GocharaEntry(body, h, good, vedha, blocked, relieved, good and not blocked)
    return entries


def gochara(
    natal: RasiChart,
    moment: datetime,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
    obstructors: Iterable[Body] = SHADBALA_PLANETS,
) -> GocharaResult:
    """(T) Gochara (transit results from the natal Moon) with Vedha.

    ``obstructors``: grahas whose presence in a Vedha house obstructs; the
    seven planets by default.  Pass ``NAVAGRAHA`` to let the nodes obstruct
    too (school-dependent, UNVERIFIED).
    """
    snap = transit_positions(natal, moment, settings, backend)
    obs = tuple(obstructors)
    houses = {b: p.house_from_moon for b, p in snap.positions.items()}
    return GocharaResult(snap, gochara_from_houses(houses, obs), obs)


# ---------------------------------------------------------------------------
# Ashtakavarga transit


@dataclass(frozen=True, slots=True)
class AshtakavargaTransit:
    body: Body
    sign_index: int
    bav_bindus: int | None  # bindus of the sign in the body's own BAV (None for nodes)
    sav_bindus: int  # bindus of the sign in the natal SAV


def ashtakavarga_transit(
    natal: RasiChart,
    moment: datetime,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
    strength_settings: StrengthSettings | None = None,
) -> dict[Body, AshtakavargaTransit]:
    """(T) Natal BAV/SAV bindus of the sign each graha is transiting.

    Classical reading (Phaladeepika ch. 23; BPHS Ashtakavarga chapters): a
    planet transiting a sign with more bindus in its own BAV (4 or more of 8)
    gives better results; SAV above 28 marks a strong sign.  Thresholds are
    left to the caller.
    """
    snap = transit_positions(natal, moment, settings, backend)
    av = ashtakavarga(natal, strength_settings)
    out = {}
    for body, pos in snap.positions.items():
        s = pos.sidereal.sign_index
        bav = av.bav[body].bindus[s] if body in av.bav else None
        out[body] = AshtakavargaTransit(body, s, bav, av.sav[s])
    return out
