# 05 · Dependency and licensing audit

Deliverable 5. Every licence was checked against the installed package's `dist-info` licence file or PyPI metadata in December 2026. Evidence paths and URLs: [research/01_astronomy_libraries_licensing.md](research/01_astronomy_libraries_licensing.md) (summary table).

## Project licence: Apache-2.0 — recommended and adopted

* Permissive, compatible with commercial use, and includes an express **patent grant** with patent-retaliation clause (§3). MIT and BSD lack this.
* Every runtime dependency below is permissive (MIT, BSD, Apache-2.0, PSF) or weak file-level copyleft used unmodified (MPL-2.0 for certifi). Apache-2.0 can include all of them.
* Patent review: the engine implements published astronomical algorithms (IAU standards, Meeus) and traditional rules from ancient texts. No known patents apply. Contributors grant patents for their contributions under §3.
* Required files: `LICENSE` (full text), `NOTICE` (attribution), and `THIRD_PARTY_LICENSES.md` (generated).

## Runtime dependency closure (what users install)

| Package | Version tested | Licence | Why we need it | Verdict |
|---|---|---|---|---|
| skyfield | 1.55 | MIT | Positions, nutation, sidereal time, rise/set | ✅ |
| jplephem | 2.24 | MIT | Reads SPK kernels (via Skyfield) | ✅ |
| sgp4 | 2.27 | MIT | Required by Skyfield (satellites; unused by us) | ✅ |
| numpy | 2.6.0 | BSD-3-Clause (+ bundled 0BSD, MIT, CC0-1.0, Zlib components) | Arrays | ✅ |
| certifi | 2026.11.20 | **MPL-2.0** | Required by Skyfield for HTTPS downloads (we never download) | ✅ unmodified; keep its licence notice in bundled builds |
| tzdata | 2026.6 | Apache-2.0 (IANA data public domain) | Time zones on systems without a tz database (Windows) | ✅ |

## Optional extras

| Extra | Package | Licence | Notes |
|---|---|---|---|
| `ephemeris` | naif-de440 | MIT wrapper + unmodified NAIF kernel | See 06_ephemeris_data.md for data terms |
| `devdata` | skyfield-data 7.0 | MIT wrapper + DE421 + IERS finals | Development/CI only |
| `api` (planned) | pydantic 2.x, pydantic-core, annotated-types, typing-extensions, typing-inspection | MIT / MIT / MIT / PSF-2.0 / MIT | Optional API layer only |
| `validation` | pyswisseph 2.10.3.2 | **AGPL-3.0** | Dev-only cross-check. Never imported by `src/`, never in a distributed artefact, never used to generate committed golden data. Removed after engine sign-off (owner decision, 29 Dec 2026) |

## Development tools (not distributed)

| Tool | Licence | Note |
|---|---|---|
| pytest | MIT | |
| hypothesis | MPL-2.0 | Fine as a test tool |
| pytest-benchmark | BSD-2-Clause | |
| ruff, mypy | MIT | |
| cyclonedx-bom | Apache-2.0 | SBOM generation |
| pip-licenses | MIT | Licence gate in CI |
| reuse | Apache-2.0 / GPL-3.0+ parts | Tool only; nothing linked |

## Candidates rejected or restricted

| Candidate | Licence | Decision |
|---|---|---|
| Swiss Ephemeris / pyswisseph | AGPL-3.0 or paid licence (CHF 700 / 6 years) | Not a runtime dependency. Dev-only cross-check, then removed |
| PyMeeus | LGPL-3.0 | Dev-only cross-check at most; not shipped |
| PyJHora | AGPL-3.0-or-later | Read for behaviour only; no code reused |
| drik-panchanga | AGPL-3.0-or-later | Same |
| kerykeion | AGPL-3.0 | Same (Western) |
| VedAstro | MIT | Could be consulted; no code reused so far |
| Jagannatha Hora | Free, closed source, no licence | Comparison oracle only (exported numbers as fixtures) |
| timezonefinder polygons | ODbL (share-alike) | Not bundled; optional separate extra if ever needed |
| IAU SOFA | SOFA licence (restrictions on modified routine names) | Use ERFA (BSD-3) if ever needed instead |

## Datasets

| Data | Licence / terms | Obligation |
|---|---|---|
| JPL DE kernels | NAIF: redistribution permitted unmodified; commercial use free | Ship unmodified, credit JPL/NAIF, record checksums |
| IANA tz database | Public domain | None |
| GeoNames (planned place lookup) | CC BY 4.0 | Attribution in NOTICE and UI |
| Natural Earth (optional) | Public domain | None |
| Hipparcos star data (a few stars) | ESA, freely usable with citation | Cite ESA 1997 / van Leeuwen 2007 |
| Traditional tables (nakshatras, BAV tables, dasha years, friendship) | Facts from ancient texts; not copyrightable | Cite text; do not copy modern translators' prose |

## Policy enforced in CI

Implemented in `tests/test_policy.py` (runs on every push): runtime licence allow-list over the installed dependency closure, a ban on Swiss Ephemeris imports in `src/`, and the layer rule from 07_architecture.md. Planned additions are SBOM generation and REUSE headers.

Original plan:

1. `pip-licenses --from=mixed --allow-only="MIT;BSD License;BSD-3-Clause;BSD-2-Clause;Apache Software License;Apache-2.0;Mozilla Public License 2.0 (MPL 2.0);Python Software Foundation License"` over the **runtime** closure. Any GPL, AGPL, LGPL or unknown licence fails the build.
2. Grep gate: `src/` must not contain `import swisseph`.
3. CycloneDX SBOM (`cyclonedx-py environment`) attached to every release.
4. REUSE headers (`SPDX-License-Identifier: Apache-2.0`) on source files; `LicenseRef-JPL-NAIF-Redistribution` for kernels.

## Clean-room rule

Constants and rules come from primary sources (ancient texts, IAU/IERS standards, IAE). Software with copyleft or no licence (Swiss Ephemeris, PyJHora, Jagannatha Hora) may be *run* to compare outputs and *read* to understand behaviour, but its code is never copied or translated. Every non-trivial constant in `src/` carries a source comment.
