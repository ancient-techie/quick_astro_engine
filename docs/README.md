# Design documents (Phase 1)

Status: **draft for owner approval**, 29 December 2026.

| # | Deliverable | Document |
|---|---|---|
| 1 | Software Requirements Specification | [01_srs.md](01_srs.md) |
| 2 | Complete feature inventory | [02_feature_inventory.md](02_feature_inventory.md) |
| 3 | Mathematical algorithm inventory | [03_algorithm_inventory.md](03_algorithm_inventory.md) |
| 4 | Astronomical library comparison | [04_library_comparison.md](04_library_comparison.md) |
| 5 | Dependency and licensing audit | [05_licensing_audit.md](05_licensing_audit.md) |
| 6 | Ephemeris data assessment | [06_ephemeris_data.md](06_ephemeris_data.md) |
| 7, 8 | System architecture and module dependency diagrams | [07_architecture.md](07_architecture.md) |
| 9 | Data models and API contracts | [09_data_models_api.md](09_data_models_api.md) |
| 10 | Formula references, conventions, defaults | [10_formula_references.md](10_formula_references.md) |
| 11 | Accuracy validation strategy | [11_validation_strategy.md](11_validation_strategy.md) |
| 12 | Performance benchmarking strategy | [12_performance_benchmarking.md](12_performance_benchmarking.md) |
| 13 | Phased development roadmap | [13_roadmap.md](13_roadmap.md) |
| 14 | Risk and feasibility assessment | [14_risks_feasibility.md](14_risks_feasibility.md) |

Decision records: [adr/](adr/). Source-level research notes (with citations, conflicts and unverified lists): [research/](research/).

## Decisions taken

1. Skyfield + JPL DE440 is the only production backend. ([ADR 0001](adr/0001-astronomy-backend.md))
2. Swiss Ephemeris is dev-only for cross-checking, then removed. ([ADR 0002](adr/0002-swiss-ephemeris-dev-only.md))
3. The project is licensed Apache-2.0. ([ADR 0003](adr/0003-project-license.md))
4. Pre-1972 civil time is treated as UT1. ([ADR 0004](adr/0004-pre-1972-time.md))
5. Ayanamsas are stored as J2000 anchors propagated with IAU 2006 precession. ([ADR 0005](adr/0005-ayanamsa-model.md))
6. The Panchangam reference is a Tamil Thirukanitha almanac. ([ADR 0006](adr/0006-panchangam-reference.md))

## Decisions waiting for the owner

The 27 convention defaults in [10_formula_references.md §A](10_formula_references.md). The ones users notice most are:

* ayanamsa;
* node type;
* house system;
* sunrise definition;
* lunar month;
* dasha year;
* Saptavargaja series;
* Sun minimum Shadbala.

Inputs needed from the owner are listed in [14_risks_feasibility.md](14_risks_feasibility.md): Jagannatha Hora reference exports, printed sources, and the name and sample pages of the Tamil Thirukanitha almanac (chosen 29 Dec 2026).
