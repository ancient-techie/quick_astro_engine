"""Data types of the yoga/dosha rules engine (rules are data, matches are results).

Research note: docs/research/04_strength_ashtakavarga_yogas.md §4 (definitions)
and §5 (engine design).  Nothing here computes anything astrological.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Category(str, Enum):
    """(T) Broad family of a rule, used for selection and display."""

    MAHAPURUSHA = "mahapurusha"
    RAJA = "raja"
    DHANA = "dhana"
    CHANDRA = "chandra"  # yogas counted from the Moon
    SURYA = "surya"  # yogas counted from the Sun
    NABHASA = "nabhasa"  # reserved: no Nabhasa yogas in v1.0
    VIPAREETA = "vipareeta"
    NEECHA_BHANGA = "neecha_bhanga"
    PARIVARTANA = "parivartana"
    DOSHA = "dosha"


class Tradition(str, Enum):
    """(T) Where a rule comes from (research note §4: "Status" column)."""

    CLASSICAL = "classical"  # BPHS, Phaladeepika and other classical texts
    LATER = "later"  # later or compiled tradition (Raman, Uttara Kalamrita, ...)
    MODERN = "modern"  # modern lists without a located classical verse
    POPULAR_MODERN = "popular_modern"  # popular sources only (e.g. newspapers)


class Nature(str, Enum):
    """(T) Conventional reading of the result: helps consumers sort output."""

    AUSPICIOUS = "auspicious"
    ADVERSE = "adverse"
    MIXED = "mixed"


class Effect(str, Enum):
    """What a modifier does to the rule it is attached to."""

    CANCELS = "cancels"  # an enabled, fired modifier sets ``YogaMatch.cancelled``
    STRENGTHENS = "strengthens"  # reported only
    NOTE = "note"  # reported only


class MatchStatus(str, Enum):
    """Three-valued outcome of a rule instance."""

    MATCH = "match"
    #: Every evaluated condition holds, but at least one condition could not be
    #: evaluated (for example a Shadbala condition without a strength provider).
    NOT_EVALUATED = "not_evaluated"
    NO_MATCH = "no_match"


@dataclass(frozen=True, slots=True)
class Source:
    """A citation copied exactly as the research note gives it."""

    citation: str
    status: str | None = None  # e.g. "UNVERIFIED", "secondary (per PyJHora)"


@dataclass(frozen=True, slots=True)
class Modifier:
    """A condition attached to a rule (cancellation, strengthening or note)."""

    id: str
    name: str
    effect: Effect
    tradition: Tradition
    sources: tuple[Source, ...]
    when: Mapping[str, Any]
    default: bool
    unverified: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Domain:
    """One ``for_each`` variable and the raw values it ranges over."""

    var: str
    values: tuple[Any, ...]


@dataclass(frozen=True, slots=True)
class Rule:
    """A declarative yoga or dosha rule (one rule per variant)."""

    id: str
    family: str
    name: str
    category: Category
    nature: Nature
    variant: str
    tradition: Tradition
    sources: tuple[Source, ...]
    default: bool
    when: Mapping[str, Any]
    participants: tuple[Any, ...]
    for_each: tuple[Domain, ...] = ()
    let: Mapping[str, Any] = field(default_factory=dict)
    where: Mapping[str, Any] | None = None
    modifiers: tuple[Modifier, ...] = ()
    unverified: tuple[str, ...] = ()
    notes: str = ""
    reference: str = ""  # section of the research note the rule implements
    instance_name: str | None = None  # template, e.g. "Kala Sarpa ({h.label})"
    labels: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    file: str = ""

    @property
    def source(self) -> str:
        """All citations joined with "; "."""
        return "; ".join(s.citation for s in self.sources)


@dataclass(frozen=True, slots=True)
class ConditionResult:
    """One node of an evaluated predicate tree, flattened in pre-order."""

    depth: int
    description: str
    value: bool | None  # None = not evaluated


@dataclass(frozen=True, slots=True)
class ModifierResult:
    id: str
    name: str
    effect: Effect
    tradition: Tradition
    source: str
    enabled: bool  # selected by the profile (only enabled CANCELS modifiers cancel)
    fired: bool | None  # None = could not be evaluated
    explanation: tuple[str, ...]
    unverified: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class YogaMatch:
    """Result of one rule instance (a match, or a non-match when requested).

    ``participants`` are the grahas named by the rule's participant templates;
    ``houses`` are the whole-sign houses from the Lagna that they occupy.
    ``satisfied`` lists the leaf conditions that make the rule true (for a
    non-match, ``failed`` lists those that make it false).  Instances of a
    multi-instance rule that name the same participants are merged and their
    bindings listed in ``bindings``.
    """

    rule_id: str
    name: str
    family: str
    category: Category
    nature: Nature
    variant: str
    source: str
    sources: tuple[Source, ...]
    tradition: Tradition
    status: MatchStatus
    participants: tuple[Any, ...]  # tuple[Body, ...]
    houses: tuple[int, ...]
    explanation: str
    satisfied: tuple[str, ...]
    failed: tuple[str, ...]
    not_evaluated: tuple[str, ...]
    conditions: tuple[ConditionResult, ...]
    bindings: tuple[Mapping[str, Any], ...]
    modifiers: tuple[ModifierResult, ...]
    cancelled: bool
    unverified: tuple[str, ...]
    default_rule: bool

    @property
    def matched(self) -> bool:
        return self.status is MatchStatus.MATCH

    @property
    def cancelled_by(self) -> tuple[str, ...]:
        return tuple(
            m.id
            for m in self.modifiers
            if m.enabled and m.effect is Effect.CANCELS and m.fired is True
        )
