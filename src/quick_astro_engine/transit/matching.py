"""Marriage compatibility from the Moon: Ashtakoota (36 points) and Tamil 10 Porutham (T).

Inputs are the bride's and groom's natal Moons, given as
:class:`~quick_astro_engine.chart.rasi.RasiChart` objects or as sidereal
Moon longitudes.  Roles matter: several kootas count from the bride to the
groom or score the pair asymmetrically.

Sourcing (read before relying on a table)
-----------------------------------------
* **Derived from rules** (M/T, verified by tests): Tara counting; Bhakoot
  sign distances; Nadi (zig-zag pattern of 3 over the nakshatras); Graha
  Maitri points derived from the BPHS 3.55 natural relations in
  :mod:`quick_astro_engine.chart.relations` with the points mapping below.
* **Checked against published tables** (29 Dec 2026; findyourfate.com,
  hindutone.com, astroved.com and a published porutham PDF): Gana and Yoni
  of each star, the seven bitter-enemy yoni pairs, Rajju groups, Vedha
  pairs, the sign-Vashya lists (astroved.com), and the Porutham rules for
  Stree Deergha, Rasi, Rasi Adhipathi and Mahendra.  Where sources differ
  (Dina, Mahendra 19, Rasi 3/5, some Vashya rows) the alternative is an
  option; see :class:`PoruthamOptions`.
* **UNVERIFIED tables** (recalled from the widely published North Indian
  tables; no primary text such as *Muhurta Chintamani* ch. 6 was
  available): Varna by sign, Vashya groups and their 5 x 5 points, the
  1/2/3 cells of the 14 x 14 Yoni points, Gana points and the Graha
  Maitri points mapping.
* **Parihara (dosha exceptions)** are later, regional rules (UNVERIFIED);
  each is a separate option, all off by default.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from ..chart.rasi import RasiChart
from ..chart.relations import NaturalRelation, natural_relation
from ..chart.signs import SIGN_LORDS, Element, element, house_from
from ..constants import NAKSHATRAS, SIGNS, Body
from ..sidereal.nakshatra import placement

# ---------------------------------------------------------------------------
# Attribute tables


class Varna(str, Enum):
    BRAHMIN = "brahmin"
    KSHATRIYA = "kshatriya"
    VAISHYA = "vaishya"
    SHUDRA = "shudra"


#: (T) Varna of the Moon sign by element: water = Brahmin, fire = Kshatriya,
#: earth = Vaishya, air = Shudra.  UNVERIFIED (common table).
VARNA_BY_ELEMENT: dict[Element, Varna] = {
    Element.WATER: Varna.BRAHMIN,
    Element.FIRE: Varna.KSHATRIYA,
    Element.EARTH: Varna.VAISHYA,
    Element.AIR: Varna.SHUDRA,
}
VARNA_RANK: dict[Varna, int] = {
    Varna.BRAHMIN: 4,
    Varna.KSHATRIYA: 3,
    Varna.VAISHYA: 2,
    Varna.SHUDRA: 1,
}


class VashyaGroup(str, Enum):
    CHATUSHPADA = "chatushpada"  # quadruped
    MANAVA = "manava"  # human (dvipada)
    JALACHARA = "jalachara"  # water-dwelling
    VANACHARA = "vanachara"  # wild (Leo)
    KEETA = "keeta"  # insect (Scorpio)


_C, _M, _J, _V, _K = VashyaGroup


def vashya_group(sidereal_longitude: float) -> VashyaGroup:
    """(T) Vashya group of a Moon longitude.

    Sagittarius: first half human, second half quadruped; Capricorn: first
    half quadruped, second half water.  UNVERIFIED (common table).
    """
    p = placement(sidereal_longitude)
    first_half = p.degree_in_sign < 15.0
    by_sign = (_C, _C, _M, _J, _V, _M, _M, _K, None, None, _M, _J)
    g = by_sign[p.sign_index]
    if g is not None:
        return g
    if p.sign_index == 8:
        return _M if first_half else _C
    return _C if first_half else _J


#: (T) Vashya points, ``[groom group][bride group]``.  UNVERIFIED.
VASHYA_POINTS: dict[VashyaGroup, dict[VashyaGroup, float]] = {
    _C: {_C: 2, _M: 1, _J: 1, _V: 0.5, _K: 1},
    _M: {_C: 1, _M: 2, _J: 0.5, _V: 0, _K: 1},
    _J: {_C: 1, _M: 0.5, _J: 2, _V: 1, _K: 1},
    _V: {_C: 0.5, _M: 0, _J: 1, _V: 2, _K: 0},
    _K: {_C: 1, _M: 1, _J: 1, _V: 0, _K: 2},
}

#: (T) Tara names, 1..9 (count from one star to the other, modulo 9).
TARA_NAMES: tuple[str, ...] = (
    "Janma",
    "Sampat",
    "Vipat",
    "Kshema",
    "Pratyak",
    "Sadhana",
    "Naidhana",
    "Mitra",
    "Parama Mitra",
)
#: (T) Inauspicious taras: Vipat (3), Pratyak (5), Naidhana (7).
BAD_TARAS: frozenset[int] = frozenset({3, 5, 7})


class Yoni(str, Enum):
    HORSE = "horse"
    ELEPHANT = "elephant"
    SHEEP = "sheep"
    SERPENT = "serpent"
    DOG = "dog"
    CAT = "cat"
    RAT = "rat"
    COW = "cow"
    BUFFALO = "buffalo"
    TIGER = "tiger"
    DEER = "deer"
    MONKEY = "monkey"
    MONGOOSE = "mongoose"
    LION = "lion"


_Y = Yoni
#: (T) Yoni of each nakshatra, Ashwini..Revati.  Verified against
#: findyourfate.com's table, enemy pairs included (read 29 Dec 2026).
YONI_BY_NAKSHATRA: tuple[Yoni, ...] = (
    _Y.HORSE, _Y.ELEPHANT, _Y.SHEEP, _Y.SERPENT, _Y.SERPENT, _Y.DOG, _Y.CAT,
    _Y.SHEEP, _Y.CAT, _Y.RAT, _Y.RAT, _Y.COW, _Y.BUFFALO, _Y.TIGER,
    _Y.BUFFALO, _Y.TIGER, _Y.DEER, _Y.DEER, _Y.DOG, _Y.MONKEY, _Y.MONGOOSE,
    _Y.MONKEY, _Y.LION, _Y.HORSE, _Y.LION, _Y.COW, _Y.ELEPHANT,
)  # fmt: skip

_YONI_ORDER: tuple[Yoni, ...] = tuple(Yoni)
#: (T) Yoni points (symmetric), rows/columns in ``Yoni`` order.  Same yoni
#: = 4 and the seven bitter-enemy pairs = 0 (horse-buffalo, elephant-lion,
#: sheep-monkey, serpent-mongoose, dog-deer, cat-rat, cow-tiger) are the
#: best-attested cells; the 1/2/3 cells are UNVERIFIED.
_YONI_MATRIX: tuple[tuple[int, ...], ...] = (
    # Ho El Sh Se Do Ca Ra Co Bu Ti De Mo Mg Li
    (4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1),  # horse
    (2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0),  # elephant
    (2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1),  # sheep
    (3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2),  # serpent
    (2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1),  # dog
    (2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1),  # cat
    (2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2),  # rat
    (1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1),  # cow
    (0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1),  # buffalo
    (1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1),  # tiger
    (3, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1),  # deer
    (3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2),  # monkey
    (2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2),  # mongoose
    (1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4),  # lion
)
YONI_POINTS: dict[Yoni, dict[Yoni, int]] = {
    a: {b: _YONI_MATRIX[i][j] for j, b in enumerate(_YONI_ORDER)} for i, a in enumerate(_YONI_ORDER)
}
#: (T) Bitter-enemy (maha-vaira) yoni pairs.
ENEMY_YONIS: frozenset[frozenset[Yoni]] = frozenset(
    frozenset({a, b}) for a in Yoni for b in Yoni if YONI_POINTS[a][b] == 0
)


class Gana(str, Enum):
    DEVA = "deva"
    MANUSHYA = "manushya"
    RAKSHASA = "rakshasa"


_D, _H, _R = Gana.DEVA, Gana.MANUSHYA, Gana.RAKSHASA
#: (T) Gana of each nakshatra, Ashwini..Revati.  Verified against
#: findyourfate.com's table (read 29 Dec 2026).
GANA_BY_NAKSHATRA: tuple[Gana, ...] = (
    _D, _H, _R, _H, _D, _H, _D, _D, _R, _R, _H, _H, _D, _R,
    _D, _R, _D, _R, _R, _H, _H, _D, _R, _R, _H, _H, _D,
)  # fmt: skip


class GanaTable(str, Enum):
    """(T) Gana points convention."""

    #: groom/bride directional table (default): Deva groom + Manushya bride 6,
    #: Manushya groom + Deva bride 5, Rakshasa groom + Deva bride 1, other
    #: Rakshasa mixes 0.  UNVERIFIED.
    DIRECTIONAL = "directional"
    #: symmetric: Deva-Manushya 5, Deva-Rakshasa 1, Manushya-Rakshasa 0.  UNVERIFIED.
    SYMMETRIC = "symmetric"


GANA_POINTS: dict[GanaTable, dict[Gana, dict[Gana, float]]] = {
    # [groom][bride]
    GanaTable.DIRECTIONAL: {
        _D: {_D: 6, _H: 6, _R: 0},
        _H: {_D: 5, _H: 6, _R: 0},
        _R: {_D: 1, _H: 0, _R: 6},
    },
    GanaTable.SYMMETRIC: {
        _D: {_D: 6, _H: 5, _R: 1},
        _H: {_D: 5, _H: 6, _R: 0},
        _R: {_D: 1, _H: 0, _R: 6},
    },
}


class Nadi(str, Enum):
    ADI = "adi"  # vata
    MADHYA = "madhya"  # pitta
    ANTYA = "antya"  # kapha


def nadi_of(nakshatra_index: int) -> Nadi:
    """(T) Nadi by the zig-zag pattern Adi, Madhya, Antya, Antya, Madhya, Adi, ...

    Ashwini Adi, Bharani Madhya, Krittika Antya, Rohini Antya, Mrigashira
    Madhya, Ardra Adi, Punarvasu Adi, ... (period 6).
    """
    return (Nadi.ADI, Nadi.MADHYA, Nadi.ANTYA, Nadi.ANTYA, Nadi.MADHYA, Nadi.ADI)[
        nakshatra_index % 6
    ]


class Rajju(str, Enum):
    PADA = "pada"  # feet
    KATI = "kati"  # waist / thigh (ooru)
    NABHI = "nabhi"  # navel (udara)
    KANTHA = "kantha"  # neck
    SIRO = "siro"  # head


def rajju_of(nakshatra_index: int) -> Rajju:
    """(T) Rajju: pattern Pada, Kati, Nabhi, Kantha, Siro, Kantha, Nabhi, Kati,
    Pada repeating every 9 stars (Ashwini Pada ... Mrigashira Siro ... Ashlesha
    Pada).  Verified: findyourfate.com and hindutone.com give the same five
    groups (read 29 Dec 2026)."""
    return (
        Rajju.PADA,
        Rajju.KATI,
        Rajju.NABHI,
        Rajju.KANTHA,
        Rajju.SIRO,
        Rajju.KANTHA,
        Rajju.NABHI,
        Rajju.KATI,
        Rajju.PADA,
    )[nakshatra_index % 9]


#: (T) Vedha (mutually obstructing) star groups.  The twelve pairs sum to
#: 17, 26 or 35 (index arithmetic); Mrigashira, Chitra and Dhanishta are
#: mutually vedha.  Verified: findyourfate.com and hindutone.com list the
#: same pairs (read 29 Dec 2026).
VEDHA_GROUPS: tuple[frozenset[int], ...] = (
    frozenset({0, 17}),  # Ashwini - Jyeshtha
    frozenset({1, 16}),  # Bharani - Anuradha
    frozenset({2, 15}),  # Krittika - Vishakha
    frozenset({3, 14}),  # Rohini - Swati
    frozenset({5, 21}),  # Ardra - Shravana
    frozenset({6, 20}),  # Punarvasu - Uttara Ashadha
    frozenset({7, 19}),  # Pushya - Purva Ashadha
    frozenset({8, 18}),  # Ashlesha - Mula
    frozenset({9, 26}),  # Magha - Revati
    frozenset({10, 25}),  # Purva Phalguni - Uttara Bhadrapada
    frozenset({11, 24}),  # Uttara Phalguni - Purva Bhadrapada
    frozenset({12, 23}),  # Hasta - Shatabhisha
    frozenset({4, 13, 22}),  # Mrigashira - Chitra - Dhanishta
)


def is_vedha(nak_a: int, nak_b: int) -> bool:
    """(T) True if two different stars are in one Vedha group."""
    return nak_a != nak_b and any(nak_a in g and nak_b in g for g in VEDHA_GROUPS)


#: (T) Vashya signs of each sign (sign-to-sign attraction) used by the
#: Tamil Vasya porutham.  Matches astroved.com (all 12 rows, read 29 Dec
#: 2026); Scorpio's Virgo is also in a second published table.  Sources
#: differ on Taurus, Leo and Capricorn-Pisces (findyourfate.com), so this
#: table stays a regional choice.
VASHYA_SIGNS: tuple[frozenset[int], ...] = (
    frozenset({4, 7}),  # Aries: Leo, Scorpio
    frozenset({3, 6}),  # Taurus: Cancer, Libra
    frozenset({5}),  # Gemini: Virgo
    frozenset({7, 8}),  # Cancer: Scorpio, Sagittarius
    frozenset({6}),  # Leo: Libra
    frozenset({11, 2}),  # Virgo: Pisces, Gemini
    frozenset({9, 5}),  # Libra: Capricorn, Virgo
    frozenset({3, 5}),  # Scorpio: Cancer, Virgo
    frozenset({11}),  # Sagittarius: Pisces
    frozenset({0, 10}),  # Capricorn: Aries, Aquarius
    frozenset({0}),  # Aquarius: Aries
    frozenset({9}),  # Pisces: Capricorn
)

#: (T) Graha Maitri points from the two natural relations (each lord's
#: attitude to the other); same lord = 5.  Mapping UNVERIFIED, but it
#: reproduces the commonly printed 7 x 7 table (see tests).
_F, _N, _E = NaturalRelation.FRIEND, NaturalRelation.NEUTRAL, NaturalRelation.ENEMY
MAITRI_POINTS: dict[frozenset[NaturalRelation], float] = {
    frozenset({_F}): 5,
    frozenset({_F, _N}): 4,
    frozenset({_N}): 3,
    frozenset({_F, _E}): 1,
    frozenset({_N, _E}): 0.5,
    frozenset({_E}): 0,
}


def graha_maitri_points(lord_a: Body, lord_b: Body) -> float:
    """(T) Graha Maitri points of two Moon-sign lords (symmetric)."""
    if lord_a is lord_b:
        return 5.0
    rels = frozenset({natural_relation(lord_a, lord_b), natural_relation(lord_b, lord_a)})
    return float(MAITRI_POINTS[rels])


#: (T) Bhakoot: sign distances (bride -> groom, counted inclusively) that
#: score 7.  2/12, 5/9 and 6/8 score 0.
BHAKOOT_GOOD: frozenset[int] = frozenset({1, 3, 4, 7, 10, 11})
_BHAKOOT_NAMES = {2: "2/12", 12: "2/12", 5: "5/9", 9: "5/9", 6: "6/8", 8: "6/8"}


# ---------------------------------------------------------------------------
# Inputs


@dataclass(frozen=True, slots=True)
class MoonFacts:
    """Everything matching needs about one person's natal Moon."""

    longitude: float
    sign_index: int
    sign: str
    sign_lord: Body
    nakshatra_index: int
    nakshatra: str
    pada: int
    varna: Varna
    vashya: VashyaGroup
    yoni: Yoni
    gana: Gana
    nadi: Nadi
    rajju: Rajju


