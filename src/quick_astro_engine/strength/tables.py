"""Constant tables of the strength layer (T unless marked), each with its source.

R4 = docs/research/04_strength_ashtakavarga_yogas.md.  1 rupa = 60 virupas.
"""

from __future__ import annotations

from enum import Enum

from ..chart.signs import SEVEN_PLANETS
from ..constants import Body
from .settings import SaptavargajaSeries

VIRUPAS_PER_RUPA = 60.0


class Dignity7(str, Enum):
    """(T) The seven dignity grades scored by Saptavargaja Bala (BPHS-S 27.2-4)."""

    MOOLATRIKONA = "moolatrikona"
    OWN_SIGN = "own_sign"
    GREAT_FRIEND = "great_friend"
    FRIEND = "friend"
    NEUTRAL = "neutral"
    ENEMY = "enemy"
    GREAT_ENEMY = "great_enemy"


#: (T) Saptavargaja virupas per dignity.  BPHS-S 27.2-4 as printed; Raman via
#: dirah.org (halving series, UNVERIFIED against the book).  R4 §1.1 table.
SAPTAVARGAJA_POINTS: dict[SaptavargajaSeries, dict[Dignity7, float]] = {
    SaptavargajaSeries.RAMAN: {
        Dignity7.MOOLATRIKONA: 45.0,
        Dignity7.OWN_SIGN: 30.0,
        Dignity7.GREAT_FRIEND: 22.5,
        Dignity7.FRIEND: 15.0,
        Dignity7.NEUTRAL: 7.5,
        Dignity7.ENEMY: 3.75,
        Dignity7.GREAT_ENEMY: 1.875,
    },
    SaptavargajaSeries.BPHS: {
        Dignity7.MOOLATRIKONA: 45.0,
        Dignity7.OWN_SIGN: 30.0,
        Dignity7.GREAT_FRIEND: 20.0,
        Dignity7.FRIEND: 15.0,
        Dignity7.NEUTRAL: 10.0,
        Dignity7.ENEMY: 4.0,
        Dignity7.GREAT_ENEMY: 2.0,
    },
}

#: (T) Vargas of Saptavargaja Bala: D1, D2, D3, D7, D9, D12, D30 (BPHS-S 27.2-4).
SAPTAVARGAJA_VARGAS: tuple[int, ...] = (1, 2, 3, 7, 9, 12, 30)


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    NEUTER = "neuter"


#: (T) Planet genders used by Drekkana Bala, BPHS-S 27.6 (R4 §1.1 table).
GENDER: dict[Body, Gender] = {
    Body.SUN: Gender.MALE,
    Body.MARS: Gender.MALE,
    Body.JUPITER: Gender.MALE,
    Body.MOON: Gender.FEMALE,
    Body.VENUS: Gender.FEMALE,
    Body.MERCURY: Gender.NEUTER,
    Body.SATURN: Gender.NEUTER,
}

#: (T) Ojayugmarasyamsa: Moon and Venus score in even signs, the rest in odd
#: signs (BPHS-S 27.4.5, R4 §1.1).
EVEN_SIGN_PLANETS: frozenset[Body] = frozenset({Body.MOON, Body.VENUS})

#: (T) Kendradi Bala by house class, BPHS-S 27.5: kendra 60, panaphara 30,
#: apoklima 15 (R4 §1.1).
KENDRADI_VIRUPAS: dict[int, float] = {
    **dict.fromkeys((1, 4, 7, 10), 60.0),
    **dict.fromkeys((2, 5, 8, 11), 30.0),
    **dict.fromkeys((3, 6, 9, 12), 15.0),
}


class DigPoint(str, Enum):
    """Angle of the chart used as a planet's point of zero directional strength."""

    ASCENDANT = "ascendant"
    NADIR = "nadir"  # IC = MC + 180
    DESCENDANT = "descendant"
    MIDHEAVEN = "midheaven"


#: (T) Point of ZERO Dig Bala, BPHS-S 27.7 (R4 §1.2): Sun and Mars the 4th
#: (nadir), Jupiter and Mercury the 7th (descendant), Moon and Venus the 10th
#: (MC), Saturn the lagna.  Maximum is 180 deg away.
DIG_ZERO_POINT: dict[Body, DigPoint] = {
    Body.SUN: DigPoint.NADIR,
    Body.MARS: DigPoint.NADIR,
    Body.JUPITER: DigPoint.DESCENDANT,
    Body.MERCURY: DigPoint.DESCENDANT,
    Body.MOON: DigPoint.MIDHEAVEN,
    Body.VENUS: DigPoint.MIDHEAVEN,
    Body.SATURN: DigPoint.ASCENDANT,
}

#: (T) Nathonnatha (Divaratri) groups, BPHS-S 27.8-9 (R4 §1.3).
NOCTURNAL: frozenset[Body] = frozenset({Body.MOON, Body.MARS, Body.SATURN})
DIURNAL: frozenset[Body] = frozenset({Body.SUN, Body.JUPITER, Body.VENUS})

