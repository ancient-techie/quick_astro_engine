"""Rules engine: rule files, schema validation, predicates, profiles, invariants.

Rule definitions: docs/research/04_strength_ashtakavarga_yogas.md §4-5;
defaults: docs/10_formula_references.md rows 25-27.  Synthetic charts are built
with :func:`facts_from_signs` so expected values follow from the placements by
hand (reasoning in comments).
"""

from __future__ import annotations

import copy
import json
import random
from datetime import datetime
from pathlib import Path

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.chart.status import ConjunctionMode, ConjunctionOptions
from quick_astro_engine.constants import NAVAGRAHA, SIGNS
from quick_astro_engine.rules import (
    NAMED_SETS,
    PROFILES,
    SPECS,
    Category,
    ChartFacts,
    Effect,
    FactsOptions,
    MatchStatus,
    MercuryNature,
    RuleProfile,
    RuleSchemaError,
    Tradition,
    chart_facts,
    default_rules,
    evaluate_rule,
    facts_from_positions,
    facts_from_signs,
    find_yogas,
    load_rules,
    parse_rule,
    parse_rule_file,
)
from quick_astro_engine.rules.predicates import Context, evaluate, support, validate_predicate

DATA = Path(__file__).resolve().parents[1] / "src" / "quick_astro_engine" / "rules" / "data"
RULES = default_rules()
Su, Mo, Ma, Me, Ju, Ve, Sa, Ra, Ke = NAVAGRAHA
SIGN = {n: i for i, n in enumerate(SIGNS)}
KEYS = {"su": Su, "mo": Mo, "ma": Ma, "me": Me, "ju": Ju, "ve": Ve, "sa": Sa, "ra": Ra}

#: Base synthetic chart, Lagna Aries (houses in brackets):
#: Sun Aries 10 [1], Moon Leo 15 [5] (elongation 125 deg: waxing), Mars Gemini [3],
#: Mercury Pisces 20 [12] (20 deg from the Sun: not combust), Jupiter Virgo [6],
#: Venus Aquarius [11], Saturn Sagittarius [9], Rahu Taurus [2], Ketu Scorpio [8].
BASE = {
    "su": ("Aries", 10.0),
    "mo": "Leo",
    "ma": "Gemini",
    "me": ("Pisces", 20.0),
    "ju": "Virgo",
    "ve": "Aquarius",
    "sa": "Sagittarius",
    "ra": "Taurus",
}


def chart(lagna: str = "Aries", retro: tuple[str, ...] = (), options=None, **over) -> ChartFacts:
    pos = {**BASE, **over}
    signs = {}
    for k, v in pos.items():
        name, deg = (v, 15.0) if isinstance(v, str) else v
        signs[KEYS[k]] = (SIGN[name], deg)
    return facts_from_signs(SIGN[lagna], signs, {KEYS[k]: True for k in retro}, options)


def ev(node: dict, facts: ChartFacts, **bindings):
    validate_predicate(node, frozenset(bindings))
    return evaluate(node, Context(facts, bindings))


# --- rule files -----------------------------------------------------------------


def test_every_rule_file_parses_and_every_rule_has_a_source():
    files = sorted(DATA.glob("*.json"))
    assert len(files) == 8
    total = 0
    for f in files:
        rules = parse_rule_file(json.loads(f.read_text(encoding="utf-8")), f.name)
        total += len(rules)
        for r in rules:
            assert r.sources and all(s.citation.strip() for s in r.sources), r.id
            for m in r.modifiers:
                assert m.sources and all(s.citation.strip() for s in m.sources), m.id
    assert total == len(RULES) == 75


def test_rule_ids_unique_and_families_consistent():
    ids = RULES.ids
    assert len(set(ids)) == len(ids)
    for r in RULES:
        assert r.id.startswith(r.family + "."), r.id
        assert r.reference.startswith("docs/research/04"), r.id


