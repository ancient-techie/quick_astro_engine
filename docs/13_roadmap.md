# 13 · Phased development roadmap

Deliverable 13. Effort is in **focused engineer-weeks for one experienced Python developer** working with Claude. It includes tests and docs but not waiting time for reference data. Complexity: L (arithmetic/tables), M (spherical astronomy or root-finding), H (many interacting conventions).

**Status, 29 Dec 2026 (v0.9.0):** Phases 1–8 and 10 are implemented and tested (1,240+ tests). Phase 9 validation is done against independent software and published astronomical data. Validation against the owner's references is still waiting on data: the JPL Horizons fixture script, Jagannatha Hora exports, and Thirukanitha almanac pages. v1.0.0 will be tagged once those pass.

---

### Phase 1 · Requirements, research, licensing audit — *in review*

* **Requirements:** documents 01–14; convention decisions signed off by the project owner.
* **Dependencies:** none.
* **Complexity:** —
* **Effort:** 1–2 weeks.
* **Acceptance:** owner approves the documents and the defaults table in 10_formula_references.md; every runtime dependency has a verified license entry.
* **Testing:** n/a. A feasibility prototype was built to measure accuracy and speed.
* **Risks:** unverified traditional tables; JH reference data not yet supplied.

### Phase 2 · Astronomical foundation and planetary positions — *about 80% done*

* **Requirements:** backend protocol; Skyfield + DE440s/DE440; apparent positions and speeds; mean/true nodes; nutation, obliquity, GAST; Asc/MC; whole-sign, equal, Sripati and Placidus houses; sunrise/sunset with selectable definition; moon phases; birth-time handling (IANA, offset, LMT, DST); pre-1972 UT1 handling; kernel coverage checks.
* **Dependencies:** skyfield, jplephem, numpy, tzdata; kernel file.
* **Complexity:** M.
* **Effort:** 2 weeks (about half done).
* **Acceptance:** tolerances in 11_validation_strategy.md met against Horizons fixtures (≥ 500 instants, 1850–2150) and SE; import-layer rule enforced in CI.
* **Testing:** unit, integration, validation, boundary (kernel limits, high latitude).
* **Risks:** Horizons fixtures must be captured outside this sandbox (network allowlist); Skyfield private nutation attributes may change (pinned by a test).

### Phase 3 · Ayanamsa, nakshatra and Panchangam

