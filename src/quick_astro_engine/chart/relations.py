"""Planetary relationships: natural, temporary and compound (five-fold).

BPHS ch.3 sl.55-58 (research note docs/research/03_vargas_dasha_dignity.md
§3.4-3.5).

* **Natural (naisargika)** relations are *derived* here from the BPHS rule
  (lords of the 2nd, 4th, 5th, 8th, 9th and 12th from the moolatrikona sign
  plus the lord of the exaltation sign are friends; lords of the remaining
  signs are enemies; a planet counted both ways is neutral).  The test suite
  asserts that the rule reproduces the standard published table.
* **Temporary (tatkalika)** friends occupy the 2nd, 3rd, 4th, 10th, 11th or
  12th sign from each other; everything else (1, 5, 6, 7, 8, 9) is a
  temporary enemy.
* **Compound (panchadha)** combines the two.

Only the seven classical planets have relationships.  Rahu/Ketu friendships
are school-dependent and absent from BPHS 3.55 (UNVERIFIED); the functions
here raise ``ValueError`` for them.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from ..constants import Body
from .dignity_tables import EXALTATION, MOOLATRIKONA_BPHS
from .signs import SEVEN_PLANETS, SIGN_LORDS, house_from

if TYPE_CHECKING:
    from .rasi import RasiChart


class NaturalRelation(str, Enum):
    FRIEND = "friend"
    NEUTRAL = "neutral"
    ENEMY = "enemy"


class TemporaryRelation(str, Enum):
    FRIEND = "friend"
    ENEMY = "enemy"


class CompoundRelation(str, Enum):
    """(T) Panchadha maitri, BPHS 3.57-58."""

    GREAT_FRIEND = "great_friend"  # adhi-mitra
    FRIEND = "friend"  # mitra
    NEUTRAL = "neutral"  # sama
    ENEMY = "enemy"  # shatru
    GREAT_ENEMY = "great_enemy"  # adhi-shatru


#: (T) Houses from the moolatrikona sign whose lords are natural friends (BPHS 3.55).
FRIENDLY_HOUSES_FROM_MT: frozenset[int] = frozenset({2, 4, 5, 8, 9, 12})

#: (T) Temporary-friend positions, BPHS 3.56: 2, 3, 4, 10, 11, 12 from each other.
TEMPORARY_FRIEND_HOUSES: frozenset[int] = frozenset({2, 3, 4, 10, 11, 12})


def _require_planet(body: Body) -> None:
    if body not in SEVEN_PLANETS:
        raise ValueError(
            f"{body.value} has no BPHS natural relationships "
            "(Rahu/Ketu and outer planets: UNVERIFIED, not implemented)"
        )


def natural_relation_by_rule(planet: Body, other: Body) -> NaturalRelation:
    """(T) Natural relation of ``planet`` towards ``other`` from the BPHS 3.55 rule.

    The rule counts friends and enemies among sign lords: for each sign, the
    lord is a friend if the sign is 2, 4, 5, 8, 9 or 12 from the planet's
    moolatrikona sign or is its exaltation sign, otherwise an enemy.  A lord
    counted both as friend and enemy (it owns two signs) is neutral.
    """
    _require_planet(planet)
    _require_planet(other)
    if planet is other:
        raise ValueError("a planet has no relationship with itself")
    friend = enemy = False
    mt = MOOLATRIKONA_BPHS[planet].sign
    exalt = EXALTATION[planet].sign
    for sign, lord in enumerate(SIGN_LORDS):
        if lord is not other:
            continue
        if house_from(mt, sign) in FRIENDLY_HOUSES_FROM_MT or sign == exalt:
            friend = True
        else:
            enemy = True
    if friend and enemy:
        return NaturalRelation.NEUTRAL
    return NaturalRelation.FRIEND if friend else NaturalRelation.ENEMY


def _build_natural_table() -> dict[Body, dict[Body, NaturalRelation]]:
    return {
        p: {q: natural_relation_by_rule(p, q) for q in SEVEN_PLANETS if q is not p}
        for p in SEVEN_PLANETS
    }


#: (T) Natural relationship table derived from the BPHS 3.55 rule at import time.
#: ``NATURAL_RELATIONS[p][q]`` is p's attitude towards q (not symmetric).
NATURAL_RELATIONS: Mapping[Body, Mapping[Body, NaturalRelation]] = _build_natural_table()


def natural_relation(planet: Body, other: Body) -> NaturalRelation:
    """(T) Natural relation of ``planet`` towards ``other`` (BPHS 3.55)."""
    _require_planet(planet)
    _require_planet(other)
    if planet is other:
        raise ValueError("a planet has no relationship with itself")
    return NATURAL_RELATIONS[planet][other]


def temporary_relation(planet_sign: int, other_sign: int) -> TemporaryRelation:
    """(T) Tatkalika relation from sign positions (BPHS 3.56); symmetric.

    ``other`` is a temporary friend when it occupies the 2nd, 3rd, 4th, 10th,
    11th or 12th sign counted from ``planet``.
    """
    h = house_from(planet_sign, other_sign)
    if h in TEMPORARY_FRIEND_HOUSES:
        return TemporaryRelation.FRIEND
    return TemporaryRelation.ENEMY


_COMPOUND: dict[tuple[NaturalRelation, TemporaryRelation], CompoundRelation] = {
    (NaturalRelation.FRIEND, TemporaryRelation.FRIEND): CompoundRelation.GREAT_FRIEND,
    (NaturalRelation.FRIEND, TemporaryRelation.ENEMY): CompoundRelation.NEUTRAL,
    (NaturalRelation.NEUTRAL, TemporaryRelation.FRIEND): CompoundRelation.FRIEND,
    (NaturalRelation.NEUTRAL, TemporaryRelation.ENEMY): CompoundRelation.ENEMY,
    (NaturalRelation.ENEMY, TemporaryRelation.FRIEND): CompoundRelation.NEUTRAL,
    (NaturalRelation.ENEMY, TemporaryRelation.ENEMY): CompoundRelation.GREAT_ENEMY,
}


def compound_relation(natural: NaturalRelation, temporary: TemporaryRelation) -> CompoundRelation:
    """(T) Panchadha relation from natural + temporary (BPHS 3.57-58)."""
    return _COMPOUND[(natural, temporary)]


@dataclass(frozen=True, slots=True)
class Relationship:
    """All three relations of ``planet`` towards ``other`` for given sign positions."""

    planet: Body
    other: Body
    natural: NaturalRelation
    temporary: TemporaryRelation
    compound: CompoundRelation


def relationship(planet: Body, other: Body, planet_sign: int, other_sign: int) -> Relationship:
    """(T) Natural, temporary and compound relation of ``planet`` towards ``other``."""
    nat = natural_relation(planet, other)
    tmp = temporary_relation(planet_sign, other_sign)
    return Relationship(planet, other, nat, tmp, compound_relation(nat, tmp))


def relationship_matrix(signs: Mapping[Body, int]) -> dict[Body, dict[Body, Relationship]]:
    """(T) Relationships among the seven planets for a set of sign positions.

    ``signs`` maps each of the seven planets to its sign index (for example
    ``{b: chart.grahas[b].sidereal.sign_index for b in SEVEN_PLANETS}``, or
    the positions inside a varga when the temporary relation is taken there).
    """
    return {
        p: {q: relationship(p, q, signs[p], signs[q]) for q in SEVEN_PLANETS if q is not p}
        for p in SEVEN_PLANETS
    }


def chart_relationships(chart: RasiChart) -> dict[Body, dict[Body, Relationship]]:
    """(T) Relationship matrix using the D1 sign positions of a ``RasiChart``."""
    return relationship_matrix({b: chart.grahas[b].sidereal.sign_index for b in SEVEN_PLANETS})