def test_unverified_flags_carried_over():
    # Sources marked UNVERIFIED in the research note keep that flag in the data.
    def flagged(rule_id):
        r = RULES.get(rule_id)
        return bool(r.unverified) or any("UNVERIFIED" in (s.status or "") for s in r.sources)

    for rid in (
        "chandra_mangala.conjunction",  # R4 §7 #12
        "budha_aditya.conjunction",  # R4 §7 #12
        "dhana_yoga.conjunction",  # R4 §7 #15
        "harsha.pd",  # R4 §7 #13
        "neecha_bhanga.pd_7_30",  # R4 §7 #14
        "neecha_bhanga.modern_retrograde",
        "adhi.moon",  # R4 §7 #16
        "kuja_dosha.lagna",  # R4 §7 #19
        "kala_sarpa.rahu_to_ketu",  # R4 §7 #18
        "pitru_dosha.ninth_house",  # R4 §7 #20
        "sunapha.bphs",  # 31-combination count, R4 §4 header
    ):
        assert flagged(rid), rid
    m = RULES.get("ruchaka.lagna").modifiers[0]
    assert m.unverified and m.default is False  # V3 cancellation, R4 §7 #17


def test_default_selection_matches_docs10():
    default = {r.id for r in RULES if r.default}
    # Row 25: Mahapurusha from the Lagna only.
    assert {"ruchaka.lagna", "sasa.lagna"} <= default
    assert not {r for r in default if r.endswith(".moon") and r.split(".")[0] in
                ("ruchaka", "bhadra", "hamsa", "malavya", "sasa")}  # fmt: skip
    # Row 26: Kuja dosha {2,4,7,8,12} from the Lagna; Moon and Venus reported separately.
    assert {"kuja_dosha.lagna", "kuja_dosha.moon", "kuja_dosha.venus"} <= default
    assert "kuja_dosha.lagna_with_first" not in default
    # Row 27: Kala Sarpa reported, tagged later tradition.
    ks = [RULES.get("kala_sarpa.rahu_to_ketu"), RULES.get("kala_sarpa.ketu_to_rahu")]
    assert all(r.default and r.tradition is Tradition.LATER for r in ks)
    # Pitru dosha shipped but disabled (research note: "Do not ship by default").
    assert all(
        not r.default and r.tradition is Tradition.POPULAR_MODERN
        for r in RULES
        if r.family == "pitru_dosha"
    )
    # Every dosha is non-classical.
    assert all(
        r.tradition is not Tradition.CLASSICAL for r in RULES if r.category is Category.DOSHA
    )


def test_required_families_present():
    fams = {r.family for r in RULES}
    for f in (
        "ruchaka", "bhadra", "hamsa", "malavya", "sasa", "gaja_kesari", "chandra_mangala",
        "budha_aditya", "raja_yoga", "dhana_yoga", "harsha", "sarala", "vimala",
        "neecha_bhanga", "kemadruma", "sunapha", "anapha", "durudhara", "adhi", "lakshmi",
        "parivartana", "kuja_dosha", "kala_sarpa", "pitru_dosha",
    ):  # fmt: skip
        assert f in fams, f


# --- schema validation ------------------------------------------------------------


def _good_rule() -> dict:
    return {
        "id": "test.rule",
        "family": "test",
        "name": "Test",
        "category": "chandra",
        "nature": "auspicious",
        "variant": "v",
        "tradition": "classical",
        "default": True,
        "sources": [{"citation": "BPHS-S 1.1"}],
        "participants": ["Moon"],
        "when": {"in_house": {"planet": "Jupiter", "houses": "kendra", "from": "Moon"}},
    }


