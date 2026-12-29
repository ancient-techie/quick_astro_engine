"""Tamil solar calendar, samvatsara, ayana, ritu and the amanta lunar month (A/T).

Tamil solar month (T, ADR 0006): month ``i`` (0 = Chithirai) is the time
the *sidereal* Sun spends in sign ``i`` (0 = Mesha).  The instant the Sun
enters a sign is the sankranti.  Which civil day becomes day 1 of the month
is a regional rule, :class:`~.settings.MonthStartRule`: day 1 is the first
civil date ``D`` whose critical instant ``c(D)`` (sunset by default) is at
or after the sankranti.  The month of any civil date ``D`` is the sign of
the sidereal Sun at ``c(D)``, and its day number counts from that day 1.

Samvatsara (T): the Tamil year begins on Chithirai 1.  The 60 names run from
Prabhava (:data:`~.names.SAMVATSARA_NAMES`).  Anchor and derivation:

* The Tamil year that began in April 2024 is Krodhi, index 37 (0-based) in
  the Prabhava list, and the one that began in April 2025 is Vishvavasu
  (index 38).  Hence index = (Y - 1987) mod 60, Y = Gregorian year in which
  the Tamil year began; 1987 = 2024 - 37 is a Prabhava year.
* The same formula is derived independently in docs/research/02 sec. 5 from
  the Wikipedia *Samvatsara* table (VS 2044 = 1987-88 Prabhava; southern
  luni-solar years begin within weeks of the Tamil year, and since the
  southern reckoning has no expunction the names coincide).
* UNVERIFIED against a printed Tamil almanac; the 2024/2025 names are
  well-known public facts (Tamil New Year "Krodhi" 2024, "Vishvavasu" 2025)
  recalled, not fetched.

Amanta lunar month (T, docs/research/02 sec. 5): from new moon to new moon.
With ``r0`` the sidereal sign of the Sun at the opening new moon, the month
is named ``LUNAR_MONTHS[(r0 + 1) % 12]`` (a month opening with the Sun in
Meena is Chaitra).  If the Sun is in the same sign at both new moons (no
sankranti inside) the month is *adhika* and the next month of the same name
is *nija*; if the Sun moves two signs, a month is *kshaya* (skipped).
Naming rule after Reingold & Dershowitz, *Calendrical Calculations*
(UNVERIFIED citation; consistent with Wikipedia "Hindu calendar").
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, tzinfo

from ..astronomy.events import find_boundaries, next_crossing, previous_crossing
from . import names
from .elements import RATE_ELONGATION, RATE_SUN
from .settings import AyanaRule, MonthStartRule
from .sky import Sky

#: Gregorian year in which a Prabhava Tamil year began (derivation above).
SAMVATSARA_EPOCH_YEAR = 1987


@dataclass(frozen=True, slots=True)
class Sankranti:
    """Entry of the sidereal Sun into a sign."""

    instant: datetime  # UTC
    sign_index: int  # sign entered, 0 = Mesha
    sign: str
    tamil_month: str  # the Tamil month that this sankranti begins


@dataclass(frozen=True, slots=True)
class TamilDate:
    month_index: int  # 0 = Chithirai
    month: str
    day: int  # 1-based
    month_start: date  # civil date of day 1
    sankranti: Sankranti  # the sankranti that began this month
    rule: MonthStartRule


@dataclass(frozen=True, slots=True)
class Samvatsara:
    index: int  # 0 = Prabhava
    name: str
    tamil: str
    year_start_gregorian_year: int  # Gregorian year in which this Tamil year began


@dataclass(frozen=True, slots=True)
class Ayana:
    index: int  # 0 = Uttarayana, 1 = Dakshinayana
    name: str
    tamil: str
    rule: AyanaRule


@dataclass(frozen=True, slots=True)
class Ritu:
    index: int  # 0 = Vasanta
    name: str
    tamil: str


@dataclass(frozen=True, slots=True)
class LunarMonth:
    """Amanta lunar month current at sunrise."""

    index: int  # 0 = Chaitra
    name: str
    adhika: bool  # no sankranti within the month
    nija: bool  # the regular month that follows an adhika month of the same name
    kshaya_follows: bool  # the Sun moved two signs: the next month name is skipped
    start: datetime  # opening new moon (UTC)
    end: datetime  # closing new moon (UTC)
    sun_sign_at_start: int
    sun_sign_at_end: int

    @property
    def display_name(self) -> str:
        if self.adhika:
            return f"Adhika {self.name}"
        if self.nija:
            return f"Nija {self.name}"
        return self.name


def sun_sign(sky: Sky, moment: datetime) -> int:
    """(M) Sidereal sign of the Sun, 0 = Mesha."""
    return min(math.floor(sky.sun_sidereal(moment) * 12 / 360.0), 11)


def previous_sankranti(sky: Sky, before: datetime) -> Sankranti:
    """(A) The latest entry of the sidereal Sun into a sign, at or before ``before``."""
    sign = sun_sign(sky, before)
    instant = previous_crossing(
        sky.sun_sidereal,
        before,
        sign * 30.0,
        RATE_SUN,
        window=timedelta(days=3),
        step=timedelta(hours=12),
    )
    return Sankranti(instant, sign, names.SIGNS_TAMIL[sign], names.TAMIL_MONTHS[sign])


def sankrantis_between(sky: Sky, start: datetime, end: datetime) -> list[Sankranti]:
    """(A) Sankrantis in (start, end]."""
    out = []
    for b in find_boundaries(sky.sun_sidereal, start, end, 30.0, timedelta(hours=12)):
        s = b.index_after
        out.append(Sankranti(b.instant, s, names.SIGNS_TAMIL[s], names.TAMIL_MONTHS[s]))
    return out


def tamil_date(
    sky: Sky,
    day: date,
    zone: tzinfo,
    critical_instant,  # Callable[[date], datetime]
    rule: MonthStartRule,
) -> TamilDate:
    """(T) Tamil solar month and day of the civil date ``day``.

    ``critical_instant(D)`` returns c(D) for the chosen rule (see module doc).
    """
    c_day = critical_instant(day)
    sank = previous_sankranti(sky, c_day)
    # Day 1 = first civil date D with c(D) >= sankranti.  Start one day
    # before the sankranti's local date and walk forward.
    candidate = sank.instant.astimezone(zone).date() - timedelta(days=1)
    while critical_instant(candidate) < sank.instant:
        candidate += timedelta(days=1)
    return TamilDate(
        month_index=sank.sign_index,
        month=names.TAMIL_MONTHS[sank.sign_index],
        day=(day - candidate).days + 1,
        month_start=candidate,
        sankranti=sank,
        rule=rule,
    )


def samvatsara(tamil: TamilDate, day: date) -> Samvatsara:
    """(T) Tamil 60-year cycle name for a civil date with Tamil date ``tamil``."""
    # Chithirai..Margazhi (0..8) fall in the Gregorian year the Tamil year
    # began, except Margazhi days in January; Thai..Panguni fall in the next.
    if tamil.month_index <= 8 and day.month >= 4:
        year = day.year
    else:
        year = day.year - 1
    i = (year - SAMVATSARA_EPOCH_YEAR) % 60
    return Samvatsara(i, names.SAMVATSARA_NAMES[i], names.SAMVATSARA_TAMIL[i], year)


def ayana(sky: Sky, tamil: TamilDate, moment: datetime, rule: AyanaRule) -> Ayana:
    """(T) Uttarayana / Dakshinayana.

    SIDEREAL_SANKRANTI: Uttarayana for Thai..Aani (Sun in Makara..Mithuna).
    TROPICAL_SOLSTICE: Uttarayana while the tropical Sun is in [270, 90).
    """
    if rule is AyanaRule.SIDEREAL_SANKRANTI:
        north = tamil.month_index >= 9 or tamil.month_index <= 2
    else:
        lon = sky.sun_tropical(moment)
        north = lon >= 270.0 or lon < 90.0
    i = 0 if north else 1
    return Ayana(i, names.AYANA_NAMES[i], names.AYANA_TAMIL[i], rule)


def ritu(tamil: TamilDate) -> Ritu:
    """(T) Season by pairs of Tamil solar months, Chithirai-Vaikasi = Vasanta.

    UNVERIFIED: the pairing is the common Tamil one (Ilavenil = Chithirai and
    Vaikasi, ...); other almanacs reckon ritus by lunar months or by the
    tropical Sun.
    """
    i = tamil.month_index // 2
    return Ritu(i, names.RITU_NAMES[i], names.RITU_TAMIL[i])


def _new_moon_before(sky: Sky, before: datetime) -> datetime:
    return previous_crossing(
        sky.elongation,
        before,
        0.0,
        RATE_ELONGATION,
        window=timedelta(days=3),
        step=timedelta(hours=8),
    )


def lunar_month(sky: Sky, moment: datetime) -> LunarMonth:
    """(T) Amanta lunar month containing ``moment`` (normally the sunrise)."""
    start = _new_moon_before(sky, moment)
    end = next_crossing(
        sky.elongation,
        moment,
        0.0,
        RATE_ELONGATION,
        window=timedelta(days=3),
        step=timedelta(hours=8),
    )
    r0, r1 = sun_sign(sky, start), sun_sign(sky, end)
    prev_start = _new_moon_before(sky, start - timedelta(days=1))
    r_prev = sun_sign(sky, prev_start)
    index = (r0 + 1) % 12
    return LunarMonth(
        index=index,
        name=names.LUNAR_MONTHS[index],
        adhika=r0 == r1,
        nija=r_prev == r0 and r0 != r1,
        kshaya_follows=(r1 - r0) % 12 == 2,
        start=start,
        end=end,
        sun_sign_at_start=r0,
        sun_sign_at_end=r1,
    )
