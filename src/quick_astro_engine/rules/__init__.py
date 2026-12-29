"""Yoga and dosha rules engine (layer 9, docs/07_architecture.md).

Rules are data (``rules/data/*.json``) evaluated against :class:`ChartFacts`
with a small predicate vocabulary (:mod:`.predicates`).  Every rule cites its
source as given in docs/research/04_strength_ashtakavarga_yogas.md §4 and
carries that note's UNVERIFIED flags.

Typical use::

    from quick_astro_engine.rules import find_yogas
    report = find_yogas(rasi_chart(birth))
    for m in report:
        print(m.name, m.status.value, m.explanation)

Layer rule: ``rules`` may import ``chart`` and ``vargas``; it does not import
``strength`` (a strength provider is passed in instead).
"""

from .engine import PROFILES, RuleProfile, YogaReport, evaluate_rule, find_yogas, resolve_profile
from .facts import (
    ChartFacts,
    FactsOptions,
    MercuryNature,
    chart_facts,
    facts_from_positions,
    facts_from_signs,
)
from .loader import RuleSet, default_rules, load_rules, parse_rule, parse_rule_file
from .model import (
    Category,
    ConditionResult,
    Effect,
    MatchStatus,
    Modifier,
    ModifierResult,
    Nature,
    Rule,
    Source,
    Tradition,
    YogaMatch,
)
from .predicates import NAMED_SETS, SPECS, RuleEvaluationError, RuleSchemaError, StrengthProvider

__all__ = [
    "NAMED_SETS",
    "PROFILES",
    "SPECS",
    "Category",
    "ChartFacts",
    "ConditionResult",
    "Effect",
    "FactsOptions",
    "MatchStatus",
    "MercuryNature",
    "Modifier",
    "ModifierResult",
    "Nature",
    "Rule",
    "RuleEvaluationError",
    "RuleProfile",
    "RuleSchemaError",
    "RuleSet",
    "Source",
    "StrengthProvider",
    "Tradition",
    "YogaMatch",
    "YogaReport",
    "chart_facts",
    "default_rules",
    "evaluate_rule",
    "facts_from_positions",
    "facts_from_signs",
    "find_yogas",
    "load_rules",
    "parse_rule",
    "parse_rule_file",
    "resolve_profile",
]
