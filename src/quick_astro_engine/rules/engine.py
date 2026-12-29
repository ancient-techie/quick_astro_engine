"""Rule evaluation, profiles and the public :func:`find_yogas` entry point.

Design: docs/research/04_strength_ashtakavarga_yogas.md §5 (facts computed
once, a small predicate vocabulary, rules as data, profiles that select
variants, explainable matches with cancellations kept apart from the base
condition).  Defaults: docs/10_formula_references.md rows 25-27.

Strength conditions (Shadbala) are not computed here: the strength layer is
optional input.  Pass ``strength=`` (a callable or mapping ``Body -> Shadbala
ratio``) to evaluate them; otherwise they are reported as "condition not
evaluated" and the rule gets status ``NOT_EVALUATED`` when everything else
holds.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from typing import TYPE_CHECKING, Any

from ..constants import Body
from .facts import ChartFacts, FactsOptions, chart_facts
from .loader import RuleSet, default_rules
from .model import (
    Category,
    ConditionResult,
    Effect,
    MatchStatus,
    ModifierResult,
    Rule,
    Tradition,
    YogaMatch,
)
from .predicates import (
    Context,
    Outcome,
    StrengthProvider,
    evaluate,
    flatten,
    resolve_houses,
    resolve_planet,
    resolve_ref,
    resolve_set,
    support,
    unevaluated,
)

if TYPE_CHECKING:
    from ..chart.rasi import RasiChart


@dataclass(frozen=True, slots=True)
class RuleProfile:
    """Which rules and modifiers are evaluated (research note §5 item 4).

    A rule runs when (``all_variants`` or its ``default`` flag or it matches an
    ``include`` pattern) and it matches no ``exclude`` pattern and passes the
    tradition/category filters.  Patterns are shell-style (``fnmatch``) and are
    tried against the rule id and its family (``"kuja_dosha.*"``,
    ``"gaja_kesari"``).  Modifiers follow the same idea with their own ids.
    """

    name: str = "default"
    all_variants: bool = False
    include: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    traditions: frozenset[Tradition] | None = None
    categories: frozenset[Category] | None = None
    all_modifiers: bool = False
    enable_modifiers: tuple[str, ...] = ()
    disable_modifiers: tuple[str, ...] = ()
    #: When False, fired cancellations are reported but never set ``cancelled``.
    apply_cancellations: bool = True

    def selects(self, rule: Rule) -> bool:
        keys = (rule.id, rule.family)
        hit = any(fnmatchcase(k, p) for k in keys for p in self.include)
        if not (self.all_variants or rule.default or hit):
            return False
        if any(fnmatchcase(k, p) for k in keys for p in self.exclude):
            return False
        if self.traditions is not None and rule.tradition not in self.traditions:
            return False
        return self.categories is None or rule.category in self.categories

    def modifier_enabled(self, modifier_id: str, default: bool) -> bool:
        if any(fnmatchcase(modifier_id, p) for p in self.disable_modifiers):
            return False
        if self.all_modifiers or default:
            return True
        return any(fnmatchcase(modifier_id, p) for p in self.enable_modifiers)


#: Named profiles.  ``default`` = docs/10 recommended defaults (rows 25-27):
#: Mahapurusha from Lagna only, Kuja dosha {2,4,7,8,12} from Lagna with Moon
#: and Venus reported separately, Kala Sarpa reported as later tradition.
PROFILES: dict[str, RuleProfile] = {
    "default": RuleProfile(),
    "all": RuleProfile("all", all_variants=True, all_modifiers=True),
    "classical": RuleProfile("classical", traditions=frozenset({Tradition.CLASSICAL})),
}


@dataclass(frozen=True, slots=True)
class YogaReport:
    """Result of :func:`find_yogas`; iterating yields the matches."""

    matches: tuple[YogaMatch, ...]
    non_matches: tuple[YogaMatch, ...]
    profile: RuleProfile
    options: FactsOptions
    strength_provided: bool
    rules_evaluated: tuple[str, ...]
    facts: ChartFacts = field(repr=False)

    def __iter__(self) -> Iterator[YogaMatch]:
        return iter(self.matches)

    def __len__(self) -> int:
        return len(self.matches)

    def ids(self, include_cancelled: bool = True) -> tuple[str, ...]:
        """Rule ids of the matches (with repeats for multi-instance rules)."""
        return tuple(m.rule_id for m in self.matches if include_cancelled or not m.cancelled)

    def get(self, rule_id: str) -> tuple[YogaMatch, ...]:
        return tuple(m for m in self.matches if m.rule_id == rule_id)

    def non_match(self, rule_id: str) -> tuple[YogaMatch, ...]:
        return tuple(m for m in self.non_matches if m.rule_id == rule_id)


def _strength_callable(
    strength: StrengthProvider | Mapping[Body, float] | None,
) -> StrengthProvider | None:
    if strength is None:
        return None
    if isinstance(strength, Mapping):
        table = dict(strength)
        return table.get
    if callable(strength):
        return strength
    raise TypeError("strength must be a callable or a mapping Body -> ratio")


_TEMPLATE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)(\.label)?\}")


def _fmt_binding(v: Any) -> str:
    return v.value if isinstance(v, Body) else str(v)


def _instance_name(rule: Rule, bindings: Mapping[str, Any]) -> str:
    if not rule.instance_name:
        return rule.name

    def sub(m: re.Match[str]) -> str:
        val = _fmt_binding(bindings[m.group(1)])
        if m.group(2):
            return rule.labels[m.group(1)].get(val, val)
        return val

    return _TEMPLATE.sub(sub, rule.instance_name)


def _participants(rule: Rule, ctx: Context) -> tuple[Body, ...]:
    out: list[Body] = []
    for term in rule.participants:
        if isinstance(term, dict) and "occupants" in term:
            occ = term["occupants"]
            ref = resolve_ref(occ.get("from", "Lagna"), ctx)
            hs = resolve_houses(occ["houses"], ctx)
            pool = resolve_set(occ.get("in", "navagraha"), ctx)
            found = [b for b in pool if ctx.facts.house_from_sign(ref[0], b) in hs] if ref else []
        else:
            p = resolve_planet(term, ctx)
            found = [p] if p is not None else []
        for b in found:
            if b not in out:
                out.append(b)
    return tuple(out)


def _status(value: bool | None) -> MatchStatus:
    if value is True:
        return MatchStatus.MATCH
    if value is None:
        return MatchStatus.NOT_EVALUATED
    return MatchStatus.NO_MATCH


_RANK = {MatchStatus.MATCH: 0, MatchStatus.NOT_EVALUATED: 1, MatchStatus.NO_MATCH: 2}


@dataclass(frozen=True, slots=True)
class _Instance:
    bindings: dict[str, Any]
    outcome: Outcome
    status: MatchStatus
    participants: tuple[Body, ...]
    ctx: Context


def _modifier_results(rule: Rule, ctx: Context, profile: RuleProfile) -> tuple[ModifierResult, ...]:
    out = []
    for m in rule.modifiers:
        o = evaluate(m.when, ctx)
        expl = support(o, True) if o.value else (unevaluated(o) if o.value is None else [])
        out.append(
            ModifierResult(
                id=m.id,
                name=m.name,
                effect=m.effect,
                tradition=m.tradition,
                source="; ".join(s.citation for s in m.sources),
                enabled=profile.modifier_enabled(m.id, m.default),
                fired=o.value,
                explanation=tuple(expl),
                unverified=m.unverified,
            )
        )
    return tuple(out)


def _build_match(rule: Rule, group: list[_Instance], profile: RuleProfile) -> YogaMatch:
    first = group[0]
    o = first.outcome
    status = first.status
    satisfied = tuple(support(o, True))
    failed = tuple(support(o, False))
    pending = tuple(unevaluated(o))
    mods = _modifier_results(rule, first.ctx, profile) if status is not MatchStatus.NO_MATCH else ()
    cancelled = profile.apply_cancellations and any(
        m.enabled and m.effect is Effect.CANCELS and m.fired is True for m in mods
    )
    f = first.ctx.facts
    houses = tuple(sorted({f.house_of(b) for b in first.participants}))
    name = _instance_name(rule, first.bindings)
    if status is MatchStatus.NO_MATCH:
        text = f"{name}: not present; " + "; ".join(failed)
    else:
        text = f"{name}: " + "; ".join(satisfied)
        if pending:
            text += " | not evaluated: " + "; ".join(pending)
        fired = [m for m in mods if m.fired is True]
        if fired:
            text += " | modifiers: " + "; ".join(
                f"{m.name} ({m.effect.value}{'' if m.enabled else ', not applied'})" for m in fired
            )
        if cancelled:
            text += " | CANCELLED"
    return YogaMatch(
        rule_id=rule.id,
        name=name,
        family=rule.family,
        category=rule.category,
        nature=rule.nature,
        variant=rule.variant,
        source=rule.source,
        sources=rule.sources,
        tradition=rule.tradition,
        status=status,
        participants=first.participants,
        houses=houses,
        explanation=text,
        satisfied=satisfied,
        failed=failed,
        not_evaluated=pending,
        conditions=tuple(ConditionResult(d, t, v) for d, t, v in flatten(o)),
        bindings=tuple(
            {
                k: v.value if isinstance(v, Body) else v
                for k, v in i.bindings.items()
                if k not in rule.let
            }
            for i in group
        ),
        modifiers=mods,
        cancelled=cancelled,
        unverified=rule.unverified,
        default_rule=rule.default,
    )


def evaluate_rule(
    rule: Rule,
    facts: ChartFacts,
    profile: RuleProfile | None = None,
    strength: StrengthProvider | Mapping[Body, float] | None = None,
    include_non_matches: bool = True,
) -> tuple[YogaMatch, ...]:
    """Evaluate every instance of ``rule``; matches and non-matches.

    Instances naming the same set of participants are merged; within such a
    group only the instances with the best status (match > not evaluated >
    no match) are kept.
    """
    prof = profile or PROFILES["default"]
    base = Context(facts, dict(rule.let), _strength_callable(strength))
    instances: list[_Instance] = []
    domains = rule.for_each
    combos = itertools.product(*(d.values for d in domains)) if domains else [()]
    for combo in combos:
        ctx = base
        for d, v in zip(domains, combo, strict=True):
            ctx = ctx.bind(d.var, v)
        if rule.where is not None:
            filt = Context(ctx.facts, ctx.bindings, ctx.strength, lazy=True)
            if evaluate(rule.where, filt).value is not True:
                continue
        o = evaluate(rule.when, ctx)
        instances.append(
            _Instance(dict(ctx.bindings), o, _status(o.value), _participants(rule, ctx), ctx)
        )
    groups: dict[frozenset[Body], list[_Instance]] = {}
    for inst in instances:
        groups.setdefault(frozenset(inst.participants), []).append(inst)
    out = []
    for group in groups.values():
        best = min(_RANK[i.status] for i in group)
        if best == _RANK[MatchStatus.NO_MATCH] and not include_non_matches:
            continue
        kept = [i for i in group if _RANK[i.status] == best]
        out.append(_build_match(rule, kept, prof))
    return tuple(out)


def resolve_profile(profile: RuleProfile | str | None) -> RuleProfile:
    if profile is None:
        return PROFILES["default"]
    if isinstance(profile, str):
        try:
            return PROFILES[profile]
        except KeyError:
            raise ValueError(f"unknown profile {profile!r}; known: {sorted(PROFILES)}") from None
    return profile


def find_yogas(
    chart: RasiChart | ChartFacts,
    profile: RuleProfile | str | None = None,
    include_non_matches: bool = False,
    *,
    strength: Callable[[Body], float | None] | Mapping[Body, float] | None = None,
    options: FactsOptions | None = None,
    rules: RuleSet | None = None,
) -> YogaReport:
    """(T) Yogas and doshas present in a chart.

    ``chart`` is a :class:`~quick_astro_engine.chart.rasi.RasiChart` (facts are
    computed with ``options``) or ready-made :class:`ChartFacts`.  ``profile``
    is a :class:`RuleProfile` or a name in :data:`PROFILES` (default
    ``"default"``).  Matches include rules whose only open conditions could not
    be evaluated (status ``NOT_EVALUATED``) and rules whose cancellation fired
    (``cancelled`` True); filter on those fields as needed.
    """
    prof = resolve_profile(profile)
    if isinstance(chart, ChartFacts):
        if options is not None and options != chart.options:
            raise ValueError("options must not differ from the options the facts were built with")
        facts = chart
    else:
        facts = chart_facts(chart, options)
    provider = _strength_callable(strength)
    rule_set = rules or default_rules()
    matches: list[YogaMatch] = []
    misses: list[YogaMatch] = []
    evaluated = []
    for rule in rule_set:
        if not prof.selects(rule):
            continue
        evaluated.append(rule.id)
        for m in evaluate_rule(rule, facts, prof, provider, include_non_matches):
            (misses if m.status is MatchStatus.NO_MATCH else matches).append(m)
    return YogaReport(
        matches=tuple(matches),
        non_matches=tuple(misses) if include_non_matches else (),
        profile=prof,
        options=facts.options,
        strength_provided=provider is not None,
        rules_evaluated=tuple(evaluated),
        facts=facts,
    )
