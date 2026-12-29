"""Astronomical and calendar inputs of the strength calculations (A/M).

Everything the Shadbala and Bhava Bala formulas need that is not a plain
sidereal longitude is gathered once into :class:`StrengthInputs`: tropical
longitudes and latitudes, speeds, obliquity, local time from midnight,
sunrise/sunset and the Vedic day.  The component formulas in
:mod:`.shadbala` are pure functions of this object, so tests can build one
by hand (:func:`make_inputs`) without an ephemeris.

Sunrise and sunset come straight from the backend's ``sun_events`` (the
panchang layer is not imported).  The Vedic day runs from sunrise to the next
sunrise; its civil date is the local-mean-time date of that sunrise.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..astronomy.skyfield_backend import SkyfieldBackend, get_backend
from ..chart.birth import BirthData
from ..chart.rasi import RasiChart, rasi_chart
from ..constants import Body
from ..settings import Settings
from .mean_elements import ss_ahargana
from .settings import NathonnathaTime, StrengthSettings, SunriseDefinition

_JDN_OFFSET = 1721425  # JDN = date.toordinal() + 1721425 (0001-01-01 is JDN 1721426)


@dataclass(frozen=True, slots=True)
class StrengthInputs:
    """Inputs of the strength formulas.  Longitudes in degrees.

    ``sidereal`` and ``tropical`` hold the seven grahas and, when available,
    Rahu and Ketu (used only to judge Mercury's association).
    """

    sidereal: Mapping[Body, float]
    tropical: Mapping[Body, float]
    latitude: Mapping[Body, float]  # ecliptic latitude
    speed: Mapping[Body, float]  # deg/day in longitude
    ascendant: float  # sidereal
    midheaven: float  # sidereal
    ayanamsa: float
    true_obliquity: float  # deg (A)
    jd_tt: float
    jd_ut: float
    #: Hours from local midnight (0..24) in the clock of ``nathonnatha_time``.
    hours_from_midnight: float
    is_day: bool
    #: Fraction (0..1) of the current day (or night) already elapsed.
    day_fraction: float
    #: Hours elapsed since the sunrise that began the Vedic day.
    hours_since_sunrise: float
    #: Length of the Vedic day's daytime and of the night containing the
    #: birth (or following the day), in hours.
    day_length_hours: float
    night_length_hours: float
    #: Weekday of the Vedic day, 0 = Sunday.
    weekday: int
    #: Surya Siddhanta ahargana of the Vedic day (:func:`.mean_elements.ss_ahargana`).
    ahargana: int
    #: Minutes from the nearest sunrise or sunset (for the twilight window).
    minutes_from_sun_event: float
    sunrise_utc: datetime | None = None
    sunset_utc: datetime | None = None
    nathonnatha_time: NathonnathaTime = NathonnathaTime.APPARENT
    sunrise_definition: SunriseDefinition = SunriseDefinition.DISC_CENTRE_NO_REFRACTION


def declination(tropical_longitude: float, latitude: float, obliquity: float) -> float:
    """(M) Declination from ecliptic coordinates: sin d = sin b cos e + cos b sin e sin l."""
    lam, beta, eps = map(math.radians, (tropical_longitude, latitude, obliquity))
    s = math.sin(beta) * math.cos(eps) + math.cos(beta) * math.sin(eps) * math.sin(lam)
    return math.degrees(math.asin(max(-1.0, min(1.0, s))))


def right_ascension(tropical_longitude: float, latitude: float, obliquity: float) -> float:
    """(M) Right ascension (deg, 0..360) from ecliptic coordinates."""
    lam, beta, eps = map(math.radians, (tropical_longitude, latitude, obliquity))
    y = math.sin(lam) * math.cos(eps) - math.tan(beta) * math.sin(eps)
    return math.degrees(math.atan2(y, math.cos(lam))) % 360.0


def _horizon(defn: SunriseDefinition) -> float | None:
    # 0.0 = geometric centre, no refraction; None = Skyfield's Sun default
    # (upper limb with 34' refraction, centre at -50').
    return 0.0 if defn is SunriseDefinition.DISC_CENTRE_NO_REFRACTION else None


def _local_mean(moment: datetime, longitude: float) -> datetime:
    return moment + timedelta(hours=longitude / 15.0)


def strength_inputs(
    birth: BirthData,
    chart: RasiChart | None = None,
    settings: Settings | None = None,
    strength_settings: StrengthSettings | None = None,
    backend: SkyfieldBackend | None = None,
) -> StrengthInputs:
    """(A) Build :class:`StrengthInputs` for a birth.

    Raises ``ValueError`` where the Sun does not rise or set within a day of
    the birth (polar day or night): Tribhaga, Vara and Hora are undefined.
    """
    ss = strength_settings or StrengthSettings()
    be = backend or get_backend()
    ch = chart or rasi_chart(birth, settings, be)
    when = ch.moment_utc
    eo = be.earth_orientation(when)

    grahas = ch.grahas
    sidereal = {b: float(g.sidereal.longitude) for b, g in grahas.items()}
    tropical = {b: float(g.tropical_longitude) for b, g in grahas.items()}
    lat = {b: float(g.latitude) for b, g in grahas.items()}
    speed = {b: float(g.speed) for b, g in grahas.items()}

    # -- local time from midnight ---------------------------------------------
    if ss.nathonnatha_time is NathonnathaTime.APPARENT:
        ra = right_ascension(tropical[Body.SUN], lat[Body.SUN], eo.true_obliquity)
        last = (eo.gast_hours * 15.0 + birth.longitude) % 360.0
        hour_angle = (last - ra) % 360.0
        hours = (hour_angle / 15.0 + 12.0) % 24.0
    else:
        lm = _local_mean(when, birth.longitude)
        hours = lm.hour + lm.minute / 60.0 + (lm.second + lm.microsecond / 1e6) / 3600.0

    # -- sunrise / sunset ------------------------------------------------------
    events = be.sun_events(
        when - timedelta(hours=40),
        when + timedelta(hours=40),
        birth.latitude,
        birth.longitude,
        birth.elevation_m,
        _horizon(ss.sunrise),
    )
    before = [e for e in events if e[0] <= when]
    after = [e for e in events if e[0] > when]
    if not before or not after:
        raise ValueError("no sunrise/sunset near the birth (polar day or night)")
    last_t, last_is_rise = before[-1]
    next_t, next_is_rise = after[0]
    if last_is_rise == next_is_rise:
        raise ValueError("irregular sunrise/sunset sequence (polar latitude)")
    if last_is_rise:
        # Day birth: the Vedic day began at the last sunrise.
        sunrise, sunset = last_t, next_t
        is_day = True
        frac = (when - sunrise) / (sunset - sunrise)
        later_rises = [t for t, r in after if r]
        if not later_rises:
            raise ValueError("no following sunrise (polar latitude)")
        night = (later_rises[0] - sunset).total_seconds() / 3600.0
    else:
        # Night birth: the Vedic day began at the sunrise before the last sunset.
        sunset, next_rise = last_t, next_t
        earlier_rises = [t for t, r in before if r]
        if not earlier_rises:
            raise ValueError("no preceding sunrise (polar latitude)")
        sunrise = earlier_rises[-1]
        is_day = False
        frac = (when - sunset) / (next_rise - sunset)
        night = (next_rise - sunset).total_seconds() / 3600.0
    day_len = (sunset - sunrise).total_seconds() / 3600.0
    since_rise = (when - sunrise).total_seconds() / 3600.0
    nearest = min(abs((t - when).total_seconds()) for t, _ in events) / 60.0

    local_date = _local_mean(sunrise, birth.longitude).date()
    weekday = (local_date.weekday() + 1) % 7  # Python Monday=0 -> Sunday=0
    ahargana = ss_ahargana(local_date.toordinal() + _JDN_OFFSET)

    return StrengthInputs(
        sidereal=sidereal,
        tropical=tropical,
        latitude=lat,
        speed=speed,
        ascendant=float(ch.lagna.longitude),
        midheaven=float(ch.midheaven_sidereal),
        ayanamsa=float(ch.ayanamsa_deg),
        true_obliquity=eo.true_obliquity,
        jd_tt=ch.jd_tt,
        jd_ut=eo.jd_ut1,
        hours_from_midnight=hours,
        is_day=is_day,
        day_fraction=min(max(frac, 0.0), 1.0 - 1e-12),
        hours_since_sunrise=since_rise,
        day_length_hours=day_len,
        night_length_hours=night,
        weekday=weekday,
        ahargana=ahargana,
        minutes_from_sun_event=nearest,
        sunrise_utc=sunrise,
        sunset_utc=sunset,
        nathonnatha_time=ss.nathonnatha_time,
        sunrise_definition=ss.sunrise,
    )


def make_inputs(
    sidereal: Mapping[Body, float],
    *,
    ascendant: float,
    midheaven: float | None = None,
    ayanamsa: float = 24.0,
    latitude: Mapping[Body, float] | None = None,
    speed: Mapping[Body, float] | None = None,
    true_obliquity: float = 23.44,
    jd_tt: float = 2451545.0,
    hours_from_midnight: float = 12.0,
    is_day: bool = True,
    day_fraction: float = 0.5,
    hours_since_sunrise: float = 6.0,
    day_length_hours: float = 12.0,
    night_length_hours: float = 12.0,
    weekday: int = 0,
    ahargana: int | None = None,
    minutes_from_sun_event: float = 360.0,
) -> StrengthInputs:
    """(M) Hand-built :class:`StrengthInputs` for tests and what-if studies.

    ``midheaven`` defaults to ``ascendant - 90`` (an equator-like square
    chart).  Tropical longitudes are ``sidereal + ayanamsa``.  Missing
    latitudes are 0; missing speeds are 0.5 deg/day (they matter only for
    the speed-heuristic Cheshta).  ``ahargana`` defaults to ``weekday`` so
    that ``ahargana % 7 == weekday``.
    """
    lat = dict(latitude or {})
    spd = dict(speed or {})
    sid = {b: v % 360.0 for b, v in sidereal.items()}
    return StrengthInputs(
        sidereal=sid,
        tropical={b: (v + ayanamsa) % 360.0 for b, v in sid.items()},
        latitude={b: lat.get(b, 0.0) for b in sid},
        speed={b: spd.get(b, 0.5) for b in sid},
        ascendant=ascendant % 360.0,
        midheaven=(ascendant - 90.0) % 360.0 if midheaven is None else midheaven % 360.0,
        ayanamsa=ayanamsa,
        true_obliquity=true_obliquity,
        jd_tt=jd_tt,
        jd_ut=jd_tt,
        hours_from_midnight=hours_from_midnight,
        is_day=is_day,
        day_fraction=day_fraction,
        hours_since_sunrise=hours_since_sunrise,
        day_length_hours=day_length_hours,
        night_length_hours=night_length_hours,
        weekday=weekday,
        ahargana=(weekday if ahargana is None else ahargana),
        minutes_from_sun_event=minutes_from_sun_event,
    )