def moon_facts(moon: RasiChart | float) -> MoonFacts:
    """(T) Matching attributes of a natal Moon (chart or sidereal longitude)."""
    lon = moon.grahas[Body.MOON].sidereal.longitude if isinstance(moon, RasiChart) else moon
    p = placement(float(lon))
    return MoonFacts(
        longitude=p.longitude,
        sign_index=p.sign_index,
        sign=SIGNS[p.sign_index],
        sign_lord=SIGN_LORDS[p.sign_index],
        nakshatra_index=p.nakshatra_index,
        nakshatra=NAKSHATRAS[p.nakshatra_index],
        pada=p.pada,
        varna=VARNA_BY_ELEMENT[element(p.sign_index)],
        vashya=vashya_group(p.longitude),
        yoni=YONI_BY_NAKSHATRA[p.nakshatra_index],
        gana=GANA_BY_NAKSHATRA[p.nakshatra_index],
        nadi=nadi_of(p.nakshatra_index),
        rajju=rajju_of(p.nakshatra_index),
    )


def _check_settings(bride: RasiChart | float, groom: RasiChart | float) -> None:
    if (
        isinstance(bride, RasiChart)
        and isinstance(groom, RasiChart)
        and bride.settings.ayanamsa is not groom.settings.ayanamsa
    ):
        raise ValueError("bride and groom charts use different ayanamsas")


