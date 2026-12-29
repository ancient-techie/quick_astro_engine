"""Predicate vocabulary of the rules engine: validation and evaluation.

A predicate is a JSON object with exactly one operator key (plus an optional
``"label"`` used in explanations), for example::

    {"in_house": {"planet": "Jupiter", "houses": "kendra", "from": "Moon"}}

Logic is three-valued (Kleene): True, False, or None = "condition not
evaluated" (only :data:`strength_at_least` without a strength provider and
varga predicates without varga data produce None).  ``all`` is False if any
child is False, else None if any child is None; ``any`` is True if any child is
True, else None if any child is None; ``not`` keeps None.

Terms
-----
* **planet**: a graha name (``"Mars"``), a variable (``"$P"``) bound to one, or
  a derived planet: ``{"lord_of": H, "from": REF}`` (lord of the H-th sign
  from REF, default Lagna), ``{"dispositor_of": P}`` (lord of P's sign),
  ``{"exaltation_lord_of": P}`` (lord of P's exaltation sign),
  ``{"exalted_in_sign_of": P}`` (the planet exalted in P's sign; may not
  exist, and a predicate on a missing planet is False).
* **ref** (reference point for counting houses): ``"Lagna"`` or a planet term.
* **houses**: an int 1..12, a variable, a group name (kendra, trikona,
  dusthana, upachaya, panaphara, apoklima) or a list of these.
* **planet set**: a list of planet terms or a named set (:data:`NAMED_SETS`).
* **signs**: a list of sign names (``"Leo"``) or indices (0 = Aries).

Houses are counted by sign from the reference point (research note §4).
The operator table :data:`SPECS` is the schema; :func:`validate_predicate`
checks a tree against it before any rule is used.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..chart.dignity import DignityState
from ..chart.dignity_tables import EXALTATION, OWN_SIGNS
from ..chart.lordship import HOUSE_GROUPS, HouseGroup
from ..chart.relations import CompoundRelation, compound_relation, natural_relation
from ..chart.relations import temporary_relation as _temporary_relation
from ..chart.signs import SEVEN_PLANETS, Modality, house_from, modality, sign_lord
from ..constants import NAVAGRAHA, SIGNS, Body
from .facts import ChartFacts

Truth = bool | None
StrengthProvider = Callable[[Body], float | None]


class RuleSchemaError(ValueError):
    """A rule file or rule does not follow the schema."""


class RuleEvaluationError(RuntimeError):
    """A validated rule could not be evaluated (bad variable binding type)."""


# --- vocabulary tables --------------------------------------------------------

_TARA = (Body.MARS, Body.MERCURY, Body.JUPITER, Body.VENUS, Body.SATURN)

#: Named planet sets.  The benefic/malefic sets depend on the chart (see
#: :mod:`.facts`); the others are fixed.
NAMED_SETS: dict[str, tuple[Body, ...] | None] = {
    "seven_planets": SEVEN_PLANETS,
    "navagraha": NAVAGRAHA,
    "tara_grahas": _TARA,  # Mars, Mercury, Jupiter, Venus, Saturn
    "tara_grahas_and_nodes": _TARA + (Body.RAHU, Body.KETU),
    "nodes": (Body.RAHU, Body.KETU),
    "natural_benefics": None,
    "natural_malefics": None,
}

HOUSE_GROUP_NAMES: dict[str, frozenset[int]] = {
    g.value: HOUSE_GROUPS[g]
    for g in (
        HouseGroup.KENDRA,
        HouseGroup.TRIKONA,
        HouseGroup.DUSTHANA,
        HouseGroup.UPACHAYA,
        HouseGroup.PANAPHARA,
        HouseGroup.APOKLIMA,
    )
}

#: Sign-level dignity flags (independent of the precedence in DignityState).
SIGN_DIGNITIES = ("own", "exaltation", "debilitation", "moolatrikona")

_BODY_NAMES = {b.value: b for b in NAVAGRAHA}
_PLANET_TERM_KEYS = ("lord_of", "dispositor_of", "exaltation_lord_of", "exalted_in_sign_of")


@dataclass(frozen=True, slots=True)
class Arg:
    kind: str
    required: bool = True


#: Operator -> argument spec.  Operators whose spec is a str take that kind of
#: value directly (``{"all": [...]}``, ``{"not": {...}}``).
SPECS: dict[str, str | dict[str, Arg]] = {
    "all": "preds",
    "any": "preds",
    "none": "preds",
    "not": "pred",
    "distinct": "planets",
    "waxing_moon": "bool",
    "exists": {
        "var": Arg("newvar"),
        "in": Arg("planet_set"),
        "except": Arg("planet_list", False),
        "where": Arg("pred"),
    },
    "forall": {
        "var": Arg("newvar"),
        "in": Arg("planet_set"),
        "except": Arg("planet_list", False),
        "where": Arg("pred"),
    },
    "count_at_least": {
        "var": Arg("newvar"),
        "in": Arg("planet_set"),
        "except": Arg("planet_list", False),
        "where": Arg("pred"),
        "n": Arg("int"),
    },
    "count_exactly": {
        "var": Arg("newvar"),
        "in": Arg("planet_set"),
        "except": Arg("planet_list", False),
        "where": Arg("pred"),
        "n": Arg("int"),
    },
    "in_house": {"planet": Arg("planet"), "houses": Arg("houses"), "from": Arg("ref", False)},
    "relative_house": {"from": Arg("ref"), "to": Arg("ref"), "houses": Arg("houses")},
    "owns_house": {"planet": Arg("planet"), "houses": Arg("houses"), "from": Arg("ref", False)},
    "in_sign": {"planet": Arg("planet"), "signs": Arg("signs")},
    "lagna_in_sign": {"signs": Arg("signs")},
    "sign_modality": {"planet": Arg("planet"), "in": Arg("modalities")},
    "dignity_in": {"planet": Arg("planet"), "states": Arg("dignity_states")},
    "sign_dignity": {"planet": Arg("planet"), "in": Arg("sign_dignities")},
    "varga_sign_dignity": {
        "planet": Arg("planet"),
        "division": Arg("int"),
        "in": Arg("sign_dignities"),
    },
    "sign_lord_relation": {
        "planet": Arg("planet"),
        "relation": Arg("relation_kind"),
        "in": Arg("relations"),
    },
    "conjunct": {"a": Arg("planet"), "b": Arg("planet_or_set")},
    "same_sign": {"a": Arg("planet"), "b": Arg("planet")},
    "aspects": {"by": Arg("planet_or_set"), "to": Arg("planet")},
    "aspects_house": {"by": Arg("planet_or_set"), "house": Arg("house"), "from": Arg("ref", False)},
    "mutual_aspect": {"a": Arg("planet"), "b": Arg("planet")},
    "exchange": {"a": Arg("planet"), "b": Arg("planet")},
    "is_same": {"a": Arg("planet"), "b": Arg("planet")},
    "retrograde": {"planet": Arg("planet")},
    "combust": {"planet": Arg("planet")},
    "is_benefic": {"planet": Arg("planet")},
    "is_malefic": {"planet": Arg("planet")},
    "value_in": {"value": Arg("value"), "in": Arg("values")},
    "lt": {"a": Arg("value"), "b": Arg("value")},
    "strength_at_least": {"planet": Arg("planet"), "ratio": Arg("number")},
    "within_arc": {"planet": Arg("planet"), "from": Arg("planet"), "to": Arg("planet")},
}


# --- validation ----------------------------------------------------------------


def _err(path: str, msg: str) -> RuleSchemaError:
    return RuleSchemaError(f"{path}: {msg}")


def _check_var(value: str, scope: frozenset[str], path: str) -> None:
    if value[1:] not in scope:
        raise _err(path, f"unbound variable {value!r} (in scope: {sorted(scope)})")


def _is_var(value: Any) -> bool:
    return isinstance(value, str) and value.startswith("$") and len(value) > 1


def validate_planet_term(value: Any, scope: frozenset[str], path: str) -> None:
    if _is_var(value):
        _check_var(value, scope, path)
    elif isinstance(value, str):
        if value not in _BODY_NAMES:
            raise _err(path, f"unknown planet {value!r} (use one of {sorted(_BODY_NAMES)})")
    elif isinstance(value, dict):
        keys = set(value)
        kinds = keys & set(_PLANET_TERM_KEYS)
        if len(kinds) != 1:
            raise _err(path, f"planet term needs exactly one of {_PLANET_TERM_KEYS}, got {keys}")
        kind = kinds.pop()
        extra = keys - {kind} - ({"from"} if kind == "lord_of" else set())
        if extra:
            raise _err(path, f"unexpected keys {sorted(extra)} in {kind} term")
        if kind == "lord_of":
            _validate_house(value[kind], scope, f"{path}.lord_of")
            if "from" in value:
                validate_ref(value["from"], scope, f"{path}.from")
        else:
            validate_planet_term(value[kind], scope, f"{path}.{kind}")
    else:
        raise _err(path, f"invalid planet term {value!r}")


def validate_ref(value: Any, scope: frozenset[str], path: str) -> None:
    if value == "Lagna":
        return
    validate_planet_term(value, scope, path)


def _validate_house(value: Any, scope: frozenset[str], path: str) -> None:
    if _is_var(value):
        _check_var(value, scope, path)
    elif isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 12:
        raise _err(path, f"house must be an int 1..12 or a variable, got {value!r}")


def _validate_houses(value: Any, scope: frozenset[str], path: str) -> None:
    items = value if isinstance(value, list) else [value]
    if not items:
        raise _err(path, "empty house list")
    for i, item in enumerate(items):
        if isinstance(item, str) and not _is_var(item):
            if item not in HOUSE_GROUP_NAMES:
                raise _err(f"{path}[{i}]", f"unknown house group {item!r}")
        else:
            _validate_house(item, scope, f"{path}[{i}]")


def validate_planet_set(value: Any, scope: frozenset[str], path: str) -> None:
    if isinstance(value, str) and not _is_var(value):
        if value not in NAMED_SETS:
            raise _err(path, f"unknown planet set {value!r} (use one of {sorted(NAMED_SETS)})")
    elif isinstance(value, list):
        if not value:
            raise _err(path, "empty planet list")
        for i, item in enumerate(value):
            validate_planet_term(item, scope, f"{path}[{i}]")
    else:
        raise _err(path, f"planet set must be a named set or a list, got {value!r}")


def _validate_enum_list(value: Any, allowed: Sequence[str], path: str) -> None:
    if not isinstance(value, list) or not value:
        raise _err(path, "expected a non-empty list")
    for item in value:
        if item not in allowed:
            raise _err(path, f"{item!r} is not one of {list(allowed)}")


def _validate_arg(kind: str, value: Any, scope: frozenset[str], path: str) -> None:
    if kind == "pred":
        validate_predicate(value, scope, path)
    elif kind == "preds":
        if not isinstance(value, list) or not value:
            raise _err(path, "expected a non-empty list of predicates")
        for i, item in enumerate(value):
            validate_predicate(item, scope, f"{path}[{i}]")
    elif kind == "planet":
        validate_planet_term(value, scope, path)
    elif kind in ("planet_or_set", "planet_set"):
        if kind == "planet_or_set" and (
            _is_var(value)
            or isinstance(value, dict)
            or (isinstance(value, str) and value in _BODY_NAMES)
        ):
            validate_planet_term(value, scope, path)
        else:
            validate_planet_set(value, scope, path)
    elif kind in ("planets", "planet_list"):
        if not isinstance(value, list) or not value:
            raise _err(path, "expected a non-empty list of planet terms")
        for i, item in enumerate(value):
            validate_planet_term(item, scope, f"{path}[{i}]")
    elif kind == "ref":
        validate_ref(value, scope, path)
    elif kind == "house":
        _validate_house(value, scope, path)
    elif kind in ("houses", "values"):
        _validate_houses(value, scope, path)
    elif kind == "value":
        _validate_house(value, scope, path)
    elif kind == "signs":
        if not isinstance(value, list) or not value:
            raise _err(path, "expected a non-empty list of signs")
        for item in value:
            if not (item in SIGNS or (isinstance(item, int) and 0 <= item <= 11)):
                raise _err(path, f"unknown sign {item!r}")
    elif kind == "newvar":
        if not isinstance(value, str) or not value.isidentifier():
            raise _err(path, f"variable name must be an identifier, got {value!r}")
    elif kind == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            raise _err(path, f"expected an int, got {value!r}")
    elif kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise _err(path, f"expected a number, got {value!r}")
    elif kind == "bool":
        if not isinstance(value, bool):
            raise _err(path, f"expected true/false, got {value!r}")
    elif kind == "modalities":
        _validate_enum_list(value, [m.value for m in Modality], path)
    elif kind == "dignity_states":
        _validate_enum_list(value, [s.value for s in DignityState], path)
    elif kind == "sign_dignities":
        _validate_enum_list(value, SIGN_DIGNITIES, path)
    elif kind == "relation_kind":
        if value not in ("natural", "compound"):
            raise _err(path, f"relation must be 'natural' or 'compound', got {value!r}")
    elif kind == "relations":
        _validate_enum_list(value, [r.value for r in CompoundRelation], path)
    else:  # pragma: no cover - programming error in SPECS
        raise AssertionError(kind)


def validate_predicate(node: Any, scope: frozenset[str], path: str = "when") -> None:
    """Check a predicate tree against :data:`SPECS`; raise :class:`RuleSchemaError`."""
    if not isinstance(node, dict):
        raise _err(path, f"predicate must be an object, got {node!r}")
    ops = [k for k in node if k != "label"]
    if len(ops) != 1:
        raise _err(path, f"predicate needs exactly one operator, got {ops}")
    if "label" in node and not isinstance(node["label"], str):
        raise _err(path, "label must be a string")
    op = ops[0]
    if op not in SPECS:
        raise _err(path, f"unknown operator {op!r} (known: {sorted(SPECS)})")
    spec = SPECS[op]
    value = node[op]
    sub = f"{path}.{op}"
    if isinstance(spec, str):
        _validate_arg(spec, value, scope, sub)
        return
    if not isinstance(value, dict):
        raise _err(sub, "arguments must be an object")
    unknown = set(value) - set(spec)
    if unknown:
        raise _err(sub, f"unknown arguments {sorted(unknown)} (allowed: {sorted(spec)})")
    for name, arg in spec.items():
        if name not in value:
            if arg.required:
                raise _err(sub, f"missing argument {name!r}")
            continue
        inner = scope
        if name == "where" and "var" in spec:
            inner = scope | {value["var"]}
        _validate_arg(arg.kind, value[name], inner, f"{sub}.{name}")


# --- evaluation ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Outcome:
    """Evaluated predicate node."""

    op: str
    value: Truth
    text: str
    children: tuple[Outcome, ...] = ()
    label: str | None = None


@dataclass(frozen=True, slots=True)
class Context:
    facts: ChartFacts
    bindings: Mapping[str, Any]
    strength: StrengthProvider | None = None
    #: Short-circuit ``all``/``any`` (used for binding filters, whose trace is not shown).
    lazy: bool = False

    def bind(self, var: str, value: Any) -> Context:
        b = dict(self.bindings)
        b[var] = value
        return Context(self.facts, b, self.strength, self.lazy)


def _deref(value: Any, ctx: Context) -> Any:
    seen = 0
    while _is_var(value):
        name = value[1:]
        if name not in ctx.bindings:
            raise RuleEvaluationError(f"unbound variable {value!r}")
        value = ctx.bindings[name]
        seen += 1
        if seen > 10:
            raise RuleEvaluationError("variable chain too long")
    return value


def resolve_planet(term: Any, ctx: Context) -> Body | None:
    """Resolve a planet term; None when a derived planet does not exist."""
    term = _deref(term, ctx)
    if isinstance(term, Body):
        return term
    if isinstance(term, str):
        if term in _BODY_NAMES:
            return _BODY_NAMES[term]
        raise RuleEvaluationError(f"{term!r} is not a planet")
    if isinstance(term, dict):
        f = ctx.facts
        if "lord_of" in term:
            ref = resolve_ref(term.get("from", "Lagna"), ctx)
            if ref is None:
                return None
            return f.lord_of_house(resolve_int(term["lord_of"], ctx), ref[0])
        key = next(k for k in _PLANET_TERM_KEYS if k in term)
        p = resolve_planet(term[key], ctx)
        if p is None:
            return None
        if key == "dispositor_of":
            return sign_lord(f.sign_of(p))
        if p not in SEVEN_PLANETS:
            return None
        if key == "exaltation_lord_of":
            return sign_lord(EXALTATION[p].sign)
        # exalted_in_sign_of: the planet whose exaltation sign is p's sign
        for q in SEVEN_PLANETS:
            if EXALTATION[q].sign == f.sign_of(p):
                return q
        return None
    raise RuleEvaluationError(f"invalid planet term {term!r}")


def resolve_ref(term: Any, ctx: Context) -> tuple[int, str] | None:
    """(sign index, display name) of a reference point."""
    term = _deref(term, ctx)
    if term == "Lagna":
        return ctx.facts.lagna_sign, "Lagna"
    p = resolve_planet(term, ctx)
    if p is None:
        return None
    return ctx.facts.sign_of(p), p.value


def resolve_int(term: Any, ctx: Context) -> int:
    value = _deref(term, ctx)
    if isinstance(value, bool) or not isinstance(value, int):
        raise RuleEvaluationError(f"expected an int, got {value!r}")
    return value


def resolve_houses(term: Any, ctx: Context) -> frozenset[int]:
    items = term if isinstance(term, list) else [term]
    out: set[int] = set()
    for item in items:
        if isinstance(item, str) and not _is_var(item):
            out |= HOUSE_GROUP_NAMES[item]
        else:
            out.add(resolve_int(item, ctx))
    return frozenset(out)


def resolve_set(term: Any, ctx: Context, exclude: Any = None) -> tuple[Body, ...]:
    if isinstance(term, str) and not _is_var(term) and term in NAMED_SETS:
        fixed = NAMED_SETS[term]
        if fixed is not None:
            bodies: tuple[Body, ...] = fixed
        elif term == "natural_benefics":
            bodies = tuple(b for b in NAVAGRAHA if b in ctx.facts.natural_benefics)
        else:
            bodies = tuple(b for b in NAVAGRAHA if b in ctx.facts.natural_malefics)
    elif isinstance(term, list):
        bodies = tuple(p for t in term if (p := resolve_planet(t, ctx)) is not None)
    else:
        p = resolve_planet(term, ctx)
        bodies = () if p is None else (p,)
    if exclude:
        drop = {resolve_planet(t, ctx) for t in exclude}
        bodies = tuple(b for b in bodies if b not in drop)
    out: list[Body] = []
    for b in bodies:
        if b not in out:
            out.append(b)
    return tuple(out)


def _resolve_signs(items: list[Any]) -> frozenset[int]:
    return frozenset(SIGNS.index(s) if isinstance(s, str) else int(s) for s in items)


def _fmt_houses(hs: frozenset[int]) -> str:
    return ",".join(str(h) for h in sorted(hs))


def _term_text(term: Any, body: Body | None, ctx: Context) -> str:
    """Display text: the resolved planet plus how it was derived."""
    raw = _deref(term, ctx)
    if isinstance(raw, dict):
        key = next(k for k in raw if k != "from")
        arg = raw[key]
        if key == "lord_of":
            ref = resolve_ref(raw.get("from", "Lagna"), ctx)
            how = f"lord of {resolve_int(arg, ctx)} from {ref[1] if ref else '?'}"
        else:
            inner = resolve_planet(arg, ctx)
            how = f"{key.replace('_', ' ')} {inner.value if inner else '?'}"
        return f"{body.value if body else 'no planet'} ({how})"
    return body.value if body else "no planet"


_GROUP_TEXT = {v: k for k, v in HOUSE_GROUP_NAMES.items()}


def _houses_text(hs: frozenset[int]) -> str:
    """'a kendra (1,4,7,10)', 'house 9' or 'houses 2,12'."""
    name = _GROUP_TEXT.get(hs)
    if name:
        return f"a {name} ({_fmt_houses(hs)})"
    return f"{'house' if len(hs) == 1 else 'houses'} {_fmt_houses(hs)}"


def _missing(op: str, term: Any, ctx: Context) -> Outcome:
    return Outcome(op, False, f"{_term_text(term, None, ctx)}: no such planet, condition false")


def _leaf(op: str, value: Any, text: str) -> Outcome:
    # Coerce numpy booleans: the three-valued logic tests identity with True/False.
    return Outcome(op, None if value is None else bool(value), text)


def _combine_all(values: Sequence[Truth]) -> Truth:
    if any(v is False for v in values):
        return False
    if any(v is None for v in values):
        return None
    return True


def _combine_any(values: Sequence[Truth]) -> Truth:
    if any(v is True for v in values):
        return True
    if any(v is None for v in values):
        return None
    return False


def _not(v: Truth) -> Truth:
    return None if v is None else not v


def _dignity_flags(body: Body, sign: int, degree: float | None, facts: ChartFacts) -> set[str]:
    flags: set[str] = set()
    if body not in SEVEN_PLANETS:
        return flags
    if sign in OWN_SIGNS[body]:
        flags.add("own")
    if sign == EXALTATION[body].sign:
        flags.add("exaltation")
    if sign == (EXALTATION[body].sign + 6) % 12:
        flags.add("debilitation")
    if degree is None:
        mt = facts.options.dignity.moolatrikona_table()[body]
        if sign == mt.sign:
            flags.add("moolatrikona")
    elif facts.dignities[body].moolatrikona:
        flags.add("moolatrikona")
    return flags


def evaluate(node: Mapping[str, Any], ctx: Context) -> Outcome:
    """Evaluate a validated predicate tree."""
    op = next(k for k in node if k != "label")
    out = _EVALUATORS[op](node[op], ctx)
    label = node.get("label")
    if label:
        return Outcome(out.op, out.value, out.text, out.children, label)
    return out


def _children(args: list[Any], ctx: Context, stop: bool) -> tuple[Outcome, ...]:
    if not ctx.lazy:
        return tuple(evaluate(a, ctx) for a in args)
    out = []
    for a in args:
        o = evaluate(a, ctx)
        out.append(o)
        if o.value is stop:
            break
    return tuple(out)


def _e_all(args: list[Any], ctx: Context) -> Outcome:
    kids = _children(args, ctx, False)
    return Outcome("all", _combine_all([k.value for k in kids]), "all of", kids)


def _e_any(args: list[Any], ctx: Context) -> Outcome:
    kids = _children(args, ctx, True)
    return Outcome("any", _combine_any([k.value for k in kids]), "any of", kids)


def _e_none(args: list[Any], ctx: Context) -> Outcome:
    kids = tuple(evaluate(a, ctx) for a in args)
    return Outcome("none", _not(_combine_any([k.value for k in kids])), "none of", kids)


def _e_not(arg: Mapping[str, Any], ctx: Context) -> Outcome:
    kid = evaluate(arg, ctx)
    return Outcome("not", _not(kid.value), "not", (kid,))


def _quantified(op: str, args: Mapping[str, Any], ctx: Context) -> Outcome:
    domain = resolve_set(args["in"], ctx, args.get("except"))
    var = args["var"]
    kids = tuple(
        Outcome(
            "binding",
            (o := evaluate(args["where"], ctx.bind(var, b))).value,
            f"[{var}={b.value}]",
            (o,),
        )
        for b in domain
    )
    values = [k.value for k in kids]
    names = ",".join(b.value for b in domain)
    if op == "exists":
        return Outcome(op, _combine_any(values), f"some {var} in {{{names}}}", kids)
    if op == "forall":
        return Outcome(op, _combine_all(values), f"every {var} in {{{names}}}", kids)
    n = int(args["n"])
    yes = sum(v is True for v in values)
    unknown = sum(v is None for v in values)
    if op == "count_at_least":
        value: Truth = True if yes >= n else (None if yes + unknown >= n else False)
        text = f"at least {n} {var} in {{{names}}} (found {yes})"
    else:
        value = (
            False if yes > n or yes + unknown < n else (True if unknown == 0 else None)
        )  # count_exactly
        text = f"exactly {n} {var} in {{{names}}} (found {yes})"
    return Outcome(op, value, text, kids)


def _e_in_house(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("in_house", args["planet"], ctx)
    ref = resolve_ref(args.get("from", "Lagna"), ctx)
    if ref is None:
        return _missing("in_house", args.get("from"), ctx)
    hs = resolve_houses(args["houses"], ctx)
    h = ctx.facts.house_from_sign(ref[0], p)
    text = f"{_term_text(args['planet'], p, ctx)} in {_houses_text(hs)} from {ref[1]} [{h}]"
    return _leaf("in_house", h in hs, text)


def _e_relative_house(args: Mapping[str, Any], ctx: Context) -> Outcome:
    a = resolve_ref(args["from"], ctx)
    b = resolve_ref(args["to"], ctx)
    if a is None or b is None:
        return _missing("relative_house", args["from"] if a is None else args["to"], ctx)
    hs = resolve_houses(args["houses"], ctx)
    h = house_from(a[0], b[0])
    text = f"{b[1]} in {_houses_text(hs)} from {a[1]} [{h}]"
    return _leaf("relative_house", h in hs, text)


def _e_owns_house(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("owns_house", args["planet"], ctx)
    ref = resolve_ref(args.get("from", "Lagna"), ctx)
    if ref is None:
        return _missing("owns_house", args.get("from"), ctx)
    hs = resolve_houses(args["houses"], ctx)
    owned = ctx.facts.houses_owned(p, ref[0])
    text = (
        f"{_term_text(args['planet'], p, ctx)} owns {_houses_text(hs)} from {ref[1]}"
        f" [owns {','.join(map(str, owned)) or 'none'}]"
    )
    return _leaf("owns_house", bool(set(owned) & hs), text)


def _sign_name(i: int) -> str:
    return SIGNS[i]


def _e_in_sign(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("in_sign", args["planet"], ctx)
    signs = _resolve_signs(args["signs"])
    s = ctx.facts.sign_of(p)
    want = ",".join(_sign_name(i) for i in sorted(signs))
    return _leaf(
        "in_sign", s in signs, f"{_term_text(args['planet'], p, ctx)} in {want} [{SIGNS[s]}]"
    )


def _e_lagna_in_sign(args: Mapping[str, Any], ctx: Context) -> Outcome:
    signs = _resolve_signs(args["signs"])
    s = ctx.facts.lagna_sign
    want = ",".join(_sign_name(i) for i in sorted(signs))
    return _leaf("lagna_in_sign", s in signs, f"Lagna in {want} [{SIGNS[s]}]")


def _e_sign_modality(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("sign_modality", args["planet"], ctx)
    m = modality(ctx.facts.sign_of(p))
    return _leaf(
        "sign_modality",
        m.value in args["in"],
        f"{_term_text(args['planet'], p, ctx)} in a {'/'.join(args['in'])} sign"
        f" [{SIGNS[ctx.facts.sign_of(p)]}: {m.value}]",
    )


def _e_dignity_in(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("dignity_in", args["planet"], ctx)
    st = ctx.facts.dignities[p].state
    return _leaf(
        "dignity_in",
        st.value in args["states"],
        f"{_term_text(args['planet'], p, ctx)} has dignity {'/'.join(args['states'])}"
        f" [{SIGNS[ctx.facts.sign_of(p)]}: {st.value}]",
    )


def _e_sign_dignity(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("sign_dignity", args["planet"], ctx)
    s = ctx.facts.sign_of(p)
    flags = _dignity_flags(p, s, ctx.facts.longitudes[p] - 30 * s, ctx.facts)
    hit = sorted(flags & set(args["in"]))
    return _leaf(
        "sign_dignity",
        bool(hit),
        f"{_term_text(args['planet'], p, ctx)} in its {'/'.join(args['in'])} sign"
        f" [{SIGNS[s]}: {','.join(sorted(flags)) or 'none'}]",
    )


def _e_varga_sign_dignity(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("varga_sign_dignity", args["planet"], ctx)
    n = int(args["division"])
    signs = ctx.facts.varga_signs.get(n)
    if signs is None:
        return _leaf(
            "varga_sign_dignity", None, f"D{n} positions not available: condition not evaluated"
        )
    s = signs[p]
    flags = _dignity_flags(p, s, None, ctx.facts)
    hit = sorted(flags & set(args["in"]))
    return _leaf(
        "varga_sign_dignity",
        bool(hit),
        f"{_term_text(args['planet'], p, ctx)} in its {'/'.join(args['in'])} sign in D{n}"
        f" [D{n} {SIGNS[s]}: {','.join(sorted(flags)) or 'none'}]",
    )


def _e_sign_lord_relation(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("sign_lord_relation", args["planet"], ctx)
    s = ctx.facts.sign_of(p)
    lord = sign_lord(s)
    head = f"{_term_text(args['planet'], p, ctx)} in {SIGNS[s]} (lord {lord.value})"
    if p not in SEVEN_PLANETS or lord is p:
        return _leaf("sign_lord_relation", False, f"{head}: no relationship applies")
    nat = natural_relation(p, lord)
    if args["relation"] == "natural":
        rel = nat.value
    else:
        tmp = _temporary_relation(s, ctx.facts.sign_of(lord))
        rel = compound_relation(nat, tmp).value
    return _leaf(
        "sign_lord_relation",
        rel in args["in"],
        f"{head}: {args['relation']} relation to the sign lord is {'/'.join(args['in'])} [{rel}]",
    )


def _e_conjunct(args: Mapping[str, Any], ctx: Context) -> Outcome:
    a = resolve_planet(args["a"], ctx)
    if a is None:
        return _missing("conjunct", args["a"], ctx)
    others = [b for b in resolve_set(args["b"], ctx) if b is not a]
    hits = [b.value for b in others if ctx.facts.is_conjunct(a, b)]
    mode = ctx.facts.options.conjunction.mode.value
    want = ",".join(b.value for b in others) or "nobody"
    text = f"{_term_text(args['a'], a, ctx)} conjunct ({mode}) one of {{{want}}}"
    if hits:
        text += f": with {','.join(hits)}"
    return _leaf("conjunct", bool(hits), text)


def _e_same_sign(args: Mapping[str, Any], ctx: Context) -> Outcome:
    a = resolve_planet(args["a"], ctx)
    b = resolve_planet(args["b"], ctx)
    if a is None or b is None:
        return _missing("same_sign", args["a"] if a is None else args["b"], ctx)
    f = ctx.facts
    return _leaf(
        "same_sign",
        a is not b and f.sign_of(a) == f.sign_of(b),
        f"{_term_text(args['a'], a, ctx)} in {SIGNS[f.sign_of(a)]}, "
        f"{_term_text(args['b'], b, ctx)} in {SIGNS[f.sign_of(b)]}: same sign",
    )


def _e_aspects(args: Mapping[str, Any], ctx: Context) -> Outcome:
    to = resolve_planet(args["to"], ctx)
    if to is None:
        return _missing("aspects", args["to"], ctx)
    by = [b for b in resolve_set(args["by"], ctx) if b is not to]
    hits = [b.value for b in by if ctx.facts.aspects(b, to)]
    text = (
        f"{_term_text(args['to'], to, ctx)} receives full graha drishti from one of "
        f"{{{','.join(b.value for b in by) or 'nobody'}}}"
    )
    if hits:
        text += f": from {','.join(hits)}"
    return _leaf("aspects", bool(hits), text)


def _e_aspects_house(args: Mapping[str, Any], ctx: Context) -> Outcome:
    ref = resolve_ref(args.get("from", "Lagna"), ctx)
    if ref is None:
        return _missing("aspects_house", args.get("from"), ctx)
    h = resolve_int(args["house"], ctx)
    by = resolve_set(args["by"], ctx)
    hits = [b.value for b in by if ctx.facts.aspects_house(b, h, ref[0])]
    text = (
        f"house {h} from {ref[1]} receives full graha drishti from one of "
        f"{{{','.join(b.value for b in by) or 'nobody'}}}"
    )
    if hits:
        text += f": from {','.join(hits)}"
    return _leaf("aspects_house", bool(hits), text)


def _e_mutual_aspect(args: Mapping[str, Any], ctx: Context) -> Outcome:
    a = resolve_planet(args["a"], ctx)
    b = resolve_planet(args["b"], ctx)
    if a is None or b is None:
        return _missing("mutual_aspect", args["a"] if a is None else args["b"], ctx)
    ok = a is not b and ctx.facts.aspects(a, b) and ctx.facts.aspects(b, a)
    return _leaf(
        "mutual_aspect",
        ok,
        f"{_term_text(args['a'], a, ctx)} and {_term_text(args['b'], b, ctx)} "
        "aspect each other (full graha drishti)",
    )


def _e_exchange(args: Mapping[str, Any], ctx: Context) -> Outcome:
    a = resolve_planet(args["a"], ctx)
    b = resolve_planet(args["b"], ctx)
    if a is None or b is None:
        return _missing("exchange", args["a"] if a is None else args["b"], ctx)
    f = ctx.facts
    ok = a is not b and sign_lord(f.sign_of(a)) is b and sign_lord(f.sign_of(b)) is a
    return _leaf(
        "exchange",
        ok,
        f"{_term_text(args['a'], a, ctx)} in {SIGNS[f.sign_of(a)]} and "
        f"{_term_text(args['b'], b, ctx)} in {SIGNS[f.sign_of(b)]}: sign exchange (parivartana)",
    )


def _e_distinct(args: list[Any], ctx: Context) -> Outcome:
    ps = [resolve_planet(t, ctx) for t in args]
    ok = all(p is not None for p in ps) and len(set(ps)) == len(ps)
    names = ",".join(p.value if p else "none" for p in ps)
    return _leaf("distinct", ok, f"distinct planets ({names})")


def _e_is_same(args: Mapping[str, Any], ctx: Context) -> Outcome:
    a = resolve_planet(args["a"], ctx)
    b = resolve_planet(args["b"], ctx)
    return _leaf(
        "is_same",
        a is not None and a is b,
        f"{_term_text(args['a'], a, ctx)} is {_term_text(args['b'], b, ctx)}",
    )


def _e_flag(op: str, mapping: str) -> Callable[[Mapping[str, Any], Context], Outcome]:
    def run(args: Mapping[str, Any], ctx: Context) -> Outcome:
        p = resolve_planet(args["planet"], ctx)
        if p is None:
            return _missing(op, args["planet"], ctx)
        if mapping == "retrograde":
            v = ctx.facts.retrograde[p]
        elif mapping == "combust":
            v = ctx.facts.combust[p]
        elif mapping == "benefic":
            v = p in ctx.facts.natural_benefics
        else:
            v = p in ctx.facts.natural_malefics
        word = {"benefic": "a natural benefic", "malefic": "a natural malefic"}.get(
            mapping, mapping
        )
        return _leaf(op, v, f"{_term_text(args['planet'], p, ctx)} is {word}")

    return run


def _e_waxing_moon(arg: bool, ctx: Context) -> Outcome:
    w = ctx.facts.waxing_moon
    return _leaf(
        "waxing_moon",
        w == arg,
        f"Moon is {'waxing' if w else 'waning'} (required {'waxing' if arg else 'waning'})",
    )


def _e_value_in(args: Mapping[str, Any], ctx: Context) -> Outcome:
    v = resolve_int(args["value"], ctx)
    allowed = resolve_houses(args["in"], ctx)
    return _leaf("value_in", v in allowed, f"{v} in {{{_fmt_houses(allowed)}}}")


def _e_lt(args: Mapping[str, Any], ctx: Context) -> Outcome:
    a = resolve_int(args["a"], ctx)
    b = resolve_int(args["b"], ctx)
    return _leaf("lt", a < b, f"{a} < {b}")


def _e_strength(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    if p is None:
        return _missing("strength_at_least", args["planet"], ctx)
    want = float(args["ratio"])
    who = _term_text(args["planet"], p, ctx)
    if ctx.strength is None:
        return _leaf(
            "strength_at_least",
            None,
            f"{who} Shadbala ratio >= {want:g}: condition not evaluated (no strength provider)",
        )
    r = ctx.strength(p)
    if r is None:
        return _leaf(
            "strength_at_least",
            None,
            f"{who} Shadbala ratio >= {want:g}: condition not evaluated (no value)",
        )
    return _leaf("strength_at_least", r >= want, f"{who} Shadbala ratio {r:.3f} >= {want:g}")


def _e_within_arc(args: Mapping[str, Any], ctx: Context) -> Outcome:
    p = resolve_planet(args["planet"], ctx)
    a = resolve_planet(args["from"], ctx)
    b = resolve_planet(args["to"], ctx)
    if p is None or a is None or b is None:
        return _missing("within_arc", args["planet"], ctx)
    lon = ctx.facts.longitudes
    span = (lon[b] - lon[a]) % 360.0
    pos = (lon[p] - lon[a]) % 360.0
    return _leaf(
        "within_arc",
        pos <= span,
        f"{p.value} {pos:.2f} deg past {a.value} within the {span:.2f} deg arc to {b.value}",
    )


_EVALUATORS: dict[str, Callable[[Any, Context], Outcome]] = {
    "all": _e_all,
    "any": _e_any,
    "none": _e_none,
    "not": _e_not,
    "exists": lambda a, c: _quantified("exists", a, c),
    "forall": lambda a, c: _quantified("forall", a, c),
    "count_at_least": lambda a, c: _quantified("count_at_least", a, c),
    "count_exactly": lambda a, c: _quantified("count_exactly", a, c),
    "in_house": _e_in_house,
    "relative_house": _e_relative_house,
    "owns_house": _e_owns_house,
    "in_sign": _e_in_sign,
    "lagna_in_sign": _e_lagna_in_sign,
    "sign_modality": _e_sign_modality,
    "dignity_in": _e_dignity_in,
    "sign_dignity": _e_sign_dignity,
    "varga_sign_dignity": _e_varga_sign_dignity,
    "sign_lord_relation": _e_sign_lord_relation,
    "conjunct": _e_conjunct,
    "same_sign": _e_same_sign,
    "aspects": _e_aspects,
    "aspects_house": _e_aspects_house,
    "mutual_aspect": _e_mutual_aspect,
    "exchange": _e_exchange,
    "distinct": _e_distinct,
    "is_same": _e_is_same,
    "retrograde": _e_flag("retrograde", "retrograde"),
    "combust": _e_flag("combust", "combust"),
    "is_benefic": _e_flag("is_benefic", "benefic"),
    "is_malefic": _e_flag("is_malefic", "malefic"),
    "waxing_moon": _e_waxing_moon,
    "value_in": _e_value_in,
    "lt": _e_lt,
    "strength_at_least": _e_strength,
    "within_arc": _e_within_arc,
}

assert set(_EVALUATORS) == set(SPECS), "every operator needs a spec and an evaluator"

# --- explanation -----------------------------------------------------------------

_POSITIVE_OPS = {"all", "any", "exists", "forall", "count_at_least", "count_exactly", "binding"}


def support(o: Outcome, positive: bool = True, prefix: str = "") -> list[str]:
    """Leaf statements that make ``o`` True (``positive``) or False (negative).

    Labelled nodes are summarised by their label.  Under a negation the
    polarity flips and the statements are prefixed with "NOT".
    """
    want = positive
    if o.value is not want:
        return []
    if o.label:
        return [f"{prefix}{'' if positive else 'NOT '}{o.label}"]
    if o.op == "not":
        return support(o.children[0], not positive, prefix)
    if o.op == "none":
        return [s for k in o.children for s in support(k, not positive, prefix)]
    if o.op == "binding":
        return support(o.children[0], positive, f"{prefix}{o.text} ")
    if o.op in _POSITIVE_OPS:
        return [s for k in o.children for s in support(k, positive, prefix)]
    return [f"{prefix}{'' if positive else 'NOT '}{o.text}"]


def unevaluated(o: Outcome) -> list[str]:
    """Leaf statements that could not be evaluated."""
    if o.value is not None:
        return []
    if not o.children:
        return [o.text]
    return [s for k in o.children for s in unevaluated(k)]


def flatten(o: Outcome, depth: int = 0) -> list[tuple[int, str, Truth]]:
    text = o.label or o.text
    rows = [(depth, text, o.value)]
    for k in o.children:
        rows.extend(flatten(k, depth + 1))
    return rows
