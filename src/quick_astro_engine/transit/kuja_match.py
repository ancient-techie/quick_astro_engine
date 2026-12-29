"""Kuja (Sevvai) dosha comparison between two charts (T).

Kuja dosha itself is evaluated by the rules engine
(:func:`quick_astro_engine.rules.find_yogas`, family ``kuja_dosha`` in
``rules/data/doshas.json``): by default Mars in houses {2, 4, 7, 8, 12}
counted from the Lagna, from the Moon and from Venus, each reported
separately (docs/10_formula_references.md row 26; the house set and every
cancellation are later or regional tradition, UNVERIFIED in the rule file).
This module runs those rules on both charts and lines them up per reference
point.

(T) Comparison rule.  A widely repeated later-tradition rule says that when
*both* partners have Kuja dosha it is balanced ("dosha samyam") and the
match is acceptable, and that it matters only when exactly one partner has
it.  No classical source has been located for it (the rule file's own notes
list "both partners manglik" as not implemented for that reason), so it is
an explicit option, :attr:`KujaBalanceRule.BOTH_OR_NEITHER`, flagged as
later tradition and UNVERIFIED.  The default,
:attr:`KujaBalanceRule.REPORT_ONLY`, gives the per-reference facts and no
verdict.

Which reference points make a person "having Kuja dosha" for the overall
summary is another (T) choice, :attr:`KujaMatchOptions.summary_references`;
the default is the Lagna only, matching the rules engine's default profile
(Moon and Venus are reported but do not enter the summary).

Cancellations are taken from the rules engine as they are: fired
cancellation modifiers are listed for each partner, and a match counts as
cancelled only when the chosen rule profile enables and applies them (the
default profile does not).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

from ..constants import Body
from ..rules import ChartFacts, Effect, RuleProfile, YogaMatch, find_yogas
from ..rules.loader import RuleSet, default_rules

if TYPE_CHECKING:
    from ..chart.rasi import RasiChart

KUJA_FAMILY = "kuja_dosha"


class KujaReference(str, Enum):
    """Reference point from which Mars' house is counted."""

    LAGNA = "Lagna"
    MOON = "Moon"
    VENUS = "Venus"


class KujaBalanceRule(str, Enum):
    """(T) How the two partners' Kuja dosha are compared."""

    #: Default: report each partner per reference point, no verdict.
    REPORT_ONLY = "report_only"
    #: Later tradition (UNVERIFIED, no classical source located): both have it
    #: -> balanced; neither -> no dosha; exactly one -> unbalanced.
    BOTH_OR_NEITHER = "both_or_neither"


class KujaVerdict(str, Enum):
    NO_DOSHA = "no_dosha"  # neither partner has it
    BALANCED = "balanced"  # both have it (BOTH_OR_NEITHER rule)
    UNBALANCED = "unbalanced"  # exactly one has it


@dataclass(frozen=True, slots=True)
class KujaMatchOptions:
    """Every (T) choice of :func:`kuja_compatibility`, with documented defaults."""

    balance_rule: KujaBalanceRule = KujaBalanceRule.REPORT_ONLY
    #: Rule profile passed to :func:`find_yogas` (selects Kuja variants and
    #: whether cancellations apply).  Default: the engine's ``"default"`` profile.
    profile: RuleProfile | str | None = None
    #: References whose (uncancelled) dosha make a partner count as having it
    #: in the summary.  Default Lagna only (docs/10 row 26).
    summary_references: tuple[KujaReference, ...] = (KujaReference.LAGNA,)


@dataclass(frozen=True, slots=True)
class KujaStatus:
    """One partner's result for one Kuja rule."""

    present: bool  # rule condition holds
    cancelled: bool  # a cancellation enabled by the profile fired
    mars_house: int  # whole-sign house of Mars from the reference point (1..12)
    reference_sign: int  # sign index of the reference point
    cancellations_fired: tuple[str, ...]  # modifier ids that fired (applied or not)
    explanation: str

    @property
    def effective(self) -> bool:
        """Present and not cancelled."""
        return self.present and not self.cancelled


@dataclass(frozen=True, slots=True)
class KujaEntry:
    """Both partners for one Kuja rule (one reference point and house set)."""

    rule_id: str
    variant: str
    reference: KujaReference
    bride: KujaStatus
    groom: KujaStatus
    verdict: KujaVerdict | None  # None under REPORT_ONLY


@dataclass(frozen=True, slots=True)
class KujaCompatibility:
    """Result of :func:`kuja_compatibility`."""

    entries: tuple[KujaEntry, ...]
    bride_has_dosha: bool  # effective in any summary reference
    groom_has_dosha: bool
    verdict: KujaVerdict | None  # None under REPORT_ONLY
    options: KujaMatchOptions
    rules_evaluated: tuple[str, ...]
    notes: tuple[str, ...] = field(default=())

    def entry(self, reference: KujaReference, variant: str | None = None) -> KujaEntry:
        """The entry for a reference point (first one, or the named variant)."""
        for e in self.entries:
            if e.reference is reference and (variant is None or e.variant == variant):
                return e
        raise KeyError(f"no Kuja entry for {reference.value} {variant or ''}".strip())