def star_count(from_nak: int, to_nak: int) -> int:
    """(M) Inclusive count from one nakshatra to another (same star = 1, 1..27)."""
    return (to_nak - from_nak) % 27 + 1


def tara_number(from_nak: int, to_nak: int) -> int:
    """(T) Tara 1..9: inclusive star count reduced modulo 9 (0 -> 9)."""
    return (star_count(from_nak, to_nak) - 1) % 9 + 1


# ---------------------------------------------------------------------------
# Ashtakoota


class PariharaMode(str, Enum):
    """(T) What to do when a dosha exception (parihara) applies."""

    OFF = "off"  # ignore exceptions (default)
    REPORT = "report"  # flag the cancellation, keep the points
    RESTORE = "restore"  # flag it and award the koota's full points


@dataclass(frozen=True, slots=True)
class AshtakootaOptions:
    gana_table: GanaTable = GanaTable.DIRECTIONAL
    parihara: PariharaMode = PariharaMode.OFF
    #: Nadi dosha cancelled when the stars are the same but padas differ,
    #: or the stars are the same but signs differ, or the signs are the same
    #: but stars differ.  UNVERIFIED (later tradition).
    nadi_exception: bool = True
    #: Bhakoot dosha cancelled when the two Moon-sign lords are the same
    #: planet or natural friends of each other.  UNVERIFIED (later tradition).
    bhakoot_exception: bool = True
    #: Gana dosha cancelled when Graha Maitri scores 4 or 5 (lords
    #: friendly).  UNVERIFIED (later tradition).
    gana_exception: bool = True


