"""Kuja (Sevvai) dosha comparison (transit/kuja_match.py).

Synthetic charts are built with facts_from_signs; the reasoning (Mars' whole-sign
house from each reference) is in the comments.  Default house set {2, 4, 7, 8, 12}
(docs/10 row 26).
"""

from __future__ import annotations

from datetime import datetime

import pytest

from quick_astro_engine.constants import SIGNS, Body
from quick_astro_engine.rules import RuleProfile, facts_from_signs
from quick_astro_engine.transit.kuja_match import (
    KujaBalanceRule,
    KujaMatchOptions,
    KujaReference,
    KujaVerdict,
    kuja_compatibility,
)

SIGN = {n: i for i, n in enumerate(SIGNS)}
KEYS = {
    "su": Body.SUN, "mo": Body.MOON, "ma": Body.MARS, "me": Body.MERCURY,
    "ju": Body.JUPITER, "ve": Body.VENUS, "sa": Body.SATURN, "ra": Body.RAHU,
}  # fmt: skip
#: Lagna Aries; Moon Leo; Venus Aquarius; Mars Gemini = 3rd from Lagna, 11th from Moon,
#: 5th from Venus: no Kuja dosha from any reference.
BASE = {
    "su": ("Aries", 10.0), "mo": "Leo", "ma": "Gemini", "me": ("Pisces", 20.0),
    "ju": "Virgo", "ve": "Aquarius", "sa": "Sagittarius", "ra": "Taurus",
}  # fmt: skip
BOTH = KujaMatchOptions(balance_rule=KujaBalanceRule.BOTH_OR_NEITHER)
DOSHA_HOUSES = {2, 4, 7, 8, 12}


def chart(lagna: str = "Aries", **over):
    signs = {}
    for k, v in {**BASE, **over}.items():
        name, deg = (v, 15.0) if isinstance(v, str) else v
        signs[KEYS[k]] = (SIGN[name], deg)
    return facts_from_signs(SIGN[lagna], signs)


NONE = chart()
#: Mars Libra: 7th from Aries Lagna (dosha); 3rd from Leo Moon; 9th from Aquarius Venus.
LAGNA_ONLY = chart(ma="Libra")
#: Mars Pisces: 12th from Lagna, 8th from Moon (Leo), 2nd from Venus (Aquarius): all three.
ALL_THREE = chart(ma="Pisces")
#: Mars Virgo: 6th from Lagna (none), 2nd from Moon Leo (dosha), 8th from Venus (dosha).
MOON_VENUS = chart(ma="Virgo")


def test_report_only_is_default_and_gives_no_verdict():
    r = kuja_compatibility(LAGNA_ONLY, NONE)
    assert r.options.balance_rule is KujaBalanceRule.REPORT_ONLY
    assert r.verdict is None
    assert all(e.verdict is None for e in r.entries)
    assert [e.reference for e in r.entries] == [
        KujaReference.LAGNA,
        KujaReference.MOON,
        KujaReference.VENUS,
    ]
    lagna = r.entry(KujaReference.LAGNA)
    assert lagna.bride.present and lagna.bride.mars_house == 7
    assert not lagna.groom.present and lagna.groom.mars_house == 3
    assert r.entry(KujaReference.MOON).bride.mars_house == 3
    assert r.entry(KujaReference.VENUS).bride.mars_house == 9
    assert r.bride_has_dosha and not r.groom_has_dosha


@pytest.mark.parametrize(
    ("bride", "groom", "expected"),
    [
        (LAGNA_ONLY, NONE, KujaVerdict.UNBALANCED),
        (NONE, ALL_THREE, KujaVerdict.UNBALANCED),
        (LAGNA_ONLY, ALL_THREE, KujaVerdict.BALANCED),
        (NONE, NONE, KujaVerdict.NO_DOSHA),
        # Moon/Venus-only dosha is reported but not in the default (Lagna) summary.
        (MOON_VENUS, NONE, KujaVerdict.NO_DOSHA),
    ],
)
def test_both_or_neither_verdict(bride, groom, expected):
    r = kuja_compatibility(bride, groom, BOTH)
    assert r.verdict is expected
    assert any("UNVERIFIED" in n for n in r.notes)


