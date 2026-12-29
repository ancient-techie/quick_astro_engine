"""Panchangam settings: every traditional (T) choice as a named option.

Defaults follow docs/10_formula_references.md ("Approved by the owner",
29 Dec 2026, and the "Recommended default" column) and ADR 0006 (Tamil
Thirukanitha reference).  Items the owner wants "as printed in the chosen
almanac" (sunrise definition, Nalla Neram, Gowri, Soolam, Tamil yogam) are
provisional until the almanac's pages are checked; the tables that could
not be sourced are empty by default and supplied through
:class:`TamilAlmanacTables`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from ..sidereal.ayanamsa import Ayanamsa


class SunriseDefinition(str, Enum):
    """(T) What "sunrise" means.  docs/research/02 sec. 4."""

    #: Geometric centre of the disc on the horizon, no refraction ("Hindu"
    #: rising, Surya Siddhanta tradition).  Owner-approved provisional default.
    DISC_CENTRE_NO_REFRACTION = "disc_centre_no_refraction"
    #: Upper limb on the horizon with standard refraction: centre at -50'
    #: (34' refraction + 16' semi-diameter; USNO).  Used by Drik Panchang.
    UPPER_LIMB_REFRACTED = "upper_limb_refracted"
    #: Centre of the disc with standard refraction: centre at -34'.
    CENTRE_REFRACTED = "centre_refracted"


class HorizonDip(str, Enum):
    """(T) Whether the observer's elevation lowers the horizon."""

    NONE = "none"  # default: sea-level horizon (Drik default; USNO advice)
    GEOMETRIC = "geometric"  # dip = arccos(R / (R + h)), no terrestrial refraction


class KaranaOrder(str, Enum):
    """(T) Order of the fixed karanas at the end of the lunar month."""

    #: k = 57 Shakuni, 58 Chatushpada, 59 Naga, 0 Kimstughna (modern; Sewell &
    #: Dikshit 1896 via Wikipedia "Karana (pancanga)").
    MODERN = "modern"
    #: Surya Siddhanta 2.67 as transliterated: Shakuni, Naga, Chatushpada.
    SURYA_SIDDHANTA_LITERAL = "surya_siddhanta_literal"


class MonthStartRule(str, Enum):
    """(T) Which civil day is day 1 of a solar month, given the sankranti instant.

    Day 1 is the first civil date D whose *critical instant* is at or after
    the sankranti.
    """

    #: Critical instant = sunset of D.  The commonly stated Tamil rule
    #: (sankranti before sunset -> same day, else next day).  UNVERIFIED
    #: against the owner's almanac (docs/10 row 8a).
    SANKRANTI_BEFORE_SUNSET_SAME_DAY = "sankranti_before_sunset_same_day"
    #: Critical instant = local midnight ending D.  UNVERIFIED regional use.
    SANKRANTI_BEFORE_MIDNIGHT_SAME_DAY = "sankranti_before_midnight_same_day"
    #: Critical instant = the next sunrise (any sankranti within the Vedic day
    #: D makes D day 1).  UNVERIFIED regional use.
    SANKRANTI_WITHIN_VEDIC_DAY = "sankranti_within_vedic_day"
    #: Critical instant = sunrise of D + 3/5 of the daytime (end of the
    #: aparahna).  Commonly attributed to Kerala; UNVERIFIED.
    SANKRANTI_BEFORE_AFTERNOON_SAME_DAY = "sankranti_before_afternoon_same_day"


class AyanaRule(str, Enum):
    """(T) How Uttarayana / Dakshinayana is decided."""

    #: Sidereal: Uttarayana from Makara sankranti (Thai 1) to Karka sankranti
    #: (Aadi 1).  Tamil almanac practice (Thai 1 = Uttarayana punyakalam).
    SIDEREAL_SANKRANTI = "sidereal_sankranti"
    #: Tropical: Uttarayana from the December solstice to the June solstice.
    TROPICAL_SOLSTICE = "tropical_solstice"


class DurmuhurtamTable(str, Enum):
    """(T) Which Durmuhurtam table to use (docs/research/02 sec. 6.1, docs/10 row 9)."""

    #: Most-published table (https://astrosight.ai/dur-muhurtam).
    COMMON = "common"
    #: Variant (PyJHora v5 constants, read as data only): Thu 4 & 7,
    #: Fri 2 & 9, Tue night muhurta 5.  UNVERIFIED primary source.
    VARIANT_PYJHORA = "variant_pyjhora"


class VarjyamDuration(str, Enum):
    """(T) Length of Varjyam / Amrita Kalam (docs/10 row 10)."""

    #: 4/60 of the actual nakshatra duration, start scaled likewise.
    SCALED = "scaled"
    #: 4 ghatis = 96 minutes, start at G ghatis of 24 min after the nakshatra start.
    FIXED_96_MIN = "fixed_96_min"