def test_good_rule_parses():
    r = parse_rule(_good_rule())
    assert r.id == "test.rule" and r.source == "BPHS-S 1.1"


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda r: r.pop("sources"), "missing keys"),
        (lambda r: r.update(sources=[]), "at least one source"),
        (lambda r: r.update(sources=[{"citation": " "}]), "non-empty string"),
        (lambda r: r.update(category="nabhasaa"), "is not one of"),
        (lambda r: r.update(tradition="ancient"), "is not one of"),
        (lambda r: r.update(id="Bad Id"), "must match"),
        (lambda r: r.update(extra=1), "unknown keys"),
        (lambda r: r.update(default="yes"), "true/false"),
        (lambda r: r.update(when={"in_houses": {}}), "unknown operator"),
        (lambda r: r.update(when={"in_house": {"planet": "Jupiter"}}), "missing argument"),
        (
            lambda r: r.update(when={"in_house": {"planet": "Pluto", "houses": [1]}}),
            "unknown planet",
        ),
        (
            lambda r: r.update(when={"in_house": {"planet": "$P", "houses": [1]}}),
            "unbound variable",
        ),
        (
            lambda r: r.update(when={"in_house": {"planet": "Sun", "houses": [13]}}),
            "house must be",
        ),
        (
            lambda r: r.update(when={"in_house": {"planet": "Sun", "houses": "kendras"}}),
            "unknown house group",
        ),
        (lambda r: r.update(when={"all": []}), "non-empty list"),
        (lambda r: r.update(when={"not": {}, "any": []}), "exactly one operator"),
        (
            lambda r: r.update(when={"in_house": {"planet": "Sun", "houses": [1], "orb": 3}}),
            "unknown arguments",
        ),
        (
            lambda r: r.update(when={"dignity_in": {"planet": "Sun", "states": ["exalt"]}}),
            "is not one of",
        ),
        (lambda r: r.update(for_each=[{"var": "h", "in": []}]), "non-empty list"),
        (lambda r: r.update(for_each=[{"var": "h", "in": "natural_benefics"}]), "fixed named"),
        (lambda r: r.update(instance_name="X {h}"), "unbound variable"),
        (lambda r: r.update(modifiers=[{"use": "nope"}]), "unknown modifier set"),
        (lambda r: r.update(participants=[]), "non-empty list"),
        (lambda r: r.update(let={"P": "Pluto"}), "must be an int"),
    ],
)
def test_schema_errors(mutate, message):
    r = _good_rule()
    mutate(r)
    with pytest.raises(RuleSchemaError, match=message):
        parse_rule(r)


def test_quantifier_scope():
    # The quantified variable is visible only inside "where".
    validate_predicate(
        {"exists": {"var": "X", "in": "tara_grahas", "where": {"retrograde": {"planet": "$X"}}}},
        frozenset(),
    )
    with pytest.raises(RuleSchemaError, match="unbound"):
        validate_predicate(
            {
                "all": [
                    {"exists": {"var": "X", "in": ["Sun"], "where": {"combust": {"planet": "$X"}}}},
                    {"combust": {"planet": "$X"}},
                ]
            },
            frozenset(),
        )


def test_file_level_errors(tmp_path):
    good = {"schema_version": 1, "rules": [_good_rule()]}
    assert len(parse_rule_file(good)) == 1
    with pytest.raises(RuleSchemaError, match="schema_version"):
        parse_rule_file({**good, "schema_version": 2})
    with pytest.raises(RuleSchemaError, match="non-empty list"):
        parse_rule_file({"schema_version": 1, "rules": []})
    with pytest.raises(RuleSchemaError, match="unknown top-level"):
        parse_rule_file({**good, "author": "x"})
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(RuleSchemaError, match="invalid JSON"):
        load_rules([bad])
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps(good), encoding="utf-8")
    b.write_text(json.dumps(good), encoding="utf-8")
    with pytest.raises(RuleSchemaError, match="already defined"):
        load_rules([a, b])
    assert len(load_rules([a])) == 1
    with pytest.raises(RuleSchemaError, match="no rule files"):
        load_rules([])


def test_error_names_file_and_rule():
    data = json.loads((DATA / "lunar.json").read_text(encoding="utf-8"))
    broken = copy.deepcopy(data)
    broken["rules"][0]["when"]["all"][0]["any"][0]["in_house"]["from"] = "Mooon"
    with pytest.raises(RuleSchemaError) as exc:
        parse_rule_file(broken, "lunar.json")
    text = str(exc.value)
    assert "lunar.json" in text and "gaja_kesari.bphs" in text and "Mooon" in text


def test_named_sets_and_specs_are_consistent():
    assert set(NAMED_SETS) >= {"seven_planets", "tara_grahas", "natural_benefics"}
    assert "strength_at_least" in SPECS and "exchange" in SPECS


# --- facts ---------------------------------------------------------------------------


