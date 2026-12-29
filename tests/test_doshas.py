"""Doshas: Kuja (Sevvai), Kala Sarpa, Pitru, with two positive and two negative charts each.

All doshas are later or popular traditions (docs/research/04_strength_ashtakavarga_yogas.md
§4 "Doshas"); defaults per docs/10_formula_references.md rows 26-27.  Charts are synthetic
(BASE plus overrides) and the comment gives the reasoning.
"""

from __future__ import annotations

import pytest

from quick_astro_engine.constants import SIGNS, Body
from quick_astro_engine.rules import (
    Category,
    RuleProfile,
    Tradition,
    default_rules,
    evaluate_rule,
    facts_from_signs,
    find_yogas,
)

RULES = default_rules()
SIGN = {n: i for i, n in enumerate(SIGNS)}
KEYS = {
    "su": Body.SUN, "mo": Body.MOON, "ma": Body.MARS, "me": Body.MERCURY,
    "ju": Body.JUPITER, "ve": Body.VENUS, "sa": Body.SATURN, "ra": Body.RAHU,
}  # fmt: skip

#: Base chart, Lagna Aries: Sun Aries 10 [1], Moon Leo [5], Mars Gemini [3],
#: Mercury Pisces 20 [12], Jupiter Virgo [6], Venus Aquarius [11], Saturn Sagittarius [9],
#: Rahu Taurus [2], Ketu Scorpio [8].  Unspecified degrees are 15.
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


def matches(rule_id, facts, profile=None):
    return [m for m in evaluate_rule(RULES.get(rule_id), facts, profile) if m.matched]


def case(rule_id, expected, why, **kwargs):
    return pytest.param(rule_id, kwargs, expected, id=f"{rule_id}-{why}")


#: Kala Sarpa test chart: Rahu Aries (Ketu Libra); Sun, Mercury Taurus; Moon, Venus Gemini;
#: Mars Cancer; Jupiter Leo; Saturn Virgo: every graha in houses 2-6 counted from Rahu.
KS1 = {"ra": "Aries", "su": "Taurus", "mo": "Gemini", "ma": "Cancer", "me": "Taurus",
       "ju": "Leo", "ve": "Gemini", "sa": "Virgo"}  # fmt: skip
#: The same pattern shifted to Leo..Aquarius: Rahu Leo (Ketu Aquarius).
KS2 = {"ra": "Leo", "su": "Virgo", "mo": "Libra", "ma": "Scorpio", "me": "Virgo",
       "ju": "Sagittarius", "ve": "Libra", "sa": "Capricorn"}  # fmt: skip

