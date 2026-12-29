"""Sign properties shared by dignity, lordship, aspects and vargas.

Sign index 0 = Aries ... 11 = Pisces (CONTRIBUTING.md).  "Odd" and "even"
signs follow the traditional 1-based count: Aries (index 0) is the 1st sign
and therefore *odd*.

Sources: BPHS ch.3 (sign lords, BPHS 3.x in the archive.org djvu text cited in
docs/research/03_vargas_dasha_dignity.md §0 and §3.3); modality and element
groupings are the standard BPHS ch.4 classification, restated in the research
note header.
"""

from __future__ import annotations

from enum import Enum

from ..constants import Body

#: (T) Lord of each sign, index 0 = Aries.  BPHS ch.3; research note §3.3:
#: ``[Ma, Ve, Me, Mo, Su, Me, Ve, Ma, Ju, Sa, Sa, Ju]``.
SIGN_LORDS: tuple[Body, ...] = (
    Body.MARS,
    Body.VENUS,
    Body.MERCURY,
    Body.MOON,
    Body.SUN,
    Body.MERCURY,
    Body.VENUS,
    Body.MARS,
    Body.JUPITER,
    Body.SATURN,
    Body.SATURN,
    Body.JUPITER,
)

#: The seven classical planets (grahas that own signs).
SEVEN_PLANETS: tuple[Body, ...] = (
    Body.SUN,
    Body.MOON,
    Body.MARS,
    Body.MERCURY,
    Body.JUPITER,
    Body.VENUS,
    Body.SATURN,
)


class Modality(str, Enum):
    """(T) Chara / sthira / dvisvabhava."""

    MOVABLE = "movable"
    FIXED = "fixed"
    DUAL = "dual"


class Element(str, Enum):
    """(T) Tattva of a sign."""

    FIRE = "fire"
    EARTH = "earth"
    AIR = "air"
    WATER = "water"


_MODALITIES = (Modality.MOVABLE, Modality.FIXED, Modality.DUAL)
_ELEMENTS = (Element.FIRE, Element.EARTH, Element.AIR, Element.WATER)


def _check(sign_index: int) -> int:
    if not 0 <= sign_index <= 11:
        raise ValueError(f"sign index must be 0..11, got {sign_index}")
    return sign_index


def sign_lord(sign_index: int) -> Body:
    """(T) Lord of a sign (BPHS ch.3)."""
    return SIGN_LORDS[_check(sign_index)]


def is_odd_sign(sign_index: int) -> bool:
    """(M) True for Aries, Gemini, Leo, Libra, Sagittarius, Aquarius."""
    return _check(sign_index) % 2 == 0


def modality(sign_index: int) -> Modality:
    """(T) Movable = 0,3,6,9; fixed = 1,4,7,10; dual = 2,5,8,11."""
    return _MODALITIES[_check(sign_index) % 3]


def element(sign_index: int) -> Element:
    """(T) Fire = 0,4,8; earth = 1,5,9; air = 2,6,10; water = 3,7,11."""
    return _ELEMENTS[_check(sign_index) % 4]


def house_from(from_sign: int, to_sign: int) -> int:
    """(M) Position of ``to_sign`` counted inclusively from ``from_sign`` (1..12).

    The same sign is the 1st, the next sign the 2nd, and so on.
    """
    return (_check(to_sign) - _check(from_sign)) % 12 + 1


def sign_at_house(from_sign: int, house: int) -> int:
    """(M) Sign index of the ``house``-th sign counted from ``from_sign``."""
    if not 1 <= house <= 12:
        raise ValueError(f"house must be 1..12, got {house}")
    return (_check(from_sign) + house - 1) % 12


def owned_signs(body: Body) -> tuple[int, ...]:
    """(T) Signs owned by a classical planet (empty for nodes and outer planets)."""
    return tuple(i for i, lord in enumerate(SIGN_LORDS) if lord is body)
