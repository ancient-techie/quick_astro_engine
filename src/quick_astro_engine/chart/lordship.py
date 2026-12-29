"""House lordship, house groups, marakas and functional nature.

Research note docs/research/03_vargas_dasha_dignity.md §5 (BPHS ch.34 and
ch.44).  House lords use sign lordship (BPHS ch.3, :data:`.signs.SIGN_LORDS`).

Functional nature algorithm (T), from the BPHS 34.2-17 principles
------------------------------------------------------------------
For a lagna sign, each of the seven planets owns one or two houses (whole-sign
count from the lagna).  The planet's lordship score is the sum, over the
houses it owns, of:

=======================  =====  ===============================================
house owned              score  principle (research note §5.2)
=======================  =====  ===============================================
5, 9 (trikona)            +2    trikona lords are auspicious
1 (lagna)                 +1    lagna lord auspicious, but it is also a kendra
3, 6, 11                  -2    lords of 3, 6, 11 give evil results
8                         -1    8th is the 12th from the 9th: not auspicious
2, 12                      0    results depend on association
4, 7, 10 (kendra)         -1    natural benefic (Jupiter, Venus, Mercury) loses
                                beneficence (kendradhipati dosha)
                           0    Moon ("middling", BPHS 34.8-10)
                          +1    natural malefic (Sun, Mars, Saturn) loses its
                                malefic nature
=======================  =====  ===============================================

Score > 0 -> BENEFIC, < 0 -> MALEFIC, 0 -> NEUTRAL.  A planet owning one of
4, 7, 10 *and* one of 5, 9 is a **yogakaraka** (BPHS 34.13) and is always
BENEFIC; the lagna lord is not called yogakaraka although house 1 is both a
kendra and a trikona.  Lords of 2 and 7 are flagged **maraka** (BPHS ch.44)
independently of the score.

Two Laghu Parashari rules (not located in the BPHS text used; attribution
UNVERIFIED) are options, off by default: the Sun and Moon carry no
8th-lordship blemish, and the 8th lord is not evil when it is also the lagna
lord.

The weights are a transparent encoding of the textual principles, not a
fitted model.  The per-lagna lists of BPHS 34.19-44 are used only as test
data; disagreements are listed in tests/test_lordship.py as convention
differences.  Rahu and Ketu own no signs here and get no functional nature.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

from ..constants import Body
from ..settings import HouseSystem
from .signs import SEVEN_PLANETS, SIGN_LORDS, sign_at_house

if TYPE_CHECKING:
    from .rasi import RasiChart


# --- house groups (T), research note §5.1 -----------------------------------

KENDRA: frozenset[int] = frozenset({1, 4, 7, 10})
TRIKONA: frozenset[int] = frozenset({1, 5, 9})
DUSTHANA: frozenset[int] = frozenset({6, 8, 12})
#: Trik houses: another name for the dusthanas.
TRIK: frozenset[int] = DUSTHANA
UPACHAYA: frozenset[int] = frozenset({3, 6, 10, 11})
PANAPHARA: frozenset[int] = frozenset({2, 5, 8, 11})
APOKLIMA: frozenset[int] = frozenset({3, 6, 9, 12})
#: Maraka houses: 2nd and 7th (12th from the longevity houses 3 and 8), BPHS ch.44.
MARAKA: frozenset[int] = frozenset({2, 7})
#: Trishadaya: 3, 6, 11 (lords give evil results, BPHS 34).
TRISHADAYA: frozenset[int] = frozenset({3, 6, 11})


class HouseGroup(str, Enum):
    KENDRA = "kendra"
    TRIKONA = "trikona"
    DUSTHANA = "dusthana"
    UPACHAYA = "upachaya"
    PANAPHARA = "panaphara"
    APOKLIMA = "apoklima"
    MARAKA = "maraka"
    TRISHADAYA = "trishadaya"


HOUSE_GROUPS: dict[HouseGroup, frozenset[int]] = {
    HouseGroup.KENDRA: KENDRA,
    HouseGroup.TRIKONA: TRIKONA,
    HouseGroup.DUSTHANA: DUSTHANA,
    HouseGroup.UPACHAYA: UPACHAYA,
    HouseGroup.PANAPHARA: PANAPHARA,
    HouseGroup.APOKLIMA: APOKLIMA,
    HouseGroup.MARAKA: MARAKA,
    HouseGroup.TRISHADAYA: TRISHADAYA,
}


def house_groups(house: int) -> frozenset[HouseGroup]:
    """(T) Every group a house (1..12) belongs to."""
    if not 1 <= house <= 12:
        raise ValueError(f"house must be 1..12, got {house}")
    return frozenset(g for g, hs in HOUSE_GROUPS.items() if house in hs)


# --- lordship ---------------------------------------------------------------


def house_lord(lagna_sign: int, house: int) -> Body:
    """(T) Whole-sign lord of ``house`` for a lagna sign."""
    return SIGN_LORDS[sign_at_house(lagna_sign, house)]


def whole_sign_house_lords(lagna_sign: int) -> dict[int, Body]:
    """(T) Lords of houses 1..12, counting whole signs from the lagna."""
    return {h: house_lord(lagna_sign, h) for h in range(1, 13)}


def houses_owned(body: Body, lagna_sign: int) -> tuple[int, ...]:
    """(T) Houses (whole-sign, ascending) owned by ``body``; empty for nodes."""
    return tuple(h for h in range(1, 13) if house_lord(lagna_sign, h) is body)


class HouseLordBasis(str, Enum):
    """(T) Which point of an unequal house decides its sign, hence its lord."""

    AUTO = "auto"  # default: bhava madhya for Sripati, house start otherwise
    HOUSE_START = "house_start"  # cusp / sandhi at the start of the house
    HOUSE_MIDDLE = "house_middle"  # bhava madhya


@dataclass(frozen=True, slots=True)
class HouseLord:
    house: int
    sign_index: int
    lord: Body


def _sign(lon: float) -> int:
    return min(int((lon % 360.0) * 12 // 360), 11)


def chart_house_lords(
    chart: RasiChart, basis: HouseLordBasis = HouseLordBasis.AUTO
) -> dict[int, HouseLord]:
    """(T) House lords from the chart's own house division (``house_starts``).

    For whole-sign houses this equals :func:`whole_sign_house_lords`.  For
    other systems the lord is the lord of the sign containing the chosen
    point of each house (see :class:`HouseLordBasis`).
    """
    if basis is HouseLordBasis.AUTO:
        use_middle = chart.settings.house_system is HouseSystem.SRIPATI
    else:
        use_middle = basis is HouseLordBasis.HOUSE_MIDDLE
    points = chart.house_middles if use_middle else chart.house_starts
    out = {}
    for i, lon in enumerate(points):
        s = _sign(lon)
        out[i + 1] = HouseLord(i + 1, s, SIGN_LORDS[s])
    return out


def maraka_lords(lagna_sign: int) -> tuple[Body, ...]:
    """(T) Lords of the 2nd and 7th houses (BPHS ch.44), without duplicates."""
    out: list[Body] = []
    for h in (2, 7):
        lord = house_lord(lagna_sign, h)
        if lord not in out:
            out.append(lord)
    return tuple(out)


def maraka_planets(chart: RasiChart) -> tuple[Body, ...]:
    """(T) Marakas of a chart: lords of 2 and 7 plus grahas placed in 2 or 7 (BPHS ch.44).

    Placement uses the chart's ``house`` numbers (its house system).
    """
    out = list(maraka_lords(chart.lagna.sign_index))
    for b, g in chart.grahas.items():
        if g.house in MARAKA and b not in out:
            out.append(b)
    return tuple(out)


# --- functional nature ------------------------------------------------------


class FunctionalNature(str, Enum):
    BENEFIC = "benefic"
    NEUTRAL = "neutral"
    MALEFIC = "malefic"


#: (T) Natural benefics for kendradhipati dosha.  BPHS 34.8-10: Jupiter and
#: Venus benefic, Mercury neutral (treated as benefic for kendra lordship, as
#: in the BPHS per-lagna lists), Moon middling (weight 0).
_KENDRA_WEIGHT: dict[Body, int] = {
    Body.JUPITER: -1,
    Body.VENUS: -1,
    Body.MERCURY: -1,
    Body.MOON: 0,
    Body.SUN: 1,
    Body.MARS: 1,
    Body.SATURN: 1,
}

_HOUSE_WEIGHT: dict[int, int] = {1: 1, 5: 2, 9: 2, 3: -2, 6: -2, 11: -2, 8: -1, 2: 0, 12: 0}


@dataclass(frozen=True, slots=True)
class FunctionalNatureOptions:
    #: Laghu Parashari: Sun and Moon carry no 8th-lordship blemish (UNVERIFIED attribution).
    sun_moon_exempt_from_eighth: bool = False
    #: Laghu Parashari: the 8th lord is not evil if also lagna lord (UNVERIFIED attribution).
    lagna_lord_exempt_from_eighth: bool = False


@dataclass(frozen=True, slots=True)
class FunctionalNatureResult:
    body: Body
    lagna_sign: int
    houses_owned: tuple[int, ...]
    score: int
    nature: FunctionalNature
    yogakaraka: bool
    maraka: bool
    kendradhipati_dosha: bool  # natural benefic owning 4, 7 or 10
    reasons: tuple[str, ...]
    options: FunctionalNatureOptions = field(default_factory=FunctionalNatureOptions)


def functional_nature(
    body: Body, lagna_sign: int, options: FunctionalNatureOptions | None = None
) -> FunctionalNatureResult:
    """(T) Functional benefic/malefic/neutral nature of ``body`` for a lagna.

    See the module docstring for the algorithm and its sources.
    """
    opts = options or FunctionalNatureOptions()
    if body not in SEVEN_PLANETS:
        raise ValueError(f"{body.value} owns no sign; functional nature undefined")
    owned = houses_owned(body, lagna_sign)
    score = 0
    reasons: list[str] = []
    for h in owned:
        if h in (4, 7, 10):
            w = _KENDRA_WEIGHT[body]
            reasons.append(f"kendra {h} lord ({w:+d})")
        elif h == 8 and (
            (opts.sun_moon_exempt_from_eighth and body in (Body.SUN, Body.MOON))
            or (opts.lagna_lord_exempt_from_eighth and 1 in owned)
        ):
            w = 0
            reasons.append("8th lord, exempt (Laghu Parashari option) (+0)")
        else:
            w = _HOUSE_WEIGHT[h]
            reasons.append(f"house {h} lord ({w:+d})")
        score += w
    yk = any(h in (4, 7, 10) for h in owned) and any(h in (5, 9) for h in owned)
    if yk:
        nature = FunctionalNature.BENEFIC
        reasons.append("owns a kendra and a trikona: yogakaraka (BPHS 34.13)")
    elif score > 0:
        nature = FunctionalNature.BENEFIC
    elif score < 0:
        nature = FunctionalNature.MALEFIC
    else:
        nature = FunctionalNature.NEUTRAL
    return FunctionalNatureResult(
        body=body,
        lagna_sign=lagna_sign,
        houses_owned=owned,
        score=score,
        nature=nature,
        yogakaraka=yk,
        maraka=any(h in MARAKA for h in owned),
        kendradhipati_dosha=_KENDRA_WEIGHT[body] < 0 and any(h in (4, 7, 10) for h in owned),
        reasons=tuple(reasons),
        options=opts,
    )


def functional_natures(
    lagna_sign: int, options: FunctionalNatureOptions | None = None
) -> dict[Body, FunctionalNatureResult]:
    """(T) Functional nature of all seven planets for a lagna sign."""
    return {b: functional_nature(b, lagna_sign, options) for b in SEVEN_PLANETS}


def yogakarakas(lagna_sign: int) -> tuple[Body, ...]:
    """(T) Planets owning both a kendra (4, 7, 10) and a trikona (5, 9) (BPHS 34.13)."""
    return tuple(b for b in SEVEN_PLANETS if functional_nature(b, lagna_sign).yogakaraka)