* **Requirements:** all ayanamsa models with sources, including star-based True Chitra (Spica from Hipparcos); nakshatra/pada; tithi, vara, nakshatra, yoga, karana with start/end times; Rahu Kalam, Yamagandam, Gulika Kalam, Abhijit, Durmuhurtam, Varjyam, Amrita Kalam; lunar month (amanta/purnimanta, adhika/kshaya), samvatsara; hora.
* **Dependencies:** Phase 2.
* **Complexity:** M (root-finding) to H (calendar rules, nakshatra ghati tables).
* **Effort:** 3 weeks.
* **Acceptance:** one full year of daily Panchangam for Chennai (plus 2 other Tamil Nadu cities if the almanac lists them) matches the chosen Tamil Thirukanitha almanac within 1 minute, and Tamil month and date match exactly (convention differences documented).
* **Testing:** boundary tests around every element change; kshaya/adhika tithi days; polar-day guard.
* **Risks:** regional Panchangam conventions differ (sunrise definition, Varjyam tables); reference almanac licensing (compare only, don't redistribute).

### Phase 4 · D1 and divisional charts

* **Requirements:** D1 with dignity, combustion, retrograde, conjunctions, aspects, lordships; D2–D60 with Parashari defaults and named alternative conventions.
* **Dependencies:** Phase 3.
* **Complexity:** L–M.
* **Effort:** 2 weeks.
* **Acceptance:** exact sign match with JH for all 16 vargas on the reference set, with conventions matched.
* **Testing:** exhaustive boundary sweep (every 1/60th division edge ± 1e-9°).
* **Risks:** text variants (D2, D3, D30, D60 deities), floating-point edges.

### Phase 5 · Vimshottari Dasha and sub-periods

* **Requirements:** balance at birth, 5 levels, selectable year length, lazy generation, extensible `DashaSystem` interface.
* **Dependencies:** Phase 3 (Moon nakshatra).
* **Complexity:** L.
* **Effort:** 1 week.
* **Acceptance:** dates within 1 minute of JH at matching year length; properties (levels sum exactly to parent) hold.
* **Testing:** property-based, boundary at the nakshatra change.
* **Risks:** year-length convention confusion; birth-time sensitivity (documented).

### Phase 6 · Shadbala, Bhavabala, Ashtakavarga

* **Requirements:** all six balas with sub-components; Ishta/Kashta phala; Bhavabala; BAV, SAV, reductions, Shodhya Pinda.
* **Dependencies:** Phases 2–4.
* **Complexity:** H (Cheshta, Kala, Yuddha conventions).
* **Effort:** 3–4 weeks.
* **Acceptance:** Ashtakavarga exact vs JH; Shadbala components within 0.5 virupa, or the difference explained as a named convention; Raman's worked example reproduced.
* **Testing:** component-level fixtures; totals invariants (SAV = 337).
* **Risks:** Cheshta Bala method choice; ambiguity in texts; JH's internal choices not documented.

### Phase 7 · Yogas, doshas, interpretation rules

* **Requirements:** declarative rule format (YAML) with predicates, variants and citations; core Parashari yogas and doshas; functional benefic/malefic tables; explanation output.
* **Dependencies:** Phases 4 and 6.
* **Complexity:** M (engine), H (rule curation).
* **Effort:** 3 weeks.
* **Acceptance:** each rule has ≥ 2 positive and ≥ 2 negative hand-verified test charts; every rule cites its source and variant.
* **Testing:** rule-level unit tests; no interpretation imports in lower layers.
* **Risks:** contested definitions; scope creep. Curation needs an astrologer reviewer.

### Phase 8 · Transits and compatibility

* **Requirements:** transit search (sign/nakshatra ingresses, stations, conjunctions), Sade Sati, Ashtakavarga transit scores; Ashtakoota (36-point) matching and Kuja dosha comparison.
* **Dependencies:** Phases 2–7.
* **Complexity:** M.
* **Effort:** 2 weeks.
* **Acceptance:** ingress times within 1 minute of JH; Ashtakoota scores exact on the reference pairs.
* **Testing:** vectorised search correctness vs brute force.
* **Risks:** regional matching variants (North vs South Indian systems).

### Phase 9 · Validation and benchmarking

* **Requirements:** complete reference set; Horizons fixtures; benchmark suite; validation report.
* **Dependencies:** all previous phases.
* **Complexity:** M.
* **Effort:** 2 weeks.
* **Acceptance:** all tolerances met or explained; benchmark baselines stored; Swiss Ephemeris removed from the repo (per owner decision).
* **Risks:** reference data gaps.

### Phase 10 · Documentation, packaging, production readiness

* **Requirements:** user guide, API reference, conventions guide, SBOM (CycloneDX), THIRD_PARTY_LICENSES, REUSE compliance, PyPI release, kernel download helper with checksums, optional CLI and local API.
* **Dependencies:** Phase 9.
* **Complexity:** L.
* **Effort:** 1–2 weeks.
* **Acceptance:** `pip install` plus a kernel file works fully offline on Linux, macOS and Windows; SBOM generated in CI; v1.0.0 tagged.
* **Risks:** kernel distribution terms (see 06_ephemeris_data.md).

---

**Total:** about 20–24 engineer-weeks for v1.0 (Parashari scope), with the main uncertainty in Phases 6 and 7.

```mermaid
gantt
    dateFormat  YYYY-MM-DD
    title Indicative schedule (1 developer)
    section Foundation
    P1 Research & audit        :done,    p1, 2026-12-29, 7d
    P2 Astronomy core          :active,  p2, after p1, 10d
    P3 Ayanamsa & Panchangam   :         p3, after p2, 15d
    section Charts
    P4 D1 & vargas             :         p4, after p3, 10d
    P5 Vimshottari             :         p5, after p4, 5d
    P6 Strength                :         p6, after p5, 18d
    section Rules & release
    P7 Yogas & doshas          :         p7, after p6, 15d
    P8 Transits & matching     :         p8, after p7, 10d
    P9 Validation & bench      :         p9, after p8, 10d
    P10 Docs & packaging       :         p10, after p9, 8d
```
