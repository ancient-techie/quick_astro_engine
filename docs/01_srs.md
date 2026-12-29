# 01 · Software Requirements Specification

Deliverable 1 · Version 0.1 (draft for approval) · 29 December 2026

## 1. Purpose and scope

`quick_astro_engine` is an open-source (Apache-2.0), locally executable Python library that computes the astronomical foundation and the traditional calculations of Parashari Vedic astrology:

* positions, Panchangam, divisional charts, dashas, strengths, yogas, transits.

It is intended for research, personal use and commercial products built on it.

**In scope for v1.0:** Parashari calculations listed in 02_feature_inventory.md.
**Out of scope for v1.0, designed for later:** Jaimini (Chara dasha, karakas, rasi drishti), KP (sub-lords, Placidus significators), Tajika/annual charts, Western astrology, natural-language interpretation text, any hosted service.

## 2. Definitions

| Term | Meaning |
|---|---|
| (A) Astronomical fact | Physical quantity from an ephemeris or IAU/IERS model (e.g. the Moon's apparent longitude) |
| (M) Mathematical definition | Deterministic derivation (e.g. tithi = elongation / 12°) |
| (T) Traditional convention | A rule from a text or school that could be otherwise (e.g. Lahiri ayanamsa, D30 mapping) |
| Profile | A named bundle of (T) settings |
| Kernel | A JPL SPK ephemeris file (e.g. de440.bsp) |

## 3. Stakeholders

* **Project owner:** approves conventions and scope.
* **Developers and contributors.**
* **Astrologer reviewers:** verify traditional rules.
* **Downstream app builders:** need a stable API and JSON schema.

## 4. Functional requirements

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| FR-1 | Accept birth data as local wall-clock time plus exactly one of: IANA zone, fixed UTC offset, or LMT; plus latitude, longitude, elevation. Reject DST-gap times; require disambiguation for DST-overlap times. | Must | 2 ✅ |
| FR-2 | Compute apparent geocentric longitude, latitude, distance and speeds for the Sun, Moon and planets (Mercury–Saturn; outer planets optional), in the true ecliptic of date. | Must | 2 ✅ |
| FR-3 | Compute Rahu/Ketu as mean or true nodes. | Must | 2 ✅ |
| FR-4 | Compute ascendant, MC and house cusps for whole-sign, equal, Sripati and Placidus. | Must | 2 (Placidus 🟡) |
| FR-5 | Convert to sidereal with selectable ayanamsa (≥ 9 models including star-based True Chitra). | Must | 2–3 |
| FR-6 | Give sign, nakshatra, pada and nakshatra lord for any point. | Must | 2 ✅ |
| FR-7 | Compute sunrise/sunset under a selectable definition; moon phases; sankrantis. | Must | 2–3 |
| FR-8 | Produce a Panchangam for a date and place: the five limbs with start/end times, the kalams and muhurtas, lunar month and samvatsara. | Must | 3 |
| FR-9 | Produce D1 with dignity, combustion, retrogression, conjunctions, aspects and lordships. | Must | 4 |
| FR-10 | Produce D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45, D60 with BPHS defaults and named variants. | Must | 4 |
| FR-11 | Produce Vimshottari dasha to 5 levels with selectable year length; extensible to other dasha systems. | Must | 5 |
| FR-12 | Compute Shadbala (all components), Ishta/Kashta Phala, Bhava Bala, BAV/SAV and reductions. | Must | 6 |
| FR-13 | Detect yogas and doshas from declarative, cited, configurable rules with explanations. | Should | 7 |
| FR-14 | Transit search (ingresses, stations) and Ashtakoota compatibility. | Should | 8 |
| FR-15 | Serialise every result to versioned JSON with provenance. | Must | 2–10 |
| FR-16 | Optional local CLI and HTTP API. | Could | 10 |

## 5. Non-functional requirements

| ID | Requirement | Measure |
|---|---|---|
| NFR-1 Accuracy | Planet positions within 0.1″ of JPL Horizons; ayanamsa within 0.5″ of IAE; other tolerances per 11_validation_strategy.md | Validation suite |
| NFR-2 Offline | No network access at run time; installable from local wheels plus a kernel file | Test with network disabled |
| NFR-3 Licensing | Runtime closure contains only permissive or MPL-2.0 (unmodified) licences; SBOM published | CI licence gate |
| NFR-4 Reproducibility | Same inputs, settings, kernel and engine version give bit-identical JSON | Regression suite |
| NFR-5 Transparency | Every (T) choice is a named setting; every constant carries a source comment | Code review checklist |
| NFR-6 Separation | Astronomy modules never import astrology modules; calculation never imports interpretation | Import-linter test |
| NFR-7 Performance | D1 chart ≤ 20 ms; full chart (D1 + vargas + dasha L3 + Shadbala + AV) ≤ 150 ms on a 2020-era laptop core | Benchmark suite |
| NFR-8 Portability | Python ≥ 3.11 on Linux, macOS, Windows; x86-64 and ARM64 | CI matrix |
| NFR-9 Date range | 1550–2650 with DE440 (1849–2150 with DE440s); clear error outside the kernel | Tests |
| NFR-10 Maintainability | Type-annotated; ≥ 90% line coverage in calculation modules | CI |

## 6. Constraints and assumptions

* Primary backend: Skyfield + JPL DE (decided 29 Dec 2026). Swiss Ephemeris is allowed only as a dev-time cross-check, then removed.
* Geocentric positions are used throughout (Parashari practice). Topocentric positions are an option for the Moon (later).
* Birth data quality is the user's responsibility; the engine reports sensitivity (for example how far the lagna and dasha would move for ±1 min).
* Traditional rules come from BPHS and the standard commentaries. Where the texts disagree, the engine offers settings rather than choosing silently.

## 7. Acceptance

v1.0 is accepted when all "Must" requirements pass their tests, the validation tolerances are met or explained, the licence gate passes, and the owner signs off the conventions table in 10_formula_references.md.