#: (T) Tribhaga lords, BPHS-S 27.12 (R4 §1.3): day thirds Mercury, Sun,
#: Saturn; night thirds Moon, Venus, Mars; Jupiter always gets 60.
TRIBHAGA_DAY: tuple[Body, Body, Body] = (Body.MERCURY, Body.SUN, Body.SATURN)
TRIBHAGA_NIGHT: tuple[Body, Body, Body] = (Body.MOON, Body.VENUS, Body.MARS)

#: (T) Abda / Masa / Vara / Hora virupas, BPHS-S 27.13.
ABDA_VIRUPAS = 15.0
MASA_VIRUPAS = 30.0
VARA_VIRUPAS = 45.0
HORA_VIRUPAS = 60.0

#: (T) Weekday lords, index 0 = Sunday (universal convention).
WEEKDAY_LORDS: tuple[Body, ...] = (
    Body.SUN,
    Body.MOON,
    Body.MARS,
    Body.MERCURY,
    Body.JUPITER,
    Body.VENUS,
    Body.SATURN,
)

#: (T) Hora sequence: each hora's lord is the next planet in descending order
#: of (geocentric) period - Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon -
#: starting with the weekday lord at sunrise.  Written from the Sun.
HORA_SEQUENCE: tuple[Body, ...] = (
    Body.SUN,
    Body.VENUS,
    Body.MERCURY,
    Body.MOON,
    Body.SATURN,
    Body.JUPITER,
    Body.MARS,
)

#: (T) Naisargika Bala = 60 k / 7 virupas with ranks Saturn 1 ... Sun 7,
#: BPHS-S 27.14 (R4 §1.5).  Stored exactly; round only for display.
NAISARGIKA_RANK: dict[Body, int] = {
    Body.SATURN: 1,
    Body.MARS: 2,
    Body.MERCURY: 3,
    Body.JUPITER: 4,
    Body.VENUS: 5,
    Body.MOON: 6,
    Body.SUN: 7,
}
NAISARGIKA_VIRUPAS: dict[Body, float] = {b: 60.0 * k / 7.0 for b, k in NAISARGIKA_RANK.items()}

#: (T) Apparent disc diameters ("bimba", arc-seconds) used by Raman's Yuddha
#: formula (R4 §1.3; Raman/Surya Siddhanta via dirah.org, UNVERIFIED in print).
DISC_DIAMETER_ARCSEC: dict[Body, float] = {
    Body.MARS: 9.4,
    Body.MERCURY: 6.6,
    Body.JUPITER: 190.4,
    Body.VENUS: 16.6,
    Body.SATURN: 158.0,
}

#: (T) Required total Shadbala in rupas, BPHS-S 27.32-33 (R4 §1.7).  The Sun's
#: value is a setting (StrengthSettings.sun_required_rupas, default 6.5).
REQUIRED_RUPAS: dict[Body, float] = {
    Body.SUN: 6.5,
    Body.MOON: 6.0,
    Body.MARS: 5.0,
    Body.MERCURY: 7.0,
    Body.JUPITER: 6.5,
    Body.VENUS: 5.5,
    Body.SATURN: 5.0,
}

#: (T) Component minimums in virupas, BPHS-S 27.34-36 (R4 §1.7), in the order
#: Sthana, Dig, Kala, Cheshta, Ayana.
COMPONENT_MINIMUMS: dict[Body, tuple[float, float, float, float, float]] = {
    Body.SUN: (165.0, 35.0, 50.0, 112.0, 30.0),
    Body.MERCURY: (165.0, 35.0, 50.0, 112.0, 30.0),
    Body.JUPITER: (165.0, 35.0, 50.0, 112.0, 30.0),
    Body.MOON: (133.0, 50.0, 30.0, 100.0, 40.0),
    Body.VENUS: (133.0, 50.0, 30.0, 100.0, 40.0),
    Body.MARS: (96.0, 30.0, 40.0, 67.0, 20.0),
    Body.SATURN: (96.0, 30.0, 40.0, 67.0, 20.0),
}

#: The seven grahas that receive Shadbala (Rahu and Ketu excluded, BPHS-S 27).
SHADBALA_PLANETS: tuple[Body, ...] = SEVEN_PLANETS

#: (T) Planets taking part in graha yuddha (R4 §1.3).
TARA_GRAHAS: tuple[Body, ...] = (Body.MARS, Body.MERCURY, Body.JUPITER, Body.VENUS, Body.SATURN)

#: (T) Natural malefics among the seven for Paksha Bala (R4 §1.3); Mercury and
#: the Moon are decided by :class:`~.settings.MercuryNature` and the phase.
NATURAL_MALEFICS: frozenset[Body] = frozenset({Body.SUN, Body.MARS, Body.SATURN})
