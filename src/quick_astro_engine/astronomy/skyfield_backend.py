"""Skyfield + JPL DE ephemeris implementation of :class:`AstronomyBackend`.

Skyfield (MIT) reads JPL SPK kernels (DE440s, DE440, DE441, DE421) through
jplephem (MIT).  It provides apparent positions with light-time, aberration,
gravitational deflection, IAU 2006 precession and IAU 2000A nutation, plus
built-in leap-second and Delta T tables, so it works fully offline once a
kernel file is on disk.

Not provided by Skyfield and therefore implemented in this package:
lunar nodes (:mod:`.lunar_nodes`), ascendant and house cusps
(:mod:`.houses`) and ayanamsa (:mod:`quick_astro_engine.sidereal`).
"""

from __future__ import annotations

import atexit
import math
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from skyfield import almanac
from skyfield.api import Loader, Star, wgs84
from skyfield.framelib import ecliptic_frame

from ..constants import Body
from .backend import EarthOrientation, EclipticPosition
from .lunar_nodes import mean_node_longitude, true_node_from_state
from .stars import FixedStar

_DEG = 180.0 / math.pi
_ASEC = 1.0 / 3600.0

# Preferred SPK target names, most precise first.  Outer planets only exist
# as system barycentres in DE440s/DE421; the offset of Jupiter's centre from
# its barycentre is below 0.1 arcsec as seen from Earth.
_TARGETS: dict[Body, tuple[str, ...]] = {
    Body.SUN: ("sun",),
    Body.MOON: ("moon",),
    Body.MERCURY: ("mercury", "mercury barycenter"),
    Body.VENUS: ("venus", "venus barycenter"),
    Body.MARS: ("mars", "mars barycenter"),
    Body.JUPITER: ("jupiter", "jupiter barycenter"),
    Body.SATURN: ("saturn", "saturn barycenter"),
    Body.URANUS: ("uranus", "uranus barycenter"),
    Body.NEPTUNE: ("neptune", "neptune barycenter"),
    Body.PLUTO: ("pluto", "pluto barycenter"),
}


_UTC_START = datetime(1972, 1, 1, tzinfo=UTC)


def _utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        raise ValueError("moment must be timezone-aware (UTC or with an offset)")
    return moment.astimezone(UTC)


def default_ephemeris_path() -> Path:
    """Find an ephemeris kernel without touching the network.

    Order:
    1. ``$QAE_EPHEMERIS``: any JPL SPK file (de440s.bsp, de440.bsp, de441.bsp);
    2. DE440 (1550-2650) from the optional ``naif-de440`` package;
    3. DE421 (1900-2050) from the optional ``skyfield-data`` package.
    """
    import os

    env = os.environ.get("QAE_EPHEMERIS")
    if env:
        return Path(env)
    try:
        from naif_de440 import de440

        return Path(de440)
    except ImportError:
        pass
    try:
        from skyfield_data import get_skyfield_data_path

        return Path(get_skyfield_data_path()) / "de421.bsp"
    except ImportError as exc:  # pragma: no cover - depends on install
        raise FileNotFoundError(
            "No ephemeris configured. Set QAE_EPHEMERIS to a JPL .bsp file "
            "or install the 'ephemeris' extra (naif-de440)."
        ) from exc


