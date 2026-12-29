"""Shadbala: the six-fold strength of Sun..Saturn, every sub-component in virupas.

Research note docs/research/04_strength_ashtakavarga_yogas.md §1 (R4); BPHS-S
ch.27 (Santhanam-style translation); B.V. Raman, *Graha and Bhava Balas*
(known through secondary sources only, R4 §0).  Conventions are options in
:class:`~.settings.StrengthSettings`.  1 rupa = 60 virupas.

Shadbala = Sthana + Dig + Kala + Cheshta + Naisargika + Drik, with

* Sthana = Uchcha + Saptavargaja + Ojayugmarasyamsa + Kendradi + Drekkana;
* Kala = Nathonnatha + Paksha + Tribhaga + Abda + Masa + Vara + Hora + Ayana
  + Yuddha.

Ranges (virupas) of each component, used by the tests:

==================  ===============================================
Uchcha              0..60
Saptavargaja        7 x (1.875 or 2) .. 7 x 45 (moolatrikona only in D1
                    by default, so max 45 + 6 x 30 = 225)
Ojayugmarasyamsa    0, 15, 30
Kendradi            15, 30, 60
Drekkana            0, 15
Dig                 0..60
Nathonnatha         0..60 (Mercury always 60)
Paksha              0..60 (Moon 0..120 when doubled, Raman)
Tribhaga            0, 60 (Jupiter always 60)
Abda/Masa/Vara/     0/15, 0/30, 0/45, 0/60
Hora
Ayana               ~0..60 (the Moon can exceed the range slightly with
                    true declination; the Sun's is doubled under Raman)
Yuddha              unbounded (+ winner, - loser)
Cheshta             0..60
Naisargika          60 k / 7
Drik                negative or positive
==================  ===============================================
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

from ..astronomy.houses import sripati_bhavas
from ..astronomy.skyfield_backend import SkyfieldBackend
from ..chart.aspects import SphutaDrishtiMode, sphuta_drishti
from ..chart.birth import BirthData
from ..chart.dignity_tables import DEBILITATION, OWN_SIGNS, moolatrikona_ranges
from ..chart.rasi import RasiChart
from ..chart.relations import (
    CompoundRelation,
    compound_relation,
    natural_relation,
    temporary_relation,
)
from ..chart.signs import house_from, is_odd_sign, sign_lord
from ..chart.status import planetary_wars
from ..constants import Body
from ..settings import Settings
from ..vargas.chart import varga_position
from .inputs import StrengthInputs, declination, strength_inputs
from .mean_elements import (
    abda_weekday,
    masa_weekday,
    modern_mean_daily_motion,
    modern_mean_longitude,
    ss_mean_longitude,
)
from .settings import (
    AyanaObliquity,
    CheshtaMethod,
    DeclinationMethod,
    DrekkanaOrder,
    DrikMode,
    HoraMethod,
    KendradiBasis,
    LuminaryCheshta,
    MeanElements,
    MercuryNature,
    MoolatrikonaInVargas,
    SaptavargajaSeries,
    StrengthSettings,
    TemporaryFriendship,
    YuddhaAmount,
    YuddhaWinner,
)
from .tables import (
    ABDA_VIRUPAS,
    COMPONENT_MINIMUMS,
    DIG_ZERO_POINT,
    DISC_DIAMETER_ARCSEC,
    EVEN_SIGN_PLANETS,
    GENDER,
    HORA_SEQUENCE,
    HORA_VIRUPAS,
    KENDRADI_VIRUPAS,
    MASA_VIRUPAS,
    NAISARGIKA_VIRUPAS,
    NATURAL_MALEFICS,
    NOCTURNAL,
    REQUIRED_RUPAS,
    SAPTAVARGAJA_POINTS,
    SAPTAVARGAJA_VARGAS,
    SHADBALA_PLANETS,
    TARA_GRAHAS,
    TRIBHAGA_DAY,
    TRIBHAGA_NIGHT,
    VARA_VIRUPAS,
    VIRUPAS_PER_RUPA,
    WEEKDAY_LORDS,
    Dignity7,
    DigPoint,
    Gender,
)

# ---------------------------------------------------------------------------
# helpers (M)


def arc(a: float, b: float) -> float:
    """(M) Shortest arc between two longitudes, 0..180 deg."""
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def _sign(lon: float) -> int:
    return min(math.floor((lon % 360.0) * 12 / 360.0), 11)


def _require(body: Body) -> None:
    if body not in SHADBALA_PLANETS:
        raise ValueError(f"Shadbala is defined for Sun..Saturn only, not {body.value}")


# ---------------------------------------------------------------------------
# Sthana Bala


def uchcha_bala(body: Body, longitude: float) -> float:
    """(T/M) Uchcha Bala = arc from the deep debilitation point / 3 (BPHS-S 27.1).

    60 at deep exaltation, 0 at deep debilitation.
    """
    _require(body)
    return arc(longitude, DEBILITATION[body].longitude) / 3.0


def varga_dignity(
    body: Body,
    division: int,
    sidereal: Mapping[Body, float],
    moolatrikona: MoolatrikonaInVargas = MoolatrikonaInVargas.D1_ONLY,
    temporary: TemporaryFriendship = TemporaryFriendship.FROM_D1,
) -> Dignity7:
    """(T) Saptavargaja grade of ``body`` in varga D``division`` (R4 §1.1).

    Order: moolatrikona (D1 by the BPHS degree range by default) -> own sign
    -> compound relation with the varga sign's lord.  An exalted planet gets
    no separate value; it is scored by its relation to the sign lord.
    ``sidereal`` must hold all seven planets (their D1 longitudes).
    """
    _require(body)
    lon = sidereal[body]
    vsign = varga_position(lon, division)[0]
    mt = moolatrikona_ranges()[body]
    if moolatrikona is MoolatrikonaInVargas.D1_ONLY:
        if division == 1:
            s = _sign(lon)
            if mt.contains(s, lon - 30.0 * s):
                return Dignity7.MOOLATRIKONA
    elif moolatrikona is MoolatrikonaInVargas.D1_ONLY_BY_SIGN:
        if division == 1 and vsign == mt.sign:
            return Dignity7.MOOLATRIKONA
    elif vsign == mt.sign:
        return Dignity7.MOOLATRIKONA
    if vsign in OWN_SIGNS[body]:
        return Dignity7.OWN_SIGN
    lord = sign_lord(vsign)
    nat = natural_relation(body, lord)
    if temporary is TemporaryFriendship.FROM_D1:
        tmp = temporary_relation(_sign(lon), _sign(sidereal[lord]))
    else:
        tmp = temporary_relation(vsign, varga_position(sidereal[lord], division)[0])
    return {
        CompoundRelation.GREAT_FRIEND: Dignity7.GREAT_FRIEND,
        CompoundRelation.FRIEND: Dignity7.FRIEND,
        CompoundRelation.NEUTRAL: Dignity7.NEUTRAL,
        CompoundRelation.ENEMY: Dignity7.ENEMY,
        CompoundRelation.GREAT_ENEMY: Dignity7.GREAT_ENEMY,
    }[compound_relation(nat, tmp)]


def saptavargaja_bala(
    body: Body,
    sidereal: Mapping[Body, float],
    series: SaptavargajaSeries = SaptavargajaSeries.RAMAN,
    moolatrikona: MoolatrikonaInVargas = MoolatrikonaInVargas.D1_ONLY,
    temporary: TemporaryFriendship = TemporaryFriendship.FROM_D1,
) -> tuple[float, dict[int, Dignity7]]:
    """(T) Saptavargaja Bala over D1, D2, D3, D7, D9, D12, D30 (BPHS-S 27.2-4).

    Returns the total and the grade in each varga.  Vargas use the BPHS
    rules of :mod:`quick_astro_engine.vargas`.
    """
    pts = SAPTAVARGAJA_POINTS[series]
    grades = {
        n: varga_dignity(body, n, sidereal, moolatrikona, temporary) for n in SAPTAVARGAJA_VARGAS
    }
    return sum(pts[g] for g in grades.values()), grades


def ojayugmarasyamsa_bala(body: Body, longitude: float) -> float:
    """(T) 15 for the rasi + 15 for the navamsa of the favoured parity
    (Moon, Venus: even; others: odd), BPHS-S 27.4.5."""
    _require(body)
    want_odd = body not in EVEN_SIGN_PLANETS
    rasi = _sign(longitude)
    navamsa = varga_position(longitude, 9)[0]
    return 15.0 * (is_odd_sign(rasi) == want_odd) + 15.0 * (is_odd_sign(navamsa) == want_odd)


def kendradi_bala(house: int) -> float:
    """(T) Kendra 60, panaphara 30, apoklima 15 (BPHS-S 27.5)."""
    if not 1 <= house <= 12:
        raise ValueError(f"house must be 1..12, got {house}")
    return KENDRADI_VIRUPAS[house]


def sripati_house(longitude: float, ascendant: float, midheaven: float) -> int:
    """(M) Sripati bhava (1..12) containing ``longitude`` (between sandhis)."""
    _, sandhis = sripati_bhavas(ascendant, midheaven)
    for i in range(12):
        a, b = sandhis[i], sandhis[(i + 1) % 12]
        if (longitude - a) % 360.0 < (b - a) % 360.0:
            return i + 1
    return 12  # unreachable for well-formed sandhis


def drekkana_bala(
    body: Body, longitude: float, order: DrekkanaOrder = DrekkanaOrder.MALE_NEUTER_FEMALE
) -> float:
    """(T) 15 when the decanate's gender matches the planet's (BPHS-S 27.6)."""
    _require(body)
    deg = longitude % 360.0 - 30.0 * _sign(longitude)
    part = min(math.floor(deg * 3 / 30.0), 2)
    genders = (
        (Gender.MALE, Gender.NEUTER, Gender.FEMALE)
        if order is DrekkanaOrder.MALE_NEUTER_FEMALE
        else (Gender.MALE, Gender.FEMALE, Gender.NEUTER)
    )
    return 15.0 if genders[part] is GENDER[body] else 0.0


# ---------------------------------------------------------------------------
# Dig Bala


def dig_point(point: DigPoint, ascendant: float, midheaven: float) -> float:
    """(A/M) Longitude of an angle of the chart."""
    return {
        DigPoint.ASCENDANT: ascendant,
        DigPoint.DESCENDANT: ascendant + 180.0,
        DigPoint.MIDHEAVEN: midheaven,
        DigPoint.NADIR: midheaven + 180.0,
    }[point] % 360.0


def dig_bala(body: Body, longitude: float, ascendant: float, midheaven: float) -> float:
    """(T/M) Arc from the point of zero strength / 3 (BPHS-S 27.7, R4 §1.2).

    The reference points are the true Asc / Dsc / MC / IC, which are also the
    Sripati bhava madhyas of houses 1, 7, 10 and 4, so Raman's "bhava madhya"
    reading and the "true cusp" reading coincide.
    """
    _require(body)
    return arc(longitude, dig_point(DIG_ZERO_POINT[body], ascendant, midheaven)) / 3.0


# ---------------------------------------------------------------------------
# Kala Bala


def nathonnatha_bala(body: Body, hours_from_midnight: float) -> float:
    """(T/M) Divaratri Bala, BPHS-S 27.8-9, complementary form (R4 §1.3).

    ``u`` = ghatis from local midnight folded to 0..30; Nata = 30 - u.
    Moon, Mars, Saturn: 2 Nata (60 at midnight); Sun, Jupiter, Venus:
    60 - 2 Nata (60 at noon); Mercury: always 60.
    """
    _require(body)
    if body is Body.MERCURY:
        return 60.0
    h = hours_from_midnight % 24.0
    u = min(h, 24.0 - h) * 2.5  # 1 hour = 2.5 ghatis
    nata = 30.0 - u
    return 2.0 * nata if body in NOCTURNAL else 60.0 - 2.0 * nata


def elongation(sun: float, moon: float) -> float:
    """(M) Moon - Sun folded to 0..180 deg."""
    return arc(moon, sun)


def is_waxing(sun: float, moon: float) -> bool:
    """(A/M) Moon in the bright fortnight: (Moon - Sun) mod 360 < 180."""
    return bool((moon - sun) % 360.0 < 180.0)


def benefic_flags(
    sidereal: Mapping[Body, float], mercury: MercuryNature = MercuryNature.ASSOCIATION
) -> dict[Body, bool]:
    """(T) Benefic (True) / malefic (False) status of the seven planets.

    Jupiter and Venus benefic; Sun, Mars, Saturn malefic; the Moon benefic
    when waxing; Mercury per :class:`~.settings.MercuryNature`.
    """
    sun, moon = sidereal[Body.SUN], sidereal[Body.MOON]
    waxing = is_waxing(sun, moon)
    flags = {b: b not in NATURAL_MALEFICS for b in SHADBALA_PLANETS}
    flags[Body.MOON] = waxing
    if mercury is not MercuryNature.ALWAYS_BENEFIC:
        msign = _sign(sidereal[Body.MERCURY])
        malefics = [Body.SUN, Body.MARS, Body.SATURN]
        if mercury is MercuryNature.ASSOCIATION:
            malefics += [Body.RAHU, Body.KETU]
        if not waxing:
            malefics.append(Body.MOON)
        flags[Body.MERCURY] = not any(
            b in sidereal and _sign(sidereal[b]) == msign for b in malefics
        )
    return flags


def paksha_bala(body: Body, sun: float, moon: float, benefic: bool) -> float:
    """(T/M) Paksha Bala, BPHS-S 27.10-11 (undoubled).

    Benefics e/3, malefics 60 - e/3, with e the folded elongation.  The Moon
    is always scored as a benefic (Raman; R4 §1.3).  ``benefic`` is ignored
    for the Moon.
    """
    _require(body)
    e = elongation(sun, moon) / 3.0
    if body is Body.MOON or benefic:
        return e
    return 60.0 - e


def tribhaga_bala(body: Body, is_day: bool, day_fraction: float) -> float:
    """(T) 60 to the lord of the current third of the day or night; Jupiter
    always 60 (BPHS-S 27.12)."""
    _require(body)
    if body is Body.JUPITER:
        return 60.0
    part = min(math.floor(day_fraction * 3.0), 2)
    lords = TRIBHAGA_DAY if is_day else TRIBHAGA_NIGHT
    return 60.0 if lords[part] is body else 0.0


@dataclass(frozen=True, slots=True)
class TimeLords:
    """Lords of the year, month, weekday and hora; Tribhaga lord (None at
    Jupiter-only)."""

    abda: Body
    masa: Body
    vara: Body
    hora: Body
    tribhaga: Body
    hora_index: int  # 0-based count of horas since sunrise


def time_lords(inputs: StrengthInputs, hora_method: HoraMethod) -> TimeLords:
    """(T) Abda, Masa (SS ahargana, R4 §1.3), Vara (Vedic weekday) and Hora lords."""
    vara = WEEKDAY_LORDS[inputs.weekday]
    if hora_method is HoraMethod.EQUAL_HOURS:
        n = math.floor(inputs.hours_since_sunrise)
    elif inputs.is_day:
        n = min(math.floor(12.0 * inputs.day_fraction), 11)
    else:
        n = 12 + min(math.floor(12.0 * inputs.day_fraction), 11)
    hora = HORA_SEQUENCE[(HORA_SEQUENCE.index(vara) + n) % 7]
    part = min(math.floor(inputs.day_fraction * 3.0), 2)
    trib = (TRIBHAGA_DAY if inputs.is_day else TRIBHAGA_NIGHT)[part]
    return TimeLords(
        abda=WEEKDAY_LORDS[abda_weekday(inputs.ahargana)],
        masa=WEEKDAY_LORDS[masa_weekday(inputs.ahargana)],
        vara=vara,
        hora=hora,
        tribhaga=trib,
        hora_index=n,
    )


def ayana_obliquity(choice: AyanaObliquity, true_obliquity: float) -> float:
    """(T/A) The obliquity E of the Ayana Bala formula."""
    if choice is AyanaObliquity.RAMAN_24:
        return 24.0
    if choice is AyanaObliquity.BPHS_23_27:
        return 23.0 + 27.0 / 60.0
    return true_obliquity


def ayana_bala(body: Body, declination_deg: float, obliquity: float = 24.0) -> float:
    """(T/M) Ayana Bala = 60 (E + s) / (2E), undoubled (R4 §1.3).

    ``s`` = +delta for Sun, Mars, Jupiter, Venus; -delta for Moon, Saturn;
    +|delta| for Mercury.  30 at delta = 0; with E = 24 this is Raman's
    (24 +- delta) x 1.25.
    """
    _require(body)
    if body is Body.MERCURY:
        s = abs(declination_deg)
    elif body in (Body.MOON, Body.SATURN):
        s = -declination_deg
    else:
        s = declination_deg
    return 60.0 * (obliquity + s) / (2.0 * obliquity)


# ---------------------------------------------------------------------------
# Cheshta Bala


def _circular_mean(a: float, b: float) -> float:
    return (a + ((b - a + 180.0) % 360.0 - 180.0) / 2.0) % 360.0


@dataclass(frozen=True, slots=True)
class CheshtaKendra:
    """Seeghrochcha computation of one planet (degrees)."""

    seeghrochcha: float
    mean_longitude: float
    true_longitude: float
    kendra: float  # folded 0..180


def cheshta_kendra(
    body: Body, inputs: StrengthInputs, elements: MeanElements = MeanElements.MODERN
) -> CheshtaKendra:
    """(A/T) Cheshta-kendra = seeghrochcha - (mean + true)/2, folded (BPHS-S 27.21-25).

    Mars, Jupiter, Saturn: seeghrochcha = mean Sun, mean = planet's mean.
    Mercury, Venus: seeghrochcha = planet's heliocentric mean, mean = mean Sun.
    """
    if body not in TARA_GRAHAS:
        raise ValueError(f"seeghrochcha Cheshta applies to Mars..Saturn, not {body.value}")
    if elements is MeanElements.MODERN:
        sun = modern_mean_longitude(Body.SUN, inputs.jd_tt)
        own = modern_mean_longitude(body, inputs.jd_tt)
        true = inputs.tropical[body]
    else:
        sun = ss_mean_longitude(Body.SUN, inputs.jd_ut)
        own = ss_mean_longitude(body, inputs.jd_ut)
        true = inputs.sidereal[body]
    if body in (Body.MERCURY, Body.VENUS):
        seeghra, mean = own, sun
    else:
        seeghra, mean = sun, own
    k = arc(seeghra, _circular_mean(mean, true))
    return CheshtaKendra(seeghra, mean, true, k)


def speed_cheshta(body: Body, speed: float) -> float:
    """ENGINE HEURISTIC (not classical, R4 §1.4 Method 2):
    60 x clip((v_mean - v) / (2 v_mean), 0, 1) with the mean geocentric motion
    from :data:`.mean_elements.MODERN_MEAN_LONGITUDE` (Sun's for Mercury/Venus)."""
    if body not in TARA_GRAHAS:
        raise ValueError(f"speed Cheshta applies to Mars..Saturn, not {body.value}")
    ref = Body.SUN if body in (Body.MERCURY, Body.VENUS) else body
    v_mean = modern_mean_daily_motion(ref)
    return 60.0 * min(max((v_mean - speed) / (2.0 * v_mean), 0.0), 1.0)


# ---------------------------------------------------------------------------
# Drik Bala


def drishti_pinda(
    body: Body | None,
    sidereal: Mapping[Body, float],
    flags: Mapping[Body, bool],
    target_longitude: float | None = None,
    drik_mode: DrikMode = DrikMode.FULL_JUPITER_MERCURY,
    sphuta_mode: SphutaDrishtiMode = SphutaDrishtiMode.RAMAN_ADDON,
) -> float:
    """(T/M) Net aspect strength on ``body`` (or on ``target_longitude``).

    Sum over the other planets of sphuta drishti, + for benefics and - for
    malefics, quartered; with ``FULL_JUPITER_MERCURY`` the aspects of Jupiter
    and Mercury are taken in full (BPHS-S 27.19).  ``body`` may be ``None``
    when a ``target_longitude`` (bhava madhya) is given.
    """
    if target_longitude is None:
        if body is None:
            raise ValueError("give a body or a target longitude")
        target = sidereal[body]
    else:
        target = target_longitude
    total = 0.0
    for q in SHADBALA_PLANETS:
        if q is body:
            continue
        v = sphuta_drishti(sidereal[q], target, q, sphuta_mode)
        full = drik_mode is DrikMode.FULL_JUPITER_MERCURY and q in (Body.JUPITER, Body.MERCURY)
        v = v if full else v / 4.0
        total += v if flags[q] else -v
    return total


# ---------------------------------------------------------------------------
# results


@dataclass(frozen=True, slots=True)
class SthanaBala:
    """Positional strength components (virupas)."""

    uchcha: float
    saptavargaja: float
    ojayugmarasyamsa: float
    kendradi: float
    drekkana: float
    #: Grade in each of D1, D2, D3, D7, D9, D12, D30.
    saptavargaja_grades: Mapping[int, Dignity7]
    total: float


@dataclass(frozen=True, slots=True)
class KalaBala:
    """Temporal strength components (virupas) as they enter the total.

    ``paksha`` and ``ayana`` include the Raman doubling for the Moon and the
    Sun when :class:`~.settings.LuminaryCheshta` is RAMAN_DOUBLED_IN_KALA;
    the undoubled values are ``paksha_raw`` and ``ayana_raw``.
    """

    nathonnatha: float
    paksha: float
    tribhaga: float
    abda: float
    masa: float
    vara: float
    hora: float
    ayana: float
    yuddha: float
    paksha_raw: float
    ayana_raw: float
    declination: float  # deg, as used for Ayana Bala
    total: float


@dataclass(frozen=True, slots=True)
class PlanetShadbala:
    body: Body
    sthana: SthanaBala
    dig: float
    kala: KalaBala
    cheshta: float
    naisargika: float
    drik: float
    total_virupas: float
    total_rupas: float
    required_rupas: float
    ratio: float  # total / required
    strong: bool  # ratio >= 1
    ishta_phala: float
    kashta_phala: float
    #: Seeghrochcha details (Mars..Saturn, seeghrochcha method) else None.
    cheshta_kendra: CheshtaKendra | None
    #: BPHS-S 27.34-36 minimums (Sthana, Dig, Kala, Cheshta, Ayana).
    component_minimums: tuple[float, float, float, float, float]


@dataclass(frozen=True, slots=True)
class PlanetaryWarResult:
    first: Body
    second: Body
    separation_deg: float
    winner: Body | None  # None = equal latitudes (samagama, no war)
    amount: float  # virupas added to the winner and taken from the loser


@dataclass(frozen=True, slots=True)
class ShadbalaResult:
    planets: dict[Body, PlanetShadbala]
    time_lords: TimeLords
    is_day: bool
    benefics: dict[Body, bool]
    wars: tuple[PlanetaryWarResult, ...]
    settings: StrengthSettings

    def totals_rupas(self) -> dict[Body, float]:
        return {b: p.total_rupas for b, p in self.planets.items()}


# ---------------------------------------------------------------------------
# assembly


@dataclass(frozen=True, slots=True)
class _Partial:
    """Components of one planet before Yuddha Bala is known."""

    sthana: SthanaBala
    dig: float
    nathonnatha: float
    paksha: float
    paksha_raw: float
    tribhaga: float
    abda: float
    masa: float
    vara: float
    hora: float
    ayana: float
    ayana_raw: float
    declination: float
    cheshta: float
    kendra: CheshtaKendra | None
    drik: float
    naisargika: float

    @property
    def tri_bala(self) -> float:
        """Raman's Yuddha basis: Sthana + Dig + Kala up to Hora (no Ayana)."""
        kala = self.nathonnatha + self.paksha + self.tribhaga
        return self.sthana.total + self.dig + kala + self.abda + self.masa + self.vara + self.hora

    @property
    def without_yuddha(self) -> float:
        """BPHS Yuddha basis: every other component."""
        return self.tri_bala + self.ayana + self.cheshta + self.naisargika + self.drik


def _ishta_cheshta(
    body: Body,
    inputs: StrengthInputs,
    cheshta: float,
    ss: StrengthSettings,
    paksha_raw: float,
    ayana_raw: float,
) -> float:
    """Cheshta value used in Ishta/Kashta Phala (R4 §1.8)."""
    if body is Body.SUN:
        if ss.luminary_cheshta is LuminaryCheshta.BPHS_IN_CHESHTA:
            return ayana_raw
        # dirah.org (Raman): ((Sun + 90) folded to <= 180) / 3, sayana Sun
        # (UNVERIFIED whether Raman uses sayana or nirayana).
        x = (inputs.tropical[Body.SUN] + 90.0) % 360.0
        return min(x, 360.0 - x) / 3.0
    if body is Body.MOON:
        return paksha_raw  # elongation / 3 in both conventions
    return cheshta


def ishta_kashta(uchcha: float, cheshta: float) -> tuple[float, float]:
    """(T) Raman: Ishta = sqrt(U C), Kashta = sqrt((60-U)(60-C)) (R4 §1.8).

    Inputs are clamped to 0..60.
    """
    u = min(max(uchcha, 0.0), 60.0)
    c = min(max(cheshta, 0.0), 60.0)
    return math.sqrt(u * c), math.sqrt((60.0 - u) * (60.0 - c))


def shadbala_from_inputs(
    inputs: StrengthInputs, strength_settings: StrengthSettings | None = None
) -> ShadbalaResult:
    """(T) Shadbala of Sun..Saturn from prepared :class:`StrengthInputs`."""
    ss = strength_settings or StrengthSettings()
    assert ss.saptavargaja_series is not None and ss.drekkana_order is not None
    assert ss.ayana_obliquity is not None and ss.luminary_cheshta is not None
    assert ss.declination is not None and ss.drik_mode is not None
    sid = inputs.sidereal
    sun, moon = sid[Body.SUN], sid[Body.MOON]
    flags = benefic_flags(sid, ss.mercury_nature)
    lords = time_lords(inputs, ss.hora_method)
    lagna_sign = _sign(inputs.ascendant)
    e_ayana = ayana_obliquity(ss.ayana_obliquity, inputs.true_obliquity)
    raman = ss.luminary_cheshta is LuminaryCheshta.RAMAN_DOUBLED_IN_KALA

    parts: dict[Body, _Partial] = {}
    for b in SHADBALA_PLANETS:
        lon = sid[b]
        # Sthana
        sv, grades = saptavargaja_bala(
            b, sid, ss.saptavargaja_series, ss.moolatrikona_in_vargas, ss.temporary_friendship
        )
        if ss.kendradi_basis is KendradiBasis.WHOLE_SIGN:
            house = house_from(lagna_sign, _sign(lon))
        else:
            house = sripati_house(lon, inputs.ascendant, inputs.midheaven)
        u = uchcha_bala(b, lon)
        oj = ojayugmarasyamsa_bala(b, lon)
        ke = kendradi_bala(house)
        dr = drekkana_bala(b, lon, ss.drekkana_order)
        sthana = SthanaBala(u, sv, oj, ke, dr, grades, u + sv + oj + ke + dr)
        # Kala (Yuddha is added below)
        pk_raw = paksha_bala(b, sun, moon, flags[b])
        if ss.declination is DeclinationMethod.TRUE:
            dec = declination(inputs.tropical[b], inputs.latitude[b], inputs.true_obliquity)
        else:
            dec = declination(inputs.tropical[b], 0.0, e_ayana)
        ay_raw = ayana_bala(b, dec, e_ayana)
        # Cheshta
        ck = None
        if b is Body.SUN:
            ch = 0.0 if raman else ay_raw
        elif b is Body.MOON:
            ch = 0.0 if raman else pk_raw
        elif ss.cheshta_method is CheshtaMethod.SEEGHROCHCHA:
            ck = cheshta_kendra(b, inputs, ss.mean_elements)
            ch = ck.kendra / 3.0
        else:
            ch = speed_cheshta(b, inputs.speed[b])
        parts[b] = _Partial(
            sthana=sthana,
            dig=dig_bala(b, lon, inputs.ascendant, inputs.midheaven),
            nathonnatha=nathonnatha_bala(b, inputs.hours_from_midnight),
            paksha=2.0 * pk_raw if (raman and b is Body.MOON) else pk_raw,
            paksha_raw=pk_raw,
            tribhaga=tribhaga_bala(b, inputs.is_day, inputs.day_fraction),
            abda=ABDA_VIRUPAS if lords.abda is b else 0.0,
            masa=MASA_VIRUPAS if lords.masa is b else 0.0,
            vara=VARA_VIRUPAS if lords.vara is b else 0.0,
            hora=HORA_VIRUPAS if lords.hora is b else 0.0,
            ayana=2.0 * ay_raw if (raman and b is Body.SUN) else ay_raw,
            ayana_raw=ay_raw,
            declination=dec,
            cheshta=ch,
            kendra=ck,
            drik=drishti_pinda(b, sid, flags, None, ss.drik_mode, ss.sphuta_mode),
            naisargika=NAISARGIKA_VIRUPAS[b],
        )

    yuddha = dict.fromkeys(SHADBALA_PLANETS, 0.0)
    wars = []
    tara = {b: sid[b] for b in TARA_GRAHAS}
    for w in planetary_wars(tara, {b: inputs.latitude.get(b, 0.0) for b in TARA_GRAHAS}):
        x, y = w.first, w.second
        if ss.yuddha_winner is YuddhaWinner.VENUS_ALWAYS_WINS and Body.VENUS in (x, y):
            winner: Body | None = Body.VENUS
        elif w.first_latitude != w.second_latitude:
            winner = x if w.first_latitude > w.second_latitude else y
        else:
            winner = None
        amount = 0.0
        if winner is not None:
            loser = y if winner is x else x
            if ss.yuddha_amount is YuddhaAmount.RAMAN:
                amount = abs(parts[x].tri_bala - parts[y].tri_bala) / abs(
                    DISC_DIAMETER_ARCSEC[x] - DISC_DIAMETER_ARCSEC[y]
                )
            else:
                amount = abs(parts[x].without_yuddha - parts[y].without_yuddha)
            yuddha[winner] += amount
            yuddha[loser] -= amount
        wars.append(PlanetaryWarResult(x, y, w.separation_deg, winner, amount))

    planets = {}
    for b, p in parts.items():
        kala_sum = (
            p.nathonnatha + p.paksha + p.tribhaga + p.abda + p.masa + p.vara + p.hora + p.ayana
        )
        kala = KalaBala(
            nathonnatha=p.nathonnatha,
            paksha=p.paksha,
            tribhaga=p.tribhaga,
            abda=p.abda,
            masa=p.masa,
            vara=p.vara,
            hora=p.hora,
            ayana=p.ayana,
            yuddha=yuddha[b],
            paksha_raw=p.paksha_raw,
            ayana_raw=p.ayana_raw,
            declination=p.declination,
            total=kala_sum + yuddha[b],
        )
        total = p.sthana.total + p.dig + kala.total + p.cheshta + p.naisargika + p.drik
        rupas = total / VIRUPAS_PER_RUPA
        req = ss.sun_required_rupas if b is Body.SUN else REQUIRED_RUPAS[b]
        ic = _ishta_cheshta(b, inputs, p.cheshta, ss, p.paksha_raw, p.ayana_raw)
        ishta, kashta = ishta_kashta(p.sthana.uchcha, ic)
        planets[b] = PlanetShadbala(
            body=b,
            sthana=p.sthana,
            dig=p.dig,
            kala=kala,
            cheshta=p.cheshta,
            naisargika=p.naisargika,
            drik=p.drik,
            total_virupas=total,
            total_rupas=rupas,
            required_rupas=req,
            ratio=rupas / req,
            strong=rupas >= req,
            ishta_phala=ishta,
            kashta_phala=kashta,
            cheshta_kendra=p.kendra,
            component_minimums=COMPONENT_MINIMUMS[b],
        )
    return ShadbalaResult(planets, lords, inputs.is_day, flags, tuple(wars), ss)


def shadbala(
    birth: BirthData,
    settings: Settings | None = None,
    strength_settings: StrengthSettings | None = None,
    backend: SkyfieldBackend | None = None,
    chart: RasiChart | None = None,
) -> ShadbalaResult:
    """(A/T) Shadbala of Sun..Saturn for a birth (see module docstring).

    ``chart`` may be passed to reuse an existing D1 chart; it must have been
    computed for ``birth``.
    """
    ss = strength_settings or StrengthSettings()
    inputs = strength_inputs(birth, chart, settings, ss, backend)
    return shadbala_from_inputs(inputs, ss)


__all__ = [
    "CheshtaKendra",
    "KalaBala",
    "PlanetShadbala",
    "PlanetaryWarResult",
    "ShadbalaResult",
    "SthanaBala",
    "TimeLords",
    "arc",
    "ayana_bala",
    "ayana_obliquity",
    "benefic_flags",
    "cheshta_kendra",
    "dig_bala",
    "dig_point",
    "drekkana_bala",
    "drishti_pinda",
    "elongation",
    "is_waxing",
    "ishta_kashta",
    "kendradi_bala",
    "nathonnatha_bala",
    "ojayugmarasyamsa_bala",
    "paksha_bala",
    "saptavargaja_bala",
    "shadbala",
    "shadbala_from_inputs",
    "speed_cheshta",
    "sripati_house",
    "time_lords",
    "tribhaga_bala",
    "uchcha_bala",
    "varga_dignity",
]
