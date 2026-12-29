# ADR 0002 · Swiss Ephemeris only as a temporary dev-time cross-check

**Status:** accepted (owner, 29 Dec 2026).

**Context:** Swiss Ephemeris is open source under AGPL-3.0, with a paid alternative licence. Linking or distributing it would force AGPL obligations on users of an Apache-2.0 engine.

**Decision:**
* pyswisseph lives only in the optional `validation` extra and in `tests/test_validation_swisseph.py`.
* It is never imported by `src/`, never shipped, and never used to generate committed reference data.
* It is removed entirely once the Skyfield engine meets the validation tolerances. After that, validation relies on JPL Horizons fixtures, IAE values and Jagannatha Hora exports.

**Enforcement:** CI grep gate on `src/` and a runtime licence allow-list.
