"""Transit search: ingresses, stations and longitude crossings (A/M).

Everything here is sidereal and settings-aware: the ayanamsa and the node
type come from :class:`~quick_astro_engine.settings.Settings`, exactly as in
:func:`~quick_astro_engine.chart.rasi.rasi_chart`, so a transit position at
an instant equals the chart position at that instant.

(M) Method
----------
1. **Monotonic segments.**  The sidereal longitude of a graha is monotonic
   between two consecutive *sidereal* stations (roots of the sidereal speed).
   Stations are bracketed by sampling the backend's longitude rate on a
   per-body grid (:data:`STATION_SCAN_DAYS`, shorter than the shortest
   retrograde or direct arc of that body) and refined on the exact numerical
   derivative of the longitude.  The Sun and Moon never station; the mean
   node always moves retrograde, so each is one segment.
2. **Crossings.**  Each segment is cut into chunks over which the body moves
   less than 180 deg (:data:`CHUNK_DAYS`), so the longitude can be unwrapped
   between chunk ends.  Because the longitude is monotonic in a segment,
   every boundary between the unwrapped end values is crossed exactly once;
   this finds every retrograde re-entry without any risk of two crossings
   hiding inside one sampling step.
3. **Refinement.**  Each crossing (and each station) is bracketed and refined
   by a safeguarded Illinois (modified regula falsi) iteration with bisection
   fallback until the bracket is shorter than :data:`TIME_TOLERANCE_DAYS`
   (0.5 s); the mid-point of the final bracket is returned.

(M) Speed: the grids of steps 1-2 are evaluated in one vectorised call each
(:mod:`~quick_astro_engine.chart.batch`), and before step 3 every bracket is
narrowed :data:`NARROW_PASSES` times by resampling it at
:data:`NARROW_POINTS` points, all brackets in one call a pass.  The function
being solved is monotonic in each bracket, so narrowing keeps the root; nine
passes of nine points leave a bracket 8**9 times smaller (under 0.5 s for
every chunk and station grid above), so the unchanged refinement usually
returns at once.  (Nine points did the least work per century in a sweep
of 5 to 33.)
A century of Saturn's ingresses went from ~11 s to ~0.4 s.

(T) Choices exposed as options: the ayanamsa and node type (``Settings``);
the frame in which a station is defined (:class:`StationFrame`).
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum

import numpy as np

from ..astronomy.lunar_nodes import mean_node_longitude
from ..astronomy.skyfield_backend import SkyfieldBackend, get_backend
from ..chart.ayanamsa import resolve
from ..chart.batch import sidereal_positions
from ..constants import NAKSHATRAS, SIGNS, Body
from ..settings import NodeType, Settings

#: (M) Refinement tolerance: final bracket width in days (0.5 s).
TIME_TOLERANCE_DAYS = 0.5 / 86_400.0

#: (M) Half-step of the central difference used for the exact speed (days).
SPEED_STEP_DAYS = 0.01

#: (A) Grid (days) on which the longitude rate is sampled to bracket
#: stations.  Must be shorter than the shortest interval between two
#: consecutive stations of the body: Mercury's retrograde arcs last about
#: 3 weeks, Venus ~6 weeks, Mars ~2 months, Jupiter ~4 months, Saturn and
#: the outer planets ~4.5-5.5 months.  The true (osculating) node turns
#: round every few days (3.2 d was the shortest gap in a 2025 scan).
STATION_SCAN_DAYS: dict[Body, float] = {
    Body.MERCURY: 4.0,
    Body.VENUS: 8.0,
    Body.MARS: 12.0,
    Body.JUPITER: 20.0,
    Body.SATURN: 20.0,
    Body.URANUS: 25.0,
    Body.NEPTUNE: 25.0,
    Body.PLUTO: 25.0,
    Body.RAHU: 0.5,  # true node only
    Body.KETU: 0.5,
}

#: (A) Chunk length (days) over which the body moves < 180 deg, so that
#: longitudes can be unwrapped between chunk ends.  Maximum speeds: Moon
#: 15.4 deg/d, Mercury 2.2, Venus 1.3, Sun 1.02, Mars 0.8, true node ~1.5
#: (transiently), others < 0.25 deg/d.
CHUNK_DAYS: dict[Body, float] = {
    Body.MOON: 5.0,
    Body.SUN: 60.0,
    Body.MERCURY: 30.0,
    Body.VENUS: 60.0,
    Body.MARS: 90.0,
    Body.JUPITER: 180.0,
    Body.SATURN: 180.0,
    Body.URANUS: 365.0,
    Body.NEPTUNE: 365.0,
    Body.PLUTO: 365.0,
    Body.RAHU: 30.0,
    Body.KETU: 30.0,
}

_NEVER_STATIONARY = frozenset({Body.SUN, Body.MOON})

#: (M) Bracket narrowing before refinement: passes, and points per bracket.
NARROW_PASSES = 9
NARROW_POINTS = 9

#: (M) Fewer new instants than this are evaluated one at a time.
_BATCH_MIN = 8


class IngressKind(str, Enum):
    """(M) Which equal division of the zodiac an ingress refers to."""

    SIGN = "sign"  # 12 x 30 deg
    NAKSHATRA = "nakshatra"  # 27 x 13 deg 20'
    PADA = "pada"  # 108 x 3 deg 20'


_DIVISIONS: dict[IngressKind, int] = {
    IngressKind.SIGN: 12,
    IngressKind.NAKSHATRA: 27,
    IngressKind.PADA: 108,
}


class StationFrame(str, Enum):
    """(T) Frame in which a station (zero longitude speed) is defined.

    ``TROPICAL``: apparent geocentric longitude in the true ecliptic and
    equinox of date, the astronomical-ephemeris definition and the one behind
    ``GrahaPosition.retrograde`` (default).  ``SIDEREAL``: zero speed against
    the chosen ayanamsa, i.e. the turning point of the sidereal longitude.
    The two differ by the ayanamsa rate (~50"/yr), which moves a Saturn
    station by tens of minutes.
    """

    TROPICAL = "tropical"
    SIDEREAL = "sidereal"


class StationKind(str, Enum):
    RETROGRADE = "retrograde"  # speed turns from + to - (stationary retrograde)
    DIRECT = "direct"  # speed turns from - to + (stationary direct)


@dataclass(frozen=True, slots=True)
class Ingress:
    """A graha entering a new sign / nakshatra / pada."""

    body: Body
    moment_utc: datetime
    kind: IngressKind
    boundary_longitude: float  # sidereal, [0, 360)
    from_index: int
    to_index: int
    from_name: str
    to_name: str
    retrograde: bool  # True if entered moving backwards (a re-entry)
    settings: Settings


@dataclass(frozen=True, slots=True)
class Station:
    body: Body
    moment_utc: datetime
    kind: StationKind
    sidereal_longitude: float
    frame: StationFrame
    settings: Settings


@dataclass(frozen=True, slots=True)
class Crossing:
    """The body passing an exact sidereal longitude (e.g. a natal point)."""

    body: Body
    moment_utc: datetime
    target_longitude: float
    retrograde: bool
    settings: Settings


@dataclass(frozen=True, slots=True)
class SignPeriod:
    """Interval ``[start, end)`` during which ``body`` stays in one division.

    ``start``/``end`` are clipped to the searched range; the flags say whether
    the true entry/exit lies outside it.
    """

    body: Body
    kind: IngressKind
    index: int
    name: str
    start_utc: datetime
    end_utc: datetime
    entered_retrograde: bool | None  # None when the entry is before the range
    starts_before_range: bool
    ends_after_range: bool


# ---------------------------------------------------------------------------
# helpers


def _aware_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        raise ValueError("moments must be timezone-aware")
    return moment.astimezone(UTC)


def _wrap180(x: float) -> float:
    """(M) Angle reduced to (-180, 180]."""
    y = math.fmod(x, 360.0)
    if y > 180.0:
        y -= 360.0
    elif y <= -180.0:
        y += 360.0
    return y


def division_name(kind: IngressKind, index: int) -> str:
    """Name of a sign, nakshatra or pada (``"Ashwini 1"``) by index."""
    if kind is IngressKind.SIGN:
        return SIGNS[index]
    if kind is IngressKind.NAKSHATRA:
        return NAKSHATRAS[index]
    return f"{NAKSHATRAS[index // 4]} {index % 4 + 1}"


def division_index(longitude: float, kind: IngressKind) -> int:
    """(M) Index of the division containing a sidereal longitude.

    Multiplies before dividing (CONTRIBUTING.md) so exact edges fall in the
    upper division.
    """
    n = _DIVISIONS[kind]
    return min(math.floor((longitude % 360.0) * n / 360.0), n - 1)


def _refine(
    f: Callable[[float], float], a: float, b: float, fa: float, fb: float, tol: float
) -> float:
    """(M) Root of ``f`` in ``[a, b]`` with ``fa * fb <= 0``.

    Illinois-modified regula falsi.  When two successive iterates agree to
    ``tol / 4`` the root is bracketed explicitly by probing ``x -/+ tol/4``.
    Every fourth step is a bisection, so convergence is never much slower
    than bisection.  Returns a point within ``tol / 2`` of a sign change.
    """
    if fa == 0.0:
        return a
    if fb == 0.0:
        return b
    if fa * fb > 0.0:
        raise ValueError("root not bracketed")
    side = 0
    prev = None
    q = tol / 4.0
    for it in range(400):
        if b - a < tol:
            break
        if it % 4 == 3:
            x = 0.5 * (a + b)
        else:
            x = (a * fb - b * fa) / (fb - fa)
            if not a < x < b:
                x = 0.5 * (a + b)
        if prev is not None and abs(x - prev) < q:
            lo, hi = max(a, x - q), min(b, x + q)
            flo, fhi = f(lo), f(hi)
            if flo * fhi <= 0.0:
                return 0.5 * (lo + hi)
            # not bracketed yet: keep the half that still holds the root
            if fa * flo > 0.0:
                a, fa = hi, fhi
            else:
                b, fb = lo, flo
            prev = None
            side = 0
            continue
        prev = x
        fx = f(x)
        if fx == 0.0:
            return x
        if fa * fx < 0.0:
            b, fb = x, fx
            if side == -1:
                fa *= 0.5
            side = -1
        else:
            a, fa = x, fx
            if side == 1:
                fb *= 0.5
            side = 1
    return 0.5 * (a + b)


class _Tracker:
    """Sidereal (and tropical) longitude of one body as a function of days.

    ``x`` is days from ``epoch`` (UTC).  Values are cached because the
    root finders revisit points.
    """

    def __init__(
        self, body: Body, epoch: datetime, settings: Settings, backend: SkyfieldBackend
    ) -> None:
        self.body = body
        self.epoch = epoch
        self.settings = settings
        self.be = backend
        self.model = resolve(settings.ayanamsa, backend)
        self.true_node = settings.node_type is NodeType.TRUE
        self.is_node = body in (Body.RAHU, Body.KETU)
        self._sid: dict[float, float] = {}
        self._trop: dict[float, float] = {}
        self._epoch_jd = backend.utc_jd(epoch)

    def moment(self, x: float) -> datetime:
        return self.epoch + timedelta(days=x)

    def prefill(self, xs, frame: StationFrame | None = None) -> None:
        """Fill the cache for many ``x`` in one vectorised call (sidereal,
        or tropical with ``frame=StationFrame.TROPICAL``)."""
        tropical = frame is StationFrame.TROPICAL
        cache = self._trop if tropical else self._sid
        todo = sorted({float(x) for x in xs if x not in cache})
        if len(todo) < _BATCH_MIN:
            return
        utc_jd = self._epoch_jd + np.asarray(todo)
        if tropical:
            jd_tt = self.be.jd_tt_from_utc_jd(utc_jd)
            if self.is_node:
                lon = self.be.lunar_nodes_at(jd_tt, self.true_node).longitude + self._node_shift()
            else:
                lon = self.be.bodies_at(jd_tt, self.body).longitude
        else:
            lon = sidereal_positions(utc_jd, (self.body,), self.settings, self.be)[
                self.body
            ].longitude
        for x, v in zip(todo, np.asarray(lon) % 360.0):
            cache[x] = float(v)

    def coarse_speeds(self, xs, frame: StationFrame) -> list[float]:
        """:meth:`coarse_speed` for many ``x`` in one vectorised call."""
        utc_jd = self._epoch_jd + np.asarray(xs, dtype=float)
        jd_tt = self.be.jd_tt_from_utc_jd(utc_jd)
        if self.is_node:
            rate = self.be.lunar_nodes_at(jd_tt, self.true_node).longitude_speed
        else:
            rate = self.be.bodies_at(jd_tt, self.body).longitude_speed
        rate = np.asarray(rate, dtype=float)
        if frame is StationFrame.SIDEREAL:
            try:
                drift = (self.model.mean(jd_tt + 1.0) - self.model.mean(jd_tt - 1.0)) / 2.0
            except TypeError:  # an evaluator that takes one instant at a time
                drift = np.array(
                    [(self.model.mean(j + 1.0) - self.model.mean(j - 1.0)) / 2.0 for j in jd_tt]
                )
            rate = rate - drift
        return [float(r) for r in rate]

    def _node_shift(self) -> float:
        return 180.0 if self.body is Body.KETU else 0.0

    def sidereal(self, x: float) -> float:
        v = self._sid.get(x)
        if v is not None:
            return v
        t = self.moment(x)
        if self.is_node and not self.true_node:
            # Mean node: nutation cancels between the node and the true
            # ayanamsa, so sidereal = mean-equinox node - mean ayanamsa.
            jd = self.be.jd_tt(t)
            v = float(mean_node_longitude(jd) - self.model.mean(jd) + self._node_shift()) % 360.0
        else:
            eo = self.be.earth_orientation(t)
            ayan = self.model.true(eo.jd_tt, eo.nutation_longitude)
            v = float(self._tropical_at(t) - ayan) % 360.0
        self._sid[x] = v
        return v

    def _tropical_at(self, t: datetime) -> float:
        if self.is_node:
            lon = self.be.lunar_node(t, self.true_node).longitude
            return float(lon + self._node_shift()) % 360.0
        return float(self.be.body(t, self.body).longitude)

    def tropical(self, x: float) -> float:
        v = self._trop.get(x)
        if v is None:
            v = self._tropical_at(self.moment(x))
            self._trop[x] = v
        return v

    def speed(self, x: float, frame: StationFrame) -> float:
        """Exact (numerical) longitude speed in deg/day."""
        f = self.sidereal if frame is StationFrame.SIDEREAL else self.tropical
        h = SPEED_STEP_DAYS
        return _wrap180(f(x + h) - f(x - h)) / (2.0 * h)

    def coarse_speed(self, x: float, frame: StationFrame) -> float:
        """Backend rate (cheap) used only to bracket stations."""
        t = self.moment(x)
        if self.is_node:
            rate = self.be.lunar_node(t, self.true_node).longitude_speed
        else:
            rate = self.be.body(t, self.body).longitude_speed
        if frame is StationFrame.SIDEREAL:
            jd = self.be.jd_tt(t)
            rate -= (self.model.mean(jd + 1.0) - self.model.mean(jd - 1.0)) / 2.0
        return float(rate)


def _narrow(
    brackets: list[tuple[float, float]],
    values: Callable[[list[float]], None],
    f: Callable[[float], float] | list[Callable[[float], float]],
) -> list[tuple[float, float]]:
    """(M) Shrink each ``(a, b)`` holding one sign change of ``f`` (one
    function for all, or one per bracket) to the 1/(NARROW_POINTS - 1) of it
    that still holds it, NARROW_PASSES times.  ``values(points)`` is called
    first with every point of a pass, so the caller can evaluate them all in
    one vectorised call."""
    fs = f if isinstance(f, list) else [f] * len(brackets)
    for _ in range(NARROW_PASSES):
        grids = [
            [a + (b - a) * i / (NARROW_POINTS - 1) for i in range(NARROW_POINTS)]
            for a, b in brackets
        ]
        values([x for g in grids for x in g])
        out = []
        for (a, b), g, fn in zip(brackets, grids, fs):
            ys = [fn(x) for x in g]
            for i in range(NARROW_POINTS - 1):
                if ys[i] == 0.0 or ys[i] * ys[i + 1] <= 0.0:
                    out.append((g[i], g[i + 1]))
                    break
            else:  # pragma: no cover - the root was bracketed by the caller
                out.append((a, b))
        brackets = out
    return brackets


def _can_station(body: Body, settings: Settings) -> bool:
    if body in _NEVER_STATIONARY:
        return False
    if body in (Body.RAHU, Body.KETU):
        return settings.node_type is NodeType.TRUE
    return True


def _station_roots(tr: _Tracker, x0: float, x1: float, frame: StationFrame) -> list[float]:
    """(M) Station instants (days) in ``[x0, x1]`` for the given frame."""
    if not _can_station(tr.body, tr.settings):
        return []
    step = STATION_SCAN_DAYS[tr.body]
    n = max(1, math.ceil((x1 - x0) / step))
    grid = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    coarse = tr.coarse_speeds(grid, frame)
    roots: list[float] = []
    h = SPEED_STEP_DAYS

    def exact(x: float) -> float:
        return tr.speed(x, frame)

    def speeds_at(xs: list[float]) -> None:
        tr.prefill([y for x in xs for y in (x - h, x + h)], frame)

    margin = step / 2.0
    cells = [i for i in range(n) if (coarse[i] > 0.0) != (coarse[i + 1] > 0.0)]
    speeds_at(
        [x for i in cells for x in (grid[i], grid[i + 1], grid[i] - margin, grid[i + 1] + margin)]
    )
    brackets: list[tuple[float, float]] = []
    for i in cells:
        a, b = grid[i], grid[i + 1]
        fa, fb = exact(a), exact(b)
        if fa * fb > 0.0:
            # Coarse and exact rates disagree in sign near an end point;
            # the exact root is within a small margin outside the cell.
            if (fa > 0.0) == (coarse[i] > 0.0):
                b = b + margin
                fb = exact(b)
            else:
                a = a - margin
                fa = exact(a)
            if fa * fb > 0.0:  # pragma: no cover - defensive
                continue
        brackets.append((a, b))
    for a, b in _narrow(brackets, speeds_at, exact):
        r = _refine(exact, a, b, exact(a), exact(b), TIME_TOLERANCE_DAYS)
        if x0 <= r <= x1 and not any(abs(r - q) < 1e-3 for q in roots):
            roots.append(r)
    return sorted(roots)


def _crossings_in(
    tr: _Tracker, x0: float, x1: float, n: int, offset: float
) -> list[tuple[float, int, bool]]:
    """(M) Crossings of ``offset + k * 360 / n`` in ``[x0, x1]``.

    Returns ``(x, k mod n, retrograde)`` where ``k`` labels the boundary.
    """
    segments: list[tuple[float, float]] = []
    edges = [x0, *_station_roots(tr, x0, x1, StationFrame.SIDEREAL), x1]
    for a, b in itertools.pairwise(edges):
        if b > a:
            segments.append((a, b))
    chunk = CHUNK_DAYS[tr.body]
    grids = []
    for sa, sb in segments:
        m = max(1, math.ceil((sb - sa) / chunk))
        grids.append([sa + (sb - sa) * i / m for i in range(m + 1)])
    tr.prefill([x for g in grids for x in g])
    found: list[tuple[float, float, float, int, bool]] = []
    for xs in grids:
        for a, b in itertools.pairwise(xs):
            la = tr.sidereal(a) - offset
            lb = la + _wrap180(tr.sidereal(b) - offset - la)
            if lb == la:
                continue
            retro = lb < la
            lo, hi = (lb, la) if retro else (la, lb)
            # boundaries B_k = k*360/n with lo < B_k <= hi (multiply first)
            k_first = math.floor(lo * n / 360.0) + 1
            k_last = math.floor(hi * n / 360.0)
            for k in range(k_first, k_last + 1):
                found.append((a, b, k * 360.0 / n + offset, k, retro))

    # Narrow every bracket together, pass by pass, each against its boundary.
    def crossing(boundary: float) -> Callable[[float], float]:
        return lambda x: _wrap180(tr.sidereal(x) - boundary)

    fs = [crossing(boundary) for _, _, boundary, _, _ in found]
    narrowed = _narrow([(a, b) for a, b, *_ in found], tr.prefill, fs)
    out: list[tuple[float, int, bool]] = []
    for (a, b), g, (_, _, _, k, retro) in zip(narrowed, fs, found):
        r = _refine(g, a, b, g(a), g(b), TIME_TOLERANCE_DAYS)
        out.append((r, k % n, retro))
    out.sort()
    return out


def _setup(
    start: datetime,
    end: datetime,
    settings: Settings | None,
    backend: SkyfieldBackend | None,
) -> tuple[datetime, float, Settings, SkyfieldBackend]:
    s = _aware_utc(start)
    e = _aware_utc(end)
    if e <= s:
        raise ValueError("end must be after start")
    return s, (e - s).total_seconds() / 86_400.0, settings or Settings(), backend or get_backend()


# ---------------------------------------------------------------------------
# public API


def sidereal_longitude(
    body: Body,
    moment: datetime,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
) -> float:
    """(A) Sidereal longitude of a graha at an instant (same as ``rasi_chart``)."""
    tr = _Tracker(body, _aware_utc(moment), settings or Settings(), backend or get_backend())
    return tr.sidereal(0.0)


def find_ingresses(
    body: Body,
    start: datetime,
    end: datetime,
    kind: IngressKind = IngressKind.SIGN,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
) -> tuple[Ingress, ...]:
    """(A/M) Every entry of ``body`` into a new sign/nakshatra/pada in ``[start, end]``.

    Retrograde re-entries are separate ingresses with ``retrograde=True``;
    Rahu/Ketu (mean nodes) always ingress retrograde.  Instants are accurate
    to about 0.25 s of the ephemeris + ayanamsa model.
    """
    s, span, st, be = _setup(start, end, settings, backend)
    tr = _Tracker(body, s, st, be)
    n = _DIVISIONS[kind]
    out = []
    for x, k, retro in _crossings_in(tr, 0.0, span, n, 0.0):
        to_idx = (k - 1) % n if retro else k
        from_idx = k if retro else (k - 1) % n
        out.append(
            Ingress(
                body=body,
                moment_utc=tr.moment(x),
                kind=kind,
                boundary_longitude=(k * 360.0 / n) % 360.0,
                from_index=from_idx,
                to_index=to_idx,
                from_name=division_name(kind, from_idx),
                to_name=division_name(kind, to_idx),
                retrograde=retro,
                settings=st,
            )
        )
    return tuple(out)


def find_stations(
    body: Body,
    start: datetime,
    end: datetime,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
    frame: StationFrame = StationFrame.TROPICAL,
) -> tuple[Station, ...]:
    """(A) Stationary-retrograde and stationary-direct instants in ``[start, end]``.

    Empty for the Sun, the Moon and the mean nodes (which never station).
    """
    s, span, st, be = _setup(start, end, settings, backend)
    tr = _Tracker(body, s, st, be)
    out = []
    for x in _station_roots(tr, 0.0, span, frame):
        before = tr.speed(x - 0.5, frame)
        kind = StationKind.RETROGRADE if before > 0.0 else StationKind.DIRECT
        out.append(Station(body, tr.moment(x), kind, tr.sidereal(x), frame, st))
    return tuple(out)


def find_longitude_crossings(
    body: Body,
    target_longitude: float,
    start: datetime,
    end: datetime,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
) -> tuple[Crossing, ...]:
    """(A/M) Instants when ``body`` is exactly at a sidereal longitude.

    Use it for exact transits over natal points (conjunction), or pass
    ``natal + angle`` for an exact aspect.  Retrograde passes are included.
    """
    s, span, st, be = _setup(start, end, settings, backend)
    tr = _Tracker(body, s, st, be)
    target = target_longitude % 360.0
    return tuple(
        Crossing(body, tr.moment(x), target, retro, st)
        for x, _, retro in _crossings_in(tr, 0.0, span, 1, target)
    )


def find_natal_conjunctions(
    body: Body,
    natal_longitude: float,
    start: datetime,
    end: datetime,
    aspect_angle: float = 0.0,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
) -> tuple[Crossing, ...]:
    """(A/M) Exact conjunctions (``aspect_angle=0``) or aspects of ``body`` to a natal longitude.

    The transiting body is at ``natal_longitude + aspect_angle`` at each
    returned instant (e.g. 180 for the exact opposition).
    """
    return find_longitude_crossings(
        body, natal_longitude + aspect_angle, start, end, settings, backend
    )


def division_periods(
    body: Body,
    start: datetime,
    end: datetime,
    kind: IngressKind = IngressKind.SIGN,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
) -> tuple[SignPeriod, ...]:
    """(A/M) Consecutive intervals of ``body`` in one sign/nakshatra/pada.

    The periods tile ``[start, end)`` exactly; each boundary is an ingress
    from :func:`find_ingresses` (retrograde re-entries included).
    """
    s, _, st, be = _setup(start, end, settings, backend)
    e = _aware_utc(end)
    ingresses = find_ingresses(body, s, e, kind, st, be)
    idx = division_index(sidereal_longitude(body, s, st, be), kind)
    periods: list[SignPeriod] = []
    cur_start, cur_retro, before = s, None, True
    for ing in ingresses:
        periods.append(
            SignPeriod(
                body, kind, idx, division_name(kind, idx), cur_start, ing.moment_utc,
                cur_retro, before, False,
            )
        )  # fmt: skip
        idx, cur_start, cur_retro, before = ing.to_index, ing.moment_utc, ing.retrograde, False
    periods.append(
        SignPeriod(body, kind, idx, division_name(kind, idx), cur_start, e, cur_retro, before, True)
    )
    return tuple(periods)
