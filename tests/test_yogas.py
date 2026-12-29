"""Yogas: at least two positive and two negative hand-built charts per rule.

Definitions: docs/research/04_strength_ashtakavarga_yogas.md §4 (rows cited per
block).  Charts are synthetic (``facts_from_signs``): every case starts from
BASE and overrides a few placements; the comment says why the rule holds or
fails.  Houses are whole signs from the reference point.
"""

from __future__ import annotations

from datetime import datetime

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import SIGNS, Body
from quick_astro_engine.rules import (
    MatchStatus,
    chart_facts,
    default_rules,
    evaluate_rule,
    facts_from_signs,
    find_yogas,
)
from quick_astro_engine.vargas.chart import varga_position

RULES = default_rules()
SIGN = {n: i for i, n in enumerate(SIGNS)}
KEYS = {
    "su": Body.SUN, "mo": Body.MOON, "ma": Body.MARS, "me": Body.MERCURY,
    "ju": Body.JUPITER, "ve": Body.VENUS, "sa": Body.SATURN, "ra": Body.RAHU,
}  # fmt: skip
NAMES = {
    "Sun": Body.SUN, "Moon": Body.MOON, "Mars": Body.MARS, "Mercury": Body.MERCURY,
    "Jupiter": Body.JUPITER, "Venus": Body.VENUS, "Saturn": Body.SATURN,
}  # fmt: skip

#: Base chart, Lagna Aries (whole-sign houses from Aries in brackets):
#: Sun Aries 10 [1]; Moon Leo 15 [5], waxing (125 deg ahead of the Sun);
#: Mars Gemini [3]; Mercury Pisces 20 [12] (debilitated, not combust: 20 deg from the Sun);
#: Jupiter Virgo [6]; Venus Aquarius [11]; Saturn Sagittarius [9];
#: Rahu Taurus [2], Ketu Scorpio [8].  Unspecified degrees are 15.
#: Lords from Aries: 1/8 Mars, 2/7 Venus, 3/6 Mercury, 4 Moon, 5 Sun, 9/12 Jupiter,
#: 10/11 Saturn.
BASE = {
    "su": ("Aries", 10.0), "mo": "Leo", "ma": "Gemini", "me": ("Pisces", 20.0),
    "ju": "Virgo", "ve": "Aquarius", "sa": "Sagittarius", "ra": "Taurus",
}  # fmt: skip


def chart(lagna: str = "Aries", retro: tuple[str, ...] = (), **over):
    pos = {**BASE, **over}
    signs = {}
    for k, v in pos.items():
        name, deg = (v, 15.0) if isinstance(v, str) else v
        signs[KEYS[k]] = (SIGN[name], deg)
    return facts_from_signs(SIGN[lagna], signs, {KEYS[k]: True for k in retro})


def matches(rule_id: str, facts, strength=None):
    return [m for m in evaluate_rule(RULES.get(rule_id), facts, strength=strength) if m.matched]


def check(rule_id, kwargs, expected, who=None, strength=None):
    facts = chart(**kwargs)
    found = matches(rule_id, facts, strength)
    if who is not None:
        want = {NAMES[w] for w in who}
        found = [m for m in found if want <= set(m.participants)]
    assert bool(found) is expected, [m.explanation for m in matches(rule_id, facts, strength)]


def case(rule_id, expected, why, who=None, **kwargs):
    return pytest.param(rule_id, kwargs, expected, who, id=f"{rule_id}-{why}")


# --- Pancha Mahapurusha (R4 §4 #1; BPHS-S 75.1-2, PD 6.1-4) --------------------------------
# family, planet key, own sign, exaltation sign, debilitation sign (BPHS ch.3 tables)
MAHAPURUSHA = [
    ("ruchaka", "ma", "Aries", "Capricorn", "Cancer"),
    ("bhadra", "me", "Gemini", "Virgo", "Pisces"),
    ("hamsa", "ju", "Sagittarius", "Cancer", "Capricorn"),
    ("malavya", "ve", "Taurus", "Pisces", "Virgo"),
    ("sasa", "sa", "Capricorn", "Libra", "Aries"),
]


def _shift(sign: str, n: int) -> str:
    return SIGNS[(SIGN[sign] + n) % 12]


MP_CASES = []
for fam, key, own, ex, deb in MAHAPURUSHA:
    MP_CASES += [
        # Own sign rising: planet in house 1 (a kendra) in its own sign.
        case(f"{fam}.lagna", True, "own-in-1", lagna=own, **{key: own}),
        # Exaltation sign in the 10th: Lagna nine signs before it.
        case(f"{fam}.lagna", True, "exalted-in-10", lagna=_shift(ex, -9), **{key: ex}),
        # Own sign but in the 2nd house (not a kendra).
        case(f"{fam}.lagna", False, "own-in-2", lagna=_shift(own, -1), **{key: own}),
        # Kendra (house 1) but debilitated, neither own nor exalted.
        case(f"{fam}.lagna", False, "debilitated-in-1", lagna=deb, **{key: deb}),
        # From the Moon (V1): Moon in the same sign as the planet in its own sign.
        case(f"{fam}.moon", True, "own-with-moon", mo=own, **{key: own}),
        # Exalted planet in the 7th from the Moon.
        case(f"{fam}.moon", True, "exalted-7th-from-moon", mo=_shift(ex, 6), **{key: ex}),
        # Own sign, but the 12th from the Moon.
        case(f"{fam}.moon", False, "own-12th-from-moon", mo=_shift(own, 1), **{key: own}),
        # With the Moon, but debilitated.
        case(f"{fam}.moon", False, "debilitated-with-moon", mo=deb, **{key: deb}),
    ]


@pytest.mark.parametrize(("rule_id", "kwargs", "expected", "who"), MP_CASES)
def test_mahapurusha(rule_id, kwargs, expected, who):
    check(rule_id, kwargs, expected, who)