def _verdict(bride: bool, groom: bool, rule: KujaBalanceRule) -> KujaVerdict | None:
    if rule is KujaBalanceRule.REPORT_ONLY:
        return None
    if bride and groom:
        return KujaVerdict.BALANCED
    if bride or groom:
        return KujaVerdict.UNBALANCED
    return KujaVerdict.NO_DOSHA


def _reference_sign(facts: ChartFacts, ref: KujaReference) -> int:
    if ref is KujaReference.LAGNA:
        return facts.lagna_sign
    return facts.sign_of(Body.MOON if ref is KujaReference.MOON else Body.VENUS)


def _kuja_matches(
    chart: RasiChart | ChartFacts, profile: RuleProfile | str | None, rules: RuleSet
) -> tuple[dict[str, YogaMatch], ChartFacts, tuple[str, ...]]:
    report = find_yogas(chart, profile, include_non_matches=True, rules=rules)
    found = {}
    for m in (*report.matches, *report.non_matches):
        if m.family == KUJA_FAMILY:
            found[m.rule_id] = m
    evaluated = tuple(r for r in report.rules_evaluated if r in found)
    return found, report.facts, evaluated


def _status(m: YogaMatch, facts: ChartFacts, ref: KujaReference) -> KujaStatus:
    ref_sign = _reference_sign(facts, ref)
    fired = tuple(x.id for x in m.modifiers if x.effect is Effect.CANCELS and x.fired is True)
    return KujaStatus(
        present=m.matched,
        cancelled=m.cancelled,
        mars_house=facts.house_from_sign(ref_sign, Body.MARS),
        reference_sign=ref_sign,
        cancellations_fired=fired,
        explanation=m.explanation,
    )


def kuja_compatibility(
    bride_chart: RasiChart | ChartFacts,
    groom_chart: RasiChart | ChartFacts,
    options: KujaMatchOptions | None = None,
    *,
    rules: RuleSet | None = None,
) -> KujaCompatibility:
    """(T) Kuja dosha of both partners side by side, per reference point.

    Charts are :class:`~quick_astro_engine.chart.rasi.RasiChart` or ready-made
    :class:`~quick_astro_engine.rules.ChartFacts`.  With the default options
    the result reports facts only (``verdict`` is None); pass
    ``KujaMatchOptions(balance_rule=KujaBalanceRule.BOTH_OR_NEITHER)`` for the
    later-tradition "both have it -> balanced" verdict.
    """
    opt = options or KujaMatchOptions()
    rule_set = rules or default_rules()
    b_matches, b_facts, evaluated = _kuja_matches(bride_chart, opt.profile, rule_set)
    g_matches, g_facts, _ = _kuja_matches(groom_chart, opt.profile, rule_set)
    entries = []
    for rule_id in evaluated:
        rule = rule_set.get(rule_id)
        ref = KujaReference(rule.let.get("REF", "Lagna"))
        b = _status(b_matches[rule_id], b_facts, ref)
        g = _status(g_matches[rule_id], g_facts, ref)
        entries.append(
            KujaEntry(
                rule_id=rule_id,
                variant=rule.variant,
                reference=ref,
                bride=b,
                groom=g,
                verdict=_verdict(b.effective, g.effective, opt.balance_rule),
            )
        )
    bride_any = any(e.bride.effective for e in entries if e.reference in opt.summary_references)
    groom_any = any(e.groom.effective for e in entries if e.reference in opt.summary_references)
    notes = [
        "Kuja dosha house set and cancellations are later/regional tradition (UNVERIFIED).",
        "Summary references: " + ", ".join(r.value for r in opt.summary_references) + ".",
    ]
    if opt.balance_rule is KujaBalanceRule.BOTH_OR_NEITHER:
        notes.append(
            "Verdict uses the later-tradition 'both partners have it -> balanced' rule "
            "(UNVERIFIED: no classical source located)."
        )
    return KujaCompatibility(
        entries=tuple(entries),
        bride_has_dosha=bride_any,
        groom_has_dosha=groom_any,
        verdict=_verdict(bride_any, groom_any, opt.balance_rule),
        options=opt,
        rules_evaluated=evaluated,
        notes=tuple(notes),
    )


__all__ = [
    "KujaBalanceRule",
    "KujaCompatibility",
    "KujaEntry",
    "KujaMatchOptions",
    "KujaReference",
    "KujaStatus",
    "KujaVerdict",
    "kuja_compatibility",
]
