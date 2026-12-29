"""Backend interface for astronomical calculations.

Everything above this layer (ayanamsa, charts, panchangam, dasha) talks to an
:class:`AstronomyBackend`, never to Skyfield directly.  That keeps the
astrological layers independent of the ephemeris library and lets a second
backend (for example an independent VSOP87/ELP implementation) be plugged in
for cross-checking.

All angles are in degrees, all times are Julian Dates in the TT scale unless
a name says otherwise.  Positions are *apparent geocentric* (light-time,
aberration, gravitational deflection and nutation applied) referred to the
*true ecliptic and equinox of date*.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol, runtime_checkable

from ..constants import Body


@dataclass(frozen=True, slots=True)
class EclipticPosition:
    """Apparent geocentric position in the true ecliptic frame of date."""

    longitude: float  # degrees, [0, 360)
    latitude: float  # degrees
    distance_au: float
    longitude_speed: float  # degrees per day
    latitude_speed: float  # degrees per day
    distance_speed_au: float  # AU per day


@dataclass(frozen=True, slots=True)
class EclipticArrays:
    """:class:`EclipticPosition` for many instants at once: each field is a
    numpy array, element *i* belonging to instant *i* (see
    :meth:`SkyfieldBackend.bodies_at`)."""

    longitude: Any  # numpy.ndarray, degrees, [0, 360)
    latitude: Any
    distance_au: Any
    longitude_speed: Any  # degrees per day
    latitude_speed: Any
    distance_speed_au: Any


@dataclass(frozen=True, slots=True)
class EarthOrientationArrays:
    """:class:`EarthOrientation` for many instants at once (numpy arrays)."""

    jd_tt: Any
    jd_ut1: Any
    nutation_longitude: Any
    nutation_obliquity: Any
    mean_obliquity: Any
    true_obliquity: Any
    gast_hours: Any


@dataclass(frozen=True, slots=True)
class EarthOrientation:
    """Nutation, obliquity and sidereal time at one instant."""

    jd_tt: float
    jd_ut1: float
    nutation_longitude: float  # delta psi, degrees
    nutation_obliquity: float  # delta epsilon, degrees
    mean_obliquity: float  # degrees
    true_obliquity: float  # degrees
    gast_hours: float  # Greenwich apparent sidereal time


@runtime_checkable
class AstronomyBackend(Protocol):
    """What the astrological layers need from an ephemeris."""

    name: str

    def jd_tt(self, moment_utc: datetime) -> float: ...

    def body(self, moment_utc: datetime, body: Body) -> EclipticPosition: ...

    def earth_orientation(self, moment_utc: datetime) -> EarthOrientation: ...

    def sun_events(
        self,
        start_utc: datetime,
        end_utc: datetime,
        latitude: float,
        longitude: float,
        elevation_m: float = 0.0,
        horizon_degrees: float | None = None,
    ) -> list[tuple[datetime, bool]]:
        """Sunrises (True) and sunsets (False) between two UTC instants."""
        ...