def test_mahapurusha_luminary_cancellation_is_reported_not_applied():
    # Ruchaka: Lagna Aries, Mars Aries 20 with the Sun (Aries 10).  V3 (UNVERIFIED) fires but
    # is disabled by default; the "all" profile applies it.
    f = chart(ma=("Aries", 20.0))
    (m,) = matches("ruchaka.lagna", f)
    assert not m.cancelled and m.modifiers[0].fired is True and not m.modifiers[0].enabled
    rep = find_yogas(f, "all")
    assert rep.get("ruchaka.lagna")[0].cancelled


# --- other yogas -------------------------------------------------------------------------

CASES = [
    # Gaja Kesari, BPHS-S 36.3-4 (R4 §4 #2): Jupiter in a kendra from the Moon or Lagna,
    # conjunct/aspected by a benefic, not debilitated, combust or in an enemy sign.
    case("gaja_kesari.bphs", True, "exalted-4th-venus-aspect", ju="Cancer", ve="Capricorn"),
    # Jupiter Cancer = house 4 (kendra from Lagna); Venus in Capricorn aspects it (7th);
    # Jupiter exalted (not enemy), 95 deg from the Sun (not combust).
    case(
        "gaja_kesari.bphs",
        True,
        "own-10th-from-moon-with-mercury",
        lagna="Gemini",
        mo="Pisces",
        ju="Sagittarius",
        me=("Sagittarius", 5.0),
        sa="Capricorn",
    ),
    # Moon Pisces: Sagittarius is the 10th from it.  Mercury conjunct Jupiter, unafflicted
    # (Saturn moved out of Sagittarius) -> benefic.  Jupiter in its own sign.
    case("gaja_kesari.bphs", False, "debilitated", ju="Capricorn", ve="Cancer"),
    # Capricorn is house 10 and Venus aspects, but Jupiter is debilitated.
    case("gaja_kesari.bphs", False, "no-benefic-contact", ju="Cancer", ve="Taurus"),
    # Nobody benefic conjoins or aspects Cancer (Moon Leo, Mercury Pisces, Venus Taurus
    # aspect only their 7th; Mars Gemini aspects Virgo/Sag/Cap; Saturn Aq/Gem/Vir).
    case("gaja_kesari.bphs", False, "combust", ju="Cancer", ve="Capricorn", su=("Cancer", 10.0)),
    # As the first positive but the Sun is 5 deg from Jupiter (orb 11): combust.
    # Raman (BVR-300 #1): kendra from the Moon only.
    case("gaja_kesari.bvr", True, "4th-from-moon", mo=("Aries", 25.0), ju="Cancer", ve="Capricorn"),
    case(
        "gaja_kesari.bvr",
        True,
        "10th-from-moon",
        lagna="Gemini",
        mo="Pisces",
        ju="Sagittarius",
        me=("Sagittarius", 5.0),
        sa="Capricorn",
    ),
    case("gaja_kesari.bvr", False, "kendra-from-lagna-only", ju="Cancer", ve="Capricorn"),
    # Cancer is the 12th from the Moon in Leo, though the 4th from the Lagna.
    case(
        "gaja_kesari.bvr", False, "no-benefic-contact", mo=("Aries", 25.0), ju="Cancer", ve="Taurus"
    ),
    # Simple variant: Jupiter in a kendra from the Moon, nothing else.
    case("gaja_kesari.simple", True, "4th", mo=("Aries", 25.0), ju="Cancer"),
    case("gaja_kesari.simple", True, "debilitated-still-counts", mo="Libra", ju="Capricorn"),
    case("gaja_kesari.simple", False, "12th", ju="Cancer"),  # Moon Leo
    case("gaja_kesari.simple", False, "2nd", mo=("Aries", 25.0), ju="Taurus"),
    # Chandra-Mangala (R4 §4 #3): Moon and Mars in the same sign.
    case("chandra_mangala.conjunction", True, "leo", ma="Leo"),
    case("chandra_mangala.conjunction", True, "pisces", mo="Pisces", ma="Pisces"),
    case("chandra_mangala.conjunction", False, "adjacent", ma="Virgo"),
    case("chandra_mangala.conjunction", False, "opposite", ma="Aquarius"),
    case("chandra_mangala.mutual_aspect", True, "leo-aquarius", ma="Aquarius"),
    case("chandra_mangala.mutual_aspect", True, "aries-libra", mo=("Aries", 25.0), ma="Libra"),
    case("chandra_mangala.mutual_aspect", False, "mars-4th", ma="Scorpio"),
    # Mars in Scorpio aspects Aquarius, Taurus, Gemini; the Moon in Leo aspects Aquarius.
    case("chandra_mangala.mutual_aspect", False, "same-sign", ma="Leo"),
    # Budha-Aditya (R4 §4 #4): Sun and Mercury in the same sign.
    case("budha_aditya.conjunction", True, "aries", me=("Aries", 25.0)),
    case("budha_aditya.conjunction", True, "leo", su=("Leo", 2.0), me="Leo"),
    case(
        "budha_aditya.conjunction",
        False,
        "pisces-aries",
    ),  # base: Mercury in Pisces
    case("budha_aditya.conjunction", False, "taurus", me="Taurus"),
    # Variant: Mercury not combust (orb 14 direct).
    case("budha_aditya.not_combust", True, "26-deg", su=("Aries", 2.0), me=("Aries", 28.0)),
    case("budha_aditya.not_combust", True, "20-deg", su=("Leo", 0.0), me=("Leo", 20.0)),
    case("budha_aditya.not_combust", False, "10-deg-combust", me=("Aries", 20.0)),
    case("budha_aditya.not_combust", False, "not-conjunct", me="Taurus"),
    # Vesi / Vasi / Ubhayachari (R4 §4 #15): Mars..Saturn in the 2nd / 12th / both from Sun.
    case("vesi.bphs", True, "mars-2nd", ma="Taurus"),
    case("vesi.bphs", True, "jupiter-2nd", ju="Taurus"),
    case("vesi.bphs", False, "only-rahu-2nd"),  # nodes excluded
    case("vesi.bphs", False, "only-moon-2nd", mo="Taurus"),  # the Moon is excluded
    case("vasi.bphs", True, "mercury-12th"),  # base: Mercury Pisces
    case("vasi.bphs", True, "venus-12th", ve="Pisces", me=("Aries", 25.0)),
    case("vasi.bphs", False, "empty-12th", me=("Aries", 25.0)),
    case("vasi.bphs", False, "only-moon-12th", mo="Pisces", me=("Aries", 25.0)),
    case("ubhayachari.bphs", True, "mars-and-mercury", ma="Taurus"),
    case("ubhayachari.bphs", True, "saturn-and-mercury", sa="Taurus"),
    case("ubhayachari.bphs", False, "12th-only"),
    case("ubhayachari.bphs", False, "2nd-only", ma="Taurus", me=("Aries", 25.0)),
    # Sunapha / Anapha / Durudhara (R4 §4 #11): Mars..Saturn in 2nd / 12th / both from Moon.
    case("sunapha.bphs", True, "jupiter-virgo"),  # base: Moon Leo, Jupiter Virgo
    case("sunapha.bphs", True, "venus-taurus", mo=("Aries", 25.0), ve="Taurus"),
    case("sunapha.bphs", False, "only-rahu", mo=("Aries", 25.0)),  # Taurus: Rahu only
    case("sunapha.bphs", False, "only-sun", ju="Libra", su="Virgo"),  # Sun excluded
    case("sunapha.with_nodes", True, "rahu", mo=("Aries", 25.0)),
    case("sunapha.with_nodes", True, "jupiter"),
    case("sunapha.with_nodes", False, "virgo-empty", ju="Libra"),
    case("sunapha.with_nodes", False, "cancer-empty", mo="Gemini"),
    case("anapha.bphs", True, "mars-cancer", ma="Cancer"),
    case("anapha.bphs", True, "saturn-aries", mo="Taurus", sa="Aries"),
    case("anapha.bphs", False, "cancer-empty"),
    case("anapha.bphs", False, "only-sun", mo="Taurus"),  # Aries holds only the Sun
    case("anapha.with_nodes", True, "rahu", mo="Gemini"),
    case("anapha.with_nodes", True, "mars", ma="Cancer"),
    case("anapha.with_nodes", False, "cancer-empty"),
    case("anapha.with_nodes", False, "only-sun", mo="Taurus"),
    case("durudhara.bphs", True, "jupiter-and-mars", ma="Cancer"),
    case("durudhara.bphs", True, "venus-and-mercury", mo=("Aries", 25.0), ve="Taurus"),
    case("durudhara.bphs", False, "12th-empty"),
    case("durudhara.bphs", False, "2nd-only-rahu", mo=("Aries", 25.0)),
    case("durudhara.with_nodes", True, "rahu-and-mercury", mo=("Aries", 25.0)),
    case("durudhara.with_nodes", True, "mars-and-rahu", mo="Gemini", ma="Cancer"),
    case("durudhara.with_nodes", False, "12th-empty"),
    case("durudhara.with_nodes", False, "2nd-empty", mo="Gemini"),
    # Kemadruma base condition (BPHS-S 37.11-13, PD 6.5-7): nothing (Mars..Saturn) in the 2nd
    # or 12th from the Moon.  Cancellations are tested separately below.
    case("kemadruma.basic", True, "leo-flanks-empty", ju="Libra"),
    case("kemadruma.basic", True, "capricorn-flanks-empty", mo="Capricorn", ve="Taurus", sa="Leo"),
    case("kemadruma.basic", False, "jupiter-2nd"),
    case("kemadruma.basic", False, "venus-2nd", mo="Capricorn"),  # Venus Aquarius
    # Raman (BVR-5): nothing but the Sun in 1/2/12 from the Moon and nothing but the Moon in
    # kendras from the Lagna.
    case(
        "kemadruma.bvr",
        True,
        "capricorn",
        mo="Capricorn",
        ve="Taurus",
        sa="Leo",
        su=("Taurus", 10.0),
    ),
    # Kendras from Aries: Aries, Cancer, Libra, Capricorn hold only the Moon.
    case(
        "kemadruma.bvr",
        True,
        "taurus-lagna",
        lagna="Taurus",
        mo=("Aries", 25.0),
        ma="Cancer",
        me="Gemini",
        ju="Virgo",
        ve=("Gemini", 25.0),
        sa="Sagittarius",
    ),
    # Moon Aries: Aries holds the Sun (allowed), Taurus Rahu (excluded), Pisces empty.
    # Kendras from Taurus: Taurus (Rahu), Leo, Scorpio (Ketu), Aquarius: no graha.
    case("kemadruma.bvr", False, "sun-in-kendra", mo="Capricorn", ve="Taurus", sa="Leo"),
    case("kemadruma.bvr", False, "base"),
    # Adhi (BPHS-S 37.5, PD 6.42-43): Mercury, Jupiter and Venus all in 6/7/8 from the Moon.
    case(
        "adhi.moon",
        True,
        "virgo-libra-scorpio",
        mo=("Aries", 25.0),
        me="Virgo",
        ju="Libra",
        ve="Scorpio",
    ),
    case("adhi.moon", True, "cap-aq-pisces", ju="Capricorn"),  # Me Pisces, Ve Aquarius (base)
    case("adhi.moon", False, "jupiter-2nd"),
    case("adhi.moon", False, "mercury-outside", ju="Aquarius", me=("Aries", 25.0)),
    case(
        "adhi.strict", True, "one-in-each", mo=("Aries", 25.0), me="Virgo", ju="Libra", ve="Scorpio"
    ),
    case("adhi.strict", True, "cap-aq-pisces", ju="Capricorn"),
    case("adhi.strict", False, "6th-empty", ju="Aquarius"),  # 7th Ju+Ve, 8th Me, 6th empty
    case("adhi.strict", False, "base"),
    case("adhi.lagna", True, "aries", me="Virgo", ju="Libra", ve="Scorpio"),
    case("adhi.lagna", True, "leo", lagna="Leo", ju="Capricorn"),
    case("adhi.lagna", False, "base"),
    case("adhi.lagna", False, "mercury-outside", lagna="Leo", ju="Aquarius", me=("Aries", 25.0)),
    # Raja yoga (R4 §4 #5): kendra lord {1,4,7,10} with trikona lord {1,5,9}, distinct planets.
    case(
        "raja_yoga.conjunction",
        True,
        "4th-and-9th-lords",
        ("Moon", "Jupiter"),
        mo="Cancer",
        ju="Cancer",
    ),
    case(
        "raja_yoga.conjunction",
        True,
        "leo-lagna-10th-5th",
        ("Venus", "Jupiter"),
        lagna="Leo",
        ve=("Virgo", 20.0),
    ),
    # Lagna Leo: Venus lord of 10, Jupiter lord of 5, both in Virgo.
    case("raja_yoga.conjunction", False, "base"),  # no two of Ma/Mo/Ve/Sa/Su/Ju share a sign
    case("raja_yoga.conjunction", False, "moon-mercury", mo="Cancer", me="Cancer"),
    case(
        "raja_yoga.mutual_aspect",
        True,
        "moon-jupiter",
        ("Moon", "Jupiter"),
        mo="Cancer",
        ju="Capricorn",
    ),
    case("raja_yoga.mutual_aspect", True, "base-saturn-mars", ("Saturn", "Mars")),
    # Base: Mars (1st lord) in Gemini and Saturn (10th lord) in Sagittarius aspect mutually.
    case("raja_yoga.mutual_aspect", False, "mars-taurus", ma="Taurus"),
    # Then only one-way aspects among kendra/trikona lords (Saturn->Jupiter, Jupiter->Mars,
    # Mars->Saturn, Mars->Moon) and the Moon-Venus pair, both kendra lords.
    case("raja_yoga.mutual_aspect", False, "saturn-cancer", ma="Taurus", sa="Cancer"),
    case("raja_yoga.exchange", True, "mars-sun", ("Mars", "Sun"), ma=("Leo", 20.0)),
    # Mars (lord 1) in Leo, Sun (lord 5) in Aries.
    case("raja_yoga.exchange", True, "moon-jupiter", ("Moon", "Jupiter"), mo="Pisces", ju="Cancer"),
    case("raja_yoga.exchange", False, "base-jupiter-mercury"),  # 9/12 lord with 3/6 lord
    case("raja_yoga.exchange", False, "moon-venus", mo="Libra", ve="Cancer"),  # two kendra lords
    case("raja_yoga.placement", True, "moon-in-5th"),  # base: Moon (lord 4) in house 5
    case(
        "raja_yoga.placement",
        True,
        "jupiter-in-4th",
        ("Jupiter",),
        su=("Taurus", 10.0),
        mo=("Gemini", 25.0),
        sa="Scorpio",
        ju="Cancer",
    ),
    case(
        "raja_yoga.placement",
        False,
        "aries-none",
        su=("Taurus", 10.0),
        mo=("Gemini", 25.0),
        sa="Scorpio",
    ),
    # Kendra lords Ma/Mo/Ve/Sa in houses 3/3/11/8 (no trikona); trikona lords Ma/Su/Ju in
    # houses 3/2/6 (no kendra).
    case(
        "raja_yoga.placement",
        False,
        "cancer-none",
        lagna="Cancer",
        su="Leo",
        mo="Gemini",
        ma="Virgo",
        me="Leo",
        ju="Taurus",
        ve="Gemini",
        sa="Leo",
        ra="Sagittarius",
    ),
    # Lagna Cancer: kendra lords Mo/Ve/Sa/Ma in 12/12/2/3; trikona lords Mo/Ma/Ju in 12/3/11.
    # Dhana yoga (R4 §4 #6): lords of {1,2,5,9,11}; Aries: Ma, Ve, Su, Ju, Sa.
    case(
        "dhana_yoga.conjunction", True, "venus-saturn", ("Venus", "Saturn"), sa=("Aquarius", 25.0)
    ),
    case("dhana_yoga.conjunction", True, "sun-jupiter", ("Sun", "Jupiter"), ju=("Aries", 25.0)),
    case("dhana_yoga.conjunction", False, "base"),
    case("dhana_yoga.conjunction", False, "moon-venus", mo="Aquarius"),  # Moon owns 4
    case("dhana_yoga.mutual_aspect", True, "base-mars-saturn", ("Mars", "Saturn")),
    case("dhana_yoga.mutual_aspect", True, "sun-venus", ("Sun", "Venus"), ve="Libra", ma="Taurus"),
    case("dhana_yoga.mutual_aspect", False, "mars-taurus", ma="Taurus"),
    case("dhana_yoga.mutual_aspect", False, "sun-moon", ma="Taurus", mo="Libra"),
    case("dhana_yoga.exchange", True, "venus-saturn", ("Venus", "Saturn"), sa=("Taurus", 25.0)),
    case(
        "dhana_yoga.exchange",
        True,
        "sun-jupiter",
        ("Sun", "Jupiter"),
        su=("Pisces", 10.0),
        ju=("Leo", 25.0),
    ),
    case("dhana_yoga.exchange", False, "base-jupiter-mercury"),
    case("dhana_yoga.exchange", False, "mars-moon", ma="Cancer", mo=("Aries", 25.0)),
    # Lakshmi, Raman (BVR-300 #27): 9th lord own/exalted in a kendra or trikona.
    case("lakshmi.bvr", True, "jupiter-cancer", ju="Cancer"),
    case("lakshmi.bvr", True, "jupiter-sagittarius", ju="Sagittarius"),  # house 9, own
    case("lakshmi.bvr", False, "jupiter-pisces-12th", ju="Pisces"),
    case("lakshmi.bvr", False, "base"),
    # Phaladeepika (PD 6.21, 6.24): 9th lord and Venus both own/exalted in kendra/trikona.
    case("lakshmi.pd", True, "aries", ju="Cancer", ve="Libra"),
    case("lakshmi.pd", True, "cancer-lagna", lagna="Cancer", ju="Pisces", ve="Libra"),
    case("lakshmi.pd", False, "venus-aquarius", ju="Cancer"),
    case("lakshmi.pd", False, "jupiter-virgo", ve="Libra"),
    # Parivartana (PD 6.32-34; R4 §4 #14).
    case("parivartana.maha", True, "1-2", ma="Taurus", ve="Aries"),
    case("parivartana.maha", True, "5-9", su=("Sagittarius", 10.0), ju=("Leo", 25.0)),
    case("parivartana.maha", False, "base-6-12"),
    case("parivartana.maha", False, "1-3", me=("Aries", 25.0)),  # Mars Gemini, Mercury Aries
    case("parivartana.khala", True, "1-3", me=("Aries", 25.0)),
    case("parivartana.khala", True, "3-4", me="Cancer", mo="Gemini"),
    case("parivartana.khala", False, "base-6-12"),
    case("parivartana.khala", False, "1-2", ma="Taurus", ve="Aries"),
    case("parivartana.dainya", True, "base-6-12"),
    case("parivartana.dainya", True, "7-8", ju=("Sagittarius", 20.0), ma="Libra", ve="Scorpio"),
    case("parivartana.dainya", False, "1-2", ma="Taurus", ve="Aries", me=("Aries", 25.0)),
    case("parivartana.dainya", False, "3-4", me="Cancer", mo="Gemini"),
    case("parivartana.dusthana_vry", True, "base-6-12"),
    case("parivartana.dusthana_vry", True, "8-12", ma="Pisces", ju="Scorpio", me=("Aries", 25.0)),
    case(
        "parivartana.dusthana_vry", False, "7-8", ju=("Sagittarius", 20.0), ma="Libra", ve="Scorpio"
    ),
    case("parivartana.dusthana_vry", False, "1-2", ma="Taurus", ve="Aries", me=("Aries", 25.0)),
    # Harsha / Sarala / Vimala (PD 6.63/65/69): lord of 6 / 8 / 12 in a dusthana.
    case("harsha.pd", True, "mercury-12th"),  # Aries: 6th lord Mercury in Pisces
    case("harsha.pd", True, "taurus-venus-8th", lagna="Taurus", ve="Sagittarius"),
    case("harsha.pd", False, "mercury-1st", me=("Aries", 25.0)),
    case("harsha.pd", False, "taurus-venus-10th", lagna="Taurus"),
    case("harsha.bvr", True, "mercury-6th", me="Virgo"),
    case("harsha.bvr", True, "taurus-venus-6th", lagna="Taurus", ve="Libra"),
    case("harsha.bvr", False, "mercury-12th"),
    case("harsha.bvr", False, "mercury-3rd", me="Gemini"),
    case("sarala.pd", True, "mars-8th", ma="Scorpio"),
    case("sarala.pd", True, "mars-6th", ma="Virgo"),
    case("sarala.pd", False, "mars-3rd"),
    case("sarala.pd", False, "mars-5th", ma="Leo"),
    case("sarala.bvr", True, "mars-8th", ma="Scorpio"),
    case("sarala.bvr", True, "taurus-jupiter-8th", lagna="Taurus", ju="Sagittarius"),
    case("sarala.bvr", False, "mars-6th", ma="Virgo"),
    case("sarala.bvr", False, "mars-3rd"),
    case("vimala.pd", True, "jupiter-6th"),
    case("vimala.pd", True, "jupiter-12th", ju="Pisces"),
    case("vimala.pd", False, "jupiter-4th", ju="Cancer"),
    case("vimala.pd", False, "jupiter-9th", ju="Sagittarius"),
    case("vimala.bvr", True, "jupiter-12th", ju="Pisces"),
    case("vimala.bvr", True, "taurus-mars-12th", lagna="Taurus", ma="Aries"),
    case("vimala.bvr", False, "jupiter-6th"),
    case("vimala.bvr", False, "jupiter-8th", ju="Scorpio"),
    # Vipareeta Raja, BPHS reading (BPHS-S 39.19-20, 28).
    case(
        "vipareeta_raja.bphs",
        True,
        "mercury-combust-7th",
        ("Mercury", "Mars"),
        ma=("Aries", 20.0),
        me="Libra",
        su=("Libra", 10.0),
    ),
    # 6th lord Mercury in Libra (aspects the Lagna, 7th), combust (5 deg); Lagna lord Mars own.
    case(
        "vipareeta_raja.bphs",
        True,
        "jupiter-great-enemy-7th",
        ("Jupiter", "Mars"),
        ma="Capricorn",
        ju="Libra",
    ),
    # 12th lord Jupiter in Libra (Venus's sign; natural enemy, Venus in the 5th from Libra =
    # temporary enemy -> great enemy), aspects Aries; Mars exalted.
    case("vipareeta_raja.bphs", False, "lagna-lord-weak", me="Libra", su=("Libra", 10.0)),
    case("vipareeta_raja.bphs", False, "mercury-not-afflicted", ma=("Aries", 20.0), me="Libra"),
    # Mercury in Libra: friend of Venus by nature, temporary enemy -> neutral; not combust.
]


