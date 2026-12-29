"""Planetary dignity (T): exaltation, moolatrikona, own sign and compound relation.

Tables: :mod:`.dignity_tables` (BPHS 3.49-54).  Relationship to the sign lord:
:mod:`.relations` (BPHS 3.55-58).  Research note:
docs/research/03_vargas_dasha_dignity.md §3.

Precedence inside a sign (research note §3.2 and §3.6), highest first:

1. debilitation sign -> ``DEEP_DEBILITATION`` (within the orb of the exact
   point) or ``DEBILITATED``;
2. exaltation sign -> ``DEEP_EXALTATION`` / ``EXALTED``, except where the
   planet's moolatrikona range lies in the same sign (Moon in Taurus, Mercury
   in Virgo): degrees before the range are exalted, the range is
   ``MOOLATRIKONA`` and degrees after it are ``OWN_SIGN`` if the planet owns
   the sign (Mercury, Virgo 20-30) and otherwise still ``EXALTED``;
3. moolatrikona range -> ``MOOLATRIKONA`` (the rest of that sign is own sign);
4. own sign -> ``OWN_SIGN``;
5. otherwise the compound relation with the sign lord (great friend ... great
   enemy).  If the lord's position is not supplied, only the natural relation
   is used (``FRIEND`` / ``NEUTRAL`` / ``ENEMY``) and the result says so.

Rahu and Ketu get ``NOT_APPLICABLE`` by default (``NodeDignity.NONE``);
optional exaltation schemes are UNVERIFIED (research note §3.1).  Outer planets
always get ``NOT_APPLICABLE``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

from ..constants import Body
from .dignity_tables import (
    DEBILITATION,
    EXALTATION,
    NODE_EXALTATION_SIGN,
    OWN_SIGNS,
    MercuryMoolatrikona,
    MoonMoolatrikona,
    NodeDignity,
    SignPoint,
    SignRange,
    VenusMoolatrikona,
    moolatrikona_ranges,
)
from .relations import (
    CompoundRelation,
    NaturalRelation,
    TemporaryRelation,
    compound_relation,
    natural_relation,
    temporary_relation,
)
from .signs import SEVEN_PLANETS, sign_lord

if TYPE_CHECKING:
    from .rasi import RasiChart


class DignityState(str, Enum):
    """(T) Dignity of a planet in a sign, strongest first (research note §3.6)."""

    DEEP_EXALTATION = "deep_exaltation"
    EXALTED = "exalted"
    MOOLATRIKONA = "moolatrikona"
    OWN_SIGN = "own_sign"
    GREAT_FRIEND = "great_friend"
    FRIEND = "friend"
    NEUTRAL = "neutral"
    ENEMY = "enemy"
    GREAT_ENEMY = "great_enemy"
    DEBILITATED = "debilitated"
    DEEP_DEBILITATION = "deep_debilitation"
    NOT_APPLICABLE = "not_applicable"  # nodes (default) and outer planets


class MoolatrikonaBasis(str, Enum):
    """(T) Whether moolatrikona is judged by degree range or by the whole sign.

    Research note R4 §1.1 (open sub-convention 3).  Degree range is the BPHS
    reading; whole-sign is used by some Saptavargaja implementations.
    """

    DEGREE_RANGE = "degree_range"  # default
    WHOLE_SIGN = "whole_sign"


@dataclass(frozen=True, slots=True)
class DignityOptions:
    """Every (T) choice that changes a dignity result."""

    moon_moolatrikona: MoonMoolatrikona = MoonMoolatrikona.BPHS
    mercury_moolatrikona: MercuryMoolatrikona = MercuryMoolatrikona.BPHS
    venus_moolatrikona: VenusMoolatrikona = VenusMoolatrikona.BPHS
    moolatrikona_basis: MoolatrikonaBasis = MoolatrikonaBasis.DEGREE_RANGE
    node_dignity: NodeDignity = NodeDignity.NONE
    #: (T) Orb in degrees around the exact exaltation/debilitation point that
    #: counts as "deep".  1 deg is a software convention (research note §3.6:
    #: "report the exact distance; +-1 deg flag"); 0 means exactly at the point.
    deep_orb_deg: float = 1.0

    def moolatrikona_table(self) -> dict[Body, SignRange]:
        return moolatrikona_ranges(
            self.moon_moolatrikona, self.mercury_moolatrikona, self.venus_moolatrikona
        )


_RELATION_STATE = {
    CompoundRelation.GREAT_FRIEND: DignityState.GREAT_FRIEND,
    CompoundRelation.FRIEND: DignityState.FRIEND,
    CompoundRelation.NEUTRAL: DignityState.NEUTRAL,
    CompoundRelation.ENEMY: DignityState.ENEMY,
    CompoundRelation.GREAT_ENEMY: DignityState.GREAT_ENEMY,
}
_NATURAL_STATE = {
    NaturalRelation.FRIEND: DignityState.FRIEND,
    NaturalRelation.NEUTRAL: DignityState.NEUTRAL,
    NaturalRelation.ENEMY: DignityState.ENEMY,
}


@dataclass(frozen=True, slots=True)
class DignityResult:
    """Dignity of one planet in one sign.

    The boolean flags are independent of the precedence used for ``state``
    (for example the Moon at Taurus 2 deg has ``exalted_sign`` True and
    ``moolatrikona`` False; at Taurus 10 deg ``state`` is MOOLATRIKONA and
    ``exalted_sign`` is still True).
    """

    body: Body
    sign_index: int
    degree_in_sign: float | None
    state: DignityState
    exalted_sign: bool
    debilitated_sign: bool
    moolatrikona: bool
    own_sign: bool
    sign_lord: Body
    natural_relation_to_lord: NaturalRelation | None
    temporary_relation_to_lord: TemporaryRelation | None
    compound_relation_to_lord: CompoundRelation | None
    #: Shortest arc (deg) to the deep exaltation point; None without a degree
    #: or for bodies with no exaltation point.
    distance_from_deep_exaltation: float | None
    options: DignityOptions = field(default_factory=DignityOptions)


def _arc(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def exaltation_point(body: Body) -> SignPoint:
    """(T) Deep exaltation point (BPHS 3.49-50)."""
    return EXALTATION[body]


def debilitation_point(body: Body) -> SignPoint:
    """(T/M) Deep debilitation point = exaltation + 180 deg."""
    return DEBILITATION[body]


def classify_dignity(
    body: Body,
    sign_index: int,
    degree_in_sign: float | None = None,
    lord_sign: int | None = None,
    options: DignityOptions | None = None,
) -> DignityResult:
    """(T) Dignity of ``body`` placed in ``sign_index`` at ``degree_in_sign``.

    ``lord_sign`` is the sign occupied by the lord of ``sign_index`` (needed
    for the temporary, hence compound, relationship: BPHS 3.56-58).  Without
    it only the natural relation is used.  ``degree_in_sign`` None means
    "sign only" (used for divisional charts where the degree is not
    meaningful): exaltation and debilitation are then by sign, moolatrikona is
    by whole sign, and no deep state is reported.
    """
    opts = options or DignityOptions()
    if not 0 <= sign_index <= 11:
        raise ValueError(f"sign index must be 0..11, got {sign_index}")
    if degree_in_sign is not None and not 0.0 <= degree_in_sign < 30.0:
        raise ValueError(f"degree in sign must be in [0, 30), got {degree_in_sign}")
    lord = sign_lord(sign_index)

    if body not in SEVEN_PLANETS:
        exalt = NODE_EXALTATION_SIGN[opts.node_dignity].get(body)
        is_ex = exalt is not None and sign_index == exalt
        is_deb = exalt is not None and sign_index == (exalt + 6) % 12
        state = (
            DignityState.EXALTED
            if is_ex
            else DignityState.DEBILITATED
            if is_deb
            else DignityState.NOT_APPLICABLE
        )
        return DignityResult(
            body, sign_index, degree_in_sign, state, is_ex, is_deb, False, False, lord,
            None, None, None, None, opts,
        )  # fmt: skip

    ex = EXALTATION[body]
    deb = DEBILITATION[body]
    mt = opts.moolatrikona_table()[body]
    by_degree = (
        degree_in_sign is not None and opts.moolatrikona_basis is MoolatrikonaBasis.DEGREE_RANGE
    )
    in_ex_sign = sign_index == ex.sign
    in_deb_sign = sign_index == deb.sign
    own = sign_index in OWN_SIGNS[body]
    if by_degree:
        assert degree_in_sign is not None
        in_mt = mt.contains(sign_index, degree_in_sign)
    else:
        in_mt = sign_index == mt.sign

    dist = None
    if degree_in_sign is not None:
        dist = _arc(sign_index * 30.0 + degree_in_sign, ex.longitude)

    nat = tmp = comp = None
    if lord is not body:
        nat = natural_relation(body, lord)
        if lord_sign is not None:
            tmp = temporary_relation(sign_index, lord_sign)
            comp = compound_relation(nat, tmp)

    def deep(point: SignPoint) -> bool:
        if degree_in_sign is None:
            return False
        return _arc(sign_index * 30.0 + degree_in_sign, point.longitude) <= opts.deep_orb_deg

    if in_deb_sign:
        state = DignityState.DEEP_DEBILITATION if deep(deb) else DignityState.DEBILITATED
    elif in_ex_sign:
        if mt.sign == ex.sign and by_degree:
            assert degree_in_sign is not None
            if degree_in_sign < mt.start:
                state = DignityState.EXALTED
            elif degree_in_sign < mt.end:
                state = DignityState.MOOLATRIKONA
            else:
                state = DignityState.OWN_SIGN if own else DignityState.EXALTED
        else:
            state = DignityState.EXALTED
        if state is DignityState.EXALTED and deep(ex):
            state = DignityState.DEEP_EXALTATION
    elif in_mt:
        state = DignityState.MOOLATRIKONA
    elif own:
        state = DignityState.OWN_SIGN
    elif comp is not None:
        state = _RELATION_STATE[comp]
    else:
        assert nat is not None
        state = _NATURAL_STATE[nat]

    return DignityResult(
        body=body,
        sign_index=sign_index,
        degree_in_sign=degree_in_sign,
        state=state,
        exalted_sign=in_ex_sign,
        debilitated_sign=in_deb_sign,
        moolatrikona=in_mt,
        own_sign=own,
        sign_lord=lord,
        natural_relation_to_lord=nat,
        temporary_relation_to_lord=tmp,
        compound_relation_to_lord=comp,
        distance_from_deep_exaltation=dist,
        options=opts,
    )


def dignity_at(
    chart: RasiChart,
    body: Body,
    longitude: float | None = None,
    options: DignityOptions | None = None,
) -> DignityResult:
    """(T) Dignity of ``body`` at ``longitude`` (default: its chart position).

    The temporary relationship uses the D1 sign of the sign lord in ``chart``.
    """
    if longitude is None:
        sid = chart.grahas[body].sidereal
        sign, deg = sid.sign_index, sid.degree_in_sign
    else:
        lon = longitude % 360.0
        sign = min(int(lon * 12 // 360), 11)
        deg = lon - 30.0 * sign
    lord = sign_lord(sign)
    lord_sign = chart.grahas[lord].sidereal.sign_index if lord in chart.grahas else None
    return classify_dignity(body, sign, deg, lord_sign, options)


def chart_dignities(
    chart: RasiChart, options: DignityOptions | None = None
) -> dict[Body, DignityResult]:
    """(T) Dignity of every body in a D1 chart."""
    return {b: dignity_at(chart, b, options=options) for b in chart.grahas}


def dignities_from_signs(
    signs: Mapping[Body, int],
    degrees: Mapping[Body, float | None] | None = None,
    options: DignityOptions | None = None,
) -> dict[Body, DignityResult]:
    """(T) Dignities for an arbitrary set of sign positions (for example a varga).

    The temporary relationship is taken from the same ``signs`` mapping, so
    passing varga positions computes it inside the varga (one of the two
    conventions listed in research note R4 §1.1).
    """
    out = {}
    for body, sign in signs.items():
        lord = sign_lord(sign)
        deg = degrees.get(body) if degrees else None
        out[body] = classify_dignity(body, sign, deg, signs.get(lord), options)
    return out
