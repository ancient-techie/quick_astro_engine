"""Generic machinery for nakshatra-based dasha systems.

A dasha system (T) is a cyclic sequence of lords with a length in years for
each, a rule that picks the running lord and the elapsed fraction of its
period at birth, and a rule for sub-periods.  Everything else here is
arithmetic (M):

* All period boundaries are kept as exact :class:`fractions.Fraction`
  offsets, in dasha years, from the birth instant.  A boundary is always
  ``parent.start + parent.length * cumulative_years / cycle_years`` computed
  from scratch, so nothing accumulates rounding error, children sum exactly
  to their parent, and neighbouring periods share their boundary exactly.
* Offsets are turned into instants only at the edge: years x days-per-year
  (:class:`YearLength`) x 86 400 s, rounded once to the microsecond and added
  to the birth instant (UTC).  Days are therefore counted on the UTC civil
  time scale (leap seconds ignored, < 1 min over a lifetime), which follows
  the "JD (UT)" recommendation in R3 "Conflicting conventions".
* Periods are half-open ``[start, end)``.
* Sub-periods are generated lazily (:meth:`DashaPeriod.sub_periods`).
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from decimal import Decimal
from enum import Enum
from fractions import Fraction
from zoneinfo import ZoneInfo

from ..chart.birth import BirthData
from ..constants import NAKSHATRAS, Body
from ..settings import Settings

#: (T) Names of the levels, 1-based.  R3 section 2.3 (PVR ch. 16).
LEVEL_NAMES: tuple[str, ...] = (
    "Mahadasha",
    "Antardasha",
    "Pratyantardasha",
    "Sookshma",
    "Prana",
    "Deha",
)
MAX_LEVELS = len(LEVEL_NAMES)

_MICROSECONDS_PER_DAY = 86_400_000_000


class YearLength(str, Enum):
    """(T) Days in one dasha year.  R3 section 2.4; docs/10 row 12.

    Default :attr:`JULIAN_365_25` (most widely used per secondary sources;
    the Jagannatha Hora default is UNVERIFIED).  Over 120 years Savana (360)
    differs from Julian by 630 days; the others by under a day.
    """

    JULIAN_365_25 = "julian_365.25"
    GREGORIAN_365_2425 = "gregorian_365.2425"  # PVR's "solar year"
    TROPICAL_365_2422 = "tropical_365.2422"  # mean tropical year 365.24219 d, 4 dp
    SIDEREAL_365_25636 = "sidereal_365.25636"  # sidereal year 365.256363 d, 5 dp
    SAVANA_360 = "savana_360"  # used throughout PVR's book (ch. 16)
    CUSTOM = "custom"  # DashaSettings.custom_year_days


#: (A/T) Exact day counts for the named year lengths.  The values are the
#: rounded figures the option names state; for other values (for example
#: 365.24219 or 365.256363) use :attr:`YearLength.CUSTOM`.
YEAR_DAYS: Mapping[YearLength, Fraction] = {
    YearLength.JULIAN_365_25: Fraction("365.25"),
    YearLength.GREGORIAN_365_2425: Fraction("365.2425"),
    YearLength.TROPICAL_365_2422: Fraction("365.2422"),
    YearLength.SIDEREAL_365_25636: Fraction("365.25636"),
    YearLength.SAVANA_360: Fraction(360),
}


def _as_fraction(value: Fraction | Decimal | float | str) -> Fraction:
    # Floats are read through their shortest repr so that 365.2425 means the
    # decimal 365.2425, not the nearest binary double.
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("custom_year_days must be finite")
        return Fraction(repr(value))
    return Fraction(value)


@dataclass(frozen=True, slots=True)
class DashaSettings:
    """Options for dasha calculation (recorded on every result).

    * ``year_length`` (T): see :class:`YearLength`; default Julian 365.25 d.
    * ``custom_year_days``: required with ``YearLength.CUSTOM``; any exact
      number type (floats are read through their decimal repr).
    * ``levels`` (M): deepest level that :meth:`DashaPeriod.sub_periods` and
      :meth:`DashaTimeline.at` will produce (1 = Mahadasha ... 5 = Prana,
      6 = Deha).  Default 5.
    """

    year_length: YearLength = YearLength.JULIAN_365_25
    custom_year_days: Fraction | None = None
    levels: int = 5

    def __post_init__(self) -> None:
        if self.year_length is YearLength.CUSTOM:
            if self.custom_year_days is None:
                raise ValueError("YearLength.CUSTOM needs custom_year_days")
            days = _as_fraction(self.custom_year_days)
            if days <= 0:
                raise ValueError("custom_year_days must be positive")
            object.__setattr__(self, "custom_year_days", days)
        elif self.custom_year_days is not None:
            raise ValueError("custom_year_days is only used with YearLength.CUSTOM")
        if not 1 <= self.levels <= MAX_LEVELS:
            raise ValueError(f"levels must be between 1 and {MAX_LEVELS}")

    @property
    def year_days(self) -> Fraction:
        """Exact number of days in one dasha year."""
        if self.year_length is YearLength.CUSTOM:
            assert self.custom_year_days is not None
            return Fraction(self.custom_year_days)
        return YEAR_DAYS[self.year_length]


@dataclass(frozen=True, slots=True)
class StartingPoint:
    """Where the dasha cycle stands at birth.

    ``lord`` is the running mahadasha lord, ``fraction_elapsed`` the exact
    fraction of its period already gone, ``nakshatra_index`` the janma
    nakshatra (0 = Ashwini).
    """

    lord: Body
    fraction_elapsed: Fraction
    nakshatra_index: int


class DashaSystem(ABC):
    """Interface of a cyclic dasha system (extension point, docs/07).

    Subclasses provide the sequence of lords, the years of each, and the
    starting rule.  The default sub-period rule (M) starts from the parent's
    own lord, follows the main sequence cyclically and gives each child
    ``parent_length x years[child] / total_years``; override
    :meth:`sub_sequence` / :meth:`sub_fraction` for systems that differ.
    """

    name: str
    sequence: tuple[Body, ...]
    years: Mapping[Body, Fraction]

    @property
    def total_years(self) -> Fraction:
        """(M) Length of one full cycle, in dasha years."""
        return sum((self.years[b] for b in self.sequence), Fraction(0))

    @abstractmethod
    def starting_point(self, moon_longitude: Fraction) -> StartingPoint:
        """(T/M) Running lord and elapsed fraction for an exact Moon longitude."""

    def rotation(self, first: Body) -> tuple[Body, ...]:
        """(M) The sequence rotated to start at ``first``."""
        i = self.sequence.index(first)
        return self.sequence[i:] + self.sequence[:i]

    def sub_sequence(self, parent: Body) -> tuple[Body, ...]:
        """(T) Order of the sub-periods of a period ruled by ``parent``."""
        return self.rotation(parent)

    def sub_fraction(self, parent: Body, child: Body) -> Fraction:
        """(T/M) Share of the parent's length given to ``child``."""
        return self.years[child] / self.total_years

    def label(self, lord: Body) -> str:
        """Display name of a lord."""
        return lord.value