@pytest.mark.parametrize(("rule_id", "kwargs", "expected", "who"), CASES)
def test_yoga_cases(rule_id, kwargs, expected, who):
    check(rule_id, kwargs, expected, who)


def test_every_yoga_rule_has_two_positive_and_two_negative_cases():
    counts: dict[str, list[int]] = {}
    for p in MP_CASES + CASES + LAKSHMI_IDS + NB_IDS:
        rid, expected = p.values[0], p.values[2]
        counts.setdefault(rid, [0, 0])[0 if expected else 1] += 1
    yogas = [r.id for r in RULES if r.category.value != "dosha"]
    for rid in yogas:
        assert rid in counts, rid
        assert min(counts[rid]) >= 2, (rid, counts[rid])


# --- Kemadruma cancellations -------------------------------------------------------------


def test_kemadruma_cancellations():
    # Moon Leo, flanks empty; Jupiter in Libra = 7th from the Lagna (kendra) -> the BPHS-S
    # reading cancels; the Moon has no companion.
    (m,) = matches("kemadruma.basic", chart(ju="Libra"))
    assert m.cancelled
    assert m.cancelled_by == ("kemadruma.cancel.kendra_from_lagna_occupied",)
    # Moon Capricorn, Venus Taurus, Saturn Leo: kendras from Aries (Aries: Sun only, Cancer,
    # Libra, Capricorn: Moon only) hold no Mars..Saturn and nothing joins the Moon.
    (m2,) = matches("kemadruma.basic", chart(mo="Capricorn", ve="Taurus", sa="Leo"))
    assert not m2.cancelled and all(x.fired is False for x in m2.modifiers)
    # Mars joins the Moon in Capricorn -> cancelled (conjunction) and the kendra from the
    # Moon (Capricorn itself) is occupied: the PD option fires but is off by default.
    (m3,) = matches("kemadruma.basic", chart(mo="Capricorn", ve="Taurus", sa="Leo", ma="Capricorn"))
    fired = {x.id: (x.fired, x.enabled) for x in m3.modifiers}
    assert fired["kemadruma.cancel.planet_conjunct_moon"] == (True, True)
    assert fired["kemadruma.cancel.kendra_from_moon_occupied"] == (True, False)
    assert m3.cancelled