@dataclass(frozen=True, slots=True)
class KootaScore:
    name: str
    max_points: float
    points: float  # after parihara (equals raw_points unless RESTORE applies)
    raw_points: float
    bride_value: str
    groom_value: str
    detail: str
    dosha: bool  # True when the koota scores 0 and is treated as a dosha
    cancelled: bool = False
    cancellation_reason: str = ""


@dataclass(frozen=True, slots=True)
class AshtakootaResult:
    bride: MoonFacts
    groom: MoonFacts
    kootas: tuple[KootaScore, ...]
    total: float
    max_total: float
    options: AshtakootaOptions = field(default_factory=AshtakootaOptions)

    def koota(self, name: str) -> KootaScore:
        for k in self.kootas:
            if k.name == name:
                return k
        raise KeyError(name)


def _koota(
    name: str,
    mx: float,
    pts: float,
    b: str,
    g: str,
    detail: str,
    dosha: bool = False,
) -> KootaScore:
    return KootaScore(name, mx, float(pts), float(pts), b, g, detail, dosha)


def ashtakoota(
    bride: RasiChart | float,
    groom: RasiChart | float,
    options: AshtakootaOptions | None = None,
) -> AshtakootaResult:
    """(T) Ashtakoota (Guna Milan) points out of 36.

    Kootas and maxima: Varna 1, Vashya 2, Tara 3, Yoni 4, Graha Maitri 5,
    Gana 6, Bhakoot 7, Nadi 8.  Role-asymmetric: Varna (the groom's varna
    must be equal or higher) and Gana with the directional table.
    """
    _check_settings(bride, groom)
    opt = options or AshtakootaOptions()
    b, g = moon_facts(bride), moon_facts(groom)
    ks: list[KootaScore] = []

    # 1. Varna (1)
    ok = VARNA_RANK[g.varna] >= VARNA_RANK[b.varna]
    ks.append(
        _koota(
            "varna",
            1,
            1 if ok else 0,
            b.varna.value,
            g.varna.value,
            "groom's varna equal or higher" if ok else "groom's varna lower than bride's",
        )
    )

    # 2. Vashya (2)
    ks.append(
        _koota(
            "vashya",
            2,
            VASHYA_POINTS[g.vashya][b.vashya],
            b.vashya.value,
            g.vashya.value,
            "group table [groom][bride]",
        )
    )

    # 3. Tara (3): 1.5 for each direction whose tara is not 3, 5 or 7
    t_bg = tara_number(b.nakshatra_index, g.nakshatra_index)
    t_gb = tara_number(g.nakshatra_index, b.nakshatra_index)
    pts = 1.5 * (t_bg not in BAD_TARAS) + 1.5 * (t_gb not in BAD_TARAS)
    ks.append(
        _koota(
            "tara",
            3,
            pts,
            b.nakshatra,
            g.nakshatra,
            f"bride->groom tara {t_bg} ({TARA_NAMES[t_bg - 1]}), "
            f"groom->bride tara {t_gb} ({TARA_NAMES[t_gb - 1]})",
        )
    )

    # 4. Yoni (4)
    yp = YONI_POINTS[b.yoni][g.yoni]
    ks.append(_koota("yoni", 4, yp, b.yoni.value, g.yoni.value, "yoni table", dosha=yp == 0))

    # 5. Graha Maitri (5)
    maitri = graha_maitri_points(b.sign_lord, g.sign_lord)
    ks.append(
        _koota(
            "graha_maitri",
            5,
            maitri,
            b.sign_lord.value,
            g.sign_lord.value,
            "natural relations of the Moon-sign lords (BPHS 3.55)",
        )
    )

    # 6. Gana (6)
    gp = GANA_POINTS[opt.gana_table][g.gana][b.gana]
    gana = _koota(
        "gana",
        6,
        gp,
        b.gana.value,
        g.gana.value,
        f"{opt.gana_table.value} table [groom][bride]",
        dosha=gp == 0,
    )
    if gana.dosha and opt.gana_exception and maitri >= 4:
        gana = _cancel(gana, opt, "Moon-sign lords friendly (Graha Maitri >= 4)")
    ks.append(gana)

    # 7. Bhakoot (7)
    dist = house_from(b.sign_index, g.sign_index)
    back = house_from(g.sign_index, b.sign_index)
    bp = 7 if dist in BHAKOOT_GOOD else 0
    bhakoot = _koota(
        "bhakoot",
        7,
        bp,
        b.sign,
        g.sign,
        f"bride->groom {dist}, groom->bride {back}"
        + (f" ({_BHAKOOT_NAMES[dist]} dosha)" if bp == 0 else ""),
        dosha=bp == 0,
    )
    if bhakoot.dosha and opt.bhakoot_exception:
        same = b.sign_lord is g.sign_lord
        friends = (
            not same
            and natural_relation(b.sign_lord, g.sign_lord) is NaturalRelation.FRIEND
            and natural_relation(g.sign_lord, b.sign_lord) is NaturalRelation.FRIEND
        )
        if same or friends:
            bhakoot = _cancel(
                bhakoot,
                opt,
                "same Moon-sign lord" if same else "Moon-sign lords are mutual friends",
            )
    ks.append(bhakoot)

    # 8. Nadi (8)
    same_nadi = b.nadi is g.nadi
    nadi = _koota(
        "nadi",
        8,
        0 if same_nadi else 8,
        b.nadi.value,
        g.nadi.value,
        "same nadi (nadi dosha)" if same_nadi else "different nadis",
        dosha=same_nadi,
    )
    if nadi.dosha and opt.nadi_exception:
        reason = ""
        if b.nakshatra_index == g.nakshatra_index and b.sign_index != g.sign_index:
            reason = "same star, different signs"
        elif b.nakshatra_index == g.nakshatra_index and b.pada != g.pada:
            reason = "same star, different padas"
        elif b.sign_index == g.sign_index and b.nakshatra_index != g.nakshatra_index:
            reason = "same sign, different stars"
        if reason:
            nadi = _cancel(nadi, opt, reason)
    ks.append(nadi)

    total = sum(k.points for k in ks)
    return AshtakootaResult(b, g, tuple(ks), total, 36.0, opt)