@dataclass(frozen=True, slots=True)
class _Context:
    system: DashaSystem
    birth_utc: datetime
    year_days: Fraction
    levels: int

    def instant(self, years_from_birth: Fraction) -> datetime:
        us = round(years_from_birth * self.year_days * _MICROSECONDS_PER_DAY)
        return self.birth_utc + timedelta(microseconds=us)

    def years_from_birth(self, moment: datetime) -> Fraction:
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise ValueError("moment must be timezone-aware")
        delta = moment.astimezone(UTC) - self.birth_utc
        us = (delta.days * 86_400 + delta.seconds) * 1_000_000 + delta.microseconds
        return Fraction(us, _MICROSECONDS_PER_DAY) / self.year_days


@dataclass(frozen=True, slots=True)
class DashaPeriod:
    """One period at any level (1 = Mahadasha ... 5 = Prana).

    ``start``/``end`` are UTC instants, half-open ``[start, end)``, rounded
    to the microsecond.  ``start_years`` and ``length_years`` are the exact
    values in dasha years, measured from the birth instant (the first
    mahadasha starts before birth, so its ``start_years`` is negative).
    ``lords`` is the chain from the mahadasha lord down to this period.
    """

    lord: Body
    level: int
    lords: tuple[Body, ...]
    start: datetime
    end: datetime
    start_years: Fraction
    length_years: Fraction
    _ctx: _Context = field(repr=False, compare=False)

    @property
    def end_years(self) -> Fraction:
        return self.start_years + self.length_years

    @property
    def level_name(self) -> str:
        return LEVEL_NAMES[self.level - 1]

    @property
    def label(self) -> str:
        """For example ``"Venus-Sun-Moon"``."""
        return "-".join(self._ctx.system.label(b) for b in self.lords)

    @property
    def duration(self) -> timedelta:
        return self.end - self.start

    @property
    def length_days(self) -> Fraction:
        """Exact length in days under the chosen year length."""
        return self.length_years * self._ctx.year_days

    def contains(self, moment: datetime) -> bool:
        """Half-open test ``start <= moment < end``."""
        if moment.tzinfo is None:
            raise ValueError("moment must be timezone-aware")
        return self.start <= moment < self.end

    def sub_periods(self) -> tuple[DashaPeriod, ...]:
        """(M) Children of this period, generated on demand.

        Returns an empty tuple at the deepest level allowed by
        ``DashaSettings.levels``.
        """
        ctx = self._ctx
        if self.level >= ctx.levels:
            return ()
        system = ctx.system
        out = []
        cumulative = Fraction(0)
        for child in system.sub_sequence(self.lord):
            share = system.sub_fraction(self.lord, child)
            start = self.start_years + self.length_years * cumulative
            cumulative += share
            end = self.start_years + self.length_years * cumulative
            out.append(
                DashaPeriod(
                    lord=child,
                    level=self.level + 1,
                    lords=self.lords + (child,),
                    start=ctx.instant(start),
                    end=ctx.instant(end),
                    start_years=start,
                    length_years=end - start,
                    _ctx=ctx,
                )
            )
        return tuple(out)

    def walk(self, depth: int) -> Iterator[DashaPeriod]:
        """Yield every descendant at absolute level ``depth`` (or self)."""
        if depth == self.level:
            yield self
        elif depth > self.level:
            for child in self.sub_periods():
                yield from child.walk(depth)