# --- Raja yoga exclusion BPHS-S 34.15 ----------------------------------------------------


def test_raja_yoga_dusthana_exclusion():
    # Lagna Aries: Moon (4) + Jupiter (9, also 12) conjunct: Jupiter owns the 12th -> cancelled.
    (m,) = [x for x in matches("raja_yoga.conjunction", chart(mo="Cancer", ju="Cancer"))]
    assert m.cancelled and m.cancelled_by == ("raja_yoga.exclude.lord_owns_dusthana",)
    # Lagna Cancer: Venus (4, 11) + Mars (5, 10) conjunct: no dusthana lordship.
    f = chart("Cancer", ve="Libra", ma="Libra")
    found = [
        x
        for x in matches("raja_yoga.conjunction", f)
        if {Body.VENUS, Body.MARS} <= set(x.participants)
    ]
    assert found and not found[0].cancelled


# --- Lakshmi (BPHS) with and without a strength provider -----------------------------------

LAKSHMI_IDS = [
    case("lakshmi.bphs", True, "jupiter-cancer-strong", ju="Cancer"),
    case("lakshmi.bphs", True, "leo-mars-scorpio", lagna="Leo", ma="Scorpio"),
    case("lakshmi.bphs", False, "weak-lagna-lord", ju="Cancer"),
    case("lakshmi.bphs", False, "jupiter-virgo"),
]


