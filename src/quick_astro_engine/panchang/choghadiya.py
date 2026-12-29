"""Choghadiya: eight day and eight night segments (T/M).

(M) The day (sunrise to sunset, length D) and the night (sunset to the next
sunrise, length N) are each divided into eight equal parts, D/8 and N/8
(one choghadiya is nominally four ghatis).  Sunrise is the one chosen in
:class:`~.settings.PanchangSettings` (``sunrise`` and ``horizon_dip``), so
the segments line up with :func:`~.core.panchangam`'s sunrise and sunset.

(T) Names, from docs/research/02_ayanamsa_panchangam_houses.md sec. 6.1
(source DRIK-CH, https://www.drikpanchang.com/tutorials/muhurat/daily/choghadiya-muhurat.html,
and the PyJHora constant tables used only as a secondary check):

* each choghadiya is ruled by a planet: Udveg (Sun), Char (Venus),
  Labh (Mercury), Amrit (Moon), Kaal (Saturn), Shubh (Jupiter), Rog (Mars);
* **day**: the first segment belongs to the weekday lord and the rest follow
  the cycle Udveg -> Char -> Labh -> Amrit -> Kaal -> Shubh -> Rog; the 8th
  segment repeats the 1st (so Sunday's day starts and ends with Udveg);
* **night**: the first segment belongs to the lord of the 5th weekday counted
  from the day's own (the same "lord of the 5th" rule as BPHS 3.66-69 for the
  night portions), and the rest follow the cycle
  Shubh -> Amrit -> Char -> Rog -> Kaal -> Labh -> Udveg (Sunday night:
  Shubh, Amrit, Char, Rog, Kaal, Labh, Udveg, Shubh); the 8th repeats the 1st.

Both cycles are tabulated below exactly as the research note gives them;
their planetary pattern (day: weekday index + 5 each step, i.e. the
descending "hora" order; night: + 4 each step) is checked in the tests.

(T) Nature: Amrit, Shubh, Labh good; Char neutral (commonly "good for
travel"); Udveg, Kaal, Rog bad.  UNVERIFIED: widely published (DRIK-CH and
many almanac sites) but not recorded in the research note, and the
WebSearch check for this change returned page titles only, no text.

The vara follows the Vedic day: the night segments belong to the weekday of
the preceding sunrise even after civil midnight.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, tzinfo
from enum import Enum

from ..astronomy.backend import AstronomyBackend
from ..constants import Body
from .core import _get_backend, _zone
from .muhurta import WEEKDAY_LORDS, portion
from .settings import PanchangSettings
from .sun import day_times, horizon_altitude


class Choghadiya(str, Enum):
    """(T) Choghadiya names (Hindi/Gujarati spelling as on DRIK-CH)."""

    UDVEG = "Udveg"
    CHAR = "Char"  # also written Chal
    LABH = "Labh"
    AMRIT = "Amrit"
    KAAL = "Kaal"
    SHUBH = "Shubh"
    ROG = "Rog"


class ChoghadiyaNature(str, Enum):
    GOOD = "good"
    NEUTRAL = "neutral"
    BAD = "bad"


#: (T) Ruling planet of each choghadiya (research note 02 sec. 6.1).
CHOGHADIYA_LORD: dict[Choghadiya, Body] = {
    Choghadiya.UDVEG: Body.SUN,
    Choghadiya.CHAR: Body.VENUS,
    Choghadiya.LABH: Body.MERCURY,
    Choghadiya.AMRIT: Body.MOON,
    Choghadiya.KAAL: Body.SATURN,
    Choghadiya.SHUBH: Body.JUPITER,
    Choghadiya.ROG: Body.MARS,
}

#: (T) Day cycle (research note 02 sec. 6.1, DRIK-CH).
DAY_CYCLE: tuple[Choghadiya, ...] = (
    Choghadiya.UDVEG,
    Choghadiya.CHAR,
    Choghadiya.LABH,
    Choghadiya.AMRIT,
    Choghadiya.KAAL,
    Choghadiya.SHUBH,
    Choghadiya.ROG,
)

#: (T) Night cycle, Sunday night's order (research note 02 sec. 6.1, DRIK-CH).
NIGHT_CYCLE: tuple[Choghadiya, ...] = (
    Choghadiya.SHUBH,
    Choghadiya.AMRIT,
    Choghadiya.CHAR,
    Choghadiya.ROG,
    Choghadiya.KAAL,
    Choghadiya.LABH,
    Choghadiya.UDVEG,
)

#: (T) Nature of each choghadiya.  UNVERIFIED (see module docstring).
CHOGHADIYA_NATURE: dict[Choghadiya, ChoghadiyaNature] = {
    Choghadiya.AMRIT: ChoghadiyaNature.GOOD,
    Choghadiya.SHUBH: ChoghadiyaNature.GOOD,
    Choghadiya.LABH: ChoghadiyaNature.GOOD,
    Choghadiya.CHAR: ChoghadiyaNature.NEUTRAL,
    Choghadiya.UDVEG: ChoghadiyaNature.BAD,
    Choghadiya.KAAL: ChoghadiyaNature.BAD,
    Choghadiya.ROG: ChoghadiyaNature.BAD,
}

_BY_LORD = {lord: name for name, lord in CHOGHADIYA_LORD.items()}


def day_sequence(weekday: int) -> tuple[Choghadiya, ...]:
    """(T) The eight day choghadiyas for weekday ``weekday`` (0 = Sunday)."""
    first = DAY_CYCLE.index(_BY_LORD[WEEKDAY_LORDS[weekday % 7]])
    return tuple(DAY_CYCLE[(first + k) % 7] for k in range(8))


def night_sequence(weekday: int) -> tuple[Choghadiya, ...]:
    """(T) The eight night choghadiyas following the day of weekday ``weekday``.

    The first is ruled by the lord of the 5th weekday from the day's own.
    """
    lord = WEEKDAY_LORDS[(weekday + 4) % 7]
    first = NIGHT_CYCLE.index(_BY_LORD[lord])
    return tuple(NIGHT_CYCLE[(first + k) % 7] for k in range(8))


@dataclass(frozen=True, slots=True)
class ChoghadiyaSegment:
    number: int  # 1..8 within the day or the night
    name: Choghadiya
    lord: Body
    nature: ChoghadiyaNature
    night: bool
    start: datetime  # UTC
    end: datetime  # UTC

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


@dataclass(frozen=True, slots=True)
class ChoghadiyaDay:
    """Choghadiyas of one Vedic day (sunrise of ``date`` to the next sunrise)."""

    date: date
    weekday: int  # 0 = Sunday
    latitude: float
    longitude: float
    zone: tzinfo
    settings: PanchangSettings
    sunrise: datetime
    sunset: datetime
    next_sunrise: datetime
    day: tuple[ChoghadiyaSegment, ...]
    night: tuple[ChoghadiyaSegment, ...]

    @property
    def segments(self) -> tuple[ChoghadiyaSegment, ...]:
        """All 16 segments in time order."""
        return self.day + self.night

    def at(self, moment: datetime) -> ChoghadiyaSegment | None:
        """The segment containing ``moment`` (start inclusive), or None outside the day."""
        for seg in self.segments:
            if seg.start <= moment < seg.end:
                return seg
        return None

    def local(self, moment: datetime) -> datetime:
        return moment.astimezone(self.zone)


def segments_for(
    weekday: int, sunrise: datetime, sunset: datetime, next_sunrise: datetime
) -> tuple[tuple[ChoghadiyaSegment, ...], tuple[ChoghadiyaSegment, ...]]:
    """(T/M) Day and night segments from given sunrise, sunset and next sunrise."""
    if not sunrise < sunset < next_sunrise:
        raise ValueError("need sunrise < sunset < next_sunrise")

    def build(names, start, end, night):
        out = []
        for k, name in enumerate(names, start=1):
            s, e = portion(start, end, 8, k)
            lord, nature = CHOGHADIYA_LORD[name], CHOGHADIYA_NATURE[name]
            out.append(ChoghadiyaSegment(k, name, lord, nature, night, s, e))
        return tuple(out)

    day = build(day_sequence(weekday), sunrise, sunset, False)
    night = build(night_sequence(weekday), sunset, next_sunrise, True)
    return day, night


def choghadiya(
    day: date,
    latitude: float,
    longitude: float,
    timezone: str | None = None,
    utc_offset_hours: float | None = None,
    elevation_m: float = 0.0,
    settings: PanchangSettings | None = None,
    backend: AstronomyBackend | None = None,
) -> ChoghadiyaDay:
    """(T) Choghadiyas for the Vedic day beginning at the sunrise of civil date ``day``.

    Arguments as for :func:`~.core.panchangam`: exactly one of ``timezone``
    (IANA) or ``utc_offset_hours``; sunrise per ``settings.sunrise`` and
    ``settings.horizon_dip``.  Raises
    :class:`~.sun.SunNeverRisesOrSetsError` in polar day or night.
    """
    if not -90.0 < latitude < 90.0:
        raise ValueError("latitude must be strictly between -90 and 90")
    if not -180.0 <= longitude <= 180.0:
        raise ValueError("longitude must be between -180 and 180")
    if isinstance(day, datetime):
        day = day.date()
    settings = settings or PanchangSettings()
    zone = _zone(timezone, utc_offset_hours)
    be = _get_backend(backend)
    alt = horizon_altitude(settings.sunrise, settings.horizon_dip, elevation_m)
    t = day_times(be, day, zone, latitude, longitude, alt)
    weekday = (day.weekday() + 1) % 7  # Python Monday=0 -> Sunday=0
    day_segs, night_segs = segments_for(weekday, t.sunrise, t.sunset, t.next_sunrise)
    return ChoghadiyaDay(
        date=day,
        weekday=weekday,
        latitude=latitude,
        longitude=longitude,
        zone=zone,
        settings=settings,
        sunrise=t.sunrise,
        sunset=t.sunset,
        next_sunrise=t.next_sunrise,
        day=day_segs,
        night=night_segs,
    )


__all__ = [
    "CHOGHADIYA_LORD",
    "CHOGHADIYA_NATURE",
    "DAY_CYCLE",
    "NIGHT_CYCLE",
    "Choghadiya",
    "ChoghadiyaDay",
    "ChoghadiyaNature",
    "ChoghadiyaSegment",
    "choghadiya",
    "day_sequence",
    "night_sequence",
    "segments_for",
]
