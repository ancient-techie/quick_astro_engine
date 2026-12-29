"""Sign, nakshatra and pada from a sidereal longitude (pure maths)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..constants import (
    NAKSHATRA_SPAN_DEG,
    NAKSHATRAS,
    SIGNS,
    VIMSHOTTARI_ORDER,
    Body,
)


@dataclass(frozen=True, slots=True)
class SiderealPlacement:
    longitude: float  # sidereal, [0, 360)
    sign_index: int  # 0 = Aries
    sign: str
    degree_in_sign: float
    nakshatra_index: int  # 0 = Ashwini
    nakshatra: str
    pada: int  # 1..4
    nakshatra_lord: Body
    fraction_traversed: float  # of the nakshatra, [0, 1)


def _index(lon: float, parts: int) -> int:
    # Multiply before dividing (lon * parts / 360) so exact boundaries such
    # as 30.0 or 180.0 land in the right part; 13.333... spans are not
    # representable in binary.  Clamp guards 359.9999999999 -> parts.
    return min(math.floor(lon * parts / 360.0), parts - 1)


def placement(sidereal_longitude: float) -> SiderealPlacement:
    lon = sidereal_longitude % 360.0
    sign = _index(lon, 12)
    nak = _index(lon, 27)
    within = lon - nak * NAKSHATRA_SPAN_DEG
    pada = _index(lon, 108) - nak * 4 + 1
    return SiderealPlacement(
        longitude=lon,
        sign_index=sign,
        sign=SIGNS[sign],
        degree_in_sign=lon - sign * 30.0,
        nakshatra_index=nak,
        nakshatra=NAKSHATRAS[nak],
        pada=pada,
        nakshatra_lord=VIMSHOTTARI_ORDER[nak % 9],
        fraction_traversed=within / NAKSHATRA_SPAN_DEG,
    )
