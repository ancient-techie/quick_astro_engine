"""Tamil almanac tables with known provenance (T).

THIRUKANITHA_DEFAULT (the engine default) bundles the tables below.  Each is
a traditional rule table (no copyrightable expression); the sources are
named so they can be checked, and any table can be replaced with the
owner's printed almanac.

GOWRI_DAY / GOWRI_NIGHT: the Gowri Panchangam day and night sequences per weekday as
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

#: Soolam (Disha Shool) by weekday, Sunday first: (direction, Parigaram).
#: Directions: drikpanchang.com Tamil daily pages (Chennai, 13-19 April
#: 2025) and thirukanithapanchangam.com daily pages (27 Dec 2026 - 2 Jan
#: 2027) agree.  Parigaram: thirukanithapanchangam.com (vellam, thayir, paal,
#: paal, ennai, vellam, thayir) and calendar.tamildot.com agree on all seven;
#: astroica.com agrees on Wednesday and Saturday.  Read 29 Dec 2026.
SOOLAM = (
    ("West", "Jaggery"),  # Sunday: vellam
    ("East", "Curd"),  # Monday: thayir
    ("North", "Milk"),  # Tuesday: paal
    ("North", "Milk"),  # Wednesday: paal
    ("South", "Oil"),  # Thursday: ennai / thailam
    ("West", "Jaggery"),  # Friday: vellam
    ("East", "Curd"),  # Saturday: thayir
)

#: Soolam (Soola dosha) duration in nazhigai from sunrise, Sunday first.
#: thirukanithapanchangam.com daily pages (12, 8, 12, 16, 20, 12, 8);
#: astroica.com agrees on Wednesday (6 h 24 min = 16) and Saturday
#: (3 h 12 min = 8).
SOOLAM_GHATIS = (12, 8, 12, 16, 20, 12, 8)

_YOGAM_CODES = {"A": "Amirtha", "S": "Siddha", "M": "Marana", "P": "Prabalarishta"}


def _yogam_row(codes: str) -> tuple[str, ...]:
    assert len(codes) == 27
    return tuple(_YOGAM_CODES[c] for c in codes)


#: Amirthadi (Tamil) yogam, weekday x nakshatra, Sunday first, Ashwini first.
#: A = Amirtha, S = Siddha, M = Marana, P = Prabalarishta.
#: Source: the weekday/nakshatra table on thirukanithapanchangam.com
#: ("siddha-marana-yogam-changing-reasons-tamil", read 29 Dec 2026), parsed
#: from its Tamil text; every cell appears exactly once.
#: Cross-check: astrotamil.co.in daily pages for 2026 (a Vakya almanac with
#: three categories only) agree on 102 of the 110 cells that could be
#: compared from its detailed entries.  Its 8 differing cells are listed in
#: TAMIL_YOGAM_DISPUTED; the 7 Prabalarishta cells are single-source.
#: Drik Panchang (Pambu) uses a different table, so it is not used here.
TAMIL_YOGAM = (
    _yogam_row("SPSSSSSSSMSASSSMMMASAAMSSAA"),  # Sunday
    _yogam_row("SSMASSASSMSSSPAMSSSMMASSMSS"),  # Monday
    _yogam_row("SSSASMSSSSSASSSMSMASPSSSMAS"),  # Tuesday
    _yogam_row("MSASSSSSSSAAMSSSSSMAASPSASM"),  # Wednesday
    _yogam_row("ASMMMMASSASMSSASSPSSSSSMSSS"),  # Thursday
    _yogam_row("ASSMSSSMMSSSASSSSMAPSMSSSSS"),  # Friday
    _yogam_row("SSSASSSSMASMMMSSSSSSSSSAMSP"),  # Saturday
)

#: Cells where the second source differs: (weekday, nakshatra index, its value).
TAMIL_YOGAM_DISPUTED = (
    (0, 12, "Amirtha"),  # Sunday + Hasta
    (1, 18, "Amirtha"),  # Monday + Mula
    (1, 19, "Siddha"),  # Monday + Purva Ashadha
    (2, 23, "Marana"),  # Tuesday + Shatabhisha
    (5, 9, "Marana"),  # Friday + Magha
    (5, 26, "Amirtha"),  # Friday + Revati
    (6, 2, "Amirtha"),  # Saturday + Krittika
    (6, 14, "Amirtha"),  # Saturday + Swati
)

THIRUKANITHA_DEFAULT = TamilAlmanacTables(
    gowri_day=GOWRI_DAY,
    gowri_night=GOWRI_NIGHT,
    soolam=SOOLAM,
    soolam_ghatis=SOOLAM_GHATIS,
    tamil_yogam=TAMIL_YOGAM,
    source=(
        "Gowri: Pambu Panchangam table as published by drikpanchang.com; "
        "Soolam direction, Parigaram and duration: drikpanchang.com, "
        "thirukanithapanchangam.com, calendar.tamildot.com, astroica.com; "
        "Tamil yogam: thirukanithapanchangam.com, cross-checked with "
        "astrotamil.co.in (8 cells differ); read 2026-12-29; no fixed "
        "Nalla Neram table"
    ),
)

#: Former name of the default tables (kept for compatibility).
GOWRI_PAMBU = THIRUKANITHA_DEFAULT