CASES = [
    # Kuja dosha, default (docs/10 row 26): Mars in 2, 4, 7, 8, 12 from the Lagna.
    case("kuja_dosha.lagna", True, "7th", ma="Libra"),
    case("kuja_dosha.lagna", True, "2nd", ma="Taurus"),
    case("kuja_dosha.lagna", False, "3rd"),  # base: Mars Gemini
    case("kuja_dosha.lagna", False, "1st-not-in-default-set", ma="Aries"),
    # From the Moon (Leo).
    case("kuja_dosha.moon", True, "8th", ma="Pisces"),
    case("kuja_dosha.moon", True, "2nd", ma="Virgo"),
    case("kuja_dosha.moon", False, "11th"),  # Gemini from Leo
    case("kuja_dosha.moon", False, "1st", ma="Leo"),
    # From Venus (Aquarius).
    case("kuja_dosha.venus", True, "4th", ma="Taurus"),
    case("kuja_dosha.venus", True, "12th", ma="Capricorn"),
    case("kuja_dosha.venus", False, "5th"),  # Gemini from Aquarius
    case("kuja_dosha.venus", False, "1st", ma="Aquarius"),
    # Variants: {1,2,4,7,8,12} and {1,4,7,8,12} from the Lagna, {1,4,7,8,12} from the Moon.
    case("kuja_dosha.lagna_with_first", True, "1st", ma="Aries"),
    case("kuja_dosha.lagna_with_first", True, "2nd", ma="Taurus"),
    case("kuja_dosha.lagna_with_first", False, "3rd"),
    case("kuja_dosha.lagna_with_first", False, "5th", ma="Leo"),
    case("kuja_dosha.lagna_first_not_second", True, "1st", ma="Aries"),
    case("kuja_dosha.lagna_first_not_second", True, "8th", ma="Scorpio"),
    case("kuja_dosha.lagna_first_not_second", False, "2nd-dropped", ma="Taurus"),
    case("kuja_dosha.lagna_first_not_second", False, "3rd"),
    case("kuja_dosha.moon_first_not_second", True, "1st", ma="Leo"),
    case("kuja_dosha.moon_first_not_second", True, "4th", ma="Scorpio"),
    case("kuja_dosha.moon_first_not_second", False, "2nd-dropped", ma="Virgo"),
    case("kuja_dosha.moon_first_not_second", False, "11th"),
    # Kala Sarpa, by sign (later tradition; Rahu -> Ketu = houses 1-7 counted from Rahu).
    case("kala_sarpa.rahu_to_ketu", True, "ks1", **KS1),
    case("kala_sarpa.rahu_to_ketu", True, "ks2", **KS2),
    case("kala_sarpa.rahu_to_ketu", False, "saturn-8th-from-rahu", **{**KS1, "sa": "Scorpio"}),
    case("kala_sarpa.rahu_to_ketu", False, "base"),  # Sun in Aries = 12th from Rahu (Taurus)
    # Ketu -> Rahu: the same planets with the nodes swapped.
    case("kala_sarpa.ketu_to_rahu", True, "ks1-swapped", **{**KS1, "ra": "Libra"}),
    case("kala_sarpa.ketu_to_rahu", True, "ks2-swapped", **{**KS2, "ra": "Aquarius"}),
    case("kala_sarpa.ketu_to_rahu", False, "ks1", **KS1),  # Taurus..Virgo = 8..12 from Ketu
    case("kala_sarpa.ketu_to_rahu", False, "saturn-out", **{**KS1, "ra": "Libra", "sa": "Scorpio"}),
    # Strict, by longitude: every graha inside a half-circle between the nodes.
    case("kala_sarpa.longitude", True, "ks1", **KS1),  # Rahu 15, Ketu 195, grahas 45..165
    case("kala_sarpa.longitude", True, "ks1-swapped", **{**KS1, "ra": "Libra"}),
    # Sun at Aries 5 is in Rahu's sign but 10 deg behind Rahu: outside the arc.
    case("kala_sarpa.longitude", False, "sun-behind-rahu", **{**KS1, "su": ("Aries", 5.0)}),
    case("kala_sarpa.longitude", False, "base"),
    # Partial: exactly six of the seven inside one arc.
    case("kala_sarpa.partial", True, "saturn-out", **{**KS1, "sa": "Scorpio"}),
    case(
        "kala_sarpa.partial", True, "saturn-out-swapped", **{**KS1, "ra": "Libra", "sa": "Scorpio"}
    ),
    case("kala_sarpa.partial", False, "all-seven-inside", **KS1),
    case("kala_sarpa.partial", False, "base"),  # 3 inside from Rahu, 4 from Ketu
    # Pitru dosha (popular-modern, off by default): each listed condition.
    case("pitru_dosha.ninth_house", True, "sun-9th", su="Sagittarius"),
    case("pitru_dosha.ninth_house", True, "rahu-9th", ra="Sagittarius"),
    case("pitru_dosha.ninth_house", False, "base-saturn-9th"),
    case("pitru_dosha.ninth_house", False, "ketu-9th", ra="Gemini"),
    case("pitru_dosha.ketu_fourth", True, "aries", ra="Capricorn"),  # Ketu Cancer
    case("pitru_dosha.ketu_fourth", True, "leo", lagna="Leo"),  # Ketu Scorpio = 4th from Leo
    case("pitru_dosha.ketu_fourth", False, "base-8th"),
    case("pitru_dosha.ketu_fourth", False, "10th", ra="Cancer"),
    case("pitru_dosha.luminary_node", True, "sun-rahu", su=("Taurus", 10.0)),
    case("pitru_dosha.luminary_node", True, "moon-ketu", mo="Scorpio"),
    case("pitru_dosha.luminary_node", False, "base"),
    case("pitru_dosha.luminary_node", False, "sun-gemini", su="Gemini"),
]