def _cancel(k: KootaScore, opt: AshtakootaOptions, reason: str) -> KootaScore:
    if opt.parihara is PariharaMode.OFF:
        return k
    pts = k.max_points if opt.parihara is PariharaMode.RESTORE else k.points
    return KootaScore(
        k.name,
        k.max_points,
        float(pts),
        k.raw_points,
        k.bride_value,
        k.groom_value,
        k.detail,
        k.dosha,
        True,
        reason,
    )


# ---------------------------------------------------------------------------
# Tamil 10 Porutham


@dataclass(frozen=True, slots=True)
class PoruthamOptions:
    #: Stree Deergha passes when the bride->groom star count exceeds this.
    #: 13: findyourfate.com and hindutone.com agree; some use 7 or 9.
    stree_deergha_threshold: int = 13
    #: Bride->groom sign counts that pass Rasi porutham: same sign, 7th and
    #: beyond except 8th (6/8) and 12th (2/12) (hindutone.com).
    #: findyourfate.com also passes 3 and 5: frozenset({1, 3, 5, 7, 9, 10, 11}).
    rasi_good_counts: frozenset[int] = frozenset({1, 7, 9, 10, 11})
    #: Bride->groom star counts that pass Mahendra.  Default without 19
    #: (findyourfate.com and a published porutham PDF); use
    #: MAHENDRA_COUNTS_WITH_19 for the list that includes 19 (hindutone.com).
    mahendra_counts: frozenset[int] = frozenset({4, 7, 10, 13, 16, 22, 25})
    #: Dina: ``None`` = remainder rule (count mod 9 in 2, 4, 6, 8, 0;
    #: hindutone.com).  DINA_COUNTS_EXPLICIT gives findyourfate.com's list,
    #: which also fails 17, 22 and 27.
    dina_good_counts: frozenset[int] | None = None
    #: Vasya passes if either sign is vashya to the other (False: only the
    #: groom's sign being vashya to the bride's sign counts).  UNVERIFIED.
    vasya_either_direction: bool = True


