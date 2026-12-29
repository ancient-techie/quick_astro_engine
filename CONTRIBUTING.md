# Contributing to quick_astro_engine

## Ground rules

1. **Licence.** Contributions are Apache-2.0. Runtime dependencies must be permissive (see `docs/05_licensing_audit.md`); `tests/test_policy.py` enforces this.
2. **Clean room.** Constants and rules come from primary sources (BPHS and classical texts, IAU/IERS standards, the Indian Astronomical Ephemeris, B.V. Raman's published methods). Copyleft or unlicensed software (Swiss Ephemeris, PyJHora, drik-panchanga, Jagannatha Hora) may be *run* to compare outputs, but its code must never be copied, translated or paraphrased, and its outputs must never be committed as golden test data.
3. **Facts, maths and traditions stay apart.** Docstrings tag each function or table as (A) astronomical, (M) mathematical or (T) traditional. Every (T) choice that changes a result is a named option with a documented default, never a hidden constant. Every non-trivial constant carries a source comment (text + chapter/verse, or paper).
4. **Unverified data is labelled.** If a table or rule could not be confirmed from a clean source, keep it, but mark it `UNVERIFIED` in a comment and in `docs/14_risks_feasibility.md`. Never invent values.
5. **Layers only import downward** (`docs/07_architecture.md`): `constants` → `astronomy`/`sidereal` → `chart` → `vargas` → `dasha` / `panchang` → `strength` → `rules` → `transit` → `output`. `tests/test_policy.py` checks this.

## Code conventions

* Python ≥ 3.11; type hints; frozen `@dataclass(frozen=True, slots=True)` results; enums (`str, Enum`) for options.
* Angles in degrees, longitudes in [0, 360). Speeds in degrees per day. Instants are timezone-aware UTC `datetime` at the API boundary; Julian Date (TT) internally.
* Sign index 0 = Aries; nakshatra index 0 = Ashwini; houses 1..12; padas 1..4.
* Index from longitude by multiplying before dividing: `floor(lon * n / 360)`. Never `floor(lon / (360/n))`, because exact boundaries then fall on the wrong side.
* Public functions take `(birth_or_chart, ..., settings=None, backend=None)` and return immutable results that record the options used.
* Ephemeris access only through `quick_astro_engine.astronomy` (never import skyfield elsewhere).

## Tests

```bash
pip install -e ".[dev,ephemeris,validation]"
ruff check src tests scripts && ruff format --check src tests scripts
pytest -q                  # everything
pytest -q -m "not validation"
```

* Unit tests for pure functions; boundary tests at every sign, nakshatra, division and period edge; invariants (for example SAV = 337, dasha levels sum to the parent).
* Expected values in tests come from texts, published almanacs or ephemerides, or are derived by hand with the derivation in a comment, never from copyleft software output.