def test_per_reference_verdicts():
    r = kuja_compatibility(MOON_VENUS, ALL_THREE, BOTH)
    assert r.entry(KujaReference.LAGNA).verdict is KujaVerdict.UNBALANCED
    assert r.entry(KujaReference.MOON).verdict is KujaVerdict.BALANCED
    assert r.entry(KujaReference.VENUS).verdict is KujaVerdict.BALANCED


def test_summary_references_option():
    opt = KujaMatchOptions(
        balance_rule=KujaBalanceRule.BOTH_OR_NEITHER,
        summary_references=(KujaReference.LAGNA, KujaReference.MOON, KujaReference.VENUS),
    )
    r = kuja_compatibility(MOON_VENUS, NONE, opt)
    assert r.bride_has_dosha and r.verdict is KujaVerdict.UNBALANCED


def test_variants_from_profile():
    # Profile "all" adds the 1st-house variants; Mars Aries is in the 1st from Aries Lagna.
    r = kuja_compatibility(chart(ma="Aries"), NONE, KujaMatchOptions(profile="all"))
    ids = [e.rule_id for e in r.entries]
    assert "kuja_dosha.lagna_with_first" in ids
    assert not r.entry(KujaReference.LAGNA, "lagna").bride.present
    assert r.entry(KujaReference.LAGNA, "lagna_with_first").bride.present
    with pytest.raises(KeyError):
        r.entry(KujaReference.VENUS, "no_such_variant")


def test_cancellations_reported_but_not_applied_by_default():
    # Lagna Capricorn, Mars Leo = 8th from Lagna -> dosha; "Mars in Leo or Aquarius"
    # cancellation (Raman per PyJHora, UNVERIFIED) fires but is off by default.
    bride = chart("Capricorn", ma="Leo")
    r = kuja_compatibility(bride, NONE)
    st = r.entry(KujaReference.LAGNA).bride
    assert st.present and st.mars_house == 8 and not st.cancelled and st.effective
    assert "kuja_dosha.cancel.mars_in_leo_or_aquarius" in st.cancellations_fired
    on = RuleProfile("cancel", enable_modifiers=("kuja_dosha.cancel.*",))
    r2 = kuja_compatibility(bride, NONE, KujaMatchOptions(KujaBalanceRule.BOTH_OR_NEITHER, on))
    st2 = r2.entry(KujaReference.LAGNA).bride
    assert st2.present and st2.cancelled and not st2.effective
    assert not r2.bride_has_dosha and r2.verdict is KujaVerdict.NO_DOSHA


@pytest.mark.parametrize("mars", SIGNS)
def test_present_iff_mars_in_dosha_house(mars):
    r = kuja_compatibility(chart(ma=mars), NONE)
    for e in r.entries:
        assert e.bride.present == (e.bride.mars_house in DOSHA_HOUSES)


def test_with_real_charts():
    from quick_astro_engine.chart.birth import BirthData
    from quick_astro_engine.chart.rasi import rasi_chart
    from quick_astro_engine.chart.signs import house_from

    b = rasi_chart(BirthData(datetime(1990, 5, 15, 10, 30), 13.08, 80.27, timezone="Asia/Kolkata"))
    g = rasi_chart(BirthData(datetime(1987, 11, 2, 6, 15), 12.97, 77.59, timezone="Asia/Kolkata"))
    r = kuja_compatibility(b, g, BOTH)
    for chart_, side in ((b, "bride"), (g, "groom")):
        mars = chart_.grahas[Body.MARS].sidereal.sign_index
        refs = {
            KujaReference.LAGNA: chart_.lagna.sign_index,
            KujaReference.MOON: chart_.grahas[Body.MOON].sidereal.sign_index,
            KujaReference.VENUS: chart_.grahas[Body.VENUS].sidereal.sign_index,
        }
        for e in r.entries:
            st = getattr(e, side)
            house = house_from(refs[e.reference], mars)
            assert st.mars_house == house
            assert st.present == (house in DOSHA_HOUSES)
    expected = r.bride_has_dosha, r.groom_has_dosha
    assert r.verdict is {
        (True, True): KujaVerdict.BALANCED,
        (False, False): KujaVerdict.NO_DOSHA,
    }.get(expected, KujaVerdict.UNBALANCED)