@pytest.mark.parametrize(("rule_id", "kwargs", "expected"), CASES)
def test_dosha_cases(rule_id, kwargs, expected):
    found = matches(rule_id, chart(**kwargs))
    assert bool(found) is expected, [m.explanation for m in found]


def test_every_dosha_rule_has_two_positive_and_two_negative_cases():
    counts: dict[str, list[int]] = {}
    for p in CASES:
        rid, expected = p.values[0], p.values[2]
        counts.setdefault(rid, [0, 0])[0 if expected else 1] += 1
    for r in RULES:
        if r.category is Category.DOSHA:
            assert min(counts.get(r.id, [0, 0])) >= 2, r.id


def test_kala_sarpa_type_names():
    # Named by Rahu's house from the Lagna (R4 §4 Doshas): 1 Ananta, 5 Padma, 7 Takshaka,
    # 11 Vishadhar.
    (m,) = matches("kala_sarpa.rahu_to_ketu", chart(**KS1))
    assert "Ananta" in m.name and m.houses == (1, 7)
    (m,) = matches("kala_sarpa.rahu_to_ketu", chart(**KS2))
    assert "Padma" in m.name
    (m,) = matches("kala_sarpa.ketu_to_rahu", chart(**{**KS1, "ra": "Libra"}))
    assert "Takshaka" in m.name
    (m,) = matches("kala_sarpa.ketu_to_rahu", chart(**{**KS2, "ra": "Aquarius"}))
    assert "Vishadhar" in m.name
    assert m.tradition is Tradition.LATER


def test_kuja_default_reports_three_references_separately():
    # Mars Taurus: 2nd from the Lagna (Aries), 10th from the Moon (Leo), 4th from Venus
    # (Aquarius): two separate default matches, none from the Moon.
    rep = find_yogas(chart(ma="Taurus"))
    kuja = [m.rule_id for m in rep if m.family == "kuja_dosha"]
    assert kuja == ["kuja_dosha.lagna", "kuja_dosha.venus"]
    assert all(
        m.tradition is Tradition.LATER and not m.cancelled for m in rep if m.family == "kuja_dosha"
    )


def test_pitru_off_by_default_on_in_all_profile():
    f = chart(su="Sagittarius")
    assert not find_yogas(f).get("pitru_dosha.ninth_house")
    (m,) = find_yogas(f, "all").get("pitru_dosha.ninth_house")
    assert m.tradition is Tradition.POPULAR_MODERN and m.unverified


# --- Kuja dosha cancellations (Raman per PyJHora, all UNVERIFIED; reported, not applied) -----