def test_facts_basics():
    f = chart()
    assert f.lagna_sign == 0 and f.signs[Ke] == SIGN["Scorpio"]
    assert f.house_of(Mo) == 5 and f.house_from_sign(f.signs[Mo], Ju) == 2
    assert f.house_lords[9] is Ju and f.lord_of_house(4, f.signs[Mo]) is Ma  # Scorpio from Leo
    assert f.houses_owned(Ma) == (1, 8)
    assert f.waxing_moon  # Moon 135 deg - Sun 10 deg = 125 deg < 180
    # Mars in Gemini aspects 4th (Virgo: Jupiter), 7th (Sagittarius: Saturn), 8th (Capricorn).
    assert f.full_aspects[Ma] == frozenset({Ju, Sa})
    assert f.aspects_house(Sa, 6)  # Saturn in Sagittarius aspects Virgo (its 10th) = house 6
    assert not f.combust[Me]  # 20 deg from the Sun, orb 14
    # Rahu and Ketu retrograde by default; dignity of Mercury in Pisces is debilitated.
    assert f.retrograde[Ra] and not f.retrograde[Ma]
    assert f.dignities[Me].debilitated_sign
    assert f.varga_signs[9][Su] == 3  # Aries 10 deg: navamsa part 3 from Aries = Cancer
    assert f.origin == "positions"


def test_natural_benefics_and_mercury_option():
    # Moon Leo, Sun Aries: waxing Moon is benefic.  Mercury alone in Pisces is benefic.
    f = chart()
    assert f.natural_benefics == {Mo, Me, Ju, Ve}
    assert f.natural_malefics == {Su, Ma, Sa, Ra, Ke}
    # Moon in Pisces 15 = 345 deg, Sun 10 deg: elongation 335 -> waning -> malefic.
    # Mercury in Pisces with the waning Moon -> afflicted -> malefic (default).
    g = chart(mo="Pisces")
    assert not g.waxing_moon and Mo in g.natural_malefics and Me in g.natural_malefics
    h = chart(mo="Pisces", options=FactsOptions(mercury_nature=MercuryNature.ALWAYS_BENEFIC))
    assert Me in h.natural_benefics
    # Elongation exactly 180 deg (full Moon) counts as waning: [0, 180) is waxing.
    full = facts_from_positions(0, {b: 0.0 for b in NAVAGRAHA} | {Mo: 180.0, Ra: 90.0})
    assert not full.waxing_moon


def test_facts_validation():
    with pytest.raises(ValueError, match="missing"):
        facts_from_positions(0, {Su: 0.0})
    with pytest.raises(ValueError, match="lagna"):
        facts_from_positions(12, {b: 0.0 for b in NAVAGRAHA})
    with pytest.raises(ValueError, match="bad placement"):
        facts_from_signs(0, {Su: (0, 30.0)})


def test_conjunction_option_changes_facts():
    # Sun Aries 10, Mercury Aries 28: same sign (default) but 18 deg apart.
    f = chart(me=("Aries", 28.0))
    assert f.is_conjunct(Su, Me)
    g = chart(
        me=("Aries", 28.0),
        options=FactsOptions(conjunction=ConjunctionOptions(ConjunctionMode.ORB, 10.0)),
    )
    assert not g.is_conjunct(Su, Me)
    assert not f.is_conjunct(Su, Su)


# --- predicates ------------------------------------------------------------------------


def test_predicate_terms():
    f = chart()
    # Lord of the 9th from Lagna Aries = Jupiter, in Virgo = house 6.
    assert ev({"in_house": {"planet": {"lord_of": 9}, "houses": [6]}}, f).value is True
    # Lord of the 4th from the Moon (Leo -> Scorpio) = Mars.
    assert ev({"is_same": {"a": {"lord_of": 4, "from": "Moon"}, "b": "Mars"}}, f).value
    # Mercury in Pisces: dispositor Jupiter; exaltation lord = lord of Virgo = Mercury.
    assert ev({"is_same": {"a": {"dispositor_of": "Mercury"}, "b": "Jupiter"}}, f).value
    assert ev({"is_same": {"a": {"exaltation_lord_of": "Mercury"}, "b": "Mercury"}}, f).value
    # Planet exalted in Mercury's sign (Pisces) = Venus; in Scorpio nobody.
    assert ev({"is_same": {"a": {"exalted_in_sign_of": "Mercury"}, "b": "Venus"}}, f).value
    o = ev({"in_house": {"planet": {"exalted_in_sign_of": "Ketu"}, "houses": "kendra"}}, f)
    assert o.value is False and "no such planet" in o.text
    # Variables.
    assert ev({"in_house": {"planet": "$P", "houses": ["$h"]}}, f, P="Venus", h=11).value