@pytest.mark.parametrize(
    ("rule_id", "kwargs", "expected", "who", "strength"),
    [
        # Lagna Aries: 9th lord Jupiter exalted in house 4; Mars (Lagna lord) ratio 1.2.
        (*LAKSHMI_IDS[0].values, {Body.MARS: 1.2}),
        # Lagna Leo: 9th lord Mars in Scorpio (own, house 4); Sun ratio exactly 1.0 (>= 1).
        (*LAKSHMI_IDS[1].values, {Body.SUN: 1.0}),
        # Same as the first, but Mars ratio 0.9 < 1.
        (*LAKSHMI_IDS[2].values, {Body.MARS: 0.9}),
        # Jupiter in Virgo (house 6): fails before strength matters.
        (*LAKSHMI_IDS[3].values, {Body.MARS: 2.0}),
    ],
)
def test_lakshmi_bphs(rule_id, kwargs, expected, who, strength):
    check(rule_id, kwargs, expected, who, strength)


def test_lakshmi_bphs_without_strength_is_not_evaluated():
    (m,) = evaluate_rule(RULES.get("lakshmi.bphs"), chart(ju="Cancer"))
    assert m.status is MatchStatus.NOT_EVALUATED and not m.matched
    assert any("Shadbala" in s for s in m.not_evaluated)
    (n,) = evaluate_rule(RULES.get("lakshmi.bphs"), chart())
    assert n.status is MatchStatus.NO_MATCH  # a False condition beats an unknown one


