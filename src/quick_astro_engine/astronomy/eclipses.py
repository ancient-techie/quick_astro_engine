"""Lunar and solar eclipses (A/M).

Lunar eclipses
--------------
(A) Delegated to Skyfield's ``skyfield.eclipselib.lunar_eclipses`` (Skyfield
>= 1.42, MIT), which follows the *Explanatory Supplement to the Astronomical
Almanac* (3rd ed.) sec. 11.2.3 and enlarges the Earth's shadow by Danjon's
rule (1 % of the Moon's horizontal parallax; NASA, "Enlargement of Earth's
Shadows", https://eclipse.gsfc.nasa.gov/LEcat5/shadow.html).  The instant
reported is the *greatest eclipse* (least angular distance between the Moon
and the shadow axis), with umbral and penumbral magnitudes.  NASA's Five
Millennium Canon of Lunar Eclipses uses Chauvenet's 2 % enlargement instead,
so its umbral magnitudes are larger by about 0.005-0.01.

Solar eclipses (global)
-----------------------
(A/M) For each new moon the Moon's shadow geometry is computed directly from
apparent geocentric positions (Sun and Moon from the JPL kernel):

* the shadow axis is the line through the Sun and the Moon;
* ``gamma`` is the least distance of that axis from the Earth's centre, in
  equatorial Earth radii, signed + when the axis passes north of the centre
  (Besselian convention); the *instant of greatest eclipse* is the instant
  at which this distance is least (definition used by NASA's canons);
* in the fundamental plane (through the Earth's centre, perpendicular to
  the axis) the penumbral and umbral cone radii ``L1`` and ``L2`` follow
  from the solar and lunar radii and the Sun-Moon distance.  ``u = L2`` is
  negative when the umbral vertex lies beyond the plane (total).

Classification follows Meeus, *Astronomical Algorithms* (2nd ed. 1998),
ch. 54, with the fixed coefficients replaced by the cone radii computed here:

* ``|gamma| < 0.9972``: central eclipse (0.9972 allows for the Earth's
  flattening, Meeus ch. 54).  Total if ``u < 0``; annular if
  ``u > omega``; hybrid (annular-total) if ``0 < u < omega``, where
  ``omega = tan(f2) * sqrt(1 - gamma**2)`` is the umbral cone's shrinkage
  between the fundamental plane and the surface point on the axis (Meeus'
  ``0.00464 * sqrt(1 - gamma**2)``).
* ``0.9972 <= |gamma| < 0.9972 + |u|``: non-central total or annular.
* otherwise partial if ``|gamma| < 1 + L1`` (Meeus' ``1.5433 + u``), else no
  eclipse.

Magnitude of greatest eclipse: for an eclipse whose axis meets the Earth,
the ratio of the apparent lunar to solar diameter seen from the surface point
on the axis; otherwise ``(L1 - (|gamma| - 1)) / (L1 + L2)``, the Besselian
magnitude at the point of the Earth nearest the axis (Meeus ch. 54 uses the
same expression with mean coefficients).

Local circumstances (whether, when and how much a solar eclipse is seen
from a given place) are NOT implemented.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum

import numpy as np

from ..constants import Body
from .events import new_moons

# -- constants ---------------------------------------------------------------------

#: (A) Equatorial radius of the Earth, km (WGS 84 / IERS Conventions 2010 table 1.2).
EARTH_EQUATORIAL_RADIUS_KM = 6378.137
#: (A) Lunar radius in Earth radii for penumbral (partial) contacts, k = 0.2725076,
#: and for umbral (total/annular) contacts, k = 0.2722810 (Espenak & Meeus, Five
#: Millennium Canon of Solar Eclipses, NASA TP-2006-214141, sec. 1.2).
K_PENUMBRAL = 0.2725076
K_UMBRAL = 0.2722810
#: (A) Solar semi-diameter at 1 au, 959.63 arcsec (Auwers 1891, as used by the NASA
#: canons; same reference as above).
SOLAR_SEMIDIAMETER_1AU_ARCSEC = 959.63
#: (A) Astronomical unit, km (IAU 2012 Resolution B2).
AU_KM = 149_597_870.7
SUN_RADIUS_KM = AU_KM * math.tan(math.radians(SOLAR_SEMIDIAMETER_1AU_ARCSEC / 3600.0))
#: (M) Central-eclipse limit of |gamma| allowing for the Earth's flattening (Meeus ch. 54).
CENTRAL_GAMMA_LIMIT = 0.9972
#: (A) Screening limit on the Moon's ecliptic latitude at conjunction.  The largest
#: |beta| at which a partial solar eclipse is possible is about 1.58 deg (Meeus ch. 54);
#: 1.7 deg leaves a margin, every candidate is then tested exactly.
SOLAR_SCREEN_LATITUDE_DEG = 1.7

_UTC_START = datetime(1972, 1, 1, tzinfo=UTC)
_JD_UNIX_EPOCH = 2440587.5


# -- results -------------------------------------------------------------------------


class LunarEclipseKind(str, Enum):
    PENUMBRAL = "penumbral"
    PARTIAL = "partial"
    TOTAL = "total"


class SolarEclipseKind(str, Enum):
    PARTIAL = "partial"
    ANNULAR = "annular"
    TOTAL = "total"
    HYBRID = "hybrid"  # annular-total


@dataclass(frozen=True, slots=True)
class LunarEclipse:
    """(A) One lunar eclipse at its greatest phase."""

    instant: datetime  # UTC, greatest eclipse
    kind: LunarEclipseKind
    umbral_magnitude: float  # fraction of the Moon's diameter in the umbra (< 0: none)
    penumbral_magnitude: float
    closest_approach_deg: float  # Moon centre to shadow axis
    moon_radius_deg: float
    umbra_radius_deg: float
    penumbra_radius_deg: float


@dataclass(frozen=True, slots=True)
class SolarEclipse:
    """(A) One solar eclipse (global circumstances) at greatest eclipse."""

    instant: datetime  # UTC, least distance of the shadow axis from the Earth's centre
    kind: SolarEclipseKind
    central: bool  # the shadow axis meets the Earth
    gamma: float  # Earth radii, + north
    magnitude: float
    penumbra_radius: float  # L1 in the fundamental plane, Earth radii
    umbra_radius: float  # L2 (u) in the fundamental plane, Earth radii (< 0: total)
    new_moon: datetime  # UTC conjunction in longitude near the eclipse


# -- time helpers -----------------------------------------------------------------------


def _civil(t) -> datetime:
    """Skyfield Time -> aware UTC datetime, UT1 before 1972 (matches ``SkyfieldBackend.time``)."""
    dt = t.utc_datetime()
    if dt < _UTC_START:
        seconds = (float(t.ut1) - _JD_UNIX_EPOCH) * 86400.0
        dt = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=seconds)
    return dt


def _get_backend(backend):
    if backend is not None:
        return backend
    from .skyfield_backend import get_backend

    return get_backend()


def _skyfield_parts(backend):
    """Ephemeris and timescale of a Skyfield backend (eclipses need raw vectors)."""
    eph = getattr(backend, "_eph", None)
    ts = getattr(backend, "_ts", None)
    if eph is None or ts is None:
        raise TypeError("eclipse search needs a SkyfieldBackend (ephemeris vectors)")
    return eph, ts


# -- lunar eclipses -----------------------------------------------------------------------


def lunar_eclipses(start: datetime, end: datetime, backend=None) -> tuple[LunarEclipse, ...]:
    """(A) Lunar eclipses with greatest eclipse in [start, end] (UTC-aware datetimes)."""
    from skyfield import eclipselib  # type: ignore[import-untyped]

    be = _get_backend(backend)
    eph, _ = _skyfield_parts(be)
    t0, t1 = be.time(start), be.time(end)
    times, codes, details = eclipselib.lunar_eclipses(t0, t1, eph)
    kinds = (LunarEclipseKind.PENUMBRAL, LunarEclipseKind.PARTIAL, LunarEclipseKind.TOTAL)
    out = []
    for i in range(len(times)):
        out.append(
            LunarEclipse(
                instant=_civil(times[i]),
                kind=kinds[int(codes[i])],
                umbral_magnitude=float(details["umbral_magnitude"][i]),
                penumbral_magnitude=float(details["penumbral_magnitude"][i]),
                closest_approach_deg=math.degrees(float(details["closest_approach_radians"][i])),
                moon_radius_deg=math.degrees(float(details["moon_radius_radians"][i])),
                umbra_radius_deg=math.degrees(float(details["umbra_radius_radians"][i])),
                penumbra_radius_deg=math.degrees(float(details["penumbra_radius_radians"][i])),
            )
        )
    return tuple(out)


# -- solar eclipses -------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ShadowGeometry:
    """(M) Shadow-cone quantities at one instant (all lengths in Earth radii)."""

    gamma: float  # signed distance of the axis from the Earth's centre
    l1: float  # penumbral radius in the fundamental plane
    l2: float  # umbral radius in the fundamental plane, Besselian sign (< 0: total)
    tan_f2: float  # tangent of the umbral cone's half-angle
    surface_diameter_ratio: float | None  # Moon/Sun apparent diameters at the axis point


def shadow_geometry(sun_km: np.ndarray, moon_km: np.ndarray) -> ShadowGeometry:
    """(M) Shadow geometry from geocentric Sun and Moon vectors (km, equatorial axes)."""
    re = EARTH_EQUATORIAL_RADIUS_KM
    rm_pen, rm_umb, rs = K_PENUMBRAL * re, K_UMBRAL * re, SUN_RADIUS_KM
    axis = moon_km - sun_km
    sun_moon = float(np.linalg.norm(axis))
    w = axis / sun_moon
    along = -float(moon_km @ w)  # Moon -> fundamental plane, along the axis
    closest = moon_km + along * w
    d = float(np.linalg.norm(closest))
    gamma = math.copysign(d / re, float(closest[2]) if closest[2] != 0 else 1.0)
    tan_f1 = (rs + rm_pen) / sun_moon
    tan_f2 = (rs - rm_umb) / sun_moon
    l1 = (rm_pen + along * tan_f1) / re
    # Besselian sign: L2 < 0 while the umbral cone still has a positive radius at
    # the plane (total), L2 > 0 beyond its vertex (antumbra, annular).
    l2 = (along * tan_f2 - rm_umb) / re
    ratio = None
    if d < re:
        q = closest - math.sqrt(re * re - d * d) * w  # surface point facing the Moon
        dm = float(np.linalg.norm(moon_km - q))
        ds = float(np.linalg.norm(sun_km - q))
        ratio = math.asin(rm_umb / dm) / math.asin(rs / ds)
    return ShadowGeometry(gamma, l1, l2, tan_f2, ratio)


def classify_solar(g: ShadowGeometry) -> tuple[SolarEclipseKind, bool, float] | None:
    """(M) Kind, centrality and magnitude (Meeus ch. 54), or None for no eclipse."""
    ag, u = abs(g.gamma), g.l2
    if ag >= 1.0 + g.l1:
        return None
    plane_mag = (g.l1 - (ag - 1.0)) / (g.l1 + g.l2)
    if ag < CENTRAL_GAMMA_LIMIT:
        omega = g.tan_f2 * math.sqrt(1.0 - ag * ag)
        if u < 0.0:
            kind = SolarEclipseKind.TOTAL
        elif u < omega:
            kind = SolarEclipseKind.HYBRID
        else:
            kind = SolarEclipseKind.ANNULAR
        mag = g.surface_diameter_ratio if g.surface_diameter_ratio is not None else plane_mag
        return kind, True, mag
    if ag < CENTRAL_GAMMA_LIMIT + abs(u):
        kind = SolarEclipseKind.TOTAL if u < 0.0 else SolarEclipseKind.ANNULAR
        mag = g.surface_diameter_ratio if g.surface_diameter_ratio is not None else plane_mag
        return kind, False, mag
    return SolarEclipseKind.PARTIAL, False, plane_mag


def _golden_min(f: Callable[[float], float], a: float, b: float, tol: float) -> float:
    """(M) Minimum of a unimodal function on [a, b] by golden-section search."""
    inv = (math.sqrt(5.0) - 1.0) / 2.0
    c, d = b - inv * (b - a), a + inv * (b - a)
    fc, fd = f(c), f(d)
    while b - a > tol:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - inv * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + inv * (b - a)
            fd = f(d)
    return 0.5 * (a + b)


def solar_eclipses(
    start: datetime,
    end: datetime,
    backend=None,
    search_window: timedelta = timedelta(hours=4),
) -> tuple[SolarEclipse, ...]:
    """(A) Solar eclipses (global) whose new moon falls in [start, end].

    Each new moon with |lunar latitude| < 1.7 deg is examined: the instant of
    least axis distance is found within ``search_window`` of the conjunction
    (golden-section search to 0.1 s), then classified (module docstring).
    """
    be = _get_backend(backend)
    eph, ts = _skyfield_parts(be)
    earth, sun, moon = eph["earth"], eph["sun"], eph["moon"]

    def vectors(jd_tt: float):
        t = ts.tt_jd(jd_tt)
        e = earth.at(t)
        s = e.observe(sun).apparent().position.km
        m = e.observe(moon).apparent().position.km
        return np.asarray(s, dtype=float), np.asarray(m, dtype=float)

    out = []
    for nm in new_moons(be, start, end):
        if abs(be.body(nm, Body.MOON).latitude) > SOLAR_SCREEN_LATITUDE_DEG:
            continue
        jd0 = be.jd_tt(nm)
        half = search_window.total_seconds() / 86400.0

        def dist(jd: float) -> float:
            s, m = vectors(jd)
            return abs(shadow_geometry(s, m).gamma)

        jd = _golden_min(dist, jd0 - half, jd0 + half, 0.1 / 86400.0)
        geo = shadow_geometry(*vectors(jd))
        verdict = classify_solar(geo)
        if verdict is None:
            continue
        kind, central, mag = verdict
        out.append(
            SolarEclipse(
                instant=_civil(ts.tt_jd(jd)),
                kind=kind,
                central=central,
                gamma=geo.gamma,
                magnitude=mag,
                penumbra_radius=geo.l1,
                umbra_radius=geo.l2,
                new_moon=nm,
            )
        )
    return tuple(out)


__all__ = [
    "LunarEclipse",
    "LunarEclipseKind",
    "ShadowGeometry",
    "SolarEclipse",
    "SolarEclipseKind",
    "classify_solar",
    "lunar_eclipses",
    "shadow_geometry",
    "solar_eclipses",
]
