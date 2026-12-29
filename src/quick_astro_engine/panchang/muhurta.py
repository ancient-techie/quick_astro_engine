"""Day-division windows: kalams, muhurtas, Varjyam, hora and Tamil daily items (T/M).

All windows use the actual day length D = sunset - sunrise and night length
N = next sunrise - sunset, never fixed 06:00-18:00 clock hours
(docs/research/02 sec. 4 and 6).  Weekday index W: 0 = Sunday.
Sources for every table are in docs/research/02 sec. 6.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from enum import Enum

from ..constants import Body
from .elements import NakshatraSpan
from .settings import DurmuhurtamTable, NallaNeramRule, TamilAlmanacTables, VarjyamDuration


@dataclass(frozen=True, slots=True)
class Window:
    """A named time window (UTC instants)."""

    name: str
    tamil: str
    start: datetime
    end: datetime
    note: str = ""

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


def portion(start: datetime, end: datetime, parts: int, number: int) -> tuple[datetime, datetime]:
    """(M) The ``number``-th (1-based) of ``parts`` equal portions of [start, end]."""
    if not 1 <= number <= parts:
        raise ValueError("portion number out of range")
    span = end - start
    a = start + span * (number - 1) / parts
    b = end if number == parts else start + span * number / parts
    return a, b


# -- Rahu Kalam, Yamagandam, Kuligai (Gulika Kalam) ---------------------------------

#: (T) Day eighth (1..8 from sunrise) of Rahu Kalam, Sun..Sat.
#: https://en.wikipedia.org/wiki/Rahukala ; hindutone (docs/research/02 sec. 6.1).
RAHU_KALAM_PORTION: tuple[int, ...] = (8, 2, 7, 5, 6, 4, 3)
#: Weekday lords in weekday order (lord index = weekday index).
WEEKDAY_LORDS: tuple[Body, ...] = (
    Body.SUN,
    Body.MOON,
    Body.MARS,
    Body.MERCURY,
    Body.JUPITER,
    Body.VENUS,
    Body.SATURN,
)


def lord_portion(lord_index: int, weekday: int, night: bool = False) -> int:
    """(T) Portion (1..8) ruled by a planet, BPHS 3.66-69.

    Day: portion 1 is ruled by the weekday lord and the next ones follow in
    weekday order; the 8th has no lord.  Night: the sequence starts from the
    lord of the 5th weekday counted from the day's own.
    Gulika = Saturn's portion (lord 6), Yamagandam = Jupiter's (lord 4).
    """
    first = weekday if not night else (weekday + 4) % 7
    return (lord_index - first) % 7 + 1


def kalam_windows(
    weekday: int, sunrise: datetime, sunset: datetime, next_sunrise: datetime
) -> dict[str, Window]:
    """(T) Rahu Kalam, Yamagandam, Kuligai (day) and Yamagandam/Kuligai (night)."""
    out: dict[str, Window] = {}
    s, e = portion(sunrise, sunset, 8, RAHU_KALAM_PORTION[weekday])
    out["rahu_kalam"] = Window("Rahu Kalam", "Raagu Kaalam", s, e)
    s, e = portion(sunrise, sunset, 8, lord_portion(4, weekday))
    out["yamagandam"] = Window("Yamagandam", "Emagandam", s, e)
    s, e = portion(sunrise, sunset, 8, lord_portion(6, weekday))
    out["kuligai"] = Window("Gulika Kalam", "Kuligai", s, e)
    s, e = portion(sunset, next_sunrise, 8, lord_portion(4, weekday, night=True))
    out["yamagandam_night"] = Window(
        "Yamagandam (night)", "Emagandam (iravu)", s, e, "BPHS 3.66-69 fifth-lord rule"
    )
    s, e = portion(sunset, next_sunrise, 8, lord_portion(6, weekday, night=True))
    out["kuligai_night"] = Window(
        "Gulika Kalam (night)", "Kuligai (iravu)", s, e, "BPHS 3.66-69 fifth-lord rule"
    )
    return out


# -- Abhijit and Durmuhurtam ------------------------------------------------------------


def abhijit(weekday: int, sunrise: datetime, sunset: datetime) -> Window:
    """(T) Abhijit muhurta: the 8th of 15 day muhurtas (centred on local apparent noon).

    Drik Panchang marks it unsuitable on Wednesday (docs/research/02 sec. 6.1).
    """
    s, e = portion(sunrise, sunset, 15, 8)
    note = "not observed on Wednesday" if weekday == 3 else ""
    return Window("Abhijit Muhurta", "Abhijit Muhurtham", s, e, note)


#: (T) Durmuhurtam as muhurta numbers (1..15 of the day; negative = night
#: muhurta of N/15 counted from sunset).  docs/research/02 sec. 6.1.
DURMUHURTAM: dict[DurmuhurtamTable, tuple[tuple[int, ...], ...]] = {
    # https://astrosight.ai/dur-muhurtam (most published).
    DurmuhurtamTable.COMMON: ((14,), (9, 12), (4, -7), (8,), (6, 12), (4, 9), (1, 2)),
    # UNVERIFIED variant (PyJHora v5 constants, read as data only).
    DurmuhurtamTable.VARIANT_PYJHORA: ((14,), (9, 12), (4, -5), (8,), (4, 7), (2, 9), (1, 2)),
}


def durmuhurtam(
    weekday: int,
    sunrise: datetime,
    sunset: datetime,
    next_sunrise: datetime,
    table: DurmuhurtamTable,
) -> tuple[Window, ...]:
    out = []
    for n in DURMUHURTAM[table][weekday]:
        if n > 0:
            s, e = portion(sunrise, sunset, 15, n)
            note = f"day muhurta {n} of 15"
        else:
            s, e = portion(sunset, next_sunrise, 15, -n)
            note = f"night muhurta {-n} of 15"
        out.append(Window("Durmuhurtam", "Dhurmuhurtham", s, e, note))
    return tuple(out)


# -- Varjyam and Amrita Kalam ------------------------------------------------------

#: (T) Varjyam start, ghatis after the nakshatra start (of a nominal 60),
#: Ashwini..Revati.  Two independent sources agree on 26 of 27 (DRIK-TY and
#: PyJHora constants; docs/research/02 sec. 6.2).  Mula: 56 (DRIK-TY), with
#: an optional second window at 20 (PyJHora/Ramakumar).
VARJYAM_GHATI: tuple[int, ...] = (
    50, 24, 30, 40, 14, 21, 30, 20, 32, 30, 20, 18, 21, 20,
    14, 14, 10, 14, 56, 24, 20, 10, 10, 18, 16, 24, 30,
)  # fmt: skip
MULA_SECOND_VARJYAM_GHATI = 20
#: (T) Amrita Kalam start, ghatis.  Single secondary source (PyJHora citing
#: K. Ramakumar, "Panchangam Calculations"): UNVERIFIED.
AMRITA_GHATI: tuple[int, ...] = (
    42, 48, 54, 52, 38, 35, 54, 44, 56, 54, 44, 42, 45, 44,
    38, 38, 34, 38, 44, 48, 44, 34, 34, 42, 40, 48, 54,
)  # fmt: skip
VARJYAM_LENGTH_GHATI = 4
#: (T) One ghati = 24 minutes (60 ghatis per day).
GHATI = timedelta(minutes=24)


def _ghati_window(
    nak: NakshatraSpan, ghati: int, mode: VarjyamDuration
) -> tuple[datetime, datetime]:
    if mode is VarjyamDuration.SCALED:
        length = nak.end - nak.start
        start = nak.start + length * ghati / 60
        return start, start + length * VARJYAM_LENGTH_GHATI / 60
    start = nak.start + GHATI * ghati
    return start, start + GHATI * VARJYAM_LENGTH_GHATI


def varjyam_and_amrita(
    nakshatras: Sequence[NakshatraSpan],
    day_start: datetime,
    day_end: datetime,
    mode: VarjyamDuration,
    mula_second: bool,
) -> tuple[tuple[Window, ...], tuple[Window, ...]]:
    """(T) Varjyam and Amrita Kalam windows overlapping [day_start, day_end)."""
    varjyam, amrita = [], []
    for nak in nakshatras:
        i = nak.number - 1
        ghatis = [VARJYAM_GHATI[i]]
        if i == 18 and mula_second:
            ghatis.insert(0, MULA_SECOND_VARJYAM_GHATI)
        for g in ghatis:
            s, e = _ghati_window(nak, g, mode)
            if e > day_start and s < day_end:
                varjyam.append(Window("Varjyam", "Thyajyam", s, e, f"{nak.name}, {g} ghatis"))
        s, e = _ghati_window(nak, AMRITA_GHATI[i], mode)
        if e > day_start and s < day_end:
            amrita.append(
                Window(
                    "Amrita Kalam",
                    "Amirtha Kaalam",
                    s,
                    e,
                    f"{nak.name}, {AMRITA_GHATI[i]} ghatis (table UNVERIFIED)",
                )
            )
    return tuple(varjyam), tuple(amrita)


# -- Hora -------------------------------------------------------------------------

#: (T/A) Chaldean order (descending sidereal period); successive horas follow
#: it, which generates the weekday order.  https://en.wikipedia.org/wiki/Planetary_hours
CHALDEAN_ORDER: tuple[Body, ...] = (
    Body.SATURN,
    Body.JUPITER,
    Body.MARS,
    Body.SUN,
    Body.VENUS,
    Body.MERCURY,
    Body.MOON,
)


@dataclass(frozen=True, slots=True)
class Hora:
    number: int  # 1..24 from sunrise (1..12 day, 13..24 night)
    lord: Body
    start: datetime
    end: datetime


def horas(
    weekday: int, sunrise: datetime, sunset: datetime, next_sunrise: datetime
) -> tuple[Hora, ...]:
    """(T) 12 day horas of D/12 and 12 night horas of N/12, the first ruled by the weekday lord."""
    first = CHALDEAN_ORDER.index(WEEKDAY_LORDS[weekday])
    out = []
    for k in range(24):
        if k < 12:
            s, e = portion(sunrise, sunset, 12, k + 1)
        else:
            s, e = portion(sunset, next_sunrise, 12, k - 11)
        out.append(Hora(k + 1, CHALDEAN_ORDER[(first + k) % 7], s, e))
    return tuple(out)


# -- Gowri Panchangam and Nalla Neram ------------------------------------------------


class Gowri(str, Enum):
    """(T) Gowri Panchangam segment names (Tamil)."""

    AMIRTHAM = "Amirtham"  # nectar
    UTHI = "Uthi"  # (Udhyogam) progress
    LAABAM = "Laabam"  # gain
    DHANAM = "Dhanam"  # wealth
    SUGAM = "Sugam"  # comfort
    ROGAM = "Rogam"  # disease
    SORAM = "Soram"  # theft / loss
    VISHAM = "Visham"  # poison


#: (T) Good segments, by the meaning of the names (UNVERIFIED as the
#: almanac's own classification).
GOOD_GOWRI: frozenset[Gowri] = frozenset(
    {Gowri.AMIRTHAM, Gowri.UTHI, Gowri.LAABAM, Gowri.DHANAM, Gowri.SUGAM}
)


@dataclass(frozen=True, slots=True)
class GowriSegment:
    name: Gowri
    good: bool
    night: bool
    start: datetime
    end: datetime


def gowri(
    weekday: int,
    sunrise: datetime,
    sunset: datetime,
    next_sunrise: datetime,
    tables: TamilAlmanacTables,
) -> tuple[GowriSegment, ...]:
    """(T) Gowri segments (D/8 by day, N/8 by night) from the supplied tables.

    Empty when the owner has not supplied the almanac's Gowri table.
    """
    out: list[GowriSegment] = []
    for rows, night, a, b in (
        (tables.gowri_day, False, sunrise, sunset),
        (tables.gowri_night, True, sunset, next_sunrise),
    ):
        if rows is None:
            continue
        for k, label in enumerate(rows[weekday]):
            g = Gowri(label)
            s, e = portion(a, b, 8, k + 1)
            out.append(GowriSegment(g, g in GOOD_GOWRI, night, s, e))
    return tuple(out)


def nalla_neram(
    rule: NallaNeramRule,
    weekday: int,
    day: date,
    zone: tzinfo,
    gowri_segments: Sequence[GowriSegment],
    tables: TamilAlmanacTables,
) -> tuple[Window, ...]:
    """(T) Nalla Neram windows; empty when the needed table was not supplied."""
    if rule is NallaNeramRule.FROM_GOWRI:
        return tuple(
            Window("Nalla Neram", "Nalla Neram", g.start, g.end, f"Gowri {g.name.value}")
            for g in gowri_segments
            if g.good
        )
    if tables.nalla_neram_fixed is None:
        return ()
    out = []
    for a, b in tables.nalla_neram_fixed[weekday]:
        s = _local(day, a, zone)
        e = _local(day, b, zone)
        if e <= s:
            e += timedelta(days=1)
        out.append(Window("Nalla Neram", "Nalla Neram", s, e, f"almanac table: {tables.source}"))
    return tuple(out)


def _local(day: date, hhmm: str, zone: tzinfo) -> datetime:
    hh, mm = (int(x) for x in hhmm.split(":"))
    return datetime.combine(day, time(hh, mm)).replace(tzinfo=zone).astimezone(UTC)


# -- Soolam, Chandrashtamam, Tamil yogam ------------------------------------------------


@dataclass(frozen=True, slots=True)
class Soolam:
    direction: str
    parigaram: str  # remedy
    source: str
    #: Soola dosha window from sunrise (``soolam_ghatis``); None without one.
    start: datetime | None = None
    end: datetime | None = None
    ghatis: int | None = None


def soolam(
    weekday: int, tables: TamilAlmanacTables, sunrise: datetime | None = None
) -> Soolam | None:
    """(T) Soolam direction, Parigaram and window for the weekday.

    The window starts at sunrise and lasts ``soolam_ghatis[weekday]``
    nazhigai of 24 minutes (fixed clock length, as the almanacs print it).
    None without a table.
    """
    if tables.soolam is None:
        return None
    direction, remedy = tables.soolam[weekday]
    if tables.soolam_ghatis is None or sunrise is None:
        return Soolam(direction, remedy, tables.source)
    g = tables.soolam_ghatis[weekday]
    return Soolam(direction, remedy, tables.source, sunrise, sunrise + timedelta(minutes=24 * g), g)


@dataclass(frozen=True, slots=True)
class Chandrashtamam:
    """While the Moon is in ``moon_sign``, natives of ``natal_rasi`` have the Moon in their 8th."""

    natal_rasi_index: int  # 0 = Mesha
    natal_rasi: str
    natal_rasi_tamil: str
    moon_sign_index: int
    start: datetime
    end: datetime


def chandrashtamam_rasi(moon_sign: int) -> int:
    """(M) Natal rasi r with the Moon in its 8th: moon_sign = r + 7 (mod 12)."""
    return (moon_sign - 7) % 12


@dataclass(frozen=True, slots=True)
class TamilYogam:
    name: str  # as in the supplied table (e.g. Amirtha / Siddha / Marana)
    nakshatra: str
    start: datetime
    end: datetime


def tamil_yogam(
    weekday: int,
    nakshatras: Sequence[NakshatraSpan],
    day_start: datetime,
    day_end: datetime,
    tables: TamilAlmanacTables,
) -> tuple[TamilYogam, ...]:
    """(T) Amirtha / Siddha / Marana yogam from weekday x nakshatra; empty without a table."""
    if tables.tamil_yogam is None:
        return ()
    out = []
    for nak in nakshatras:
        label = tables.tamil_yogam[weekday][nak.number - 1]
        if not label:
            continue
        out.append(TamilYogam(label, nak.name, max(nak.start, day_start), min(nak.end, day_end)))
    return tuple(out)
