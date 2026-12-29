"""Sade Sati, Ashtama Shani and Kantaka Shani (T) from Saturn's sign ingresses.

Saturn's sign of transit is counted from the natal Moon sign (whole signs):

* **Sade Sati** ("seven and a half"): Saturn in the 12th, 1st and 2nd from
  the Moon, about 2.5 years each.  Phases: rising (12th), peak (1st, Janma
  Shani) and setting (2nd).
* **Ashtama Shani**: Saturn in the 8th from the Moon.
* **Kantaka Shani**: Saturn in a kendra from the Moon, by default the 4th,
  7th and 10th (:class:`KantakaHouses`); the 4th alone is also called
  Ardhashtama Shani.

These are later (post-classical) traditions in wide use in South India; the
house sets are as commonly stated (UNVERIFIED against a classical verse).
Windows are built from :func:`~.search.division_periods`, so a retrograde
re-entry splits or extends a window exactly at the ingress instants.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..astronomy.skyfield_backend import SkyfieldBackend
from ..chart.rasi import RasiChart
from ..chart.signs import house_from
from ..constants import SIGNS, Body
from ..settings import Settings
from .search import IngressKind, SignPeriod, division_periods


class SadeSatiPhase(str, Enum):
    RISING = "rising"  # Saturn in the 12th from the Moon
    PEAK = "peak"  # Saturn over the Moon sign
    SETTING = "setting"  # Saturn in the 2nd from the Moon


_PHASE_BY_HOUSE = {12: SadeSatiPhase.RISING, 1: SadeSatiPhase.PEAK, 2: SadeSatiPhase.SETTING}


class KantakaHouses(str, Enum):
    """(T) Which kendras from the Moon count as Kantaka Shani."""

    FOUR_SEVEN_TEN = "4_7_10"  # default; the 1st is already Sade Sati's peak
    ALL_KENDRAS = "1_4_7_10"


_KANTAKA = {
    KantakaHouses.FOUR_SEVEN_TEN: frozenset({4, 7, 10}),
    KantakaHouses.ALL_KENDRAS: frozenset({1, 4, 7, 10}),
}


@dataclass(frozen=True, slots=True)
class SaturnSpan:
    """Saturn continuously in one sign, as seen from the natal Moon."""

    house_from_moon: int
    sign_index: int
    sign: str
    start_utc: datetime
    end_utc: datetime
    entered_retrograde: bool | None
    starts_before_range: bool
    ends_after_range: bool


@dataclass(frozen=True, slots=True)
class SadeSatiWindow:
    """One continuous Sade Sati (Saturn never left the 12th-1st-2nd block)."""

    start_utc: datetime
    end_utc: datetime
    spans: tuple[SaturnSpan, ...]  # each with its phase via ``phase_of``
    phases: tuple[SadeSatiPhase, ...]  # phase of each span, same order
    starts_before_range: bool
    ends_after_range: bool


@dataclass(frozen=True, slots=True)
class ShaniPeriod:
    """Continuous stay of Saturn in a set of houses from the Moon."""

    kind: str  # "ashtama" or "kantaka"
    start_utc: datetime
    end_utc: datetime
    spans: tuple[SaturnSpan, ...]
    starts_before_range: bool
    ends_after_range: bool


@dataclass(frozen=True, slots=True)
class SaturnTransitReport:
    moon_sign_index: int
    settings: Settings
    spans: tuple[SaturnSpan, ...]
    sade_sati: tuple[SadeSatiWindow, ...]
    ashtama: tuple[ShaniPeriod, ...]
    kantaka: tuple[ShaniPeriod, ...]
    kantaka_houses: KantakaHouses


def _span(p: SignPeriod, moon_sign: int) -> SaturnSpan:
    return SaturnSpan(
        house_from_moon=house_from(moon_sign, p.index),
        sign_index=p.index,
        sign=SIGNS[p.index],
        start_utc=p.start_utc,
        end_utc=p.end_utc,
        entered_retrograde=p.entered_retrograde,
        starts_before_range=p.starts_before_range,
        ends_after_range=p.ends_after_range,
    )


def _group(spans: tuple[SaturnSpan, ...], houses: frozenset[int]) -> list[tuple[SaturnSpan, ...]]:
    """Maximal runs of consecutive spans whose house is in ``houses``."""
    runs: list[tuple[SaturnSpan, ...]] = []
    cur: list[SaturnSpan] = []
    for s in spans:
        if s.house_from_moon in houses:
            cur.append(s)
        elif cur:
            runs.append(tuple(cur))
            cur = []
    if cur:
        runs.append(tuple(cur))
    return runs


def saturn_transits(
    moon_sign_index: int,
    start: datetime,
    end: datetime,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
    kantaka_houses: KantakaHouses = KantakaHouses.FOUR_SEVEN_TEN,
) -> SaturnTransitReport:
    """(T) Sade Sati, Ashtama and Kantaka Shani windows in ``[start, end)``.

    Windows that run past either end of the range are clipped and flagged.
    Kantaka windows are runs of consecutive spans in the chosen kendras, so
    4th, 7th and 10th stays are separate unless Saturn moves directly from
    one to another (it cannot, except by retrograde re-entry into the same
    sign).
    """
    if not 0 <= moon_sign_index <= 11:
        raise ValueError("moon_sign_index must be 0..11")
    st = settings or Settings()
    periods = division_periods(Body.SATURN, start, end, IngressKind.SIGN, st, backend)
    spans = tuple(_span(p, moon_sign_index) for p in periods)

    sade = []
    for run in _group(spans, frozenset(_PHASE_BY_HOUSE)):
        sade.append(
            SadeSatiWindow(
                run[0].start_utc,
                run[-1].end_utc,
                run,
                tuple(_PHASE_BY_HOUSE[s.house_from_moon] for s in run),
                run[0].starts_before_range,
                run[-1].ends_after_range,
            )
        )

    def periods_for(kind: str, houses: frozenset[int]) -> tuple[ShaniPeriod, ...]:
        out = []
        for run in _group(spans, houses):
            # split runs that change house (e.g. 4th -> 7th is impossible
            # directly, but keep each house separate for clarity)
            cur: list[SaturnSpan] = []
            for s in run:
                if cur and s.house_from_moon != cur[-1].house_from_moon:
                    out.append(_shani(kind, cur))
                    cur = []
                cur.append(s)
            out.append(_shani(kind, cur))
        return tuple(out)

    return SaturnTransitReport(
        moon_sign_index=moon_sign_index,
        settings=st,
        spans=spans,
        sade_sati=tuple(sade),
        ashtama=periods_for("ashtama", frozenset({8})),
        kantaka=periods_for("kantaka", _KANTAKA[kantaka_houses]),
        kantaka_houses=kantaka_houses,
    )


def _shani(kind: str, spans: list[SaturnSpan]) -> ShaniPeriod:
    return ShaniPeriod(
        kind,
        spans[0].start_utc,
        spans[-1].end_utc,
        tuple(spans),
        spans[0].starts_before_range,
        spans[-1].ends_after_range,
    )


def saturn_transits_for_chart(
    natal: RasiChart,
    start: datetime,
    end: datetime,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
    kantaka_houses: KantakaHouses = KantakaHouses.FOUR_SEVEN_TEN,
) -> SaturnTransitReport:
    """(T) :func:`saturn_transits` from a natal chart's Moon sign and settings."""
    return saturn_transits(
        natal.grahas[Body.MOON].sidereal.sign_index,
        start,
        end,
        settings or natal.settings,
        backend,
        kantaka_houses,
    )