class NallaNeramRule(str, Enum):
    """(T) How Nalla Neram (good time) is produced."""

    #: Good Gowri segments (Amirtham, Uthi, Laabam, Dhanam, Sugam) of the day
    #: and night.  Needs a Gowri table.  UNVERIFIED as the almanac's method.
    FROM_GOWRI = "from_gowri"
    #: Fixed clock windows per weekday, as printed in the almanac.
    FIXED_TABLE = "fixed_table"


@dataclass(frozen=True, slots=True)
class TamilAlmanacTables:
    """(T) Tamil almanac tables: Gowri, Soolam, Tamil yogam, fixed Nalla Neram.

    The default (:data:`~quick_astro_engine.panchang.tamil_tables.THIRUKANITHA_DEFAULT`)
    carries tables read from published sources; see that module for each
    table's provenance.  Any table can be replaced with the owner's own
    almanac.  When a table is ``None`` the matching result field is empty,
    never guessed.

    Shapes (weekday index 0 = Sunday):

    * ``gowri_day`` / ``gowri_night``: 7 rows of 8 names, one per D/8 (N/8)
      segment from sunrise (sunset).  Names must be values of
      :class:`~quick_astro_engine.panchang.muhurta.Gowri`.
    * ``soolam``: 7 rows of (direction, parigaram remedy).
    * ``soolam_ghatis``: 7 durations in nazhigai (24 min) from sunrise, or
      ``None`` for no Soolam window.
    * ``nalla_neram_fixed``: 7 rows of ("HH:MM", "HH:MM") local-time windows.
    * ``tamil_yogam``: 7 rows of 27 values (Amirtha / Siddha / Marana /
      Prabalarishta, or "" for none) for weekday x nakshatra, Ashwini first.
    """

    gowri_day: tuple[tuple[str, ...], ...] | None = None
    gowri_night: tuple[tuple[str, ...], ...] | None = None
    soolam: tuple[tuple[str, str], ...] | None = None
    soolam_ghatis: tuple[int, ...] | None = None
    nalla_neram_fixed: tuple[tuple[tuple[str, str], ...], ...] | None = None
    tamil_yogam: tuple[tuple[str, ...], ...] | None = None
    source: str = "none supplied"

    def __post_init__(self) -> None:
        for name, rows, width in (
            ("gowri_day", self.gowri_day, 8),
            ("gowri_night", self.gowri_night, 8),
            ("soolam", self.soolam, 2),
            ("tamil_yogam", self.tamil_yogam, 27),
        ):
            if rows is None:
                continue
            if len(rows) != 7 or any(len(r) != width for r in rows):
                raise ValueError(f"{name} must have 7 rows of {width} entries")
        if self.soolam_ghatis is not None and (
            len(self.soolam_ghatis) != 7 or any(not 0 < g <= 60 for g in self.soolam_ghatis)
        ):
            raise ValueError("soolam_ghatis must have 7 values in 1..60")
        if self.nalla_neram_fixed is not None and len(self.nalla_neram_fixed) != 7:
            raise ValueError("nalla_neram_fixed must have 7 rows")


@dataclass(frozen=True, slots=True)
class PanchangSettings:
    """All options that change a Panchangam; recorded in every result."""

    ayanamsa: Ayanamsa = Ayanamsa.LAHIRI
    sunrise: SunriseDefinition = SunriseDefinition.DISC_CENTRE_NO_REFRACTION
    horizon_dip: HorizonDip = HorizonDip.NONE
    karana_order: KaranaOrder = KaranaOrder.MODERN
    month_start_rule: MonthStartRule = MonthStartRule.SANKRANTI_BEFORE_SUNSET_SAME_DAY
    ayana_rule: AyanaRule = AyanaRule.SIDEREAL_SANKRANTI
    durmuhurtam_table: DurmuhurtamTable = DurmuhurtamTable.COMMON
    varjyam_duration: VarjyamDuration = VarjyamDuration.SCALED
    #: Also report the second Mula Varjyam at 20 ghatis.  On by default: the
    #: Thirukanitha reference (Drik Panchang, Chennai 2024-11-05) lists it.
    mula_varjyam_at_20: bool = True
    nalla_neram_rule: NallaNeramRule = NallaNeramRule.FROM_GOWRI
    #: Default: THIRUKANITHA_DEFAULT (panchang/tamil_tables.py): Pambu Gowri,
    #: Soolam with Parigaram and duration, Thirukanitha Tamil yogam.  No fixed
    #: Nalla Neram table (published daily times are not fixed per weekday).
    tamil_tables: TamilAlmanacTables = field(default_factory=lambda: _default_tables())


def _default_tables() -> TamilAlmanacTables:
    from .tamil_tables import THIRUKANITHA_DEFAULT

    return THIRUKANITHA_DEFAULT