def test_three_valued_logic():
    f = chart()
    unknown = {"strength_at_least": {"planet": "Sun", "ratio": 1.0}}
    true = {"retrograde": {"planet": "Rahu"}}
    false = {"retrograde": {"planet": "Mars"}}
    assert ev(unknown, f).value is None
    assert ev({"all": [true, unknown]}, f).value is None
    assert ev({"all": [false, unknown]}, f).value is False
    assert ev({"any": [true, unknown]}, f).value is True
    assert ev({"any": [false, unknown]}, f).value is None
    assert ev({"not": unknown}, f).value is None
    assert ev({"none": [false, false]}, f).value is True
    assert ev({"none": [false, true]}, f).value is False
    with_strength = Context(f, {}, {Su: 1.0}.get)
    assert evaluate(unknown, with_strength).value is True  # boundary: >= 1.0
    assert evaluate(unknown, Context(f, {}, {Su: 0.99}.get)).value is False
    assert evaluate(unknown, Context(f, {}, {}.get)).value is None  # provider has no value


def test_quantifiers():
    f = chart()
    q = {"var": "X", "in": "tara_grahas", "where": {"in_house": {"planet": "$X", "houses": [3, 6]}}}
    # Mars in house 3 and Jupiter in house 6: two of the five.
    assert ev({"exists": q}, f).value is True
    assert ev({"forall": q}, f).value is False
    assert ev({"count_at_least": {**q, "n": 2}}, f).value is True
    assert ev({"count_at_least": {**q, "n": 3}}, f).value is False
    assert ev({"count_exactly": {**q, "n": 2}}, f).value is True
    assert ev({"exists": {**q, "except": ["Mars", "Jupiter"]}}, f).value is False
    # Unknown children: exactly-n is undecidable when unknowns could change the count.
    qu = {
        "var": "X",
        "in": ["Sun", "Moon"],
        "where": {"strength_at_least": {"planet": "$X", "ratio": 1}},
    }
    assert ev({"count_exactly": {**qu, "n": 1}}, f).value is None
    assert ev({"count_at_least": {**qu, "n": 3}}, f).value is False


def test_relationship_predicates():
    f = chart()
    # Mars (Gemini) and Saturn (Sagittarius): 7th from each other -> mutual aspect.
    assert ev({"mutual_aspect": {"a": "Mars", "b": "Saturn"}}, f).value
    # Saturn aspects Jupiter (Virgo = 10th from Sagittarius) but Jupiter (5/7/9 from Virgo =
    # Capricorn, Pisces, Taurus) does not aspect Saturn.
    assert ev({"aspects": {"by": "Saturn", "to": "Jupiter"}}, f).value
    assert not ev({"mutual_aspect": {"a": "Jupiter", "b": "Saturn"}}, f).value
    # Jupiter in Virgo (Mercury's) and Mercury in Pisces (Jupiter's): exchange.
    assert ev({"exchange": {"a": "Jupiter", "b": "Mercury"}}, f).value
    assert not ev({"exchange": {"a": "Jupiter", "b": "Jupiter"}}, f).value
    assert not ev({"conjunct": {"a": "Sun", "b": "Sun"}}, f).value
    # Rahu casts no aspect by default (docs/10 row 15): Rahu Taurus, Ketu Scorpio 7th.
    assert not ev({"aspects": {"by": "Rahu", "to": "Ketu"}}, f).value
    # Mars in Gemini: natural relation to Mercury = enemy (BPHS 3.55).
    assert ev(
        {"sign_lord_relation": {"planet": "Mars", "relation": "natural", "in": ["enemy"]}}, f
    ).value
    # Mars is in Gemini, a dual sign; Lagna Aries.
    assert ev({"sign_modality": {"planet": "Mars", "in": ["dual"]}}, f).value
    assert ev({"lagna_in_sign": {"signs": ["Aries", 5]}}, f).value
    assert ev({"waxing_moon": True}, f).value and not ev({"waxing_moon": False}, f).value
    assert ev({"value_in": {"value": "$h", "in": "dusthana"}}, f, h=8).value
    assert ev({"lt": {"a": 3, "b": "$h"}}, f, h=8).value
    assert ev({"distinct": [{"lord_of": 1}, {"lord_of": 5}]}, f).value
    assert not ev({"distinct": [{"lord_of": 1}, {"lord_of": 8}]}, f).value  # both Mars