class SkyfieldBackend:
    """Apparent geocentric positions from a JPL kernel via Skyfield."""

    name = "skyfield"

    def __init__(self, ephemeris_path: str | Path | None = None) -> None:
        path = Path(ephemeris_path) if ephemeris_path else default_ephemeris_path()
        if not path.is_file():
            raise FileNotFoundError(f"Ephemeris file not found: {path}")
        loader = Loader(str(path.parent), expire=False, verbose=False)
        self.ephemeris_path = path
        self._eph = loader(path.name)
        atexit.register(self._eph.close)
        # builtin=True: leap seconds and Delta T from files shipped inside
        # Skyfield, so no download is ever attempted.
        self._ts = loader.timescale(builtin=True)
        self._earth = self._eph["earth"]
        self._moon = self._eph["moon"]
        self._targets = {b: self._resolve(names) for b, names in _TARGETS.items()}
        # One-day margin for light-time iteration and finite differences.
        segments = [s.spk_segment for s in self._eph.segments]
        self.coverage_jd_tdb = (
            max(s.start_jd for s in segments) + 1.0,
            min(s.end_jd for s in segments) - 1.0,
        )

    def _resolve(self, names: tuple[str, ...]):
        for name in names:
            try:
                return self._eph[name]
            except KeyError:
                continue
        return None

    # -- time ---------------------------------------------------------------

    def time(self, moment_utc: datetime):
        """Skyfield Time for a civil instant.

        Before 1972 civil time (GMT and zone times derived from it) followed
        the Earth's rotation, i.e. UT1.  Skyfield's ``utc`` scale instead
        extends atomic UTC backwards (TAI - 10 s), which differs from UT1 by
        up to ~42 s around 1900.  So pre-1972 instants are read as UT1;
        from 1972 on, UTC is used (|UT1 - UTC| < 0.9 s).
        """
        m = _utc(moment_utc)
        if m < _UTC_START:
            sec = m.second + m.microsecond / 1e6
            t = self._ts.ut1(m.year, m.month, m.day, m.hour, m.minute, sec)
        else:
            t = self._ts.from_datetime(m)
        lo, hi = self.coverage_jd_tdb
        if not lo <= t.tdb <= hi:
            raise ValueError(
                f"{moment_utc.isoformat()} is outside the ephemeris coverage "
                f"(JD {lo:.1f}-{hi:.1f}) of {self.ephemeris_path.name}"
            )
        return t

    def jd_tt(self, moment_utc: datetime) -> float:
        return float(self.time(moment_utc).tt)

    # -- positions ----------------------------------------------------------

    def body(self, moment_utc: datetime, body: Body) -> EclipticPosition:
        return self._body_at(self.time(moment_utc), body)

    def body_jd_tt(self, jd_tt: float, body: Body) -> EclipticPosition:
        """Same as :meth:`body` for an instant given as a TT Julian Date."""
        return self._body_at(self._ts.tt_jd(jd_tt), body)

    def _body_at(self, t, body: Body) -> EclipticPosition:
        if body in (Body.RAHU, Body.KETU):
            raise ValueError("Use lunar_node() for Rahu and Ketu")
        target = self._targets.get(body)
        if target is None:
            raise ValueError(f"{body.value} is not in {self.ephemeris_path.name}")
        apparent = self._earth.at(t).observe(target).apparent()
        lat, lon, dist, lat_rate, lon_rate, dist_rate = apparent.frame_latlon_and_rates(
            ecliptic_frame
        )
        return EclipticPosition(
            longitude=float(lon.degrees) % 360.0,
            latitude=float(lat.degrees),
            distance_au=float(dist.au),
            longitude_speed=float(lon_rate.degrees.per_day),
            latitude_speed=float(lat_rate.degrees.per_day),
            distance_speed_au=float(dist_rate.au_per_d),
        )

    def lunar_node(self, moment_utc: datetime, true_node: bool = False) -> EclipticPosition:
        """Rahu (ascending node) in the true ecliptic and equinox of date.

        Mean node: Chapront et al. polynomial plus nutation in longitude.
        True node: osculating node of the Moon's geocentric orbit.
        Speed is a central difference over +/- 1 hour.
        """
        jd = float(self.time(moment_utc).tt)

        def node(jd_tt: float) -> float:
            tt = self._ts.tt_jd(jd_tt)
            if true_node:
                rel = (self._moon - self._earth).at(tt)
                pos, vel = rel.frame_xyz_and_velocity(ecliptic_frame)
                return true_node_from_state(pos.au, vel.au_per_d)
            d_psi, _ = tt._nutation_angles_radians
            return (mean_node_longitude(jd_tt) + d_psi * _DEG) % 360.0

        lon = float(node(jd))
        step = 1.0 / 24.0
        diff = (node(jd + step) - node(jd - step) + 540.0) % 360.0 - 180.0
        return EclipticPosition(
            longitude=lon,
            latitude=0.0,
            distance_au=0.0,
            longitude_speed=float(diff / (2 * step)),
            latitude_speed=0.0,
            distance_speed_au=0.0,
        )

    def star_longitude_jd_tt(self, jd_tt: float, star: FixedStar, apparent: bool = True) -> float:
        """Geocentric ecliptic longitude of a fixed star, true equinox of date.

        ``apparent=True`` includes annual aberration and light deflection;
        ``False`` gives the astrometric direction (proper motion and parallax
        only) rotated to the true ecliptic and equinox of date.
        """
        t = self._ts.tt_jd(jd_tt)
        target = Star(
            ra_hours=star.ra_deg / 15.0,
            dec_degrees=star.dec_deg,
            ra_mas_per_year=star.pm_ra_mas_per_year,
            dec_mas_per_year=star.pm_dec_mas_per_year,
            parallax_mas=star.parallax_mas,
            radial_km_per_s=star.radial_km_per_s,
        )
        pos = self._earth.at(t).observe(target)
        if apparent:
            pos = pos.apparent()
        _, lon, _ = pos.frame_latlon(ecliptic_frame)
        return float(lon.degrees) % 360.0

    def nutation_longitude_jd_tt(self, jd_tt: float) -> float:
        """Nutation in longitude (degrees) at a TT Julian Date."""
        d_psi, _ = self._ts.tt_jd(jd_tt)._nutation_angles_radians
        return float(d_psi) * _DEG

    # -- Earth orientation --------------------------------------------------

    def earth_orientation(self, moment_utc: datetime) -> EarthOrientation:
        t = self.time(moment_utc)
        # Skyfield exposes these as private attributes; they are the same
        # values it uses for its own ecliptic_frame and GAST, which keeps
        # ascendant and planet positions on one consistent equinox.
        d_psi, d_eps = t._nutation_angles_radians
        mean_eps = t._mean_obliquity_radians
        return EarthOrientation(
            jd_tt=float(t.tt),
            jd_ut1=float(t.ut1),
            nutation_longitude=d_psi * _DEG,
            nutation_obliquity=d_eps * _DEG,
            mean_obliquity=mean_eps * _DEG,
            true_obliquity=(mean_eps + d_eps) * _DEG,
            gast_hours=float(t.gast),
        )

    # -- rise / set -----------------------------------------------------------

    def sun_events(
        self,
        start_utc: datetime,
        end_utc: datetime,
        latitude: float,
        longitude: float,
        elevation_m: float = 0.0,
        horizon_degrees: float | None = None,
    ) -> list[tuple[datetime, bool]]:
        """Sunrise (True) / sunset (False) instants.

        ``horizon_degrees=None`` uses Skyfield's default for the Sun:
        upper limb on a sea-level horizon with standard refraction
        (centre at -50 arcmin = 16' radius + 34' refraction).  Pass
        ``0.0`` for the geometric centre of the disc with no refraction.
        """
        observer = self._earth + wgs84.latlon(latitude, longitude, elevation_m=elevation_m)
        t0, t1 = self.time(start_utc), self.time(end_utc)
        sun = self._targets[Body.SUN]
        rises, rise_ok = almanac.find_risings(observer, sun, t0, t1, horizon_degrees)
        sets, set_ok = almanac.find_settings(observer, sun, t0, t1, horizon_degrees)
        events = [(t.utc_datetime(), True) for t, ok in zip(rises, rise_ok) if ok]
        events += [(t.utc_datetime(), False) for t, ok in zip(sets, set_ok) if ok]
        return sorted(events)


@lru_cache(maxsize=4)
def get_backend(ephemeris_path: str | None = None) -> SkyfieldBackend:
    """Shared backend instance (loading a kernel takes ~50 ms)."""
    return SkyfieldBackend(ephemeris_path)
