"""D1 (Rasi) chart: sidereal positions of the grahas, lagna and houses.

This module only *places* things.  Dignity, aspects, yogas and any other
interpretation live in later layers that consume :class:`RasiChart`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..astronomy import houses
from ..astronomy.backend import EclipticPosition
from ..astronomy.skyfield_backend import SkyfieldBackend, get_backend
from ..constants import NAVAGRAHA, Body
from ..settings import HouseSystem, NodeType, Settings
from ..sidereal.ayanamsa import tropical_to_sidereal
from ..sidereal.nakshatra import SiderealPlacement, placement
from .ayanamsa import resolve
from .birth import BirthData


@dataclass(frozen=True, slots=True)
class GrahaPosition:
    body: Body
    tropical_longitude: float
    latitude: float
    speed: float  # degrees/day in longitude
    retrograde: bool
    sidereal: SiderealPlacement
    house: int  # 1..12 under the chosen house system


@dataclass(frozen=True, slots=True)
class RasiChart:
    moment_utc: datetime
    jd_tt: float
    settings: Settings
    ayanamsa_deg: float  # true ayanamsa applied
    lagna: SiderealPlacement
    midheaven_sidereal: float
    house_starts: tuple[float, ...]  # sidereal start of each house
    house_middles: tuple[float, ...]
    grahas: dict[Body, GrahaPosition]
    ephemeris: str


def _house_of(lon: float, starts: tuple[float, ...]) -> int:
    for i in range(12):
        a, b = starts[i], starts[(i + 1) % 12]
        if (lon - a) % 360.0 < (b - a) % 360.0 or (a == b):
            return i + 1
    return 12  # unreachable with well-formed cusps


def rasi_chart(
    birth: BirthData,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
) -> RasiChart:
    settings = settings or Settings()
    be = backend or get_backend()
    when = birth.to_utc()
    eo = be.earth_orientation(when)
    ayan = resolve(settings.ayanamsa, be).true(eo.jd_tt, eo.nutation_longitude)

    ramc = houses.ramc_degrees(eo.gast_hours, birth.longitude)
    asc_trop = houses.ascendant(ramc, eo.true_obliquity, birth.latitude)
    mc_trop = houses.midheaven(ramc, eo.true_obliquity)
    asc = tropical_to_sidereal(asc_trop, ayan)
    mc = tropical_to_sidereal(mc_trop, ayan)

    if settings.house_system is HouseSystem.WHOLE_SIGN:
        starts = houses.whole_sign_cusps(asc)
        middles = [(s + 15.0) % 360.0 for s in starts]
    elif settings.house_system is HouseSystem.EQUAL:
        starts = houses.equal_cusps(asc)
        middles = [(s + 15.0) % 360.0 for s in starts]
    elif settings.house_system is HouseSystem.PLACIDUS:
        trop = houses.placidus_cusps(ramc, eo.true_obliquity, birth.latitude)
        starts = [tropical_to_sidereal(c, ayan) for c in trop]
        middles = [
            (starts[i] + ((starts[(i + 1) % 12] - starts[i]) % 360.0) / 2.0) % 360.0
            for i in range(12)
        ]
    else:
        middles, starts = houses.sripati_bhavas(asc, mc)

    raw: dict[Body, EclipticPosition] = {}
    bodies = list(NAVAGRAHA)
    if settings.include_outer_planets:
        bodies += [Body.URANUS, Body.NEPTUNE, Body.PLUTO]
    for body in bodies:
        if body is Body.RAHU:
            raw[body] = be.lunar_node(when, settings.node_type is NodeType.TRUE)
        elif body is Body.KETU:
            r = raw[Body.RAHU]
            raw[body] = EclipticPosition(
                (r.longitude + 180.0) % 360.0, 0.0, 0.0, r.longitude_speed, 0.0, 0.0
            )
        else:
            raw[body] = be.body(when, body)

    grahas = {}
    for body, pos in raw.items():
        sid = tropical_to_sidereal(pos.longitude, ayan)
        grahas[body] = GrahaPosition(
            body=body,
            tropical_longitude=pos.longitude,
            latitude=pos.latitude,
            speed=pos.longitude_speed,
            retrograde=pos.longitude_speed < 0.0,
            sidereal=placement(sid),
            house=_house_of(sid, tuple(starts)),
        )

    return RasiChart(
        moment_utc=when,
        jd_tt=eo.jd_tt,
        settings=settings,
        ayanamsa_deg=ayan,
        lagna=placement(asc),
        midheaven_sidereal=mc,
        house_starts=tuple(starts),
        house_middles=tuple(middles),
        grahas=grahas,
        ephemeris=be.ephemeris_path.name,
    )
