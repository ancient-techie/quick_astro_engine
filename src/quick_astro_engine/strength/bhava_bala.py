"""Bhava Bala: strength of the twelve houses (R4 §2; BPHS-S 27.26-31).

Bhava Bala = Bhavadhipati + Bhava Dig + Bhava Drishti (+ the BPHS-S 27.30-31
additions when ``StrengthSettings.bhava_additions`` is on):

* **Bhavadhipati** (T): total Shadbala (virupas) of the lord of the sign that
  holds the bhava madhya.
* **Bhava Dig** (T/M): by the sign group of the bhava madhya;
  :class:`~.settings.BhavaDigMethod` selects the BPHS degree rule (default) or
  the Raman 10-virupa steps (UNVERIFIED).
* **Bhava Drishti** (T/M): sphuta drishti of the seven planets on the bhava
  madhya, + from benefics and - from malefics, quartered (Jupiter and Mercury
  in full under ``DrikMode.FULL_JUPITER_MERCURY``).
* **Additions** (T): +60 for each of Jupiter and Mercury in the bhava, -60 for
  each of Saturn, Mars and the Sun; +15 when the bhava's sign is seershodaya
  and the birth is by day, prishtodaya at night, or Pisces at twilight
  (twilight group UNVERIFIED, window off by default).

House basis (:class:`~.settings.BhavaBasis`): whole-sign (default; the madhya
is the middle of the sign and occupancy is by sign) or Sripati (madhya =
Porphyry cusp, occupancy between the sandhis).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..astronomy.houses import sripati_bhavas
from ..astronomy.skyfield_backend import SkyfieldBackend
from ..chart.birth import BirthData
from ..chart.rasi import RasiChart
from ..chart.signs import sign_lord
from ..constants import Body
from ..settings import Settings
from .inputs import StrengthInputs, strength_inputs
from .settings import BhavaBasis, BhavaDigMethod, StrengthSettings
from .shadbala import ShadbalaResult, arc, drishti_pinda, shadbala_from_inputs
from .tables import SHADBALA_PLANETS, VIRUPAS_PER_RUPA, DigPoint

#: (T) BPHS-S 27.30: occupants adding (+60) or removing (-60) house strength.
OCCUPANT_VIRUPAS: dict[Body, float] = {
    Body.JUPITER: 60.0,
    Body.MERCURY: 60.0,
    Body.SATURN: -60.0,
    Body.MARS: -60.0,
    Body.SUN: -60.0,
}
#: (T) Seershodaya (head-rising) signs: Gemini, Leo, Virgo, Libra, Scorpio,
#: Aquarius; +15 for a day birth (BPHS-S 27.31, R4 §2 item 4).
SEERSHODAYA: frozenset[int] = frozenset({2, 4, 5, 6, 7, 10})
#: (T) Prishtodaya (back-rising) signs: Aries, Taurus, Cancer, Sagittarius,
#: Capricorn; +15 for a night birth.
PRISHTODAYA: frozenset[int] = frozenset({0, 1, 3, 8, 9})
#: (T) Ubhayodaya: Pisces; +15 for a twilight birth (UNVERIFIED reading of the
#: OCR's "dual signs", R4 §2 item 4).
UBHAYODAYA: frozenset[int] = frozenset({11})
DAY_NIGHT_VIRUPAS = 15.0


def _sign(lon: float) -> int:
    return min(math.floor((lon % 360.0) * 12 / 360.0), 11)


def bhava_points(
    ascendant: float, midheaven: float, basis: BhavaBasis = BhavaBasis.WHOLE_SIGN
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """(M) ``(madhyas, starts)`` of houses 1..12 (index 0 = house 1).

    Whole-sign: start = sign start, madhya = start + 15.  Sripati: madhya =
    Porphyry cusp, start = sandhi (midpoint of adjacent madhyas).
    """
    if basis is BhavaBasis.WHOLE_SIGN:
        first = 30.0 * _sign(ascendant)
        starts = tuple((first + 30.0 * i) % 360.0 for i in range(12))
        return tuple((s + 15.0) % 360.0 for s in starts), starts
    madhya, sandhi = sripati_bhavas(ascendant, midheaven)
    return tuple(madhya), tuple(sandhi)


def house_of(longitude: float, starts: tuple[float, ...]) -> int:
    """(M) House (1..12) whose span [start_n, start_n+1) contains ``longitude``."""
    for i in range(12):
        a, b = starts[i], starts[(i + 1) % 12]
        if (longitude - a) % 360.0 < (b - a) % 360.0:
            return i + 1
    return 12  # unreachable for well-formed starts


def _bphs_dig_reference(sign: int, degree: float) -> DigPoint:
    """BPHS-S 27.26-29 (R4 §2 item 2): point subtracted from the bhava madhya."""
    if sign in (2, 5, 6, 10) or (sign == 8 and degree < 15.0):
        return DigPoint.DESCENDANT  # nara: strongest in the lagna
    if sign in (3, 7):
        return DigPoint.ASCENDANT  # keeta (Cancer, Scorpio): strongest in the 7th
    if sign == 11 or (sign == 9 and degree >= 15.0):
        return DigPoint.MIDHEAVEN  # jalachara: strongest in the 4th
    return DigPoint.NADIR  # chatushpada (Ar, Ta, Le, Cp 0-15, Sg 15-30): 10th


def _raman_strongest_house(sign: int, degree: float) -> int:
    """Raman per PyJHora (UNVERIFIED, R4 §2 item 2): house of maximum strength."""
    if sign in (2, 5, 6, 10) or (sign == 8 and degree < 15.0):
        return 1  # nara
    if sign in (3, 11) or (sign == 9 and degree >= 15.0):
        return 4  # jalachara (Cancer included)
    if sign == 7:
        return 7  # keeta (Scorpio)
    return 10  # chatushpada


def bhava_dig_bala(
    madhya: float,
    house: int,
    ascendant: float,
    midheaven: float,
    method: BhavaDigMethod = BhavaDigMethod.BPHS_DEGREES,
) -> float:
    """(T/M) Directional strength of house ``house`` with bhava madhya ``madhya``."""
    sign = _sign(madhya)
    degree = madhya % 360.0 - 30.0 * sign
    if method is BhavaDigMethod.BPHS_DEGREES:
        ref = {
            DigPoint.ASCENDANT: ascendant,
            DigPoint.DESCENDANT: ascendant + 180.0,
            DigPoint.MIDHEAVEN: midheaven,
            DigPoint.NADIR: midheaven + 180.0,
        }[_bphs_dig_reference(sign, degree)]
        return arc(madhya, ref) / 3.0
    k = (house - _raman_strongest_house(sign, degree)) % 12
    return 60.0 - 10.0 * min(k, 12 - k)


def day_night_bala(sign: int, is_day: bool, twilight: bool) -> float:
    """(T) +15 by sign rising type and time of birth (BPHS-S 27.31)."""
    if twilight:
        return DAY_NIGHT_VIRUPAS if sign in UBHAYODAYA else 0.0
    group = SEERSHODAYA if is_day else PRISHTODAYA
    return DAY_NIGHT_VIRUPAS if sign in group else 0.0


@dataclass(frozen=True, slots=True)
class HouseBala:
    house: int
    madhya: float  # sidereal longitude of the bhava madhya
    sign_index: int
    lord: Body
    adhipati: float
    dig: float
    drishti: float
    occupation: float  # BPHS-S 27.30 (0 when additions are off)
    day_night: float  # BPHS-S 27.31 (0 when additions are off)
    occupants: tuple[Body, ...]
    total_virupas: float
    total_rupas: float
    required_rupas: float  # UNVERIFIED minimum (settings.bhava_required_rupas)
    ratio: float


@dataclass(frozen=True, slots=True)
class BhavaBalaResult:
    houses: dict[int, HouseBala]
    shadbala: ShadbalaResult
    settings: StrengthSettings


def bhava_bala_from_inputs(
    inputs: StrengthInputs,
    strength_settings: StrengthSettings | None = None,
    shadbala_result: ShadbalaResult | None = None,
) -> BhavaBalaResult:
    """(T) Bhava Bala from prepared inputs (Shadbala is computed if not given)."""
    ss = strength_settings or StrengthSettings()
    assert ss.drik_mode is not None
    sb = shadbala_result or shadbala_from_inputs(inputs, ss)
    sid = inputs.sidereal
    madhyas, starts = bhava_points(inputs.ascendant, inputs.midheaven, ss.bhava_basis)
    twilight = ss.twilight_minutes > 0 and inputs.minutes_from_sun_event <= ss.twilight_minutes
    if ss.bhava_basis is BhavaBasis.WHOLE_SIGN:
        lagna = _sign(inputs.ascendant)
        place = {b: (_sign(sid[b]) - lagna) % 12 + 1 for b in SHADBALA_PLANETS}
    else:
        place = {b: house_of(sid[b], starts) for b in SHADBALA_PLANETS}

    houses = {}
    for i, madhya in enumerate(madhyas):
        h = i + 1
        sign = _sign(madhya)
        lord = sign_lord(sign)
        adhipati = sb.planets[lord].total_virupas
        dig = bhava_dig_bala(madhya, h, inputs.ascendant, inputs.midheaven, ss.bhava_dig_method)
        drishti = drishti_pinda(None, sid, sb.benefics, madhya, ss.drik_mode, ss.sphuta_mode)
        occupants = tuple(b for b in SHADBALA_PLANETS if place[b] == h)
        occ = dn = 0.0
        if ss.bhava_additions:
            occ = sum(OCCUPANT_VIRUPAS.get(b, 0.0) for b in occupants)
            dn = day_night_bala(sign, inputs.is_day, twilight)
        total = adhipati + dig + drishti + occ + dn
        rupas = total / VIRUPAS_PER_RUPA
        houses[h] = HouseBala(
            house=h,
            madhya=madhya,
            sign_index=sign,
            lord=lord,
            adhipati=adhipati,
            dig=dig,
            drishti=drishti,
            occupation=occ,
            day_night=dn,
            occupants=occupants,
            total_virupas=total,
            total_rupas=rupas,
            required_rupas=ss.bhava_required_rupas,
            ratio=rupas / ss.bhava_required_rupas,
        )
    return BhavaBalaResult(houses, sb, ss)


def bhava_bala(
    birth: BirthData,
    settings: Settings | None = None,
    strength_settings: StrengthSettings | None = None,
    backend: SkyfieldBackend | None = None,
    chart: RasiChart | None = None,
) -> BhavaBalaResult:
    """(A/T) Bhava Bala of the twelve houses for a birth (see module docstring)."""
    ss = strength_settings or StrengthSettings()
    inputs = strength_inputs(birth, chart, settings, ss, backend)
    return bhava_bala_from_inputs(inputs, ss)