#: (T) Mahendra: bride->groom star counts that pass (default, without 19).
MAHENDRA_COUNTS: frozenset[int] = frozenset({4, 7, 10, 13, 16, 22, 25})
#: (T) Mahendra list that also passes 19 (hindutone.com).
MAHENDRA_COUNTS_WITH_19: frozenset[int] = MAHENDRA_COUNTS | {19}
#: (T) Dina: explicit passing counts (findyourfate.com).
DINA_COUNTS_EXPLICIT: frozenset[int] = frozenset({2, 4, 6, 8, 9, 11, 13, 15, 18, 20, 24, 26})
#: (T) Dina: bride->groom star count modulo 9 that passes (2, 4, 6, 8, 9).
DINA_GOOD_REMAINDERS: frozenset[int] = frozenset({0, 2, 4, 6, 8})
#: (T) Poruthams usually treated as indispensable.
ESSENTIAL_PORUTHAMS: tuple[str, ...] = ("rajju", "vedha")


@dataclass(frozen=True, slots=True)
class PoruthamItem:
    name: str
    matched: bool
    reason: str


@dataclass(frozen=True, slots=True)
class PoruthamResult:
    bride: MoonFacts
    groom: MoonFacts
    items: tuple[PoruthamItem, ...]
    matched_count: int
    essential_matched: bool  # Rajju and Vedha both matched
    options: PoruthamOptions = field(default_factory=PoruthamOptions)

    def item(self, name: str) -> PoruthamItem:
        for it in self.items:
            if it.name == name:
                return it
        raise KeyError(name)


