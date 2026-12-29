"""Tamil almanac tables with known provenance (T).

GOWRI_PAMBU: the Gowri Panchangam day and night sequences per weekday as
published by Drik Panchang, which states that its Gowri timings follow the
Gowri Panchangam table of the Pambu Panchangam (Tamil Nadu).  Read on
29 Dec 2026 from drikpanchang.com (Chennai, 13-19 April 2025, one page per
weekday).  The Gowri table is a fixed division of day and night and is used
alike by Vakya and Thirukanitha almanacs.

UNVERIFIED until checked against the owner's printed Thirukanitha almanac.
In particular the Saturday night row lists Soram twice and no Rogam, exactly
as the source shows it.
"""

from __future__ import annotations

from .settings import TamilAlmanacTables

A, U, L, D, S, R, SO, V = (
    "Amirtham",
    "Uthi",
    "Laabam",
    "Dhanam",
    "Sugam",
    "Rogam",
    "Soram",
    "Visham",
)

#: Weekday index 0 = Sunday; eight segments from sunrise (day) / sunset (night).
GOWRI_DAY = (
    (U, A, R, L, D, S, SO, V),  # Sunday
    (A, V, R, L, D, S, SO, U),  # Monday
    (R, L, D, S, SO, U, V, A),  # Tuesday
    (L, D, S, SO, V, U, A, R),  # Wednesday
    (D, S, SO, U, A, V, R, L),  # Thursday
    (S, SO, U, V, A, R, L, D),  # Friday
    (SO, U, V, A, R, L, D, S),  # Saturday
)
GOWRI_NIGHT = (
    (D, S, SO, V, U, A, R, L),  # Sunday
    (S, SO, U, A, V, R, L, D),  # Monday
    (SO, U, V, A, R, L, D, S),  # Tuesday
    (U, A, R, L, D, S, SO, V),  # Wednesday
    (A, V, R, L, D, S, SO, U),  # Thursday
    (R, L, D, S, SO, U, V, A),  # Friday
    (L, D, S, SO, U, V, A, SO),  # Saturday (as published; UNVERIFIED)
)

#: Soolam (Disha Shool) direction by weekday, Sunday first, as shown on Drik
#: Panchang's Tamil daily pages for Chennai, 13-19 April 2025 (Thiru Ganita).
#: The Parigaram remedies are not given there, so they are left empty.
SOOLAM = (
    ("West", ""),  # Sunday
    ("East", ""),  # Monday
    ("North", ""),  # Tuesday
    ("North", ""),  # Wednesday
    ("South", ""),  # Thursday
    ("West", ""),  # Friday
    ("East", ""),  # Saturday
)

GOWRI_PAMBU = TamilAlmanacTables(
    gowri_day=GOWRI_DAY,
    gowri_night=GOWRI_NIGHT,
    soolam=SOOLAM,
    source=(
        "Gowri: Pambu Panchangam table as published by drikpanchang.com; "
        "Soolam directions: drikpanchang.com Tamil daily pages (read "
        "2026-12-29); UNVERIFIED against the owner's almanac; Parigaram, "
        "fixed Nalla Neram and Tamil yogam not supplied"
    ),
)
