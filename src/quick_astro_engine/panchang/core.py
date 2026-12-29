"""Daily Panchangam for a place: the public entry point (A/M/T).

:func:`panchangam` computes everything for the Vedic day that begins at the
sunrise of a civil date and ends at the next sunrise, following the Tamil
Thirukanitha reference (ADR 0006) with the options in
:class:`~.settings.PanchangSettings`.  All instants are timezone-aware UTC;
use :meth:`Panchangam.local` to show them in the place's zone.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, tzinfo
from datetime import timezone as fixed_offset
from zoneinfo import ZoneInfo

from ..astronomy.backend import AstronomyBackend
from ..astronomy.events import find_boundaries, next_crossing, previous_crossing
from ..constants import SIGNS, Body
from ..sidereal.nakshatra import SiderealPlacement, placement
from . import calendar as cal
from . import muhurta as mu
from . import names
from .elements import (
    RATE_MOON,
    NakshatraSpan,
    PadaSpan,
    Span,
    TithiSpan,
    karana_spans,
    nakshatra_and_pada_spans,
    tithi_spans,
    yoga_spans,
)
from .settings import MonthStartRule, PanchangSettings
from .sky import InterpolatedSky, Sky
from .sun import DayTimes, day_times, horizon_altitude, local_midnight


@dataclass(frozen=True, slots=True)
class Vara:
    index: int  # 0 = Sunday
    name: str
    sanskrit: str
    tamil: str
    lord: Body


@dataclass(frozen=True, slots=True)
class Panchangam:
    """Panchangam of one Vedic day (sunrise to next sunrise) at one place."""

    date: date  # civil date of the sunrise
    latitude: float
    longitude: float
    elevation_m: float
    zone: tzinfo
    settings: PanchangSettings
    ephemeris: str
    # Sun
    sunrise: datetime
    sunset: datetime
    next_sunrise: datetime
    # Five limbs
    vara: Vara
    tithis: tuple[TithiSpan, ...]
    nakshatras: tuple[NakshatraSpan, ...]
    padas: tuple[PadaSpan, ...]
    yogas: tuple[Span, ...]
    karanas: tuple[Span, ...]
    # Positions at sunrise
    ayanamsa_at_sunrise: float
    sun_at_sunrise: SiderealPlacement
    moon_at_sunrise: SiderealPlacement
    # Calendar
    tamil_date: cal.TamilDate
    samvatsara: cal.Samvatsara
    ayana: cal.Ayana
    ritu: cal.Ritu
    lunar_month: cal.LunarMonth
    sankrantis: tuple[cal.Sankranti, ...]  # within this Vedic day
    # Windows
    rahu_kalam: mu.Window
    yamagandam: mu.Window
    kuligai: mu.Window
    yamagandam_night: mu.Window
    kuligai_night: mu.Window
    abhijit: mu.Window
    durmuhurtam: tuple[mu.Window, ...]
    varjyam: tuple[mu.Window, ...]
    amrita_kalam: tuple[mu.Window, ...]
    horas: tuple[mu.Hora, ...]
    # Tamil daily items
    gowri: tuple[mu.GowriSegment, ...]
    nalla_neram: tuple[mu.Window, ...]
    soolam: mu.Soolam | None
    chandrashtamam: tuple[mu.Chandrashtamam, ...]
    tamil_yogam: tuple[mu.TamilYogam, ...]
    notes: tuple[str, ...] = field(default=())

    @property
    def day_length(self) -> timedelta:
        return self.sunset - self.sunrise

    @property
    def night_length(self) -> timedelta:
        return self.next_sunrise - self.sunset

    @property
    def tithi(self) -> TithiSpan:
        """Udaya tithi: the one current at sunrise."""
        return self.tithis[0]

    @property
    def nakshatra(self) -> NakshatraSpan:
        return self.nakshatras[0]

    @property
    def yoga(self) -> Span:
        return self.yogas[0]

    @property
    def karana(self) -> Span:
        return self.karanas[0]

    def local(self, moment: datetime) -> datetime:
        """An instant in the place's time zone."""
        return moment.astimezone(self.zone)