def porutham(
    bride: RasiChart | float,
    groom: RasiChart | float,
    options: PoruthamOptions | None = None,
) -> PoruthamResult:
    """(T) Tamil 10 Porutham: Dina, Gana, Mahendra, Stree Deergha, Yoni, Rasi,
    Rasi Adhipathi, Vasya, Rajju, Vedha.

    Counts go from the bride's star/sign to the groom's (inclusive).  All
    pass rules are UNVERIFIED common Tamil rules (see the module docstring).
    """
    _check_settings(bride, groom)
    opt = options or PoruthamOptions()
    b, g = moon_facts(bride), moon_facts(groom)
    c = star_count(b.nakshatra_index, g.nakshatra_index)
    items: list[PoruthamItem] = []

    r9 = c % 9
    if opt.dina_good_counts is None:
        dm, dwhy = r9 in DINA_GOOD_REMAINDERS, f"star count {c}, remainder {r9} after dividing by 9"
    else:
        dm, dwhy = c in opt.dina_good_counts, f"star count {c} (explicit list)"
    items.append(PoruthamItem("dina", dm, dwhy))

    if b.gana is g.gana:
        gm, why = True, f"same gana ({b.gana.value})"
    elif {b.gana, g.gana} == {Gana.DEVA, Gana.MANUSHYA}:
        gm, why = True, f"{b.gana.value} bride, {g.gana.value} groom (deva/manushya)"
    else:
        gm, why = False, f"{b.gana.value} bride, {g.gana.value} groom (rakshasa with another gana)"
    items.append(PoruthamItem("gana", gm, why))

    mc = opt.mahendra_counts
    items.append(
        PoruthamItem(
            "mahendra",
            c in mc,
            f"star count {c}"
            + (" is" if c in mc else " is not")
            + " in "
            + ", ".join(map(str, sorted(mc))),
        )
    )

    items.append(
        PoruthamItem(
            "stree_deergha",
            c > opt.stree_deergha_threshold,
            f"star count {c} vs threshold {opt.stree_deergha_threshold}",
        )
    )

    enemy = frozenset({b.yoni, g.yoni}) in ENEMY_YONIS
    items.append(
        PoruthamItem(
            "yoni",
            not enemy,
            f"{b.yoni.value} bride, {g.yoni.value} groom" + (" (bitter enemies)" if enemy else ""),
        )
    )

    rc = house_from(b.sign_index, g.sign_index)
    items.append(
        PoruthamItem(
            "rasi",
            rc in opt.rasi_good_counts,
            f"groom's sign is {rc} from the bride's",
        )
    )

    if b.sign_lord is g.sign_lord:
        am, why = True, f"same lord ({b.sign_lord.value})"
    else:
        r1 = natural_relation(b.sign_lord, g.sign_lord)
        r2 = natural_relation(g.sign_lord, b.sign_lord)
        am = NaturalRelation.ENEMY not in (r1, r2)
        why = (
            f"{b.sign_lord.value} regards {g.sign_lord.value} as {r1.value}; "
            f"{g.sign_lord.value} regards {b.sign_lord.value} as {r2.value}"
        )
    items.append(PoruthamItem("rasi_adhipathi", am, why))

    g_in_b = g.sign_index in VASHYA_SIGNS[b.sign_index]
    b_in_g = b.sign_index in VASHYA_SIGNS[g.sign_index]
    vm = g_in_b or (opt.vasya_either_direction and b_in_g)
    items.append(
        PoruthamItem(
            "vasya",
            vm,
            f"groom's sign vashya to bride's: {g_in_b}; bride's sign vashya to groom's: {b_in_g}",
        )
    )

    same_rajju = b.rajju is g.rajju
    items.append(
        PoruthamItem(
            "rajju",
            not same_rajju,
            f"{b.rajju.value} bride, {g.rajju.value} groom"
            + (" (same rajju)" if same_rajju else ""),
        )
    )

    vd = is_vedha(b.nakshatra_index, g.nakshatra_index)
    items.append(
        PoruthamItem(
            "vedha",
            not vd,
            f"{b.nakshatra} and {g.nakshatra}" + (" are vedha" if vd else " are not vedha"),
        )
    )

    by_name = {i.name: i for i in items}
    return PoruthamResult(
        b,
        g,
        tuple(items),
        sum(i.matched for i in items),
        all(by_name[n].matched for n in ESSENTIAL_PORUTHAMS),
        opt,
    )
