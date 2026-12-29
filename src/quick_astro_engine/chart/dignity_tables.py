"""Dignity reference tables (T): exaltation, debilitation, moolatrikona, own signs.

Source: BPHS ch.3 sl.49-54 (archive.org djvu text cited in
docs/research/03_vargas_dasha_dignity.md §0), restated in research note §3.1-3.3.
Degrees are within the sign; absolute longitude = 30 * sign + degree.

Kept separate from :mod:`.dignity` so that :mod:`.relations` (which needs the
moolatrikona and exaltation signs for the natural-friendship rule) and
:mod:`.dignity` (which needs relations) do not import each other.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..constants import Body


@dataclass(frozen=True, slots=True)
class SignPoint:
    """A sign and a degree within it."""

    sign: int  # 0 = Aries
    degree: float  # [0, 30)

    @property
    def longitude(self) -> float:
        return self.sign * 30.0 + self.degree


@dataclass(frozen=True, slots=True)
class SignRange:
    """Half-open range ``[start, end)`` of degrees inside one sign."""

    sign: int
    start: float
    end: float

    def contains(self, sign: int, degree: float) -> bool:
        return sign == self.sign and self.start <= degree < self.end


#: (T) Deep exaltation points, BPHS 3.49-50 (research note §3.1 table).
#: Sun Ar 10, Moon Ta 3, Mars Cp 28, Mercury Vi 15, Jupiter Cn 5, Venus Pi 27, Saturn Li 20.
EXALTATION: dict[Body, SignPoint] = {
    Body.SUN: SignPoint(0, 10.0),
    Body.MOON: SignPoint(1, 3.0),
    Body.MARS: SignPoint(9, 28.0),
    Body.MERCURY: SignPoint(5, 15.0),
    Body.JUPITER: SignPoint(3, 5.0),
    Body.VENUS: SignPoint(11, 27.0),
    Body.SATURN: SignPoint(6, 20.0),
}

#: (M) Deep debilitation = deep exaltation + 180 deg (research note §3.1).
DEBILITATION: dict[Body, SignPoint] = {
    b: SignPoint((p.sign + 6) % 12, p.degree) for b, p in EXALTATION.items()
}

#: (T) Moolatrikona ranges, BPHS 3.51-54 (research note §3.2, "MT range" column).
MOOLATRIKONA_BPHS: dict[Body, SignRange] = {
    Body.SUN: SignRange(4, 0.0, 20.0),  # Leo 0-20
    Body.MOON: SignRange(1, 3.0, 30.0),  # Taurus 3-30 (after the exaltation portion)
    Body.MARS: SignRange(0, 0.0, 12.0),  # Aries 0-12
    Body.MERCURY: SignRange(5, 15.0, 20.0),  # Virgo 15-20
    Body.JUPITER: SignRange(8, 0.0, 10.0),  # Sagittarius 0-10
    Body.VENUS: SignRange(6, 0.0, 15.0),  # Libra 0-15
    Body.SATURN: SignRange(10, 0.0, 20.0),  # Aquarius 0-20
}

#: (T) Own signs, BPHS ch.3 (research note §3.3).
OWN_SIGNS: dict[Body, tuple[int, ...]] = {
    Body.SUN: (4,),
    Body.MOON: (3,),
    Body.MARS: (0, 7),
    Body.MERCURY: (2, 5),
    Body.JUPITER: (8, 11),
    Body.VENUS: (1, 6),
    Body.SATURN: (9, 10),
}


class MoonMoolatrikona(str, Enum):
    """(T) Moon's moolatrikona range in Taurus."""

    BPHS = "3-30"  # BPHS 3.51 (default)
    FROM_4_TO_30 = "4-30"  # secondary sources; attribution UNVERIFIED
    FROM_4_TO_20 = "4-20"  # secondary sources; attribution UNVERIFIED


class MercuryMoolatrikona(str, Enum):
    """(T) Mercury's moolatrikona range in Virgo."""

    BPHS = "15-20"  # BPHS 3.52 (default)
    FROM_16_TO_20 = "16-20"  # attribution UNVERIFIED


class VenusMoolatrikona(str, Enum):
    """(T) Venus's moolatrikona range in Libra."""

    BPHS = "0-15"  # BPHS 3.53 (default)
    FROM_0_TO_5 = "0-5"  # attribution UNVERIFIED


_MOON_MT = {
    MoonMoolatrikona.BPHS: SignRange(1, 3.0, 30.0),
    MoonMoolatrikona.FROM_4_TO_30: SignRange(1, 4.0, 30.0),
    MoonMoolatrikona.FROM_4_TO_20: SignRange(1, 4.0, 20.0),
}
_MERCURY_MT = {
    MercuryMoolatrikona.BPHS: SignRange(5, 15.0, 20.0),
    MercuryMoolatrikona.FROM_16_TO_20: SignRange(5, 16.0, 20.0),
}
_VENUS_MT = {
    VenusMoolatrikona.BPHS: SignRange(6, 0.0, 15.0),
    VenusMoolatrikona.FROM_0_TO_5: SignRange(6, 0.0, 5.0),
}


def moolatrikona_ranges(
    moon: MoonMoolatrikona = MoonMoolatrikona.BPHS,
    mercury: MercuryMoolatrikona = MercuryMoolatrikona.BPHS,
    venus: VenusMoolatrikona = VenusMoolatrikona.BPHS,
) -> dict[Body, SignRange]:
    """(T) Moolatrikona table with the chosen variants (BPHS by default)."""
    table = dict(MOOLATRIKONA_BPHS)
    table[Body.MOON] = _MOON_MT[moon]
    table[Body.MERCURY] = _MERCURY_MT[mercury]
    table[Body.VENUS] = _VENUS_MT[venus]
    return table


class NodeDignity(str, Enum):
    """(T) Exaltation scheme for Rahu/Ketu.  Research note §3.1.

    No primary citation was located for either view (UNVERIFIED); the default
    is to give the nodes no dignity at all.
    """

    NONE = "none"  # default
    TAURUS_SCORPIO = "taurus_scorpio"  # View A: Rahu exalted Taurus, Ketu Scorpio (UNVERIFIED)
    GEMINI_SAGITTARIUS = "gemini_sagittarius"  # View B: Rahu Gemini, Ketu Sagittarius (UNVERIFIED)


#: (T) UNVERIFIED node exaltation signs per view (debilitation = opposite sign).
NODE_EXALTATION_SIGN: dict[NodeDignity, dict[Body, int]] = {
    NodeDignity.NONE: {},
    NodeDignity.TAURUS_SCORPIO: {Body.RAHU: 1, Body.KETU: 7},
    NodeDignity.GEMINI_SAGITTARIUS: {Body.RAHU: 2, Body.KETU: 8},
}
