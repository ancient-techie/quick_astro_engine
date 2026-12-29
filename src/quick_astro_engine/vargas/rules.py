"""Varga (divisional chart) mapping rules and their registry.

Every rule maps a D1 position (sign index ``s``, degree in sign ``d``) to a
varga sign.  Rules are registered under ``(division, convention)``; BPHS is the
default convention for every division (docs/10_formula_references.md #13).

Sources: BPHS ch.6 (verse numbers per research note
docs/research/03_vargas_dasha_dignity.md §1.2) and the alternative
conventions of research note §1.3.  The *names* of the alternatives follow
Jagannatha Hora as mirrored by PyJHora's option enums; JH's own menu wording
is UNVERIFIED (research note "Unverified" #2), but each mapping is defined
mathematically in the research note.  Where the research note's wording
leaves the mapping open, the interpretation used is stated and the rule is
marked ``unverified``.

Not implemented: Kashinatha hora (D2) and Raman hora; the research note does
not define the ordering of the two halves precisely enough (UNVERIFIED), and a
plausible reading disagreed with JH-style software in a black-box check.
Kalachakra and nadi navamsa need tables not yet sourced.

Notation: ``k`` = index of the equal part (0..n-1), ``(x) mod 12`` implied.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

from ..chart.signs import is_odd_sign
from .arith import degree_in_part, equal_part
from .deities import d30_trimsamsa


class VargaConvention(str, Enum):
    """(T) Named conventions for computing a varga."""

    #: BPHS ch.6 rule for the division (default for every varga).
    BPHS = "bphs"
    #: Parivritti (cyclic): ``n*s + k``; parts counted continuously from Aries.
    PARIVRITTI = "parivritti"
    #: Parivritti with the parts of even signs taken in reverse order:
    #: odd ``n*s + k``, even ``n*s + (n-1-k)``.  For D2 PyJHora calls this
    #: "Parasara / Uma-Shambhu"; for D9 it is the "uniform" (Krishna Mishra)
    #: navamsa (attribution UNVERIFIED).
    PARIVRITTI_EVEN_REVERSE = "parivritti_even_reverse"
    #: Somanatha (parivritti-alternate): odd signs count forward from Aries
    #: continuing across odd signs; even signs count backward from Pisces
    #: continuing across even signs.
    SOMANATHA = "somanatha"
    #: Even signs start where BPHS starts them but count backward:
    #: ``bphs(s, 0) - k`` (D7 "even from the 7th, backward"; D10 "even from the
    #: 9th, backward"; D12 "BPHS with even-sign reversal"; D24 PVR "corrected"
    #: Cancer, Gemini, Taurus ...; D60 "even-reverse from the sign").  "Reverse"
    #: is read as counting backward from the same start sign, as PVR defines
    #: it for D24.
    EVEN_BACKWARD = "even_backward"
    #: D7: even signs counted backward from the sign itself, ``s - k``, so the
    #: last part falls in the 7th.
    EVEN_ENDS_IN_SEVENTH = "even_ends_in_seventh"
    #: D10: even signs counted backward from the 9th sign counted in reverse,
    #: ``s - 8 - k``.  Interpretation of research note wording, UNVERIFIED.
    EVEN_BACKWARD_FROM_REVERSE_NINTH = "even_backward_from_reverse_ninth"
    #: D24 "double reverse": even signs also start from Leo, so every sign
    #: counts forward from Leo (``4 + k``).  Literal reading of the research
    #: note wording; UNVERIFIED.
    DOUBLE_REVERSE = "double_reverse"
    #: D3 Jagannatha drekkana: the movable sign of the sign's element, then
    #: its 5th and 9th (Taurus -> Capricorn, Taurus, Virgo).
    JAGANNATHA = "jagannatha"
    #: D30 cyclic trimsamsa of 1-degree parts from the sign itself: ``s + k``.
    CYCLIC_FROM_SIGN = "cyclic_from_sign"


#: Result of a rule: (varga sign, part index within the D1 sign, degree inside
#: the varga sign or None where not meaningful).
Placement = tuple[int, int, float | None]


@dataclass(frozen=True, slots=True)
class VargaRule:
    """One registered varga mapping."""

    division: int
    convention: VargaConvention
    description: str
    source: str
    unverified: bool
    place: Callable[[int, float], Placement]


VARGA_REGISTRY: dict[tuple[int, VargaConvention], VargaRule] = {}

#: Divisions with a BPHS rule (BPHS 6.2-4 list of 16 vargas).
DIVISIONS: tuple[int, ...] = (1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60)


def register_varga(rule: VargaRule, replace: bool = False) -> None:
    """Register a mapping under ``(division, convention)`` (extension point)."""
    key = (rule.division, rule.convention)
    if key in VARGA_REGISTRY and not replace:
        raise ValueError(f"varga rule {key} already registered")
    VARGA_REGISTRY[key] = rule


def get_rule(division: int, convention: VargaConvention | None = None) -> VargaRule:
    """Look up a rule; ``convention=None`` means BPHS."""
    key = (division, convention or VargaConvention.BPHS)
    try:
        return VARGA_REGISTRY[key]
    except KeyError:
        known = sorted(c.value for d, c in VARGA_REGISTRY if d == division)
        raise KeyError(
            f"no varga rule for D{division} / {key[1].value}; available: {known}"
        ) from None


def conventions_for(division: int) -> tuple[VargaConvention, ...]:
    """Conventions registered for a division (BPHS first)."""
    found = [c for d, c in VARGA_REGISTRY if d == division]
    return tuple(sorted(found, key=lambda c: (c is not VargaConvention.BPHS, c.value)))


# --- building blocks ----------------------------------------------------------

SignMap = Callable[[int, int], int]  # (s, k) -> varga sign


def _equal(n: int, f: SignMap) -> Callable[[int, float], Placement]:
    def place(s: int, d: float) -> Placement:
        k, frac = equal_part(d, n)
        return f(s, k) % 12, k, degree_in_part(frac)

    return place


def _by_modality(movable: int, fixed: int, dual: int) -> SignMap:
    starts = (movable, fixed, dual)
    return lambda s, k: starts[s % 3] + k


def _odd_even(odd_start: SignMap, even_start: SignMap) -> SignMap:
    return lambda s, k: odd_start(s, k) if is_odd_sign(s) else even_start(s, k)


# BPHS ch.6 rules as (s, k) -> sign.  Comments give the verse and the rule.
_BPHS: dict[int, SignMap] = {
    # 6.5-6 Hora: odd 1st half Leo (Sun), 2nd Cancer (Moon); even the reverse.
    2: lambda s, k: (4, 3)[k] if is_odd_sign(s) else (3, 4)[k],
    # 6.7-8 Drekkana: 1st, 5th, 9th from the sign.
    3: lambda s, k: s + 4 * k,
    # 6.9 Chaturthamsa: 1st, 4th, 7th, 10th from the sign.
    4: lambda s, k: s + 3 * k,
    # 6.10-11 Saptamsa: odd from the sign, even from the 7th.
    7: _odd_even(lambda s, k: s + k, lambda s, k: s + 6 + k),
    # 6.12 Navamsa: movable from the sign, fixed from the 9th, dual from the 5th.
    9: lambda s, k: s + (0, 8, 4)[s % 3] + k,
    # 6.13-14 Dasamsa: odd from the sign, even from the 9th.
    10: _odd_even(lambda s, k: s + k, lambda s, k: s + 8 + k),
    # 6.15 Dwadasamsa: from the sign.
    12: lambda s, k: s + k,
    # 6.16 Shodasamsa: movable Aries, fixed Leo, dual Sagittarius.
    16: _by_modality(0, 4, 8),
    # 6.17-21 Vimsamsa: movable Aries, fixed Sagittarius, dual Leo.
    20: _by_modality(0, 8, 4),
    # 6.22-23 Chaturvimsamsa: odd from Leo, even from Cancer.
    24: _odd_even(lambda s, k: 4 + k, lambda s, k: 3 + k),
    # 6.24-26 Bhamsa: fire Aries, earth Cancer, air Libra, water Capricorn.
    27: lambda s, k: (0, 3, 6, 9)[s % 4] + k,
    # 6.29-30 Khavedamsa: odd from Aries, even from Libra.
    40: _odd_even(lambda s, k: k, lambda s, k: 6 + k),
    # 6.31-32 Akshavedamsa: movable Aries, fixed Leo, dual Sagittarius.
    45: _by_modality(0, 4, 8),
    # 6.33 Shashtiamsa: drop the sign, double the degrees, count from the sign.
    60: lambda s, k: s + k,
}

_BPHS_VERSE = {
    2: "6.5-6",
    3: "6.7-8",
    4: "6.9",
    7: "6.10-11",
    9: "6.12",
    10: "6.13-14",
    12: "6.15",
    16: "6.16",
    20: "6.17-21",
    24: "6.22-23",
    27: "6.24-26",
    30: "6.27-28",
    40: "6.29-30",
    45: "6.31-32",
    60: "6.33",
}

_R3 = "docs/research/03_vargas_dasha_dignity.md §1.3"


def _parivritti(n: int) -> SignMap:
    return lambda s, k: n * s + k


def _parivritti_even_reverse(n: int) -> SignMap:
    return lambda s, k: n * s + (k if is_odd_sign(s) else n - 1 - k)


def _somanatha(n: int) -> SignMap:
    def f(s: int, k: int) -> int:
        j = n * (s // 2) + k  # ordinal of the part among odd (or even) signs
        return j if is_odd_sign(s) else 11 - j

    return f


def _even_backward(n: int) -> SignMap:
    base = _BPHS[n]
    return lambda s, k: base(s, k) if is_odd_sign(s) else base(s, 0) - k


def _jagannatha_d3(s: int, k: int) -> int:
    movable = (0, 9, 6, 3)[s % 4]  # fire Aries, earth Capricorn, air Libra, water Cancer
    return movable + 4 * k


def _d1(s: int, d: float) -> Placement:
    return s, 0, d


def _d30_bphs(s: int, d: float) -> Placement:
    t = d30_trimsamsa(s, d)
    return t.sign_index, t.part, None


def _reg(
    n: int,
    conv: VargaConvention,
    desc: str,
    source: str,
    unverified: bool,
    place: Callable[[int, float], Placement],
) -> None:
    register_varga(VargaRule(n, conv, desc, source, unverified, place))


def _register_defaults() -> None:
    C = VargaConvention
    _reg(1, C.BPHS, "Rasi: the sign itself", "BPHS ch.6", False, _d1)
    for n, f in _BPHS.items():
        _reg(n, C.BPHS, f"BPHS D{n}", f"BPHS {_BPHS_VERSE[n]}", False, _equal(n, f))
    _reg(30, C.BPHS, "BPHS trimsamsa 5/5/8/7/5", f"BPHS {_BPHS_VERSE[30]}", False, _d30_bphs)

    generic_src = f"{_R3} generic family (JH name via PyJHora: UNVERIFIED)"
    families = {
        C.PARIVRITTI: (_parivritti, "cyclic from Aries: n*s + k"),
        C.PARIVRITTI_EVEN_REVERSE: (_parivritti_even_reverse, "cyclic, even signs reversed"),
        C.SOMANATHA: (_somanatha, "odd forward from Aries, even backward from Pisces"),
    }
    # Which generic families the research note lists for each division (§1.3).
    listed = {
        2: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        3: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        4: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        7: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        9: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        10: (C.PARIVRITTI, C.SOMANATHA),
        12: (C.PARIVRITTI, C.SOMANATHA),
        16: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        20: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        27: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        30: (C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        40: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        45: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE, C.SOMANATHA),
        60: (C.PARIVRITTI, C.PARIVRITTI_EVEN_REVERSE),
    }
    for n, convs in listed.items():
        for conv in convs:
            make, desc = families[conv]
            # D30 equal-part families: the research note lists them without
            # defining the base cycle; the generic n=30 family is used (UNVERIFIED).
            _reg(n, conv, desc, generic_src, True, _equal(n, make(n)))

    _rev = f"{_R3} ('reversal' read as a backward count, as PVR's D24: UNVERIFIED)"
    _reg(12, C.EVEN_BACKWARD, "BPHS, even signs counted backward from the sign", _rev, True,
         _equal(12, _even_backward(12)))  # fmt: skip
    _reg(60, C.EVEN_BACKWARD, "from the sign, even signs counted backward", _rev, True,
         _equal(60, _even_backward(60)))  # fmt: skip
    _reg(7, C.EVEN_BACKWARD, "even from the 7th, backward", _R3, False,
         _equal(7, _even_backward(7)))  # fmt: skip
    _reg(7, C.EVEN_ENDS_IN_SEVENTH, "even reversed, ending in the 7th", _R3, False,
         _equal(7, _odd_even(lambda s, k: s + k, lambda s, k: s - k)))  # fmt: skip
    _reg(10, C.EVEN_BACKWARD, "even from the 9th, backward", _R3, False,
         _equal(10, _even_backward(10)))  # fmt: skip
    _reg(10, C.EVEN_BACKWARD_FROM_REVERSE_NINTH, "even from the reverse 9th, backward",
         f"{_R3} (interpretation UNVERIFIED)", True,
         _equal(10, _odd_even(lambda s, k: s + k, lambda s, k: s - 8 - k)))  # fmt: skip
    _reg(24, C.EVEN_BACKWARD, "PVR: even from Cancer, backward",
         f"{_R3}; PVR 'Parasara's D-24' (vedicastrologer.org/articles/para_d24.pdf)", False,
         _equal(24, _even_backward(24)))  # fmt: skip
    _reg(24, C.DOUBLE_REVERSE, "all signs from Leo, forward",
         f"{_R3} (interpretation of 'double reverse' UNVERIFIED)", True,
         _equal(24, lambda s, k: 4 + k))  # fmt: skip
    _reg(3, C.JAGANNATHA, "movable sign of the element, then 5th and 9th", _R3, False,
         _equal(3, _jagannatha_d3))  # fmt: skip
    _reg(30, C.CYCLIC_FROM_SIGN, "1-degree parts from the sign: s + floor(d)", _R3, False,
         _equal(30, lambda s, k: s + k))  # fmt: skip


_register_defaults()


def varga_sign(
    sign_index: int, degree_in_sign: float, division: int, convention: VargaConvention | None = None
) -> Placement:
    """(T) ``(varga sign, part index, degree in varga sign | None)`` for a D1 position."""
    if not 0 <= sign_index <= 11:
        raise ValueError(f"sign index must be 0..11, got {sign_index}")
    return get_rule(division, convention).place(sign_index, degree_in_sign)


__all__ = [
    "DIVISIONS",
    "VARGA_REGISTRY",
    "Placement",
    "VargaConvention",
    "VargaRule",
    "conventions_for",
    "get_rule",
    "register_varga",
    "varga_sign",
]