def _zone(timezone_name: str | None, utc_offset_hours: float | None) -> tzinfo:
    if (timezone_name is None) == (utc_offset_hours is None):
        raise ValueError("give exactly one of timezone or utc_offset_hours")
    if timezone_name is not None:
        return ZoneInfo(timezone_name)
    assert utc_offset_hours is not None
    if not -14 <= utc_offset_hours <= 14:
        raise ValueError("utc_offset_hours must be within -14..14")
    return fixed_offset(timedelta(hours=utc_offset_hours))


def _get_backend(backend: AstronomyBackend | None) -> AstronomyBackend:
    if backend is not None:
        return backend
    from ..astronomy.skyfield_backend import get_backend

    return get_backend()


def panchangam(
    day: date,
    latitude: float,
    longitude: float,
    timezone: str | None = None,
    utc_offset_hours: float | None = None,
    elevation_m: float = 0.0,
    settings: PanchangSettings | None = None,
    backend: AstronomyBackend | None = None,
) -> Panchangam:
    """Panchangam for the Vedic day beginning at the sunrise of civil date ``day``.

    ``timezone`` (IANA name) or ``utc_offset_hours`` fixes the civil date and
    the local clock; exactly one must be given.  Raises
    :class:`~.sun.SunNeverRisesOrSetsError` where the Sun does not rise or
    set (polar day or night).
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
    # The interpolated Sky needs the batch API; any other backend gets the
    # one-instant-at-a-time Sky (same answers, slower).
    sky = (InterpolatedSky if hasattr(be, "bodies_at") else Sky)(be, settings.ayanamsa)
    alt = horizon_altitude(settings.sunrise, settings.horizon_dip, elevation_m)

    cache: dict[date, DayTimes] = {}

    def times(d: date) -> DayTimes:
        if d not in cache:
            cache[d] = day_times(be, d, zone, latitude, longitude, alt)
        return cache[d]

    t = times(day)
    sunrise, sunset, next_sunrise = t.sunrise, t.sunset, t.next_sunrise

    weekday = (day.weekday() + 1) % 7  # Python Monday=0 -> Sunday=0
    vara = Vara(
        weekday,
        names.VARA_NAMES[weekday],
        names.VARA_SANSKRIT[weekday],
        names.VARA_TAMIL[weekday],
        mu.WEEKDAY_LORDS[weekday],
    )

    tithis = tithi_spans(sky.elongation, sunrise, next_sunrise)
    karanas = karana_spans(sky.elongation, sunrise, next_sunrise, settings.karana_order)
    nakshatras, padas = nakshatra_and_pada_spans(sky.moon_sidereal, sunrise, next_sunrise)
    yogas = yoga_spans(sky.yoga_sum, sunrise, next_sunrise)

    _, _, aya = sky.state(sunrise)
    sun_pl = placement(sky.sun_sidereal(sunrise))
    moon_pl = placement(sky.moon_sidereal(sunrise))

    # Calendar.
    rule = settings.month_start_rule

    def critical(d: date) -> datetime:
        if rule is MonthStartRule.SANKRANTI_BEFORE_SUNSET_SAME_DAY:
            return times(d).sunset
        if rule is MonthStartRule.SANKRANTI_BEFORE_MIDNIGHT_SAME_DAY:
            return local_midnight(d + timedelta(days=1), zone).astimezone(UTC)
        if rule is MonthStartRule.SANKRANTI_WITHIN_VEDIC_DAY:
            return times(d).next_sunrise
        td = times(d)
        return td.sunrise + (td.sunset - td.sunrise) * 3 / 5

    tdate = cal.tamil_date(sky, day, zone, critical, rule)
    year = cal.samvatsara(tdate, day)
    ayana = cal.ayana(sky, tdate, sunrise, settings.ayana_rule)
    ritu = cal.ritu(tdate)
    lunar = cal.lunar_month(sky, sunrise)
    sankrantis = tuple(cal.sankrantis_between(sky, sunrise, next_sunrise))

    # Windows.
    k = mu.kalam_windows(weekday, sunrise, sunset, next_sunrise)
    dur = mu.durmuhurtam(weekday, sunrise, sunset, next_sunrise, settings.durmuhurtam_table)
    varjyam, amrita = mu.varjyam_and_amrita(
        nakshatras, sunrise, next_sunrise, settings.varjyam_duration, settings.mula_varjyam_at_20
    )
    hora_list = mu.horas(weekday, sunrise, sunset, next_sunrise)

    tables = settings.tamil_tables
    gowri = mu.gowri(weekday, sunrise, sunset, next_sunrise, tables)
    nalla = mu.nalla_neram(settings.nalla_neram_rule, weekday, day, zone, gowri, tables)
    chandrashtamam = _chandrashtamam(sky, sunrise, next_sunrise)
    yogam = mu.tamil_yogam(weekday, nakshatras, sunrise, next_sunrise, tables)

    notes = []
    if tables.gowri_day is None:
        notes.append("Gowri table not supplied: Gowri and Gowri-based Nalla Neram are empty.")
    if tables.soolam is None:
        notes.append("Soolam table not supplied.")
    if tables.tamil_yogam is None:
        notes.append("Tamil yogam table not supplied.")
    notes.append("Amrita Kalam ghati table is single-source (UNVERIFIED).")
    notes.append(f"Tamil month day-start rule: {rule.value} (UNVERIFIED against the almanac).")

    return Panchangam(
        date=day,
        latitude=latitude,
        longitude=longitude,
        elevation_m=elevation_m,
        zone=zone,
        settings=settings,
        ephemeris=getattr(be, "name", type(be).__name__),
        sunrise=sunrise,
        sunset=sunset,
        next_sunrise=next_sunrise,
        vara=vara,
        tithis=tithis,
        nakshatras=nakshatras,
        padas=padas,
        yogas=yogas,
        karanas=karanas,
        ayanamsa_at_sunrise=aya,
        sun_at_sunrise=sun_pl,
        moon_at_sunrise=moon_pl,
        tamil_date=tdate,
        samvatsara=year,
        ayana=ayana,
        ritu=ritu,
        lunar_month=lunar,
        sankrantis=sankrantis,
        rahu_kalam=k["rahu_kalam"],
        yamagandam=k["yamagandam"],
        kuligai=k["kuligai"],
        yamagandam_night=k["yamagandam_night"],
        kuligai_night=k["kuligai_night"],
        abhijit=mu.abhijit(weekday, sunrise, sunset),
        durmuhurtam=dur,
        varjyam=varjyam,
        amrita_kalam=amrita,
        horas=hora_list,
        gowri=gowri,
        nalla_neram=nalla,
        soolam=mu.soolam(weekday, tables, sunrise),
        chandrashtamam=chandrashtamam,
        tamil_yogam=yogam,
        notes=tuple(notes),
    )


def _chandrashtamam(
    sky: Sky, sunrise: datetime, next_sunrise: datetime
) -> tuple[mu.Chandrashtamam, ...]:
    """(T) For each Moon sign during the day, the natal rasi having it in the 8th."""

    def sign(t: datetime) -> int:
        return min(math.floor(sky.moon_sidereal(t) * 12 / 360.0), 11)

    first = sign(sunrise)
    start = previous_crossing(
        sky.moon_sidereal,
        sunrise,
        first * 30.0,
        RATE_MOON,
        window=timedelta(days=1.5),
        step=timedelta(hours=6),
    )
    inside = [
        b
        for b in find_boundaries(sky.moon_sidereal, sunrise, next_sunrise, 30.0)
        if b.instant < next_sunrise
    ]
    last = inside[-1].index_after if inside else first
    end = next_crossing(
        sky.moon_sidereal,
        next_sunrise,
        ((last + 1) % 12) * 30.0,
        RATE_MOON,
        window=timedelta(days=1.5),
        step=timedelta(hours=6),
    )
    segments = []
    current, begin = first, start
    for b in inside:
        segments.append((current, begin, b.instant))
        current, begin = b.index_after, b.instant
    segments.append((current, begin, end))
    out = []
    for moon_sign, s, e in segments:
        r = mu.chandrashtamam_rasi(moon_sign)
        out.append(mu.Chandrashtamam(r, SIGNS[r], names.SIGNS_TAMIL[r], moon_sign, s, e))
    return tuple(out)