# --- Neecha Bhanga (PD 7.26-30; modern list) ---------------------------------------------
# Mercury is moved to Aries 25 (not debilitated, 15 deg from the Sun: not combust) so only
# the planet under test is debilitated unless stated.

NB_IDS = [
    # PD 7.26: Sun debilitated in Libra; dispositor Venus in Aquarius = kendra (7th) from the
    # Moon in Leo.
    case(
        "neecha_bhanga.pd_7_26",
        True,
        "sun-venus-kendra-moon",
        ("Sun",),
        su="Libra",
        me=("Aries", 25.0),
    ),
    # Jupiter debilitated in Capricorn; dispositor Saturn in Libra = house 7.
    case(
        "neecha_bhanga.pd_7_26",
        True,
        "jupiter-saturn-7th",
        ("Jupiter",),
        ju="Capricorn",
        sa="Libra",
        me=("Aries", 25.0),
    ),
    # Venus Gemini (3rd; 11th from Moon), Mars Virgo (6th; 2nd from Moon): no kendra.
    case(
        "neecha_bhanga.pd_7_26",
        False,
        "sun-no-kendra",
        ("Sun",),
        su="Libra",
        ve="Gemini",
        ma="Virgo",
        me=("Aries", 25.0),
    ),
    # Saturn Sagittarius (9th; 5th from Moon); exaltation lord Moon in Leo (5th); the Moon is
    # not counted from itself.
    case(
        "neecha_bhanga.pd_7_26",
        False,
        "jupiter-moon-not-from-itself",
        ("Jupiter",),
        ju="Capricorn",
        me=("Aries", 25.0),
    ),
    # PD 7.27: dispositor and exaltation lord in mutual kendras.
    case(
        "neecha_bhanga.pd_7_27",
        True,
        "venus-mars",
        ("Sun",),
        su="Libra",
        ma="Taurus",
        me=("Aries", 25.0),
    ),  # Taurus -> Aquarius is the 10th
    case(
        "neecha_bhanga.pd_7_27",
        True,
        "saturn-moon",
        ("Jupiter",),
        ju="Capricorn",
        mo="Pisces",
        me=("Aries", 25.0),
    ),  # Sagittarius -> Pisces is the 4th
    case(
        "neecha_bhanga.pd_7_27", False, "venus-mars-9th", ("Sun",), su="Libra", me=("Aries", 25.0)
    ),  # Gemini -> Aquarius is the 9th
    case(
        "neecha_bhanga.pd_7_27",
        False,
        "saturn-moon-9th",
        ("Jupiter",),
        ju="Capricorn",
        me=("Aries", 25.0),
    ),  # Sagittarius -> Leo is the 9th
    # PD 7.28: debilitated planet aspected by its dispositor.
    case(
        "neecha_bhanga.pd_7_28",
        True,
        "sun-venus-7th",
        ("Sun",),
        su="Libra",
        ve=("Aries", 25.0),
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.pd_7_28",
        True,
        "mars-moon-7th",
        ("Mars",),
        ma="Cancer",
        mo="Capricorn",
        me=("Aries", 25.0),
    ),
    case("neecha_bhanga.pd_7_28", False, "venus-5th", ("Sun",), su="Libra", me=("Aries", 25.0)),
    case("neecha_bhanga.pd_7_28", False, "moon-2nd", ("Mars",), ma="Cancer", me=("Aries", 25.0)),
    # PD 7.30 (secondary reading): planet exalted in the debilitation sign, in a kendra.
    case(
        "neecha_bhanga.pd_7_30",
        True,
        "sun-saturn-10th",
        ("Sun",),
        su="Libra",
        sa="Capricorn",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.pd_7_30",
        True,
        "jupiter-mars-1st",
        ("Jupiter",),
        ju="Capricorn",
        ma="Aries",
        me=("Aries", 25.0),
    ),
    case("neecha_bhanga.pd_7_30", False, "saturn-9th", ("Sun",), su="Libra", me=("Aries", 25.0)),
    case(
        "neecha_bhanga.pd_7_30",
        False,
        "moon-scorpio-none-exalted",
        ("Moon",),
        mo="Scorpio",
        me=("Aries", 25.0),
    ),
    # Modern conditions (tradition "modern", off by default).
    case(
        "neecha_bhanga.modern_exchange",
        True,
        "sun-venus",
        ("Sun",),
        su="Libra",
        ve="Leo",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_exchange",
        True,
        "saturn-mars",
        ("Saturn",),
        sa=("Aries", 25.0),
        ma="Aquarius",
        me=("Taurus", 5.0),
    ),
    case(
        "neecha_bhanga.modern_exchange",
        False,
        "sun-venus-aquarius",
        ("Sun",),
        su="Libra",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_exchange",
        False,
        "saturn-mars-gemini",
        ("Saturn",),
        sa=("Aries", 25.0),
        me=("Taurus", 5.0),
    ),
    case(
        "neecha_bhanga.modern_conjunct_exalted_planet",
        True,
        "sun-saturn",
        ("Sun",),
        su=("Libra", 10.0),
        sa=("Libra", 20.0),
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_conjunct_exalted_planet",
        True,
        "venus-mercury",
        ("Venus",),
        ve="Virgo",
        me=("Virgo", 25.0),
    ),
    case(
        "neecha_bhanga.modern_conjunct_exalted_planet",
        False,
        "sun-alone",
        ("Sun",),
        su="Libra",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_conjunct_exalted_planet",
        False,
        "moon-scorpio-mars",
        ("Moon",),
        mo="Scorpio",
        ma="Scorpio",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_conjunct_lord",
        True,
        "sun-venus",
        ("Sun",),
        su=("Libra", 10.0),
        ve=("Libra", 20.0),
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_conjunct_lord",
        True,
        "sun-mars",
        ("Sun",),
        su=("Libra", 10.0),
        ma=("Libra", 20.0),
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_conjunct_lord",
        False,
        "sun-alone",
        ("Sun",),
        su="Libra",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_conjunct_lord",
        False,
        "moon-scorpio",
        ("Moon",),
        mo="Scorpio",
        ve="Taurus",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_mutual_aspect_debilitated",
        True,
        "sun-saturn",
        ("Sun",),
        su="Libra",
        sa=("Aries", 25.0),
        me=("Taurus", 5.0),
    ),
    case(
        "neecha_bhanga.modern_mutual_aspect_debilitated",
        True,
        "jupiter-mars",
        ("Jupiter",),
        ju="Capricorn",
        ma="Cancer",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_mutual_aspect_debilitated",
        False,
        "only-sun",
        ("Sun",),
        su="Libra",
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_mutual_aspect_debilitated",
        False,
        "sun-moon-2nd",
        ("Sun",),
        su="Libra",
        mo="Scorpio",
        me=("Aries", 25.0),
    ),
    # Navamsa (BPHS D9): Libra is movable, so its navamsas start from Libra; part 6
    # (20 - 23.33 deg) is Aries, the Sun's exaltation.  Virgo is dual: navamsas start from the
    # 5th sign, Capricorn; part 2 (6.67 - 10 deg) is Pisces, Venus's exaltation.
    case(
        "neecha_bhanga.modern_navamsa_exalted",
        True,
        "sun-libra-21",
        ("Sun",),
        su=("Libra", 21.0),
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_navamsa_exalted",
        True,
        "venus-virgo-8",
        ("Venus",),
        ve=("Virgo", 8.0),
        me=("Aries", 25.0),
    ),
    case(
        "neecha_bhanga.modern_navamsa_exalted",
        False,
        "sun-libra-15",
        ("Sun",),
        su=("Libra", 15.0),
        me=("Aries", 25.0),
    ),  # part 4 = Aquarius
    case(
        "neecha_bhanga.modern_navamsa_exalted",
        False,
        "venus-virgo-2",
        ("Venus",),
        ve=("Virgo", 2.0),
        me=("Aries", 25.0),
    ),  # part 0 = Capricorn
    case(
        "neecha_bhanga.modern_retrograde",
        True,
        "saturn",
        ("Saturn",),
        sa=("Aries", 25.0),
        me=("Taurus", 5.0),
        retro=("sa",),
    ),
    case("neecha_bhanga.modern_retrograde", True, "mercury", ("Mercury",), retro=("me",)),
    case(
        "neecha_bhanga.modern_retrograde",
        False,
        "saturn-direct",
        ("Saturn",),
        sa=("Aries", 25.0),
        me=("Taurus", 5.0),
    ),
    case("neecha_bhanga.modern_retrograde", False, "sun", ("Sun",), su="Libra", me=("Aries", 25.0)),
]


