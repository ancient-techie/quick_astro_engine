"""Varga part attributes (T): D60 shashtiamsa deities and D30 trimsamsa lords.

Source: docs/research/03_vargas_dasha_dignity.md §1.2 (D30) and §1.5 (D60).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..chart.signs import is_odd_sign
from ..constants import Body
from .arith import equal_part, unequal_part


class DeityNature(str, Enum):
    BENEFIC = "benefic"  # saumya
    MALEFIC = "malefic"  # krura


#: Source tag for the D60 names and labels.  Names: BPHS 6.33-41 as reproduced
#: by theastrosecrets.blogspot.com and barbarapijan.com (the two agree on the
#: order).  Benefic/malefic labels: theastrosecrets only.  The labels are the
#: least certain part and differ between editions (research note §1.5): they
#: are UNVERIFIED.  barbarapijan's two tables also disagree at #13 and #57.
D60_SOURCE = (
    "BPHS 6.33-41 via theastrosecrets.blogspot.com / barbarapijan.com "
    "(names); labels theastrosecrets, UNVERIFIED"
)

_B, _M = DeityNature.BENEFIC, DeityNature.MALEFIC

#: (T) D60 deities for ODD signs, parts 1..60 (index 0 = part 1).
#: Even signs use the reverse order (part p <-> entry 61-p), BPHS 6.40.
D60_DEITIES: tuple[tuple[str, DeityNature], ...] = (
    ("Ghora", _M),
    ("Rakshasa", _M),
    ("Deva", _B),
    ("Kubera", _B),
    ("Yaksha", _B),
    ("Kinnara", _B),
    ("Bhrashta", _M),
    ("Kulaghna", _M),
    ("Garala", _M),
    ("Vahni", _M),
    ("Maya", _M),
    ("Purishaka", _M),
    ("Apampati", _B),  # #13: barbarapijan tables disagree (Apampathi vs Amrita)
    ("Marutvan", _B),
    ("Kala", _M),
    ("Sarpa", _M),
    ("Amrita", _B),
    ("Indu", _B),
    ("Mridu", _B),
    ("Komala", _B),
    ("Heramba", _B),
    ("Brahma", _B),
    ("Vishnu", _B),
    ("Maheshvara", _B),
    ("Deva", _B),
    ("Ardra", _B),
    ("Kalinasha", _B),
    ("Kshitisha", _B),
    ("Kamalakara", _B),
    ("Gulika", _M),
    ("Mrityu", _M),
    ("Kala", _M),
    ("Davagni", _M),
    ("Ghora", _M),
    ("Yama", _M),
    ("Kantaka", _M),
    ("Sudha", _B),
    ("Amrita", _B),
    ("Purnachandra", _B),
    ("Vishadagdha", _M),
    ("Kulanasha", _M),
    ("Vamshakshaya", _M),
    ("Utpata", _M),
    ("Kala", _M),
    ("Saumya", _B),
    ("Komala", _B),
    ("Shitala", _B),
    ("Karaladamshtra", _M),
    ("Chandramukhi", _B),
    ("Pravina", _B),
    ("Kalapavaka", _M),
    ("Dandayudha", _M),  # #52: some lists treat it differently (research note §1.5)
    ("Nirmala", _B),
    ("Saumya", _B),
    ("Krura", _M),
    ("Atishitala", _B),
    ("Amrita", _B),  # #57: barbarapijan tables disagree (Amrita vs Apampati)
    ("Payodhi", _B),
    ("Bhramana", _M),
    ("Chandrarekha", _B),  # also called Indurekha
)


@dataclass(frozen=True, slots=True)
class ShashtiamsaDeity:
    part: int  # 1..60, counted within the D1 sign
    name: str
    nature: DeityNature
    source: str = D60_SOURCE


def d60_deity(sign_index: int, degree_in_sign: float) -> ShashtiamsaDeity:
    """(T) Shashtiamsa deity for a position (part = floor(2d) + 1; reversed in even signs)."""
    k, _ = equal_part(degree_in_sign, 60)
    idx = k if is_odd_sign(sign_index) else 59 - k
    name, nature = D60_DEITIES[idx]
    return ShashtiamsaDeity(k + 1, name, nature)


#: (T) D30 (trimsamsa) for odd signs, BPHS 6.27-28: (end degree, lord, varga sign, deity).
D30_ODD: tuple[tuple[float, Body, int, str], ...] = (
    (5.0, Body.MARS, 0, "Agni"),  # Aries
    (10.0, Body.SATURN, 10, "Vayu"),  # Aquarius
    (18.0, Body.JUPITER, 8, "Indra"),  # Sagittarius
    (25.0, Body.MERCURY, 2, "Kubera"),  # Gemini
    (30.0, Body.VENUS, 6, "Varuna"),  # Libra
)
#: (T) D30 for even signs: the odd scheme reversed (BPHS 6.28).
D30_EVEN: tuple[tuple[float, Body, int, str], ...] = (
    (5.0, Body.VENUS, 1, "Varuna"),  # Taurus
    (12.0, Body.MERCURY, 5, "Kubera"),  # Virgo
    (20.0, Body.JUPITER, 11, "Indra"),  # Pisces
    (25.0, Body.SATURN, 9, "Vayu"),  # Capricorn
    (30.0, Body.MARS, 7, "Agni"),  # Scorpio
)


def d30_edges(sign_index: int) -> tuple[float, ...]:
    """(T) Part edges of the BPHS trimsamsa in a sign: (0, 5, 10, 18, 25, 30) or reversed."""
    table = D30_ODD if is_odd_sign(sign_index) else D30_EVEN
    return (0.0,) + tuple(row[0] for row in table)


@dataclass(frozen=True, slots=True)
class Trimsamsa:
    part: int  # 0..4 within the D1 sign
    lord: Body
    sign_index: int
    deity: str


def d30_trimsamsa(sign_index: int, degree_in_sign: float) -> Trimsamsa:
    """(T) BPHS trimsamsa part, lord, varga sign and deity for a position."""
    table = D30_ODD if is_odd_sign(sign_index) else D30_EVEN
    k = unequal_part(degree_in_sign, d30_edges(sign_index))
    _, lord, sign, deity = table[k]
    return Trimsamsa(k, lord, sign, deity)


def d30_lord(sign_index: int, degree_in_sign: float) -> Body:
    """(T) Lord of the BPHS trimsamsa: Ma, Sa, Ju, Me, Ve (odd) / reversed (even)."""
    return d30_trimsamsa(sign_index, degree_in_sign).lord
