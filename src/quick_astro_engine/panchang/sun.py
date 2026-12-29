"""Sunrise, sunset and the Vedic day (A/T).

(T) The Vedic day (ahoratra) runs from sunrise to the next sunrise; its
weekday (vara) is the weekday of the civil date of that sunrise
(docs/research/02 sec. 4).  What "sunrise" means is a named option,
:class:`~.settings.SunriseDefinition`:

=============================  =========================================
Definition                     altitude of the Sun's centre at the event
=============================  =========================================
DISC_CENTRE_NO_REFRACTION      0 (geometric; "Hindu" rising)
CENTRE_REFRACTED               -34' (standard refraction, USNO)
UPPER_LIMB_REFRACTED           -50' (34' refraction + 16' semi-diameter)
=============================  =========================================

With :attr:`~.settings.HorizonDip.GEOMETRIC` the geometric dip of the horizon
for the observer's elevation is subtracted as well.

(A) Altitudes are topocentric, of the Sun's centre, without refraction
(:func:`quick_astro_engine.astronomy.events.sun_altitude`); for altitude 0
this agrees with Skyfield's ``find_risings(horizon_degrees=0.0)`` to within
0.05 s (tests/test_events.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, tzinfo

from ..astronomy.backend import AstronomyBackend
from ..astronomy.events import (
    MEAN_SOLAR_SEMIDIAMETER_DEG,
    STANDARD_REFRACTION_DEG,
    find_altitude_crossings,
    geometric_dip_deg,
    predict_rise_set,
    refine_altitude_crossing,
)
from .settings import HorizonDip, SunriseDefinition


class SunNeverRisesOrSetsError(ValueError):
    """The Sun does not rise or does not set on the requested date (polar day/night)."""


def horizon_altitude(
    definition: SunriseDefinition, dip: HorizonDip = HorizonDip.NONE, elevation_m: float = 0.0
) -> float:
    """(T/A) Altitude (degrees) of the Sun's centre at which rise/set is counted."""
    base = {
        SunriseDefinition.DISC_CENTRE_NO_REFRACTION: 0.0,
        SunriseDefinition.CENTRE_REFRACTED: -STANDARD_REFRACTION_DEG,
        SunriseDefinition.UPPER_LIMB_REFRACTED: -(
            STANDARD_REFRACTION_DEG + MEAN_SOLAR_SEMIDIAMETER_DEG
        ),
    }[definition]
    if dip is HorizonDip.GEOMETRIC:
        base -= geometric_dip_deg(elevation_m)
    return base


@dataclass(frozen=True, slots=True)
class DayTimes:
    """Sunrise of a civil date, the following sunset and the next sunrise (UTC)."""

    date: date
    sunrise: datetime
    sunset: datetime
    next_sunrise: datetime

    @property
    def day_length(self) -> timedelta:  # dinamana
        return self.sunset - self.sunrise

    @property
    def night_length(self) -> timedelta:  # ratrimana
        return self.next_sunrise - self.sunset


def local_midnight(day: date, zone: tzinfo) -> datetime:
    """Start of the civil date ``day`` in ``zone`` (aware datetime)."""
    return datetime.combine(day, time(0, 0)).replace(tzinfo=zone)


def day_times(
    backend: AstronomyBackend,
    day: date,
    zone: tzinfo,
    latitude: float,
    longitude: float,
    altitude_deg: float,
) -> DayTimes:
    """(A) First sunrise on local date ``day``, then the next sunset and sunrise.

    Fast path: predict each event from the semi-diurnal arc and refine it
    locally.  If any prediction or refinement fails (high latitudes, unusual
    zone offsets), fall back to a 1-hour grid search over 36-84 h, which
    also decides whether the Sun rises and sets at all.

    Raises :class:`SunNeverRisesOrSetsError` when there is no sunrise on that
    date or no sunset/sunrise within the following 36 hours.
    """
    fast = _fast_day_times(backend, day, zone, latitude, longitude, altitude_deg)
    if fast is not None:
        return fast
    return _grid_day_times(backend, day, zone, latitude, longitude, altitude_deg)


def _fast_day_times(
    backend: AstronomyBackend,
    day: date,
    zone: tzinfo,
    latitude: float,
    longitude: float,
    altitude_deg: float,
) -> DayTimes | None:
    out = []
    for offset in (0, 1):
        d = day + timedelta(days=offset)
        # Local apparent noon is near 12:00 UTC - longitude / 15 h.
        noon = datetime.combine(d, time(12, 0)).replace(tzinfo=UTC) - timedelta(
            hours=longitude / 15.0
        )
        pred = predict_rise_set(backend, noon, latitude, longitude, altitude_deg)
        if pred is None:
            return None
        out.append(pred)
    rise = refine_altitude_crossing(backend, out[0][0], latitude, longitude, altitude_deg, True)
    sset = refine_altitude_crossing(backend, out[0][1], latitude, longitude, altitude_deg, False)
    nrise = refine_altitude_crossing(backend, out[1][0], latitude, longitude, altitude_deg, True)
    if rise is None or sset is None or nrise is None:
        return None
    if not (rise < sset < nrise) or rise.astimezone(zone).date() != day:
        return None
    if nrise.astimezone(zone).date() != day + timedelta(days=1):
        return None
    return DayTimes(day, rise, sset, nrise)


def _grid_day_times(
    backend: AstronomyBackend,
    day: date,
    zone: tzinfo,
    latitude: float,
    longitude: float,
    altitude_deg: float,
) -> DayTimes:
    start = local_midnight(day, zone)
    day_end = local_midnight(day + timedelta(days=1), zone)
    # Normally everything lies within 36 h of local midnight; search further
    # only when it does not (high latitudes, odd zone offsets).
    events = find_altitude_crossings(
        backend, start, day_end + timedelta(hours=12), latitude, longitude, altitude_deg
    )
    if sum(1 for _, rising in events if rising) < 2 or len(events) < 3:
        events = find_altitude_crossings(
            backend, start, day_end + timedelta(hours=60), latitude, longitude, altitude_deg
        )
    rises = [t for t, rising in events if rising and t < day_end]
    if not rises:
        raise SunNeverRisesOrSetsError(
            f"The Sun does not rise on {day.isoformat()} at latitude {latitude:.4f} "
            f"(altitude {altitude_deg:+.4f} deg is never crossed upward that day); "
            "a sunrise-based Panchangam is undefined there (polar day or night)."
        )
    sunrise = rises[0]
    sets = [
        t for t, rising in events if not rising and sunrise < t <= sunrise + timedelta(hours=36)
    ]
    if not sets:
        raise SunNeverRisesOrSetsError(
            f"The Sun does not set within 36 h after sunrise on {day.isoformat()} "
            f"at latitude {latitude:.4f} (polar day)."
        )
    sunset = sets[0]
    nexts = [t for t, rising in events if rising and sunset < t <= sunset + timedelta(hours=36)]
    if not nexts:
        raise SunNeverRisesOrSetsError(
            f"The Sun does not rise again within 36 h after sunset on {day.isoformat()} "
            f"at latitude {latitude:.4f} (polar night)."
        )
    return DayTimes(day, sunrise, sunset, nexts[0])