def test_within_arc_edges():
    # Rahu at 15, Ketu at 195: the arc Rahu -> Ketu is [15, 195] inclusive.
    lons = {Su: 15.0, Mo: 195.0, Ma: 100.0, Me: 14.999, Ju: 50, Ve: 60, Sa: 70, Ra: 15.0}
    f = facts_from_positions(0, lons)
    arc = {"within_arc": {"planet": "$P", "from": "Rahu", "to": "Ketu"}}
    assert ev(arc, f, P="Sun").value and ev(arc, f, P="Moon").value
    assert not ev(arc, f, P="Mercury").value


def test_sign_and_varga_dignity():
    f = chart(me=("Virgo", 17.0))
    # Mercury Virgo 17: own sign, exaltation sign and moolatrikona (15-20) at once.
    o = ev({"sign_dignity": {"planet": "Mercury", "in": ["moolatrikona"]}}, f)
    assert o.value and "exaltation" in o.text and "own" in o.text
    # Navamsa: varga facts present for D9 only by default.
    assert (
        ev({"varga_sign_dignity": {"planet": "Sun", "division": 10, "in": ["own"]}}, f).value
        is None
    )
    g = chart(options=FactsOptions(varga_divisions=()))
    assert (
        ev({"varga_sign_dignity": {"planet": "Sun", "division": 9, "in": ["own"]}}, g).value is None
    )


def test_explanations():
    f = chart(ju="Cancer", ve="Capricorn")
    node = {"all": [
        {"in_house": {"planet": "Jupiter", "houses": "kendra"}},
        {"not": {"combust": {"planet": "Jupiter"}}},
        {"label": "Venus placed well", "any": [{"in_house": {"planet": "Venus", "houses": [10]}}]},
    ]}  # fmt: skip
    o = ev(node, f)
    s = support(o, True)
    assert s[0] == "Jupiter in a kendra (1,4,7,10) from Lagna [4]"
    assert s[1] == "NOT Jupiter is combust"
    assert s[2] == "Venus placed well"
    g = chart()
    o2 = ev(node, g)
    assert o2.value is False
    assert support(o2, False)[0] == "NOT Jupiter in a kendra (1,4,7,10) from Lagna [6]"


# --- engine ----------------------------------------------------------------------------


def test_find_yogas_report_shape():
    f = chart()
    rep = find_yogas(f)
    assert rep.profile.name == "default" and rep.options == f.options
    assert set(rep.rules_evaluated) == {r.id for r in RULES if r.default}
    assert all(m.status is not MatchStatus.NO_MATCH for m in rep)
    assert rep.non_matches == ()
    for m in rep:
        assert m.source and m.explanation.startswith(m.name)
        assert all(1 <= h <= 12 for h in m.houses)
    full = find_yogas(f, include_non_matches=True)
    assert full.matches == rep.matches
    assert full.non_matches and all(m.status is MatchStatus.NO_MATCH for m in full.non_matches)
    assert all(m.failed for m in full.non_matches)


def test_find_yogas_accepts_rasi_chart_and_rejects_bad_input():
    f = chart()
    with pytest.raises(ValueError, match="unknown profile"):
        find_yogas(f, "jh")
    with pytest.raises(ValueError, match="options"):
        find_yogas(f, options=FactsOptions(mercury_nature=MercuryNature.ALWAYS_BENEFIC))
    with pytest.raises(TypeError):
        find_yogas(f, strength=42)  # type: ignore[arg-type]


