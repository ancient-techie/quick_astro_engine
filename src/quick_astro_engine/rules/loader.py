"""Loading and schema validation of rule files (JSON, stdlib only).

Rule files live in ``rules/data/*.json``.  A file is an object::

    {
      "schema_version": 1,
      "title": "...",
      "modifier_sets": {"name": [<modifier>, ...]},   # optional, reusable
      "rules": [<rule>, ...]
    }

A **rule** has the keys listed in :data:`RULE_KEYS` (required ones in
:data:`REQUIRED_RULE_KEYS`).  ``for_each`` makes a multi-instance rule: a
list of ``{"var": name, "in": [values] | "<named set>"}``; every combination
of values is one candidate instance, kept when the optional ``where``
predicate is True.  ``let`` binds constants (for example ``{"REF": "Moon"}``).
``participants`` is a list of planet terms or
``{"occupants": {"houses": ..., "from": REF, "in": <planet set>}}``.
A **modifier** (cancellation, strengthening or note) has the keys in
:data:`MODIFIER_KEYS`; ``{"use": "<set name>"}`` inlines a modifier set.

Every rule must cite at least one source.  JSON was chosen because YAML would
need a new dependency (PyYAML) and ``tomllib`` cannot express the nested
predicate trees as readably.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from functools import lru_cache
from importlib import resources
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ..constants import NAVAGRAHA
from .model import Category, Domain, Effect, Modifier, Nature, Rule, Source, Tradition
from .predicates import (
    NAMED_SETS,
    RuleSchemaError,
    validate_planet_set,
    validate_planet_term,
    validate_predicate,
    validate_ref,
)

SCHEMA_VERSION = 1

REQUIRED_RULE_KEYS = frozenset(
    {
        "id",
        "family",
        "name",
        "category",
        "nature",
        "variant",
        "tradition",
        "sources",
        "default",
        "when",
        "participants",
    }
)
RULE_KEYS = REQUIRED_RULE_KEYS | {
    "for_each",
    "let",
    "where",
    "modifiers",
    "unverified",
    "notes",
    "reference",
    "instance_name",
    "labels",
}
REQUIRED_MODIFIER_KEYS = frozenset(
    {"id", "name", "effect", "tradition", "sources", "default", "when"}
)
MODIFIER_KEYS = REQUIRED_MODIFIER_KEYS | {"unverified"}

_ID = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+)*$")
_TEMPLATE_FIELD = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)(\.label)?\}")
_BODY_VALUES = {b.value for b in NAVAGRAHA}


@dataclass(frozen=True, slots=True)
class RuleSet:
    """A validated collection of rules."""

    rules: tuple[Rule, ...]
    files: tuple[str, ...]

    def __iter__(self):  # type: ignore[no-untyped-def]
        return iter(self.rules)

    def __len__(self) -> int:
        return len(self.rules)

    def get(self, rule_id: str) -> Rule:
        for r in self.rules:
            if r.id == rule_id:
                return r
        raise KeyError(rule_id)

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(r.id for r in self.rules)


def _enum(cls: type, value: Any, path: str) -> Any:
    try:
        return cls(value)
    except ValueError:
        allowed = [m.value for m in cls]  # type: ignore[attr-defined]
        raise RuleSchemaError(f"{path}: {value!r} is not one of {allowed}") from None


def _str(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RuleSchemaError(f"{path}: expected a non-empty string, got {value!r}")
    return value


def _str_list(value: Any, path: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise RuleSchemaError(f"{path}: expected a list of strings")
    return tuple(value)


def _sources(value: Any, path: str) -> tuple[Source, ...]:
    if not isinstance(value, list) or not value:
        raise RuleSchemaError(f"{path}: every rule needs at least one source")
    out = []
    for i, s in enumerate(value):
        p = f"{path}[{i}]"
        if not isinstance(s, dict) or set(s) - {"citation", "status"}:
            raise RuleSchemaError(f"{p}: a source is {{'citation': str, 'status'?: str}}")
        status = s.get("status")
        if status is not None:
            _str(status, f"{p}.status")
        out.append(Source(_str(s.get("citation"), f"{p}.citation"), status))
    return tuple(out)


def _check_keys(obj: Any, required: frozenset[str], allowed: frozenset[str], path: str) -> None:
    if not isinstance(obj, dict):
        raise RuleSchemaError(f"{path}: expected an object")
    missing = required - set(obj)
    if missing:
        raise RuleSchemaError(f"{path}: missing keys {sorted(missing)}")
    unknown = set(obj) - allowed
    if unknown:
        raise RuleSchemaError(f"{path}: unknown keys {sorted(unknown)}")


def _modifier(obj: Any, scope: frozenset[str], path: str) -> Modifier:
    _check_keys(obj, REQUIRED_MODIFIER_KEYS, frozenset(MODIFIER_KEYS), path)
    mid = _str(obj["id"], f"{path}.id")
    if not _ID.match(mid):
        raise RuleSchemaError(f"{path}.id: {mid!r} must match {_ID.pattern}")
    if not isinstance(obj["default"], bool):
        raise RuleSchemaError(f"{path}.default: expected true/false")
    validate_predicate(obj["when"], scope, f"{path}.when")
    return Modifier(
        id=mid,
        name=_str(obj["name"], f"{path}.name"),
        effect=_enum(Effect, obj["effect"], f"{path}.effect"),
        tradition=_enum(Tradition, obj["tradition"], f"{path}.tradition"),
        sources=_sources(obj["sources"], f"{path}.sources"),
        when=obj["when"],
        default=obj["default"],
        unverified=_str_list(obj.get("unverified", []), f"{path}.unverified"),
    )


def _domain(obj: Any, path: str) -> Domain:
    if not isinstance(obj, dict) or set(obj) != {"var", "in"}:
        raise RuleSchemaError(f"{path}: for_each entry is {{'var': name, 'in': values}}")
    var = obj["var"]
    if not isinstance(var, str) or not var.isidentifier():
        raise RuleSchemaError(f"{path}.var: variable name must be an identifier")
    vals = obj["in"]
    if isinstance(vals, str):
        fixed = NAMED_SETS.get(vals)
        if fixed is None:
            raise RuleSchemaError(
                f"{path}.in: {vals!r} is not a fixed named set "
                f"({sorted(k for k, v in NAMED_SETS.items() if v is not None)})"
            )
        return Domain(var, tuple(b.value for b in fixed))
    if not isinstance(vals, list) or not vals:
        raise RuleSchemaError(f"{path}.in: expected a non-empty list or a named set")
    for v in vals:
        ok = (isinstance(v, int) and not isinstance(v, bool)) or v in _BODY_VALUES or v == "Lagna"
        if not ok:
            raise RuleSchemaError(f"{path}.in: {v!r} must be an int, a planet or 'Lagna'")
    return Domain(var, tuple(vals))


def _participant(obj: Any, scope: frozenset[str], path: str) -> None:
    if isinstance(obj, dict) and "occupants" in obj:
        if set(obj) != {"occupants"}:
            raise RuleSchemaError(f"{path}: occupants term has extra keys")
        occ = obj["occupants"]
        if not isinstance(occ, dict) or set(occ) - {"houses", "from", "in"} or "houses" not in occ:
            raise RuleSchemaError(f"{path}.occupants: needs houses, optional from and in")
        validate_predicate(
            {"in_house": {"planet": "Sun", "houses": occ["houses"]}}, scope, f"{path}.occupants"
        )
        if "from" in occ:
            validate_ref(occ["from"], scope, f"{path}.occupants.from")
        if "in" in occ:
            validate_planet_set(occ["in"], scope, f"{path}.occupants.in")
    else:
        validate_planet_term(obj, scope, path)


def parse_rule(
    obj: Any, modifier_sets: Mapping[str, list[Any]] | None = None, path: str = "rule"
) -> Rule:
    """Validate one rule object and build a :class:`Rule`."""
    _check_keys(obj, REQUIRED_RULE_KEYS, frozenset(RULE_KEYS), path)
    rid = _str(obj["id"], f"{path}.id")
    path = f"{path} ({rid})"
    if not _ID.match(rid):
        raise RuleSchemaError(f"{path}.id: must match {_ID.pattern}")
    if not isinstance(obj["default"], bool):
        raise RuleSchemaError(f"{path}.default: expected true/false")

    domains = tuple(
        _domain(d, f"{path}.for_each[{i}]") for i, d in enumerate(obj.get("for_each", []))
    )
    let = obj.get("let", {})
    if not isinstance(let, dict):
        raise RuleSchemaError(f"{path}.let: expected an object")
    for k, v in let.items():
        if not k.isidentifier():
            raise RuleSchemaError(f"{path}.let: {k!r} is not an identifier")
        if not (isinstance(v, int) or v in _BODY_VALUES or v == "Lagna"):
            raise RuleSchemaError(f"{path}.let.{k}: {v!r} must be an int, a planet or 'Lagna'")
    names = [d.var for d in domains] + list(let)
    if len(set(names)) != len(names):
        raise RuleSchemaError(f"{path}: duplicate variable names {names}")
    scope = frozenset(names)

    where = obj.get("where")
    if where is not None:
        validate_predicate(where, scope, f"{path}.where")
    validate_predicate(obj["when"], scope, f"{path}.when")

    parts = obj["participants"]
    if not isinstance(parts, list) or not parts:
        raise RuleSchemaError(f"{path}.participants: expected a non-empty list")
    for i, p in enumerate(parts):
        _participant(p, scope, f"{path}.participants[{i}]")

    mods: list[Modifier] = []
    for i, m in enumerate(obj.get("modifiers", [])):
        mp = f"{path}.modifiers[{i}]"
        if isinstance(m, dict) and set(m) == {"use"}:
            sets = modifier_sets or {}
            if m["use"] not in sets:
                raise RuleSchemaError(f"{mp}: unknown modifier set {m['use']!r}")
            for j, mm in enumerate(sets[m["use"]]):
                mods.append(_modifier(mm, scope, f"{mp} -> {m['use']}[{j}]"))
        else:
            mods.append(_modifier(m, scope, mp))
    mids = [m.id for m in mods]
    if len(set(mids)) != len(mids):
        raise RuleSchemaError(f"{path}.modifiers: duplicate modifier ids")

    labels = obj.get("labels", {})
    if not isinstance(labels, dict) or not all(
        k in scope and isinstance(v, dict) and all(isinstance(x, str) for x in v.values())
        for k, v in labels.items()
    ):
        raise RuleSchemaError(f"{path}.labels: expected {{var: {{value: label}}}} for bound vars")
    template = obj.get("instance_name")
    if template is not None:
        _str(template, f"{path}.instance_name")
        for var, lab in _TEMPLATE_FIELD.findall(template):
            if var not in scope:
                raise RuleSchemaError(f"{path}.instance_name: unbound variable {var!r}")
            if lab and var not in labels:
                raise RuleSchemaError(f"{path}.instance_name: no labels for {var!r}")

    return Rule(
        id=rid,
        family=_str(obj["family"], f"{path}.family"),
        name=_str(obj["name"], f"{path}.name"),
        category=_enum(Category, obj["category"], f"{path}.category"),
        nature=_enum(Nature, obj["nature"], f"{path}.nature"),
        variant=_str(obj["variant"], f"{path}.variant"),
        tradition=_enum(Tradition, obj["tradition"], f"{path}.tradition"),
        sources=_sources(obj["sources"], f"{path}.sources"),
        default=obj["default"],
        when=obj["when"],
        participants=tuple(parts),
        for_each=domains,
        let=MappingProxyType(dict(let)),
        where=where,
        modifiers=tuple(mods),
        unverified=_str_list(obj.get("unverified", []), f"{path}.unverified"),
        notes=obj.get("notes", ""),
        reference=obj.get("reference", ""),
        instance_name=template,
        labels=MappingProxyType({k: MappingProxyType(dict(v)) for k, v in labels.items()}),
    )


def parse_rule_file(data: Any, file: str = "<memory>") -> tuple[Rule, ...]:
    """Validate a decoded rule file and return its rules."""
    if not isinstance(data, dict):
        raise RuleSchemaError(f"{file}: top level must be an object")
    unknown = set(data) - {"schema_version", "title", "modifier_sets", "rules"}
    if unknown:
        raise RuleSchemaError(f"{file}: unknown top-level keys {sorted(unknown)}")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise RuleSchemaError(
            f"{file}: schema_version must be {SCHEMA_VERSION}, got {data.get('schema_version')!r}"
        )
    sets = data.get("modifier_sets", {})
    if not isinstance(sets, dict) or not all(isinstance(v, list) for v in sets.values()):
        raise RuleSchemaError(f"{file}: modifier_sets must map names to lists")
    rules = data.get("rules")
    if not isinstance(rules, list) or not rules:
        raise RuleSchemaError(f"{file}: 'rules' must be a non-empty list")
    out = []
    for i, r in enumerate(rules):
        rule = parse_rule(r, sets, f"{file}: rules[{i}]")
        out.append(_with_file(rule, file))
    return tuple(out)


def _with_file(rule: Rule, file: str) -> Rule:
    return replace(rule, file=file)


def _default_files() -> list[tuple[str, str]]:
    base = resources.files("quick_astro_engine.rules") / "data"
    return sorted(
        (entry.name, entry.read_text(encoding="utf-8"))
        for entry in base.iterdir()
        if entry.name.endswith(".json")
    )


def load_rules(paths: Iterable[str | Path] | None = None) -> RuleSet:
    """Load and validate rule files (default: the packaged ``rules/data/*.json``).

    Raises :class:`RuleSchemaError` naming the file, rule and key at fault, also
    for invalid JSON and for rule ids that repeat across files.
    """
    if paths is None:
        texts = _default_files()
    else:
        texts = [(str(p), Path(p).read_text(encoding="utf-8")) for p in paths]
    if not texts:
        raise RuleSchemaError("no rule files found")
    all_rules: list[Rule] = []
    seen: dict[str, str] = {}
    for name, text in texts:
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise RuleSchemaError(f"{name}: invalid JSON: {exc}") from exc
        for r in parse_rule_file(data, name):
            if r.id in seen:
                raise RuleSchemaError(f"{name}: rule id {r.id!r} already defined in {seen[r.id]}")
            seen[r.id] = name
            all_rules.append(r)
    return RuleSet(tuple(all_rules), tuple(n for n, _ in texts))


@lru_cache(maxsize=1)
def default_rules() -> RuleSet:
    """The packaged rule set, loaded and validated once."""
    return load_rules()