KUJA_CANCEL = [
    # (modifier, chart for the fired case, chart for the not-fired case); Mars must be in a
    # dosha house from the Lagna in both so that the Kuja rule matches.
    ("mars_in_leo_or_aquarius", {"lagna": "Leo", "ma": "Aquarius"}, {"ma": "Taurus"}),
    # Lagna Leo: Aquarius is the 7th.  Not fired: Mars in Taurus.
    ("house2_gemini_virgo", {"lagna": "Taurus", "ma": "Gemini"}, {"ma": "Taurus"}),
    ("house4_aries_scorpio", {"lagna": "Capricorn", "ma": "Aries"}, {"ma": "Cancer"}),
    ("house7_cancer_capricorn", {"lagna": "Capricorn", "ma": "Cancer"}, {"ma": "Libra"}),
    ("house8_sagittarius_pisces", {"lagna": "Taurus", "ma": "Sagittarius"}, {"ma": "Scorpio"}),
    ("house12_taurus_libra", {"lagna": "Gemini", "ma": "Taurus"}, {"ma": "Pisces"}),
    # Mars Taurus receives Jupiter's 9th aspect from Virgo.  Mars Libra: Jupiter (Virgo) and
    # Saturn (Sagittarius) neither join nor aspect it.
    ("jupiter_or_saturn_influence", {"ma": "Taurus"}, {"ma": "Libra"}),
    ("mars_retrograde", {"ma": "Libra", "retro": ("ma",)}, {"ma": "Libra"}),
    ("mars_combust", {"ma": ("Libra", 10.0), "su": ("Libra", 15.0)}, {"ma": "Libra"}),
    # Lagna Scorpio, Mars in Sagittarius (2nd): Mars rules the Lagna.  Lagna Taurus: Venus.
    (
        "mars_lagna_lord",
        {"lagna": "Scorpio", "ma": "Sagittarius"},
        {"lagna": "Taurus", "ma": "Gemini"},
    ),
    ("cancer_or_leo_lagna", {"lagna": "Leo", "ma": "Virgo"}, {"ma": "Taurus"}),
    # Mars Scorpio: own sign.  Mars Taurus: Venus's sign, natural relation neutral.
    ("mars_own_exalted_or_friend", {"ma": "Scorpio"}, {"ma": "Taurus"}),
    ("mars_movable_sign", {"ma": "Libra"}, {"ma": "Taurus"}),
    ("mars_conjunct_jupiter_or_venus", {"ma": "Taurus", "ve": ("Taurus", 20.0)}, {"ma": "Taurus"}),
    ("jupiter_or_venus_in_lagna", {"ma": "Taurus", "ju": ("Aries", 25.0)}, {"ma": "Taurus"}),
]


@pytest.mark.parametrize(("mod", "fired", "quiet"), KUJA_CANCEL, ids=[k[0] for k in KUJA_CANCEL])
def test_kuja_cancellations(mod, fired, quiet):
    mid = f"kuja_dosha.cancel.{mod}"
    for kwargs, expected in ((fired, True), (quiet, False)):
        (m,) = matches("kuja_dosha.lagna", chart(**kwargs))
        r = next(x for x in m.modifiers if x.id == mid)
        assert r.fired is expected, (mod, kwargs, r.explanation)
        assert r.enabled is False and not m.cancelled  # reported only, by default
    # Enabling exactly this modifier cancels the fired case.
    prof = RuleProfile("one", enable_modifiers=(mid,))
    (m,) = matches("kuja_dosha.lagna", chart(**fired), prof)
    assert m.cancelled and m.cancelled_by == (mid,)


def test_kuja_cancellation_set_is_complete():
    ids = {m.id.rsplit(".", 1)[1] for m in RULES.get("kuja_dosha.lagna").modifiers}
    assert ids == {k[0] for k in KUJA_CANCEL}
    for rid in ("kuja_dosha.moon", "kuja_dosha.venus"):
        assert len(RULES.get(rid).modifiers) == len(KUJA_CANCEL)


def test_house_sign_cancellation_counts_from_the_rule_reference():
    # From the Moon (Leo): Mars in Virgo is the 2nd from the Moon, in Virgo -> fires for the
    # Moon rule; from the Lagna (Aries) Virgo is the 6th, so the Lagna rule does not match.
    f = chart(ma="Virgo")
    (m,) = matches("kuja_dosha.moon", f)
    r = next(x for x in m.modifiers if x.id == "kuja_dosha.cancel.house2_gemini_virgo")
    assert r.fired is True
    assert matches("kuja_dosha.lagna", f) == []
