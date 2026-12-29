"""Project policy checks: licensing and layer separation.

* The runtime dependency closure may only contain licences on the allow-list
  (docs/05_licensing_audit.md).  GPL, AGPL, LGPL or unknown licences fail.
* The engine never imports Swiss Ephemeris (ADR 0002).
* Lower layers never import higher ones (docs/07_architecture.md).
"""

from __future__ import annotations

import ast
import importlib.metadata as md
import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "quick_astro_engine"

ALLOWED = {
    "MIT",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "0BSD",
    "Apache-2.0",
    "ISC",
    "PSF-2.0",
    "CC0-1.0",
    "Zlib",  # bundled in some NumPy wheels
    "MPL-2.0",  # certifi, used unmodified (file-level copyleft only)
}
ALLOWED_CLASSIFIERS = {
    "License :: OSI Approved :: MIT License": "MIT",
    "License :: OSI Approved :: BSD License": "BSD-3-Clause",
    "License :: OSI Approved :: Apache Software License": "Apache-2.0",
    "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
    "License :: OSI Approved :: Python Software Foundation License": "PSF-2.0",
}


def _licences(dist: md.Distribution) -> set[str]:
    expr = dist.metadata.get("License-Expression")
    if expr:
        return {t for t in re.split(r"\s+|\(|\)", expr) if t and t not in {"AND", "OR", "WITH"}}
    found = {
        ALLOWED_CLASSIFIERS.get(c, c)
        for c in dist.metadata.get_all("Classifier") or []
        if c.startswith("License ::")
    }
    if found:
        return found
    raw = (dist.metadata.get("License") or "").strip()
    return {raw} if raw and len(raw) < 40 else {"UNKNOWN"}


def _runtime_closure(root: str) -> dict[str, set[str]]:
    requirements = pytest.importorskip("packaging.requirements")
    seen: dict[str, set[str]] = {}

    def walk(name: str) -> None:
        try:
            dist = md.distribution(name)
        except md.PackageNotFoundError:
            pytest.fail(f"runtime dependency {name} is not installed")
        key = dist.metadata["Name"].lower()
        if key in seen:
            return
        seen[key] = _licences(dist)
        for line in dist.requires or []:
            req = requirements.Requirement(line)
            if req.marker and not req.marker.evaluate({"extra": ""}):
                continue  # optional extras are not part of the runtime closure
            walk(req.name)

    walk(root)
    return seen


def test_runtime_licences_are_allowed():
    try:
        md.distribution("quick-astro-engine")
    except md.PackageNotFoundError:
        pytest.skip("package not installed (pip install -e .)")
    bad = {
        name: lic
        for name, lic in _runtime_closure("quick-astro-engine").items()
        if not lic <= ALLOWED
    }
    assert not bad, f"licences outside the allow-list: {bad}"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    package = ".".join(path.relative_to(SRC.parent).with_suffix("").parts[:-1])
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")[: len(package.split(".")) - node.level + 1]
                names.add(".".join(base + ([node.module] if node.module else [])))
            elif node.module:
                names.add(node.module)
    return names


ALL_FILES = sorted(SRC.rglob("*.py"))


@pytest.mark.parametrize("path", ALL_FILES, ids=lambda p: str(p.relative_to(SRC)))
def test_no_swiss_ephemeris_in_engine(path):
    assert not any(n.split(".")[0] in {"swisseph", "pyswisseph"} for n in _imports(path))


# layer -> packages it must not import
FORBIDDEN = {
    "astronomy": (
        "chart",
        "sidereal",
        "settings",
        "panchang",
        "vargas",
        "dasha",
        "strength",
        "rules",
    ),
    "sidereal": ("chart", "astronomy", "panchang", "vargas", "dasha", "strength", "rules"),
    "chart": ("panchang", "vargas", "dasha", "strength", "rules"),
    "vargas": ("panchang", "dasha", "strength", "rules", "transit"),
    "dasha": ("panchang", "strength", "rules", "transit"),
    "panchang": ("vargas", "dasha", "strength", "rules", "transit"),
    "strength": ("rules", "transit"),
    "rules": ("transit",),
}


@pytest.mark.parametrize("path", ALL_FILES, ids=lambda p: str(p.relative_to(SRC)))
def test_layers_only_import_downward(path):
    rel = path.relative_to(SRC).parts
    if len(rel) < 2 or rel[0] not in FORBIDDEN:
        return
    for name in _imports(path):
        parts = name.split(".")
        if parts[0] == "quick_astro_engine" and len(parts) > 1:
            assert parts[1] not in FORBIDDEN[rel[0]], f"{'/'.join(rel)} imports {name}"