@pytest.mark.parametrize(("rule_id", "kwargs", "expected", "who"), NB_IDS)
def test_neecha_bhanga(rule_id, kwargs, expected, who):
    check(rule_id, kwargs, expected, who)


def test_navamsa_hand_derivation_agrees_with_vargas():
    assert varga_position(180.0 + 21.0, 9)[0] == SIGN["Aries"]
    assert varga_position(150.0 + 8.0, 9)[0] == SIGN["Pisces"]
    assert varga_position(180.0 + 15.0, 9)[0] == SIGN["Aquarius"]
    assert varga_position(150.0 + 2.0, 9)[0] == SIGN["Capricorn"]


def test_neecha_bhanga_needs_debilitation_and_reports_strengthening():
    # No debilitated planet in this chart (Mercury moved out of Pisces): no instance at all.
    f = chart(me=("Aries", 25.0))
    for r in RULES:
        if r.family == "neecha_bhanga":
            assert evaluate_rule(r, f) == ()
    # PD 7.28 "foremost king": Sun debilitated in Libra (house 7, not a dusthana).
    (m,) = matches("neecha_bhanga.pd_7_28", chart(su="Libra", ve=("Aries", 25.0),
                                                   me=("Aries", 25.0)))  # fmt: skip
    assert m.modifiers[0].fired is True and m.modifiers[0].effect.value == "strengthens"
    assert m.bindings == ({"P": "Sun"},) and m.participants == (Body.SUN, Body.VENUS)