def test_profiles():
    f = chart()
    allr = find_yogas(f, "all")
    assert len(allr.rules_evaluated) == len(RULES)
    classical = find_yogas(f, "classical")
    assert all(RULES.get(i).tradition is Tradition.CLASSICAL for i in classical.rules_evaluated)
    p = RuleProfile("mine", include=("kuja_dosha.*",), exclude=("kala_sarpa*", "*.venus"))
    sel = find_yogas(f, p).rules_evaluated
    assert "kuja_dosha.lagna_with_first" in sel and "kuja_dosha.venus" not in sel
    assert not any(i.startswith("kala_sarpa") for i in sel)
    only = RuleProfile("lunar", all_variants=True, categories=frozenset({Category.CHANDRA}))
    assert all(
        RULES.get(i).category is Category.CHANDRA for i in find_yogas(f, only).rules_evaluated
    )
    fam = RuleProfile("gk", include=("gaja_kesari",))  # a family name selects all its variants
    assert {"gaja_kesari.bvr", "gaja_kesari.simple"} <= set(find_yogas(f, fam).rules_evaluated)
    assert set(PROFILES) == {"default", "all", "classical"}


def test_modifier_profile_controls():
    # Kuja dosha from Lagna Aries with Mars in Libra (7th): the movable-sign cancellation
    # (Raman per PyJHora, UNVERIFIED) fires but is not applied by default.
    f = chart(ma="Libra")
    rule = RULES.get("kuja_dosha.lagna")
    (m,) = evaluate_rule(rule, f)
    assert m.matched and not m.cancelled
    movable = next(x for x in m.modifiers if x.id == "kuja_dosha.cancel.mars_movable_sign")
    assert movable.fired is True and movable.enabled is False and movable.effect is Effect.CANCELS
    on = RuleProfile("on", enable_modifiers=("kuja_dosha.cancel.mars_movable_sign",))
    (m2,) = evaluate_rule(rule, f, on)
    assert m2.cancelled and m2.cancelled_by == ("kuja_dosha.cancel.mars_movable_sign",)
    keep = RuleProfile("keep", all_modifiers=True, apply_cancellations=False)
    (m3,) = evaluate_rule(rule, f, keep)
    assert not m3.cancelled and "not applied" not in m3.explanation
    off = RuleProfile("off", all_modifiers=True, disable_modifiers=("kuja_dosha.cancel.*",))
    (m4,) = evaluate_rule(rule, f, off)
    assert not m4.cancelled


def test_strength_provider_mapping_and_callable():
    # Lakshmi (BPHS-S 36.27-28): Lagna Aries, 9th lord Jupiter exalted in Cancer (house 4);
    # the Lagna lord Mars must be strong (ratio >= 1).
    f = chart(ju="Cancer")
    no = find_yogas(f).get("lakshmi.bphs")
    assert no[0].status is MatchStatus.NOT_EVALUATED
    assert "not evaluated" in no[0].not_evaluated[0] and "not evaluated" in no[0].explanation
    yes = find_yogas(f, strength={Ma: 1.25})
    assert yes.strength_provided and yes.get("lakshmi.bphs")[0].matched
    weak = find_yogas(f, strength=lambda b: 0.8)
    assert weak.get("lakshmi.bphs") == ()


def test_merging_of_instances():
    # Lagna Gemini: Mercury owns 1 and 4, Venus owns 5 (and 12).  Mercury + Venus conjunct in
    # Leo gives the pairs (1,5) and (4,5): one merged match with two bindings.
    f = chart("Gemini", me="Leo", ve=("Leo", 20.0), su=("Aries", 10.0))
    (m,) = [x for x in evaluate_rule(RULES.get("raja_yoga.conjunction"), f) if x.matched]
    assert set(m.participants) == {Me, Ve}
    assert sorted((b["hk"], b["ht"]) for b in m.bindings) == [(1, 5), (4, 5)]
    assert m.houses == (3,)


def test_instance_name_labels():
    # Rahu in house 1 from Lagna: Kala Sarpa type Ananta (R4 §4 Doshas list).
    f = chart(ra="Aries", su="Taurus", mo="Gemini", ma="Cancer", me="Taurus", ju="Leo",
              ve="Gemini", sa="Virgo")  # fmt: skip
    (m,) = [x for x in evaluate_rule(RULES.get("kala_sarpa.rahu_to_ketu"), f) if x.matched]
    assert m.name.startswith("Kala Sarpa (Ananta;") and m.bindings == ({"h": 1},)


# --- invariants over random charts ---------------------------------------------------------


