"""Generic event search: when does an angle of time reach a value?

(M) Every Panchangam boundary (tithi, nakshatra, yoga, karana, sankranti,
new and full moon) and every sunrise/sunset is the root of a smooth function
of time.  This module finds such roots:

1. sample the function on a grid fine enough that it changes by less than
   180 degrees (for angles) between samples;
2. *unwrap* the samples (add or subtract 360 degrees so consecutive values
   differ by less than 180) to see which targets are crossed in each step;
3. refine each bracketed crossing with the Illinois variant of regula falsi,
   a bracketing method that cannot escape the bracket and converges
   superlinearly (Dowell & Jarratt 1971, BIT 11, 168), to well below 1 s.

The functions take and return timezone-aware ``datetime`` objects in UTC;
internally time is POSIX seconds (float), which keeps sub-millisecond
resolution for the dates the ephemeris covers.  Leap seconds are irrelevant
here: the backend converts each ``datetime`` (UTC) to TT itself.

Sun-specific helpers (:func:`sun_altitude`, :func:`find_altitude_crossings`)
use only :class:`~.backend.AstronomyBackend` methods, so any backend works.

Limits (documented, not hidden): a grid search cannot see two crossings that
both fall inside one grid step.  Callers choose the step from the function's
maximum rate (defaults below are safe for the Sun and the Moon).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from ..constants import Body
from .backend import AstronomyBackend

AngleFunction = Callable[[datetime], float]
"""A function of a UTC instant returning an angle in degrees."""

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)

#: Default tolerance of refined instants.
DEFAULT_TOLERANCE = timedelta(milliseconds=50)


def _to_seconds(moment: datetime) -> float:
    if moment.tzinfo is None:
        raise ValueError("instants must be timezone-aware")
    return (moment - _EPOCH).total_seconds()


def _to_datetime(seconds: float) -> datetime:
    return _EPOCH + timedelta(seconds=seconds)


def wrap180(angle: float) -> float:
    """(M) Reduce an angle to [-180, 180)."""
    return (angle + 180.0) % 360.0 - 180.0


@dataclass(frozen=True, slots=True)
class Crossing:
    """One instant at which ``f`` passed through a target value."""

    instant: datetime  # UTC
    target: float  # degrees, as given (or the boundary value for step functions)
    increasing: bool  # True if f was increasing through the target


@dataclass(frozen=True, slots=True)
class Boundary:
    """An instant at which ``floor(f / span)`` changed (a step-function edge)."""

    instant: datetime  # UTC
    index_before: int  # floor(f / span) mod parts just before the instant
    index_after: int  # ... and just after


# -- root refinement ------------------------------------------------------------


def _refine(
    g: Callable[[float], float],
    a: float,
    b: float,
    ga: float,
    gb: float,
    tolerance_s: float,
    max_iter: int = 60,
) -> float:
    """(M) Root of ``g`` in [a, b] given a sign change, Illinois regula falsi.

    Stops when the bracket is shorter than ``tolerance_s`` seconds, when two
    successive estimates differ by less than ``tolerance_s / 10`` (the
    method is superlinear, so the error is then far below the tolerance),
    or when ``g`` is exactly zero.  Every estimate stays inside the bracket;
    a step that would leave it is replaced by bisection.
    """
    if ga == 0.0:
        return a
    if gb == 0.0:
        return b
    if (ga > 0) == (gb > 0):
        raise ValueError("root is not bracketed")
    side = 0
    previous = math.inf
    c = 0.5 * (a + b)
    for _ in range(max_iter):
        if b - a <= tolerance_s:
            break
        c = (a * gb - b * ga) / (gb - ga)
        if not a < c < b:
            c = 0.5 * (a + b)
        gc = g(c)
        if gc == 0.0 or abs(c - previous) < tolerance_s / 10.0:
            return c
        previous = c
        if (gc > 0) == (gb > 0):
            b, gb = c, gc
            if side == -1:
                ga *= 0.5
            side = -1
        else:
            a, ga = c, gc
            if side == 1:
                gb *= 0.5
            side = 1
    return c if a <= c <= b else 0.5 * (a + b)


def _grid(start: float, end: float, step: float) -> list[float]:
    if end <= start:
        raise ValueError("end must be after start")
    if step <= 0:
        raise ValueError("step must be positive")
    n = max(1, math.ceil((end - start) / step))
    return [start + (end - start) * i / n for i in range(n + 1)]


def _unwrapped_samples(f: AngleFunction, times: list[float]) -> list[float]:
    values: list[float] = []
    for t in times:
        v = f(_to_datetime(t))
        if values:
            v = values[-1] + wrap180(v - values[-1])
        values.append(v)
    return values


# -- public search functions ----------------------------------------------------


def find_crossings(
    f: AngleFunction,
    start: datetime,
    end: datetime,
    target_deg: float,
    step: timedelta = timedelta(hours=6),
    tolerance: timedelta = DEFAULT_TOLERANCE,
) -> list[Crossing]:
    """(M) All instants in [start, end] at which the angle ``f`` equals ``target_deg`` (mod 360).

    ``step`` must be short enough that ``f`` changes by less than 180 degrees
    and crosses the target at most once per step.
    """
    t0, t1 = _to_seconds(start), _to_seconds(end)
    times = _grid(t0, t1, step.total_seconds())
    u = _unwrapped_samples(f, times)
    tol = tolerance.total_seconds()
    out: list[Crossing] = []
    for i in range(len(times) - 1):
        lo, hi = sorted((u[i], u[i + 1]))
        # Integers m such that target + 360 m lies in (lo, hi] (or exactly at the start).
        m_first = math.ceil((lo - target_deg) / 360.0)
        m_last = math.floor((hi - target_deg) / 360.0)
        for m in range(m_first, m_last + 1):
            level = target_deg + 360.0 * m
            if level == u[i] and i > 0:
                continue  # already reported as the end of the previous step
            out.append(_solve_level(f, times[i], times[i + 1], u[i], u[i + 1], level, tol))
    return out


def _solve_level(
    f: AngleFunction,
    a: float,
    b: float,
    ua: float,
    ub: float,
    level: float,
    tol: float,
) -> Crossing:
    target = level % 360.0

    def g(t: float) -> float:
        # Continuous near the root because |f - level| < 180 within one step.
        return wrap180(f(_to_datetime(t)) - target)

    ga, gb = ua - level, ub - level
    root = _refine(g, a, b, ga, gb, tol)
    return Crossing(instant=_to_datetime(root), target=target, increasing=ub > ua)


def find_boundaries(
    f: AngleFunction,
    start: datetime,
    end: datetime,
    span_deg: float,
    step: timedelta = timedelta(hours=6),
    tolerance: timedelta = DEFAULT_TOLERANCE,
) -> list[Boundary]:
    """(M) Instants in (start, end] where ``floor(f / span_deg)`` changes.

    ``f`` is an angle in degrees; the index is taken modulo ``360 / span_deg``
    (which should be an integer, e.g. 12 deg tithis -> 30 parts).  Works for
    decreasing functions too.  Boundary values are computed by multiplying
    before dividing (``m * 360 / parts``) so they are exact where possible.
    """
    parts = round(360.0 / span_deg)
    if not math.isclose(parts * span_deg, 360.0, rel_tol=1e-12):
        raise ValueError("span_deg must divide 360 exactly")
    t0, t1 = _to_seconds(start), _to_seconds(end)
    times = _grid(t0, t1, step.total_seconds())
    u = _unwrapped_samples(f, times)
    tol = tolerance.total_seconds()
    out: list[Boundary] = []
    for i in range(len(times) - 1):
        k0 = math.floor(u[i] * parts / 360.0)
        k1 = math.floor(u[i + 1] * parts / 360.0)
        if k1 == k0:
            continue
        if k1 > k0:  # increasing: boundaries k0+1 .. k1
            levels = range(k0 + 1, k1 + 1)
        else:  # decreasing: boundaries k0 .. k1+1 (crossing downward)
            levels = range(k0, k1, -1)
        for m in levels:
            level = m * 360.0 / parts
            c = _solve_level(f, times[i], times[i + 1], u[i], u[i + 1], level, tol)
            if k1 > k0:
                before, after = (m - 1) % parts, m % parts
            else:
                before, after = m % parts, (m - 1) % parts
            out.append(Boundary(instant=c.instant, index_before=before, index_after=after))
    return out


def _bracket_walk(
    g: Callable[[float], float],
    guess: float,
    step: float,
    lo_limit: float,
    hi_limit: float,
    max_steps: int,
) -> tuple[float, float, float, float] | None:
    """Walk from ``guess`` in ``step`` increments until an *increasing* ``g`` changes sign.

    g > 0 means the root is earlier, so the walk goes backwards; g < 0 means
    later.  Returns (a, b, g(a), g(b)) with a <= b, or None if a limit is
    reached first.
    """
    t = min(max(guess, lo_limit), hi_limit)
    gt = g(t)
    if gt == 0.0:
        return t, t, 0.0, 0.0
    direction = -1.0 if gt > 0 else 1.0
    for _ in range(max_steps):
        u = min(max(t + direction * step, lo_limit), hi_limit)
        if u == t:
            return None
        gu = g(u)
        if (gu > 0) != (gt > 0) or gu == 0.0:
            return (t, u, gt, gu) if t < u else (u, t, gu, gt)
        t, gt = u, gu
    return None


def _bracket_increasing(
    f: AngleFunction,
    target_deg: float,
    guess: float,
    step: float,
    lo_limit: float,
    hi_limit: float,
    max_steps: int,
) -> tuple[float, float, float, float] | None:
    """Bracket the crossing of an increasing angle ``f`` through ``target_deg``."""

    def g(t: float) -> float:
        return wrap180(f(_to_datetime(t)) - target_deg)

    return _bracket_walk(g, guess, step, lo_limit, hi_limit, max_steps)


def _monotone_crossing(
    f: AngleFunction,
    target_deg: float,
    guess: datetime,
    lo_limit: datetime,
    hi_limit: datetime,
    step: timedelta,
    tolerance: timedelta,
) -> datetime | None:
    lo, hi = _to_seconds(lo_limit), _to_seconds(hi_limit)
    found = _bracket_increasing(
        f,
        target_deg,
        _to_seconds(guess),
        step.total_seconds(),
        lo,
        hi,
        max_steps=int((hi - lo) / step.total_seconds()) + 2,
    )
    if found is None:
        return None
    a, b, ga, gb = found
    if a == b:
        return _to_datetime(a)

    def g(t: float) -> float:
        return wrap180(f(_to_datetime(t)) - target_deg)

    return _to_datetime(_refine(g, a, b, ga, gb, tolerance.total_seconds()))


def previous_crossing(
    f: AngleFunction,
    before: datetime,
    target_deg: float,
    rate_deg_per_day: float,
    window: timedelta = timedelta(days=2),
    step: timedelta = timedelta(hours=6),
    tolerance: timedelta = DEFAULT_TOLERANCE,
) -> datetime:
    """(M) Latest instant <= ``before`` at which an *increasing* angle ``f`` equals the target.

    ``rate_deg_per_day`` is a typical (mean) rate used only to predict the
    instant; from the prediction the search walks in ``step`` increments
    until the target is bracketed, within ``window`` beyond the prediction
    (``f`` must not move by 180 deg or more in one step).
    """
    gap = (f(before) - target_deg) % 360.0
    guess = before - timedelta(days=gap / rate_deg_per_day)
    lo = guess - window
    found = _monotone_crossing(f, target_deg, guess, lo, before, step, tolerance)
    if found is None:
        raise ValueError("no crossing found; check rate_deg_per_day and window")
    return found


def next_crossing(
    f: AngleFunction,
    after: datetime,
    target_deg: float,
    rate_deg_per_day: float,
    window: timedelta = timedelta(days=2),
    step: timedelta = timedelta(hours=6),
    tolerance: timedelta = DEFAULT_TOLERANCE,
) -> datetime:
    """(M) Earliest instant >= ``after`` at which an *increasing* angle ``f`` equals the target."""
    gap = (target_deg - f(after)) % 360.0
    guess = after + timedelta(days=gap / rate_deg_per_day)
    hi = guess + window
    found = _monotone_crossing(f, target_deg, guess, after, hi, step, tolerance)
    if found is None:
        raise ValueError("no crossing found; check rate_deg_per_day and window")
    return found


# -- Sun and Moon -----------------------------------------------------------------

#: (A) Mean synodic month 29.530589 d (Meeus, Astronomical Algorithms, ch. 49),
#: so the elongation grows on average by 360 / 29.530589 deg per day.
MEAN_ELONGATION_RATE = 360.0 / 29.530589


def elongation(backend: AstronomyBackend, moment: datetime) -> float:
    """(A) Moon minus Sun apparent geocentric ecliptic longitude, [0, 360).

    Independent of ayanamsa and of the equinox used, since both bodies are
    referred to the same frame.
    """
    sun = backend.body(moment, Body.SUN).longitude
    moon = backend.body(moment, Body.MOON).longitude
    return (moon - sun) % 360.0


def find_elongation(
    backend: AstronomyBackend, start: datetime, end: datetime, target_deg: float
) -> list[datetime]:
    """(A) Instants in [start, end] at which the Moon-Sun elongation equals ``target_deg``.

    The elongation always increases (10-16 deg/day), so a 12 h grid is safe.
    """
    return [
        c.instant
        for c in find_crossings(
            lambda t: elongation(backend, t), start, end, target_deg, timedelta(hours=12)
        )
        if c.increasing
    ]


def new_moons(backend: AstronomyBackend, start: datetime, end: datetime) -> list[datetime]:
    """(A) Conjunctions (elongation 0) in [start, end]."""
    return find_elongation(backend, start, end, 0.0)


def full_moons(backend: AstronomyBackend, start: datetime, end: datetime) -> list[datetime]:
    """(A) Oppositions (elongation 180) in [start, end]."""
    return find_elongation(backend, start, end, 180.0)


def previous_new_moon(backend: AstronomyBackend, before: datetime) -> datetime:
    """(A) Latest conjunction at or before ``before``."""
    return previous_crossing(
        lambda t: elongation(backend, t), before, 0.0, MEAN_ELONGATION_RATE, step=timedelta(hours=8)
    )


def next_new_moon(backend: AstronomyBackend, after: datetime) -> datetime:
    """(A) Earliest conjunction after ``after``."""
    return next_crossing(
        lambda t: elongation(backend, t), after, 0.0, MEAN_ELONGATION_RATE, step=timedelta(hours=8)
    )


# -- Sun altitude, rise and set ------------------------------------------------------

#: (A) Standard horizontal refraction at the horizon, 34 arcmin (USNO,
#: https://aa.usno.navy.mil/faq/RST_defs).
STANDARD_REFRACTION_DEG = 34.0 / 60.0
#: (A) Mean solar semi-diameter used for rise/set, 16 arcmin (USNO, same page).
MEAN_SOLAR_SEMIDIAMETER_DEG = 16.0 / 60.0
#: (A) Solar parallax 8.794148 arcsec (IAU 2009 System of Astronomical Constants).
SOLAR_PARALLAX_ARCSEC = 8.794148
#: (A) Mean Earth radius (IUGG), metres; used only for the dip of the horizon.
EARTH_RADIUS_M = 6_371_000.0


def geometric_dip_deg(elevation_m: float) -> float:
    """(M) Geometric dip of the sea horizon for an observer ``elevation_m`` above it.

    dip = arccos(R / (R + h)).  No terrestrial refraction is applied (its
    coefficient is a convention, docs/research/02 sec. 9 item 7).
    """
    if elevation_m <= 0.0:
        return 0.0
    return math.degrees(math.acos(EARTH_RADIUS_M / (EARTH_RADIUS_M + elevation_m)))


def sun_altitude(
    backend: AstronomyBackend, moment: datetime, latitude: float, longitude: float
) -> float:
    """(A) Topocentric altitude of the Sun's centre in degrees, *without* refraction.

    Apparent geocentric ecliptic coordinates of date -> true equator of date
    (true obliquity) -> hour angle from Greenwich apparent sidereal time ->
    altitude, then minus the parallax in altitude
    ``p = P cos(alt)`` with horizontal parallax ``P = 8.794148"/r`` (IAU 2009
    solar parallax; r in au).  ``latitude`` is geodetic.  Diurnal aberration
    (<= 0.3 arcsec) and the observer's height (<= 0.01 arcsec of parallax)
    are ignored.  The Sun's ecliptic latitude is kept.
    """
    pos = backend.body(moment, Body.SUN)
    eo = backend.earth_orientation(moment)
    lam, beta = math.radians(pos.longitude), math.radians(pos.latitude)
    eps = math.radians(eo.true_obliquity)
    sin_dec = math.sin(beta) * math.cos(eps) + math.cos(beta) * math.sin(eps) * math.sin(lam)
    dec = math.asin(max(-1.0, min(1.0, sin_dec)))
    ra = math.atan2(math.sin(lam) * math.cos(eps) - math.tan(beta) * math.sin(eps), math.cos(lam))
    hour_angle = math.radians(eo.gast_hours * 15.0 + longitude) - ra
    phi = math.radians(latitude)
    sin_alt = math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.cos(hour_angle)
    alt = math.asin(max(-1.0, min(1.0, sin_alt)))
    parallax = math.radians(SOLAR_PARALLAX_ARCSEC / 3600.0) / pos.distance_au
    return math.degrees(alt - parallax * math.cos(alt))


def find_altitude_crossings(
    backend: AstronomyBackend,
    start: datetime,
    end: datetime,
    latitude: float,
    longitude: float,
    altitude_deg: float = 0.0,
    step: timedelta = timedelta(hours=1),
    tolerance: timedelta = DEFAULT_TOLERANCE,
) -> list[tuple[datetime, bool]]:
    """(A) Instants when the Sun's centre (no refraction) crosses ``altitude_deg``.

    Returns ``(instant, rising)`` pairs in time order; ``rising`` is True
    when the altitude increases through the target.  To model refraction,
    the semi-diameter or the dip of the horizon, lower ``altitude_deg``
    accordingly (e.g. -50 arcmin for the USNO upper-limb sunrise).
    A 1 h grid resolves every rise and set except grazing ones within
    about an hour of each other (only near the polar circles).
    """
    t0, t1 = _to_seconds(start), _to_seconds(end)
    times = _grid(t0, t1, step.total_seconds())

    def g(t: float) -> float:
        return sun_altitude(backend, _to_datetime(t), latitude, longitude) - altitude_deg

    values = [g(t) for t in times]
    tol = tolerance.total_seconds()
    out: list[tuple[datetime, bool]] = []
    for i in range(len(times) - 1):
        ga, gb = values[i], values[i + 1]
        if ga == 0.0 and i > 0:
            continue
        if (ga < 0.0 <= gb) or (gb < 0.0 <= ga) or ga == 0.0:
            if ga == gb:
                continue
            root = _refine(g, times[i], times[i + 1], ga, gb, tol)
            out.append((_to_datetime(root), gb > ga))
    return out


def _hour_angle_and_declination(
    backend: AstronomyBackend, moment: datetime, longitude: float
) -> tuple[float, float]:
    """Local hour angle in [-180, 180) and declination of the Sun, degrees (geocentric)."""
    pos = backend.body(moment, Body.SUN)
    eo = backend.earth_orientation(moment)
    lam, beta = math.radians(pos.longitude), math.radians(pos.latitude)
    eps = math.radians(eo.true_obliquity)
    sin_dec = math.sin(beta) * math.cos(eps) + math.cos(beta) * math.sin(eps) * math.sin(lam)
    ra = math.degrees(
        math.atan2(math.sin(lam) * math.cos(eps) - math.tan(beta) * math.sin(eps), math.cos(lam))
    )
    return wrap180(eo.gast_hours * 15.0 + longitude - ra), math.degrees(math.asin(sin_dec))


def predict_rise_set(
    backend: AstronomyBackend,
    near: datetime,
    latitude: float,
    longitude: float,
    altitude_deg: float = 0.0,
) -> tuple[datetime, datetime] | None:
    """(A) Approximate rise and set around the solar transit nearest ``near``.

    Classical semi-diurnal-arc estimate (Meeus, *Astronomical Algorithms*,
    ch. 15): transit when the hour angle is 0 (the Earth turns ~360.9856 deg
    per day relative to the stars, ~360 relative to the Sun), and
    cos H0 = (sin h0 - sin phi sin dec) / (cos phi cos dec).  Accurate to a
    few minutes; returns None when |cos H0| > 0.98 (Sun near the horizon all
    day), where callers must use the robust grid search instead.
    """
    ha, _ = _hour_angle_and_declination(backend, near, longitude)
    transit = near - timedelta(days=ha / 360.0)
    ha, dec = _hour_angle_and_declination(backend, transit, longitude)
    transit -= timedelta(days=ha / 360.0)
    phi, d = math.radians(latitude), math.radians(dec)
    cos_h0 = (math.sin(math.radians(altitude_deg)) - math.sin(phi) * math.sin(d)) / (
        math.cos(phi) * math.cos(d)
    )
    if abs(cos_h0) > 0.98:
        return None
    semi = timedelta(days=math.degrees(math.acos(cos_h0)) / 360.0)
    return transit - semi, transit + semi


def refine_altitude_crossing(
    backend: AstronomyBackend,
    guess: datetime,
    latitude: float,
    longitude: float,
    altitude_deg: float,
    rising: bool,
    window: timedelta = timedelta(hours=1),
    step: timedelta = timedelta(minutes=10),
    tolerance: timedelta = DEFAULT_TOLERANCE,
) -> datetime | None:
    """(A) Exact rise (``rising``) or set within ``window`` of a predicted instant.

    Returns None if the Sun's centre does not cross ``altitude_deg`` in the
    expected direction within the window.
    """
    sign = 1.0 if rising else -1.0

    def g(t: float) -> float:
        alt = sun_altitude(backend, _to_datetime(t), latitude, longitude)
        return sign * (alt - altitude_deg)

    t0 = _to_seconds(guess)
    w = window.total_seconds()
    found = _bracket_walk(
        g, t0, step.total_seconds(), t0 - w, t0 + w, int(w / step.total_seconds()) + 2
    )
    if found is None:
        return None
    a, b, ga, gb = found
    if a == b:
        return _to_datetime(a)
    return _to_datetime(_refine(g, a, b, ga, gb, tolerance.total_seconds()))
