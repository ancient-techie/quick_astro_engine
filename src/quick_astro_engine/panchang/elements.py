"""The five limbs with start and end instants (A/M/T).

Each limb is a step function ``floor(f(t) * parts / 360)`` of a smooth angle
``f`` (docs/research/02 sec. 5):

=========  =====================================  =====  ==========================
Limb       f(t)                                   parts  Source
=========  =====================================  =====  ==========================
Tithi      Moon - Sun (elongation)                30     Surya Siddhanta 2.64, 66
Karana     Moon - Sun                             60     Surya Siddhanta 2.67-69
Nakshatra  sidereal Moon                          27     Surya Siddhanta 2.64
Pada       sidereal Moon                          108    quarter nakshatra
Yoga       sidereal Sun + sidereal Moon           27     Surya Siddhanta 2.65
=========  =====================================  =====  ==========================

For a Vedic day [sunrise, next sunrise) every element that is current at
any moment of the day is returned with its true start and end, which may lie
before sunrise or after the next sunrise.  An element that starts and ends
inside the day is *kshaya* (no sunrise falls in it); one that contains both
sunrises is *vriddhi* (it rules two days).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..astronomy.events import find_boundaries, next_crossing, previous_crossing
from ..constants import NAKSHATRAS, VIMSHOTTARI_ORDER, Body
from . import names
from .settings import KaranaOrder

AngleFn = Callable[[datetime], float]

# (A) Mean rates in degrees per day, used only to predict search windows.
#: Mean synodic month 29.530589 d (Meeus ch. 49).
RATE_ELONGATION = 360.0 / 29.530589
#: Mean sidereal month 27.321662 d (Meeus ch. 49), Moon's sidereal rate.
RATE_MOON = 360.0 / 27.321662
#: Sidereal year 365.256363 d, Sun's sidereal rate.
RATE_SUN = 360.0 / 365.256363
RATE_YOGA = RATE_MOON + RATE_SUN

#: Grid step for day searches: the fastest of these angles moves < 17 deg/day,
#: so 6 h steps change it by < 4.3 deg, below every span (6 deg karana).
STEP = timedelta(hours=6)
#: How far beyond a predicted crossing the search may walk, and its step.
#: Predictions from mean rates err by < 0.3 d for one span of any limb.
WINDOW = timedelta(days=1)
WINDOW_STEP = timedelta(hours=3)


@dataclass(frozen=True, slots=True)
class Span:
    """One limb element and the instants (UTC) at which it begins and ends."""

    number: int  # 1-based: tithi 1..30, nakshatra 1..27, yoga 1..27, karana 1..60
    name: str
    tamil: str
    start: datetime
    end: datetime
    kshaya: bool = False  # starts and ends within the day (no sunrise in it)
    vriddhi: bool = False  # contains both this sunrise and the next one

    @property
    def duration(self) -> timedelta:
        return self.end - self.start

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment < self.end


@dataclass(frozen=True, slots=True)
class TithiSpan(Span):
    paksha: str = ""  # "Shukla" (1..15) / "Krishna" (16..30)
    paksha_tamil: str = ""


@dataclass(frozen=True, slots=True)
class NakshatraSpan(Span):
    lord: Body | None = None  # Vimshottari lord


@dataclass(frozen=True, slots=True)
class PadaSpan:
    nakshatra: int  # 1..27
    pada: int  # 1..4
    start: datetime
    end: datetime


@dataclass(frozen=True, slots=True)
class RawSpan:
    index: int  # 0-based index of the step function
    start: datetime
    end: datetime


def step_spans(
    f: AngleFn,
    parts: int,
    sunrise: datetime,
    next_sunrise: datetime,
    rate: float,
) -> list[RawSpan]:
    """(M) Every value of ``floor(f * parts / 360)`` current during [sunrise, next_sunrise).

    ``f`` must be increasing (true for all limb angles).  Boundaries inside
    the day come from a grid search; the start of the first element and the
    end of the last come from a predicted search before / after the day.
    """
    span = 360.0 / parts
    inside = find_boundaries(f, sunrise, next_sunrise, span, STEP)
    # A boundary exactly at next sunrise belongs to the next day.
    inside = [b for b in inside if b.instant < next_sunrise]
    first = math.floor(f(sunrise) * parts / 360.0) % parts
    start = previous_crossing(
        f, sunrise, first * 360.0 / parts, rate, window=WINDOW, step=WINDOW_STEP
    )
    last = inside[-1].index_after if inside else first
    end = next_crossing(
        f, next_sunrise, ((last + 1) % parts) * 360.0 / parts, rate, window=WINDOW, step=WINDOW_STEP
    )
    out: list[RawSpan] = []
    index, begin = first, start
    for b in inside:
        out.append(RawSpan(index, begin, b.instant))
        index, begin = b.index_after, b.instant
    out.append(RawSpan(index, begin, end))
    return out


def _flags(raw: RawSpan, sunrise: datetime, next_sunrise: datetime) -> tuple[bool, bool]:
    kshaya = raw.start > sunrise and raw.end < next_sunrise
    vriddhi = raw.start <= sunrise and raw.end >= next_sunrise
    return kshaya, vriddhi


def tithi_number(elongation: float) -> int:
    """(M) Tithi 1..30 from the Moon-Sun elongation (12 deg each)."""
    return min(math.floor((elongation % 360.0) * 30 / 360.0), 29) + 1


def karana_number(elongation: float) -> int:
    """(M) Karana 1..60 from the elongation (6 deg each)."""
    return min(math.floor((elongation % 360.0) * 60 / 360.0), 59) + 1


def yoga_number(sidereal_sum: float) -> int:
    """(M) Nitya yoga 1..27 from (sidereal Sun + sidereal Moon) mod 360."""
    return min(math.floor((sidereal_sum % 360.0) * 27 / 360.0), 26) + 1


def karana_names(number: int, order: KaranaOrder = KaranaOrder.MODERN) -> tuple[str, str]:
    """(T) (Sanskrit, Tamil) name of karana ``number`` 1..60.

    1 = Kimstughna; 2..57 = the seven movable karanas cycling from Bava
    (eight rounds); 58 = Shakuni; 59 = Chatushpada; 60 = Naga (modern order).
    The Surya Siddhanta literal order swaps 59 and 60.
    """
    if not 1 <= number <= 60:
        raise ValueError("karana number must be 1..60")
    if number == 1:
        return names.KIMSTUGHNA
    if number <= 57:
        i = (number - 2) % 7
        return names.MOVABLE_KARANAS[i], names.MOVABLE_KARANAS_TAMIL[i]
    if number == 58:
        return names.SHAKUNI
    fixed = (names.CHATUSHPADA, names.NAGA)
    if order is KaranaOrder.SURYA_SIDDHANTA_LITERAL:
        fixed = (names.NAGA, names.CHATUSHPADA)
    return fixed[number - 59]


def tithi_spans(
    elongation: AngleFn, sunrise: datetime, next_sunrise: datetime
) -> tuple[TithiSpan, ...]:
    out = []
    for raw in step_spans(elongation, 30, sunrise, next_sunrise, RATE_ELONGATION):
        n = raw.index + 1
        name, tamil = names.tithi_names(n)
        p = 0 if n <= 15 else 1
        kshaya, vriddhi = _flags(raw, sunrise, next_sunrise)
        out.append(
            TithiSpan(
                n,
                name,
                tamil,
                raw.start,
                raw.end,
                kshaya,
                vriddhi,
                names.PAKSHA_NAMES[p],
                names.PAKSHA_TAMIL[p],
            )
        )
    return tuple(out)


def karana_spans(
    elongation: AngleFn,
    sunrise: datetime,
    next_sunrise: datetime,
    order: KaranaOrder = KaranaOrder.MODERN,
) -> tuple[Span, ...]:
    out = []
    for raw in step_spans(elongation, 60, sunrise, next_sunrise, RATE_ELONGATION):
        n = raw.index + 1
        name, tamil = karana_names(n, order)
        kshaya, vriddhi = _flags(raw, sunrise, next_sunrise)
        out.append(Span(n, name, tamil, raw.start, raw.end, kshaya, vriddhi))
    return tuple(out)


def yoga_spans(yoga_sum: AngleFn, sunrise: datetime, next_sunrise: datetime) -> tuple[Span, ...]:
    out = []
    for raw in step_spans(yoga_sum, 27, sunrise, next_sunrise, RATE_YOGA):
        kshaya, vriddhi = _flags(raw, sunrise, next_sunrise)
        out.append(
            Span(
                raw.index + 1,
                names.YOGA_NAMES[raw.index],
                names.YOGA_TAMIL[raw.index],
                raw.start,
                raw.end,
                kshaya,
                vriddhi,
            )
        )
    return tuple(out)


def nakshatra_and_pada_spans(
    moon_sidereal: AngleFn, sunrise: datetime, next_sunrise: datetime
) -> tuple[tuple[NakshatraSpan, ...], tuple[PadaSpan, ...]]:
    """Nakshatras and padas current during the day.

    Padas come from one 108-part search; nakshatra boundaries are the pada
    boundaries at multiples of 4, plus the true start of the first and end
    of the last nakshatra (searched separately when the day begins or ends
    inside a nakshatra's later padas).
    """
    padas = step_spans(moon_sidereal, 108, sunrise, next_sunrise, RATE_MOON)
    pada_out = tuple(PadaSpan(p.index // 4 + 1, p.index % 4 + 1, p.start, p.end) for p in padas)
    # Group padas into nakshatras.
    groups: list[list[RawSpan]] = []
    for p in padas:
        if groups and groups[-1][0].index // 4 == p.index // 4:
            groups[-1].append(p)
        else:
            groups.append([p])
    out = []
    for gi, group in enumerate(groups):
        nak = group[0].index // 4
        start, end = group[0].start, group[-1].end
        if gi == 0 and group[0].index % 4 != 0:
            start = previous_crossing(
                moon_sidereal,
                sunrise,
                nak * 360.0 / 27,
                RATE_MOON,
                window=WINDOW,
                step=WINDOW_STEP,
            )
        if gi == len(groups) - 1 and group[-1].index % 4 != 3:
            end = next_crossing(
                moon_sidereal,
                next_sunrise,
                ((nak + 1) % 27) * 360.0 / 27,
                RATE_MOON,
                window=WINDOW,
                step=WINDOW_STEP,
            )
        raw = RawSpan(nak, start, end)
        kshaya, vriddhi = _flags(raw, sunrise, next_sunrise)
        out.append(
            NakshatraSpan(
                nak + 1,
                NAKSHATRAS[nak],
                names.NAKSHATRA_TAMIL[nak],
                start,
                end,
                kshaya,
                vriddhi,
                VIMSHOTTARI_ORDER[nak % 9],
            )
        )
    return tuple(out), pada_out