def _random_facts(rng: random.Random) -> ChartFacts:
    lons = {b: rng.uniform(0, 360) for b in (Su, Mo, Ma, Me, Ju, Ve, Sa, Ra)}
    return facts_from_positions(
        rng.randrange(12), lons, {b: rng.random() < 0.2 for b in (Ma, Me, Ju, Ve, Sa)}
    )


def _ids(facts, strength=None):
    rep = find_yogas(facts, "all", strength=strength)
    return {m.rule_id for m in rep if m.matched}, rep


def test_invariants_on_random_charts():
    rng = random.Random(20261229)
    seen: set[str] = set()
    for _ in range(150):
        f = _random_facts(rng)
        ids, rep = _ids(f, strength=lambda b: 1.0)
        seen |= ids
        for m in rep:
            assert m.participants and m.status is not MatchStatus.NOT_EVALUATED
        # Durudhara = Sunapha and Anapha; Ubhayachari = Vesi and Vasi.
        assert ("durudhara.bphs" in ids) == ({"sunapha.bphs", "anapha.bphs"} <= ids)
        assert ("ubhayachari.bphs" in ids) == ({"vesi.bphs", "vasi.bphs"} <= ids)
        # Kemadruma's base condition excludes Sunapha and Anapha.
        assert not ("kemadruma.basic" in ids and ids & {"sunapha.bphs", "anapha.bphs"})
        # Variant implications.
        for strong, weak in (
            ("gaja_kesari.bvr", "gaja_kesari.bphs"),
            ("gaja_kesari.bvr", "gaja_kesari.simple"),
            ("harsha.bvr", "harsha.pd"),
            ("sarala.bvr", "sarala.pd"),
            ("vimala.bvr", "vimala.pd"),
            ("adhi.strict", "adhi.moon"),
            ("budha_aditya.not_combust", "budha_aditya.conjunction"),
            ("kemadruma.bvr", "kemadruma.basic"),
            ("sunapha.bphs", "sunapha.with_nodes"),
        ):  # fmt: skip
            assert strong not in ids or weak in ids, (strong, weak)
        # Lakshmi (Raman) is wider than Lakshmi (BPHS) when the strength condition holds.
        assert "lakshmi.bphs" not in ids or "lakshmi.bvr" in ids
        # Each exchange is exactly one of Maha / Khala / Dainya.
        ex = [
            m for m in rep if m.family == "parivartana" and m.rule_id != "parivartana.dusthana_vry"
        ]
        pairs = [tuple(sorted((b["h1"], b["h2"]))) for m in ex for b in m.bindings]
        assert len(pairs) == len(set(pairs))
    # The random sample exercises most default rules.
    assert len(seen) > 40


def test_parivartana_partition_66_30_8_28():
    # (M) check from the research note: C(12,2) = 66 = 30 Dainya + 8 Khala + 28 Maha.
    # Evaluate each rule's house-class conditions (the third "where" clause onward) for all
    # house pairs h1 < h2.
    f = chart()
    counts = {}
    for variant in ("maha", "khala", "dainya"):
        rule = RULES.get(f"parivartana.{variant}")
        cls = {"all": rule.where["all"][2:]}
        counts[variant] = sum(
            evaluate(cls, Context(f, {"h1": a, "h2": b})).value is True
            for a in range(1, 13)
            for b in range(a + 1, 13)
        )
    assert counts == {"dainya": 30, "khala": 8, "maha": 28}


# --- integration -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def real_chart():
    try:
        return rasi_chart(
            BirthData(datetime(1990, 7, 15, 10, 30), 13.0827, 80.2707, "Asia/Kolkata")
        )
    except FileNotFoundError as exc:  # pragma: no cover
        pytest.skip(str(exc))


def test_chart_facts_equal_position_facts(real_chart):
    f = chart_facts(real_chart)
    lons = {b: g.sidereal.longitude for b, g in real_chart.grahas.items()}
    retro = {b: g.retrograde for b, g in real_chart.grahas.items()}
    g = facts_from_positions(real_chart.lagna.sign_index, lons, retro)
    assert f.signs == g.signs and f.combust == g.combust and f.full_aspects == g.full_aspects
    assert f.origin == "rasi_chart"
    assert find_yogas(real_chart, "all").ids() == find_yogas(g, "all").ids()
