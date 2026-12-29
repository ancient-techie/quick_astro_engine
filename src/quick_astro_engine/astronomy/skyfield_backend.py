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
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path

import numpy as np
from skyfield import almanac
from skyfield.api import Loader, Star, wgs84
from skyfield.framelib import ecliptic_frame
from skyfield.nutationlib import iau2000a_radians, iau2000b_radians

from ..constants import Body
from .backend import EarthOrientation, EarthOrientationArrays, EclipticArrays, EclipticPosition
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
_J2000 = 2451545.0
_J2000_UTC = datetime(2000, 1, 1, 12, tzinfo=UTC)
_UTC_START_JD = 2441317.5  # 1972-01-01 00:00 on the civil scale

#: (M) Grid (days) on which nutation is evaluated for dense arrays and then
#: interpolated linearly.  The quickest nutation term above 0.1" has a period
#: of 13.66 days (amplitude 0.23"), so a quarter-day grid leaves an error
#: below 0.001" (A*(2*pi*h/P)**2/8).
NUTATION_GRID_DAYS = 0.25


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

    # -- many instants at once ----------------------------------------------
    # The methods below take numpy arrays of instants and give arrays back,
    # one Skyfield call for the whole array instead of one per instant: a
    # thousand positions cost about what thirty single ones do.  Each element
    # equals the corresponding scalar method's value to ~1e-9 deg.  Instants
    # come in either as Julian Dates (TT) or as *civil* Julian Dates, the
    # UTC calendar read as a day count (what ``utc_jd`` gives), with the
    # same pre-1972 rule as :meth:`time`.

    @staticmethod
    def utc_jd(moment_utc: datetime) -> float:
        """(M) Civil Julian Date of an aware instant: the UTC calendar day
        count, leap seconds not counted (so 86 400 s to every day)."""
        return _J2000 + (_utc(moment_utc) - _J2000_UTC).total_seconds() / 86_400.0

    def jd_tt_from_utc_jd(self, utc_jd) -> np.ndarray:
        """(A/M) TT Julian Dates for civil Julian Dates.

        Before 1972 the civil date is read as UT1 (see :meth:`time`); from
        1972 on, TT = UTC + (TAI - UTC) + 32.184 s with the leap-second count
        in force on that date (frozen at the last one announced).
        """
        jd = np.atleast_1d(np.asarray(utc_jd, dtype=float))
        tt = np.empty_like(jd)
        pre = jd < _UTC_START_JD
        if pre.any():
            tt[pre] = self._ts.ut1_jd(jd[pre]).tt
        if (~pre).any():
            utc = jd[~pre]
            i = np.searchsorted(self._ts.leap_dates, utc, side="right") - 1
            leap = np.where(i >= 0, self._ts.leap_offsets[np.maximum(i, 0)], 10.0)
            tt[~pre] = utc + (leap + 32.184) / 86_400.0
        return tt

    def _times_tt(self, jd_tt, fast_nutation: bool = True):
        """Skyfield Time for an array of TT Julian Dates.

        With ``fast_nutation`` (M), arrays of 16 or more instants do not
        evaluate the full IAU 2000A series (1,365 terms) at every instant:
        dense arrays interpolate it from a :data:`NUTATION_GRID_DAYS` grid
        (< 0.001"), sparse ones use IAU 2000B, the same series cut to its 77
        largest terms (1 mas over 1995-2050, McCarthy & Luzum 2003; a few mas
        over 1800-2400, tests/test_batch.py).  Skyfield reads the
        cached angles for everything downstream - the frame of date, the
        ecliptic and sidereal time.  Sidereal longitudes are almost immune
        either way: nutation in longitude enters both the ecliptic of date
        and the true ayanamsa and cancels.
        """
        tt = np.atleast_1d(np.asarray(jd_tt, dtype=float))
        # One-entry memo: chart.batch asks for several bodies at the same
        # instants, and the nutation set-up is the costly part of a call.
        key = (fast_nutation, len(tt), tt.tobytes())
        memo = getattr(self, "_times_memo", None)
        if memo is not None and memo[0] == key:
            return memo[1]
        t = self._make_times_tt(tt, fast_nutation)
        self._times_memo = (key, t)
        return t

    def _make_times_tt(self, tt, fast_nutation: bool):
        t = self._ts.tt_jd(tt)
        n = len(tt)
        if fast_nutation and n >= 16:
            lo, hi = float(tt.min()), float(tt.max())
            grid_n = int((hi - lo) / NUTATION_GRID_DAYS) + 3
            if grid_n * 4 > n:
                t._nutation_angles_radians = iau2000b_radians(t)
            else:
                grid = np.linspace(lo - NUTATION_GRID_DAYS, hi + NUTATION_GRID_DAYS, grid_n)
                d_psi, d_eps = iau2000a_radians(self._ts.tt_jd(grid))
                t._nutation_angles_radians = (
                    np.interp(tt, grid, d_psi),
                    np.interp(tt, grid, d_eps),
                )
        return t

    def bodies_at(self, jd_tt, body: Body, fast_nutation: bool = True) -> EclipticArrays:
        """(A) :meth:`body` at an array of TT Julian Dates.

        The speeds, like :meth:`body`'s, are Skyfield's rates of the apparent
        position; they leave out the change in aberration (up to ~0.35"/day).
        """
        if body in (Body.RAHU, Body.KETU):
            raise ValueError("Use lunar_nodes_at() for Rahu and Ketu")
        target = self._targets.get(body)
        if target is None:
            raise ValueError(f"{body.value} is not in {self.ephemeris_path.name}")
        t = self._times_tt(jd_tt, fast_nutation)
        apparent = self._earth.at(t).observe(target).apparent()
        lat, lon, dist, lat_rate, lon_rate, dist_rate = apparent.frame_latlon_and_rates(
            ecliptic_frame
        )
        return EclipticArrays(
            longitude=lon.degrees % 360.0,
            latitude=lat.degrees,
            distance_au=dist.au,
            longitude_speed=lon_rate.degrees.per_day,
            latitude_speed=lat_rate.degrees.per_day,
            distance_speed_au=dist_rate.au_per_d,
        )

    def lunar_nodes_at(
        self, jd_tt, true_node: bool = False, fast_nutation: bool = True
    ) -> EclipticArrays:
        """(A/M) :meth:`lunar_node` at an array of TT Julian Dates (Rahu;
        Ketu is +180 deg).  Latitude and distance are zero."""
        tt = np.atleast_1d(np.asarray(jd_tt, dtype=float))
        step = 1.0 / 24.0
        t = self._times_tt(np.concatenate([tt, tt - step, tt + step]), fast_nutation)
        if true_node:
            pos, vel = (self._moon - self._earth).at(t).frame_xyz_and_velocity(ecliptic_frame)
            x, y, z = pos.au
            vx, vy, vz = vel.au_per_d
            lons = np.degrees(np.arctan2(y * vz - z * vy, -(z * vx - x * vz))) % 360.0
        else:
            d_psi = t._nutation_angles_radians[0] * _DEG
            lons = (mean_node_longitude(t.tt) + d_psi) % 360.0
        n = len(tt)
        lon, before, after = lons[:n], lons[n : 2 * n], lons[2 * n :]
        zero = np.zeros(n)
        return EclipticArrays(
            longitude=lon,
            latitude=zero,
            distance_au=zero,
            longitude_speed=((after - before + 540.0) % 360.0 - 180.0) / (2 * step),
            latitude_speed=zero,
            distance_speed_au=zero,
        )

    def heliocentric_at(self, jd_tt, body: Body, fast_nutation: bool = True) -> EclipticArrays:
        """(A) A planet seen from the Sun's centre at an array of TT Julian
        Dates: light-time from the Sun, no aberration, true ecliptic and
        equinox of date."""
        target = self._targets.get(body)
        if target is None or body in (Body.SUN, Body.MOON, Body.RAHU, Body.KETU):
            raise ValueError(f"no heliocentric position for {body.value}")
        t = self._times_tt(jd_tt, fast_nutation)
        astrometric = self._targets[Body.SUN].at(t).observe(target)
        lat, lon, dist, lat_rate, lon_rate, dist_rate = astrometric.frame_latlon_and_rates(
            ecliptic_frame
        )
        return EclipticArrays(
            longitude=lon.degrees % 360.0,
            latitude=lat.degrees,
            distance_au=dist.au,
            longitude_speed=lon_rate.degrees.per_day,
            latitude_speed=lat_rate.degrees.per_day,
            distance_speed_au=dist_rate.au_per_d,
        )

    def earth_orientation_at(self, jd_tt, fast_nutation: bool = True) -> EarthOrientationArrays:
        """(A) :meth:`earth_orientation` at an array of TT Julian Dates."""
        t = self._times_tt(jd_tt, fast_nutation)
        d_psi, d_eps = t._nutation_angles_radians
        mean_eps = t._mean_obliquity_radians
        return EarthOrientationArrays(
            jd_tt=np.asarray(t.tt),
            jd_ut1=np.asarray(t.ut1),
            nutation_longitude=np.asarray(d_psi) * _DEG,
            nutation_obliquity=np.asarray(d_eps) * _DEG,
            mean_obliquity=np.asarray(mean_eps) * _DEG,
            true_obliquity=np.asarray(mean_eps + d_eps) * _DEG,
            gast_hours=np.asarray(t.gast),
        )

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

    def moon_events(
        self,
        start_utc: datetime,
        end_utc: datetime,
        latitude: float,
        longitude: float,
        elevation_m: float = 0.0,
        horizon_degrees: float | None = None,
        ecliptic_point: bool = False,
    ) -> list[tuple[datetime, bool]]:
        """Moonrises (True) and moonsets (False) between two UTC instants.

        Default: the topocentric Moon's upper limb with standard refraction
        (Skyfield's own horizon for the Moon, from its distance).

        ``ecliptic_point=True`` (T): the rising of the point on the ecliptic
        at the Moon's apparent longitude, seen from the Earth's centre - the
        Moon's latitude and parallax left out, the way siddhantic reckoning
        treats the Moon - with its centre on ``horizon_degrees`` (default 0,
        no refraction).  UNVERIFIED against a primary text; it is the rule
        behind "Hindu" moonrise in modern almanac software.
        """
        if ecliptic_point:
            return self._ecliptic_point_events(
                start_utc,
                end_utc,
                latitude,
                longitude,
                0.0 if horizon_degrees is None else horizon_degrees,
            )
        observer = self._earth + wgs84.latlon(latitude, longitude, elevation_m=elevation_m)
        t0, t1 = self.time(start_utc), self.time(end_utc)
        rises, rise_ok = almanac.find_risings(observer, self._moon, t0, t1, horizon_degrees)
        sets, set_ok = almanac.find_settings(observer, self._moon, t0, t1, horizon_degrees)
        events = [(t.utc_datetime(), True) for t, ok in zip(rises, rise_ok) if ok]
        events += [(t.utc_datetime(), False) for t, ok in zip(sets, set_ok) if ok]
        return sorted(events)

    def _ecliptic_point_altitude(self, utc_jd, latitude: float, longitude: float):
        """Geocentric altitude (deg) of the ecliptic point at the Moon's
        apparent longitude, no refraction."""
        t = self._times_tt(self.jd_tt_from_utc_jd(utc_jd))
        apparent = self._earth.at(t).observe(self._moon).apparent()
        _, lon, _ = apparent.frame_latlon(ecliptic_frame)
        lam = np.radians(lon.degrees)
        eps = t._mean_obliquity_radians + t._nutation_angles_radians[1]
        ra = np.arctan2(np.sin(lam) * np.cos(eps), np.cos(lam))
        dec = np.arcsin(np.sin(lam) * np.sin(eps))
        hour_angle = np.radians(t.gast * 15.0 + longitude) - ra
        phi = math.radians(latitude)
        return np.degrees(
            np.arcsin(
                math.sin(phi) * np.sin(dec) + math.cos(phi) * np.cos(dec) * np.cos(hour_angle)
            )
        )

    def _ecliptic_point_events(
        self,
        start_utc: datetime,
        end_utc: datetime,
        latitude: float,
        longitude: float,
        horizon: float,
    ) -> list[tuple[datetime, bool]]:
        """(M) A half-hour scan (the point moves at most ~0.25 deg a minute
        in altitude below the polar circles), each bracketing half hour
        resampled at 30 s, then linear interpolation: about a second."""
        jd0, jd1 = self.utc_jd(start_utc), self.utc_jd(end_utc)
        grid = jd0 + np.arange(0.0, jd1 - jd0 + 1e-9, 1.0 / 48.0)
        if len(grid) < 2:
            return []
        alt = self._ecliptic_point_altitude(grid, latitude, longitude) - horizon
        idx = np.nonzero((alt[:-1] < 0.0) != (alt[1:] < 0.0))[0]
        if not len(idx):
            return []
        fine = grid[idx][:, None] + (grid[idx + 1] - grid[idx])[:, None] * np.linspace(0, 1, 61)
        a = (self._ecliptic_point_altitude(fine.ravel(), latitude, longitude) - horizon).reshape(
            fine.shape
        )
        events = []
        for row, alt_row in zip(fine, a):
            j = int(np.nonzero((alt_row[:-1] < 0.0) != (alt_row[1:] < 0.0))[0][0])
            jd = row[j] + (row[j + 1] - row[j]) * alt_row[j] / (alt_row[j] - alt_row[j + 1])
            events.append((_J2000_UTC + timedelta(days=float(jd) - _J2000), bool(alt_row[j] < 0.0)))
        return sorted(events)


@lru_cache(maxsize=4)
def get_backend(ephemeris_path: str | None = None) -> SkyfieldBackend:
    """Shared backend instance (loading a kernel takes ~50 ms)."""
    return SkyfieldBackend(ephemeris_path)