@dataclass(frozen=True, slots=True)
class DashaTimeline:
    """Dasha periods for one birth.

    ``mahadashas`` holds one full cycle, starting with the (partial)
    mahadasha running at birth, whose notional ``start`` is before birth so
    that every boundary lies on the full-cycle grid.  Later cycles are
    available through :meth:`mahadasha` / :meth:`iter_mahadashas`.
    """

    system: str
    settings: DashaSettings
    birth_utc: datetime
    moon_longitude: float
    nakshatra_index: int
    nakshatra: str
    birth_lord: Body
    fraction_elapsed: Fraction
    balance_years: Fraction
    cycle_start: datetime
    mahadashas: tuple[DashaPeriod, ...]
    chart_settings: Settings | None
    ephemeris: str | None
    _ctx: _Context = field(repr=False, compare=False)

    @property
    def balance(self) -> timedelta:
        """Balance of the birth mahadasha, i.e. ``mahadashas[0].end - birth``."""
        return self.mahadashas[0].end - self.birth_utc

    @property
    def balance_days(self) -> Fraction:
        return self.balance_years * self.settings.year_days

    def __iter__(self) -> Iterator[DashaPeriod]:
        return iter(self.mahadashas)

    def mahadasha(self, index: int) -> DashaPeriod:
        """Mahadasha number ``index`` (0 = the one running at birth; may exceed 8)."""
        if index < 0:
            raise ValueError("index must be >= 0")
        system = self._ctx.system
        order = system.rotation(self.birth_lord)
        cycles, r = divmod(index, len(order))
        start = (
            -system.years[self.birth_lord] * self.fraction_elapsed
            + cycles * system.total_years
            + sum((system.years[b] for b in order[:r]), Fraction(0))
        )
        lord = order[r]
        length = system.years[lord]
        return DashaPeriod(
            lord=lord,
            level=1,
            lords=(lord,),
            start=self._ctx.instant(start),
            end=self._ctx.instant(start + length),
            start_years=start,
            length_years=length,
            _ctx=self._ctx,
        )

    def iter_mahadashas(self, start_index: int = 0) -> Iterator[DashaPeriod]:
        """Endless iterator over mahadashas, repeating the cycle."""
        i = start_index
        while True:
            yield self.mahadasha(i)
            i += 1

    def _mahadasha_index_at(self, moment: datetime) -> int:
        system = self._ctx.system
        rel = self._ctx.years_from_birth(moment) - self.mahadashas[0].start_years
        cycles = math.floor(rel / system.total_years)
        rel -= cycles * system.total_years
        index = cycles * len(system.sequence)
        for lord in system.rotation(self.birth_lord):
            if rel < system.years[lord]:
                break
            rel -= system.years[lord]
            index += 1
        # The exact search above and the microsecond-rounded datetimes agree
        # except within half a microsecond of a boundary; the datetimes are
        # authoritative so that at(p.start) always returns p.
        index = max(index, 0)
        while index > 0 and moment < self.mahadasha(index).start:
            index -= 1
        while moment >= self.mahadasha(index).end:
            index += 1
        return index

    def at(self, moment: datetime, depth: int = 3) -> tuple[DashaPeriod, ...]:
        """Chain of running periods (Mahadasha first) at ``moment``.

        Intervals are half-open, so at an exact boundary the period that
        starts there is returned.  ``depth`` is 1..``settings.levels``.
        Moments before the notional start of the first mahadasha raise.
        """
        if not 1 <= depth <= self.settings.levels:
            raise ValueError(f"depth must be between 1 and {self.settings.levels}")
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise ValueError("moment must be timezone-aware")
        if moment < self.cycle_start:
            raise ValueError("moment is before the start of the first mahadasha")
        period = self.mahadasha(self._mahadasha_index_at(moment))
        chain = [period]
        while len(chain) < depth:
            period = next(c for c in period.sub_periods() if c.start <= moment < c.end)
            chain.append(period)
        return tuple(chain)

    def periods(
        self,
        level: int = 1,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> Iterator[DashaPeriod]:
        """Periods at ``level`` overlapping ``[start, end)``, in time order.

        Defaults: from the start of the first mahadasha to the end of
        ``mahadashas`` (one full cycle).
        """
        if not 1 <= level <= self.settings.levels:
            raise ValueError(f"level must be between 1 and {self.settings.levels}")
        for given in (start, end):
            if given is not None and (given.tzinfo is None or given.utcoffset() is None):
                raise ValueError("start and end must be timezone-aware")
        lo = self.cycle_start if start is None else max(start, self.cycle_start)
        hi = self.mahadashas[-1].end if end is None else end

        def overlapping(p: DashaPeriod) -> Iterator[DashaPeriod]:
            if p.end <= lo or p.start >= hi:
                return
            if p.level == level:
                yield p
                return
            for c in p.sub_periods():
                yield from overlapping(c)

        if lo >= hi:
            return
        for md in self.iter_mahadashas(self._mahadasha_index_at(lo)):
            if md.start >= hi:
                return
            yield from overlapping(md)


def dasha_timeline(
    system: DashaSystem,
    moon_longitude: float | Fraction,
    birth_utc: datetime,
    settings: DashaSettings | None = None,
    *,
    chart_settings: Settings | None = None,
    ephemeris: str | None = None,
) -> DashaTimeline:
    """(M) Build a timeline from an exact Moon longitude and birth instant.

    ``moon_longitude`` is the sidereal longitude in degrees; a float is used
    at its exact binary value (no decimal rounding).
    """
    settings = settings or DashaSettings()
    if birth_utc.tzinfo is None or birth_utc.utcoffset() is None:
        raise ValueError("birth_utc must be timezone-aware")
    birth_utc = birth_utc.astimezone(UTC)
    if isinstance(moon_longitude, float) and not math.isfinite(moon_longitude):
        raise ValueError("moon_longitude must be finite")
    lon = Fraction(moon_longitude) % 360
    sp = system.starting_point(lon)
    ctx = _Context(system, birth_utc, settings.year_days, settings.levels)
    lord_years = system.years[sp.lord]
    timeline = DashaTimeline(
        system=system.name,
        settings=settings,
        birth_utc=birth_utc,
        moon_longitude=float(lon),
        nakshatra_index=sp.nakshatra_index,
        nakshatra=NAKSHATRAS[sp.nakshatra_index],
        birth_lord=sp.lord,
        fraction_elapsed=sp.fraction_elapsed,
        balance_years=lord_years * (1 - sp.fraction_elapsed),
        cycle_start=ctx.instant(-lord_years * sp.fraction_elapsed),
        mahadashas=(),
        chart_settings=chart_settings,
        ephemeris=ephemeris,
        _ctx=ctx,
    )
    cycle = tuple(timeline.mahadasha(i) for i in range(len(system.sequence)))
    object.__setattr__(timeline, "mahadashas", cycle)
    return timeline


def birth_tzinfo(birth: BirthData) -> tzinfo:
    """The time zone a :class:`BirthData` was recorded in.

    IANA zone -> :class:`zoneinfo.ZoneInfo` (historical/DST rules apply at
    each converted instant); fixed offset -> that offset; LMT -> longitude/15 h.
    """
    if birth.utc_offset_hours is not None:
        return timezone(timedelta(hours=birth.utc_offset_hours))
    if birth.lmt:
        return timezone(timedelta(hours=birth.longitude / 15.0))
    assert birth.timezone is not None
    return ZoneInfo(birth.timezone)


def to_birth_timezone(moment: datetime, birth: BirthData | tzinfo | str) -> datetime:
    """Convert a UTC instant (for example ``period.start``) to the birth zone.

    ``birth`` may be the :class:`BirthData`, a ``tzinfo`` or an IANA name.
    """
    if moment.tzinfo is None:
        raise ValueError("moment must be timezone-aware")
    if isinstance(birth, BirthData):
        tz = birth_tzinfo(birth)
    elif isinstance(birth, str):
        tz = ZoneInfo(birth)
    else:
        tz = birth
    return moment.astimezone(tz)
