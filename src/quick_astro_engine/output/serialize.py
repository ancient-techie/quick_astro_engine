"""Convert engine results to plain JSON-compatible data.

Every result type in the engine is a frozen dataclass built from enums,
floats, datetimes and nested results.  :func:`to_data` turns any of them
into dicts, lists and scalars; :func:`to_json` adds a versioned envelope
with provenance so a stored result can always be traced to the engine
version, ephemeris file and settings that produced it.
"""

from __future__ import annotations

import dataclasses
import json
import math
import platform
from collections.abc import Mapping
from datetime import date, datetime, timedelta, tzinfo
from enum import Enum
from fractions import Fraction
from typing import Any

SCHEMA_VERSION = 1


def to_data(obj: Any, *, _depth: int = 0) -> Any:
    """Recursively convert a result object to JSON-compatible data."""
    if _depth > 64:
        raise ValueError("structure too deep to serialise")
    d = _depth + 1
    if obj is None or isinstance(obj, (bool, int, str)):
        return obj
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, timedelta):
        return obj.total_seconds()
    if isinstance(obj, tzinfo):
        return getattr(obj, "key", None) or str(obj)
    if isinstance(obj, Fraction):
        return float(obj)
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        out = {}
        for f in dataclasses.fields(obj):
            if f.name.startswith("_") or not f.repr:
                continue
            out[f.name] = to_data(getattr(obj, f.name), _depth=d)
        return out
    if isinstance(obj, Mapping):
        return {_key(k): to_data(v, _depth=d) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        items = sorted(obj, key=str) if isinstance(obj, (set, frozenset)) else obj
        return [to_data(v, _depth=d) for v in items]
    if hasattr(obj, "item") and callable(obj.item):  # numpy scalar
        return to_data(obj.item(), _depth=d)
    if hasattr(obj, "to_data") and callable(obj.to_data):
        return to_data(obj.to_data(), _depth=d)
    raise TypeError(f"cannot serialise {type(obj).__name__}")


def _key(k: Any) -> str:
    if isinstance(k, Enum):
        return str(k.value)
    return str(k)


def provenance(result: Any = None) -> dict[str, Any]:
    """Engine, library and ephemeris versions for reproducibility."""
    from importlib.metadata import PackageNotFoundError, version

    from .. import __version__

    def v(name: str) -> str | None:
        try:
            return version(name)
        except PackageNotFoundError:
            return None

    info: dict[str, Any] = {
        "engine": "quick_astro_engine",
        "engine_version": __version__,
        "skyfield": v("skyfield"),
        "numpy": v("numpy"),
        "python": platform.python_version(),
    }
    eph = getattr(result, "ephemeris", None)
    if eph is None:
        chart = getattr(result, "chart", None)
        eph = getattr(chart, "ephemeris", None)
    if eph:
        info["ephemeris"] = eph
    return info


def to_json(result: Any, kind: str | None = None, *, indent: int | None = 2) -> str:
    """Serialise a result with a ``{"schema", "kind", "provenance", "data"}`` envelope."""
    envelope = {
        "schema": f"qae/{SCHEMA_VERSION}",
        "kind": kind or type(result).__name__,
        "provenance": provenance(result),
        "data": to_data(result),
    }
    return json.dumps(envelope, indent=indent, ensure_ascii=False, allow_nan=False)
