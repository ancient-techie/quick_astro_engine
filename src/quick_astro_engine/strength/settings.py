"""Strength settings (T): every convention that changes a Shadbala, Bhava Bala
or Ashtakavarga number is a named option here.

Research note: docs/research/04_strength_ashtakavarga_yogas.md (cited below as
R4).  Recommended defaults: docs/10_formula_references.md rows 18-24.

Profiles
--------
:class:`StrengthProfile` bundles the conventions where B.V. Raman's *Graha and
Bhava Balas* and the BPHS text (Santhanam-style translation, ch.27) differ.
A field left as ``None`` is filled from the profile in ``__post_init__``, so a
constructed :class:`StrengthSettings` never contains ``None`` and every result
records the fully resolved conventions.  Any field can be overridden
explicitly.

=========================  ===========================  ==========================
field                      RAMAN (default)              BPHS
=========================  ===========================  ==========================
saptavargaja_series        RAMAN 45/30/22.5/15/7.5/..   BPHS 45/30/20/15/10/4/2
drekkana_order             male-neuter-female           male-female-neuter
ayana_obliquity            24 deg                       true obliquity of date
declination                kranti of ecliptic point     true declination (A)
yuddha_amount              RAMAN (tri-bala / disc)      BPHS (Shadbala difference)
luminary_cheshta           doubled inside Kala Bala     Sun Ayana / Moon Paksha
                                                        as Cheshta
drik_mode                  all aspects quartered        Jupiter/Mercury in full
ashtakavarga_table         Table B (BPHS)               Table B (BPHS)
=========================  ===========================  ==========================

Evidence for the RAMAN column of ``declination`` and ``drik_mode``: for Raman's
worked example (16 Oct 1918, 14:22:16 IST, 13 N 77 E 35, Raman ayanamsa), the
ecliptic-point kranti with 24 deg and the all-quartered Drik Bala reproduce
the published Ayana and Drik values to 0.6 and 0.03 virupa, while true
declination and full Jupiter/Mercury aspects miss them by up to 6 and 31
virupas.  The published values were seen only in a secondary
transcription (PyJHora's test file), so this remains UNVERIFIED against the
book.

All other options have one documented default independent of the profile.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..chart.aspects import SphutaDrishtiMode


class StrengthProfile(str, Enum):
    """(T) Bundle of Raman vs BPHS conventions (docs/10 rows 18-24)."""

    RAMAN = "raman"  # default (owner-approved recommendation, docs/10)
    BPHS = "bphs"


class SaptavargajaSeries(str, Enum):
    """(T) Virupas per dignity in Saptavargaja Bala (R4 §1.1)."""

    #: 45 / 30 / 22.5 / 15 / 7.5 / 3.75 / 1.875 (Raman via dirah.org; UNVERIFIED
    #: against Raman's book directly, R4 §7 item 2).
    RAMAN = "raman"
    #: 45 / 30 / 20 / 15 / 10 / 4 / 2 (BPHS-S 27.2-4 as printed).
    BPHS = "bphs"


class DrekkanaOrder(str, Enum):
    """(T) Gender of the three decanates of a sign for Drekkana Bala (R4 §1.1)."""

    #: 1st male, 2nd neuter, 3rd female: Raman / dirah.org, said to follow
    #: Saravali 4.38 (UNVERIFIED, R4 §7 item 21).
    MALE_NEUTER_FEMALE = "male_neuter_female"
    #: 1st male, 2nd female, 3rd neuter: BPHS-S 27.6.
    MALE_FEMALE_NEUTER = "male_female_neuter"


class AyanaObliquity(str, Enum):
    """(T/A) Obliquity ``E`` in Ayana Bala = 60 (E +- delta) / (2E) (R4 §1.3)."""

    RAMAN_24 = "raman_24"  # 24 deg: (24 +- delta) * 1.25 (Raman)
    BPHS_23_27 = "bphs_23_27"  # 23 deg 27 min (BPHS-S translator's note)
    TRUE = "true"  # true obliquity of date from the ephemeris (A)


class DeclinationMethod(str, Enum):
    """(A/T) Declination used in Ayana Bala."""

    #: (A) True apparent declination from the ephemeris ecliptic longitude,
    #: latitude and the true obliquity of date (R4 §1.3 recommendation).
    TRUE = "true"
    #: (T) Classical *kranti* of the planet's ecliptic point: latitude ignored
    #: and the obliquity of :class:`AyanaObliquity` used (the BPHS khanda table
    #: sums to 24 deg, i.e. Raman's value).
    ECLIPTIC_POINT = "ecliptic_point"


class YuddhaAmount(str, Enum):
    """(T) Amount of Yuddha (planetary war) Bala (R4 §1.3)."""

    #: (difference of Sthana + Dig + Kala up to Hora bala) / (difference of
    #: disc diameters) - Raman via dirah.org (UNVERIFIED in print).
    RAMAN = "raman"
    #: Difference of the two Shadbala totals (all other components), BPHS-S 27.20.
    BPHS = "bphs"


class YuddhaWinner(str, Enum):
    """(T/A) Who wins a planetary war (R4 §1.3)."""

    #: Greater (more northern) ecliptic latitude wins: Karanaratna 8.22-23 as
    #: quoted by Subbarayappa (R4 §1.3 recommendation).
    NORTHERN_LATITUDE = "northern_latitude"
    #: As above, but Venus always wins (same source's remark).
    VENUS_ALWAYS_WINS = "venus_always_wins"


class LuminaryCheshta(str, Enum):
    """(T) Bookkeeping of the Sun's and Moon's motional strength (R4 §1.4).

    Totals are identical; only the component tables differ.
    """

    #: Raman: Sun's Ayana Bala and Moon's Paksha Bala are doubled inside Kala
    #: Bala and their Cheshta Bala is 0.
    RAMAN_DOUBLED_IN_KALA = "raman_doubled_in_kala"
    #: BPHS-S 27.18: Sun's Cheshta = its Ayana Bala, Moon's Cheshta = its
    #: Paksha Bala; nothing is doubled.
    BPHS_IN_CHESHTA = "bphs_in_cheshta"


class CheshtaMethod(str, Enum):
    """(A/T) Cheshta Bala for Mars..Saturn (R4 §1.4)."""

    #: BPHS-S 27.21-25: cheshta-kendra = seeghrochcha - (mean + true)/2,
    #: folded to 0..180, divided by 3.
    SEEGHROCHCHA = "seeghrochcha"
    #: ENGINE HEURISTIC, not classical (R4 §1.4 "Method 2"):
    #: 60 * clip((v_mean - v) / (2 v_mean), 0, 1).
    SPEED_HEURISTIC = "speed_heuristic"


class MeanElements(str, Enum):
    """(A/T) Source of mean longitudes for the seeghrochcha method."""

    #: Modern mean heliocentric longitudes, mean equinox of date: Meeus,
    #: *Astronomical Algorithms* 2nd ed. (1998) Table 31.A, from Simon et al.
    #: (1994) A&A 282, 663.  Used with tropical true longitudes.
    MODERN = "modern"
    #: Surya Siddhanta 1.29-34 revolutions per Mahayuga (Burgess 1860), no bija
    #: correction, epoch = start of planetary motion (SS ahargana).  Sidereal
    #: in the SS frame; used with the chart's sidereal true longitudes as
    #: Raman does.  Reproduction of Raman's own tables is UNVERIFIED.
    SURYA_SIDDHANTA = "surya_siddhanta"


class HoraMethod(str, Enum):
    """(T) Hora used for Hora Bala (R4 §1.3, UNVERIFIED which one Raman uses)."""

    EQUAL_HOURS = "equal_hours"  # 60-minute horas from sunrise (default)
    UNEQUAL = "unequal"  # day/12 from sunrise, night/12 from sunset


class NathonnathaTime(str, Enum):
    """(A/T) Clock used to measure the time from local midnight."""

    APPARENT = "apparent"  # local apparent (true solar) time, from the Sun's hour angle
    MEAN = "mean"  # local mean time = UT + longitude / 15 h


class SunriseDefinition(str, Enum):
    """(A/T) Sunrise/sunset used for Tribhaga, Vara, Hora and day/night."""

    #: Centre of the disc on the geometric horizon, no refraction (the
    #: classical "Hindu" sunrise; provisional owner default, docs/10 row 5).
    DISC_CENTRE_NO_REFRACTION = "disc_centre_no_refraction"
    #: Upper limb with standard refraction (centre at -50', Skyfield default).
    UPPER_LIMB_REFRACTION = "upper_limb_refraction"


class KendradiBasis(str, Enum):
    """(T) Houses used for Kendradi Bala (R4 §1.1, Raman's basis UNVERIFIED)."""

    WHOLE_SIGN = "whole_sign"  # signs counted from the lagna sign (default)
    SRIPATI = "sripati"  # Sripati bhava (between Porphyry-midpoint sandhis)


class MoolatrikonaInVargas(str, Enum):
    """(T) Where Saptavargaja Bala awards the moolatrikona value (R4 §1.1)."""

    #: D1 only, by the BPHS degree range (R4 §6 default; dirah/Raman).
    D1_ONLY = "d1_only"
    #: D1 only, by sign (the whole moolatrikona sign; behaviour of PyJHora's
    #: Saptavargaja observed in a black-box comparison).
    D1_ONLY_BY_SIGN = "d1_only_by_sign"
    #: Every varga (D1 included), by sign (saravali.github.io reading).
    ALL_VARGAS_BY_SIGN = "all_vargas_by_sign"


class TemporaryFriendship(str, Enum):
    """(T) Positions used for the temporary relation in Saptavargaja (R4 §1.1)."""

    FROM_D1 = "from_d1"  # default (R4 §6)
    PER_VARGA = "per_varga"


class DrikMode(str, Enum):
    """(T) How Jupiter's and Mercury's aspects enter Drik Bala and Bhava Drishti."""

    #: Every aspect quartered: (sum benefic - sum malefic) / 4.  PyJHora's
    #: ``_drik_bala`` does this and reproduces the Drik values that its test
    #: file attributes to Raman's worked example (secondary evidence only).
    QUARTER_ALL = "quarter_all"
    #: BPHS-S 27.19: other aspects quartered, Jupiter's and Mercury's added in
    #: full (with Mercury's sign following its benefic/malefic nature).
    FULL_JUPITER_MERCURY = "full_jupiter_mercury"


class MercuryNature(str, Enum):
    """(T) Benefic/malefic status of Mercury for Paksha, Drik and Bhava Drishti."""

    #: Malefic when it shares a sign with the Sun, Mars, Saturn, Rahu, Ketu or
    #: a waning Moon; otherwise benefic.  The exact malefic set is UNVERIFIED
    #: (R4 §1.3 "well-associated Mercury").
    ASSOCIATION = "association"
    #: As ASSOCIATION but Rahu and Ketu do not make Mercury malefic.
    ASSOCIATION_NO_NODES = "association_no_nodes"
    ALWAYS_BENEFIC = "always_benefic"


class BhavaBasis(str, Enum):
    """(T) House basis for Bhava Bala (owner: whole-sign default, Sripati option)."""

    WHOLE_SIGN = "whole_sign"  # madhya = middle (15 deg) of the house sign
    SRIPATI = "sripati"  # madhya = Porphyry cusp; occupancy between sandhis


class BhavaDigMethod(str, Enum):
    """(T) Bhava Dig Bala (R4 §2 item 2)."""

    #: BPHS-S 27.26-29: degrees from a reference point / 3 (Cancer, Scorpio
    #: strongest in the 7th).  R4 §6 default.
    BPHS_DEGREES = "bphs_degrees"
    #: Raman per PyJHora (UNVERIFIED in print): 60 - 10 x houses from the
    #: strongest house (Cancer grouped with the water signs, strongest in 4th).
    RAMAN_HOUSE_STEPS = "raman_house_steps"


class AshtakavargaTable(str, Enum):
    """(T) Variant cells of the Moon's and Venus's BAV (R4 §3.1-3.2)."""

    #: Table A: Phaladeepika XXII.4 text / Raman / Varahamihira's reading.
    A_RAMAN = "a_raman"
    #: Table B: BPHS (R. Santhanam translation, ch. 66, vv. 20-22 Moon and
    #: 35-38 Venus).  Those verses list the karana (no-bindu) places per
    #: house; their counts total 47 and 44, i.e. 96 - 49 and 96 - 52, and the
    #: complements give exactly these cells.  Checked on 29 Dec 2026 from the
    #: archive.org full text.  Default for both profiles.
    B_BPHS = "b_bphs"


class EkadhipatyaRule(str, Enum):
    """(T) Ekadhipatya: an empty sign with more bindus than its occupied pair."""

    SET_EQUAL = "set_equal"  # PVR / PyJHora (R4 §3.5 default)
    SUBTRACT = "subtract"  # BPHS-S OCR reading: empty - occupied


class EkadhipatyaOccupants(str, Enum):
    """(T) What makes a sign "occupied" in Ekadhipatya Shodhana (R4 §3.5,
    UNVERIFIED; R4 §7 item 11)."""

    GRAHAS = "grahas"  # Sun..Saturn only (R4 default)
    GRAHAS_AND_NODES = "grahas_and_nodes"  # + Rahu and Ketu
    #: + Rahu, Ketu and the lagna: the behaviour of PyJHora 5.0.8.5 observed in
    #: a black-box comparison (400 random charts, all agree).
    GRAHAS_NODES_LAGNA = "grahas_nodes_lagna"


class VirgoGunakara(str, Enum):
    """(T) Rasi multiplier of Virgo in Shodhya Pinda (R4 §3.6)."""

    COMMON_5 = "common_5"  # Raman, Horosoft, PyJHora default
    PVR_6 = "pvr_6"  # PVR's book per PyJHora


_PROFILE_DEFAULTS: dict[StrengthProfile, dict[str, Enum]] = {
    StrengthProfile.RAMAN: {
        "saptavargaja_series": SaptavargajaSeries.RAMAN,
        "drekkana_order": DrekkanaOrder.MALE_NEUTER_FEMALE,
        "ayana_obliquity": AyanaObliquity.RAMAN_24,
        "declination": DeclinationMethod.ECLIPTIC_POINT,
        "drik_mode": DrikMode.QUARTER_ALL,
        "yuddha_amount": YuddhaAmount.RAMAN,
        "luminary_cheshta": LuminaryCheshta.RAMAN_DOUBLED_IN_KALA,
        # Ashtakavarga follows BPHS in both profiles (verified, see enum).
        "ashtakavarga_table": AshtakavargaTable.B_BPHS,
    },
    StrengthProfile.BPHS: {
        "saptavargaja_series": SaptavargajaSeries.BPHS,
        "drekkana_order": DrekkanaOrder.MALE_FEMALE_NEUTER,
        "ayana_obliquity": AyanaObliquity.TRUE,
        "declination": DeclinationMethod.TRUE,
        "drik_mode": DrikMode.FULL_JUPITER_MERCURY,
        "yuddha_amount": YuddhaAmount.BPHS,
        "luminary_cheshta": LuminaryCheshta.BPHS_IN_CHESHTA,
        "ashtakavarga_table": AshtakavargaTable.B_BPHS,
    },
}


@dataclass(frozen=True, slots=True)
class StrengthSettings:
    """Every (T) choice of the strength layer, resolved against a profile.

    Profile-dependent fields default to ``None`` and are filled from
    :data:`_PROFILE_DEFAULTS`; give a value to override the profile.
    """

    profile: StrengthProfile = StrengthProfile.RAMAN
    # -- profile-dependent ----------------------------------------------------
    saptavargaja_series: SaptavargajaSeries | None = None
    drekkana_order: DrekkanaOrder | None = None
    ayana_obliquity: AyanaObliquity | None = None
    declination: DeclinationMethod | None = None
    drik_mode: DrikMode | None = None
    yuddha_amount: YuddhaAmount | None = None
    luminary_cheshta: LuminaryCheshta | None = None
    ashtakavarga_table: AshtakavargaTable | None = None
    # -- Shadbala, profile-independent ---------------------------------------
    yuddha_winner: YuddhaWinner = YuddhaWinner.NORTHERN_LATITUDE
    cheshta_method: CheshtaMethod = CheshtaMethod.SEEGHROCHCHA
    mean_elements: MeanElements = MeanElements.MODERN
    hora_method: HoraMethod = HoraMethod.EQUAL_HOURS
    nathonnatha_time: NathonnathaTime = NathonnathaTime.APPARENT
    sunrise: SunriseDefinition = SunriseDefinition.DISC_CENTRE_NO_REFRACTION
    kendradi_basis: KendradiBasis = KendradiBasis.WHOLE_SIGN
    moolatrikona_in_vargas: MoolatrikonaInVargas = MoolatrikonaInVargas.D1_ONLY
    temporary_friendship: TemporaryFriendship = TemporaryFriendship.FROM_D1
    #: (T) Special-aspect handling of sphuta drishti (chart.aspects, R4 §1.6).
    sphuta_mode: SphutaDrishtiMode = SphutaDrishtiMode.RAMAN_ADDON
    mercury_nature: MercuryNature = MercuryNature.ASSOCIATION
    #: (T) Minimum Shadbala of the Sun in rupas: 6.5 per BPHS-S 27.32-33 and
    #: Phaladeepika 4.21-23 (docs/10 row 23); 5 is one reading of Raman
    #: (dirah.org, UNVERIFIED).
    sun_required_rupas: float = 6.5
    # -- Bhava Bala ----------------------------------------------------------
    bhava_basis: BhavaBasis = BhavaBasis.WHOLE_SIGN
    bhava_dig_method: BhavaDigMethod = BhavaDigMethod.BPHS_DEGREES
    #: (T) Apply the BPHS-S 27.30-31 occupation (+-60) and day/night (+15)
    #: additions (R4 §6 "Apply (BPHS)").  Raman reportedly omits them (UNVERIFIED).
    bhava_additions: bool = True
    #: (T) Half-width, in minutes, of the twilight window around sunrise and
    #: sunset in which the +15 goes to the "twilight" sign (Pisces).  The text
    #: gives no window and the sign group itself is UNVERIFIED (R4 §2 item 4),
    #: so the default 0 disables the twilight case.
    twilight_minutes: float = 0.0
    #: (T) Minimum Bhava Bala in rupas.  7 is PyJHora's value; no source
    #: found (UNVERIFIED, R4 §2 item 5).  Reported only.
    bhava_required_rupas: float = 7.0
    # -- Ashtakavarga --------------------------------------------------------
    ekadhipatya_rule: EkadhipatyaRule = EkadhipatyaRule.SET_EQUAL
    ekadhipatya_occupants: EkadhipatyaOccupants = EkadhipatyaOccupants.GRAHAS
    virgo_gunakara: VirgoGunakara = VirgoGunakara.COMMON_5

    def __post_init__(self) -> None:
        for name, value in _PROFILE_DEFAULTS[self.profile].items():
            if getattr(self, name) is None:
                object.__setattr__(self, name, value)
        if self.sun_required_rupas <= 0 or self.bhava_required_rupas <= 0:
            raise ValueError("required rupas must be positive")
        if self.twilight_minutes < 0:
            raise ValueError("twilight_minutes must be >= 0")