# --- real-date integration -------------------------------------------------------------------


def _chart(dt, lat=13.0827, lon=80.2707):
    try:
        return rasi_chart(BirthData(dt, lat, lon, "Asia/Kolkata"))
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


def test_hamsa_real_date():
    # Jupiter was in sidereal (Lahiri) Cancer, its exaltation sign, from mid-2014 to mid-2015,
    # and the Sun enters sidereal Capricorn (Thai 1) on 14-15 January, so a Chennai chart soon
    # after sunrise on 15 Jan 2015 has a Capricorn Lagna with Jupiter in the 7th: Hamsa.
    c = _chart(datetime(2015, 1, 15, 6, 45))
    assert SIGNS[c.lagna.sign_index] == "Capricorn"
    assert SIGNS[c.grahas[Body.JUPITER].sidereal.sign_index] == "Cancer"
    rep = find_yogas(c)
    (m,) = rep.get("hamsa.lagna")
    assert m.participants == (Body.JUPITER,) and m.houses == (7,)


def test_sasa_real_date():
    # Saturn was in sidereal Libra (exaltation) from Nov 2011 to Nov 2014; the Sun enters
    # sidereal Aries (Chithirai 1) on 14 April.  At 06:30 IST on 20 Apr 2013 in Chennai the
    # Lagna is Aries, so Saturn is in the 7th: Sasa.
    c = _chart(datetime(2013, 4, 20, 6, 30))
    assert SIGNS[c.lagna.sign_index] == "Aries"
    assert SIGNS[c.grahas[Body.SATURN].sidereal.sign_index] == "Libra"
    assert find_yogas(c).get("sasa.lagna")


@pytest.mark.parametrize(
    "dt",
    [datetime(1990, 7, 15, 10, 30), datetime(2000, 1, 1, 5, 30), datetime(2024, 3, 9, 18, 0)],
)
def test_real_charts_agree_with_hand_arithmetic(dt):
    # Independent arithmetic on the chart's own signs: simple Gaja Kesari iff Jupiter is
    # 0/3/6/9 signs from the Moon; Kuja dosha (Lagna) iff Mars is in house 2/4/7/8/12.
    c = _chart(dt)
    s = {b: g.sidereal.sign_index for b, g in c.grahas.items()}
    rep = find_yogas(chart_facts(c), "all")
    gk = (s[Body.JUPITER] - s[Body.MOON]) % 3 == 0
    assert bool(rep.get("gaja_kesari.simple")) is gk
    mars_house = (s[Body.MARS] - c.lagna.sign_index) % 12 + 1
    assert bool(rep.get("kuja_dosha.lagna")) is (mars_house in (2, 4, 7, 8, 12))
    for m in rep:
        assert m.explanation and m.source
