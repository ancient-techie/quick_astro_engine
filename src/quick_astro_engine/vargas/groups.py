"""Standard varga groups (T) used for Vimsopaka bala and Saptavargaja bala.

Source: BPHS ch.6 sl.2-4 (the sixteen vargas) and ch.7 (Vimsopaka bala:
shadvarga, saptavarga, dashavarga, shodashavarga), Santhanam ed.; verse
numbers within ch.7 not checked (UNVERIFIED).  Saptavargaja bala uses the
saptavarga set (BPHS 27.2-4; docs/research/04_strength_ashtakavarga_yogas.md §1.1).
Weights for Vimsopaka are deliberately not included here (strength layer).
"""

from __future__ import annotations

#: D1, D2, D3, D9, D12, D30.
SHADVARGA: tuple[int, ...] = (1, 2, 3, 9, 12, 30)
#: Shadvarga + D7.
SAPTAVARGA: tuple[int, ...] = (1, 2, 3, 7, 9, 12, 30)
#: Saptavarga + D10, D16, D60.
DASHAVARGA: tuple[int, ...] = (1, 2, 3, 7, 9, 10, 12, 16, 30, 60)
#: All sixteen BPHS vargas.
SHODASHAVARGA: tuple[int, ...] = (1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60)

VARGA_GROUPS: dict[str, tuple[int, ...]] = {
    "shadvarga": SHADVARGA,
    "saptavarga": SAPTAVARGA,
    "dashavarga": DASHAVARGA,
    "shodashavarga": SHODASHAVARGA,
}

#: (T) Conventional names of the sixteen vargas (BPHS ch.6).
VARGA_NAMES: dict[int, str] = {
    1: "Rasi",
    2: "Hora",
    3: "Drekkana",
    4: "Chaturthamsa",
    7: "Saptamsa",
    9: "Navamsa",
    10: "Dasamsa",
    12: "Dwadasamsa",
    16: "Shodasamsa",
    20: "Vimsamsa",
    24: "Chaturvimsamsa",
    27: "Bhamsa",
    30: "Trimsamsa",
    40: "Khavedamsa",
    45: "Akshavedamsa",
    60: "Shashtiamsa",
}
