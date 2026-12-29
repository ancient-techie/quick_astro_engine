# Changelog

## 0.9.0 (release candidate, 29 Dec 2026)

* Panchangam (Tamil Thirukanitha reference): five limbs with times, Tamil solar calendar, samvatsara, amanta month, muhurtas, Varjyam, Amrita Kalam, horas, Gulika/Mandi points; Tamil almanac tables pluggable.
* Transits (ingress, station, conjunction search; Sade Sati; gochara; Ashtakavarga transits) and matching (Ashtakoota, Tamil 10 Porutham).
* Star-based ayanamsas (True Chitra, True Pushya) and custom ayanamsa models.
* `horoscope()` one-call API; CLI commands panchang, ingress, sadesati, match, serve; local HTTP API.
* Benchmarks, offline-install test, SBOM and build artefacts in CI.

## 0.1.0.dev0

* Phase 1 design documents (docs/01–14, ADRs, research notes).
* Astronomy core on Skyfield + JPL DE440: apparent positions and speeds, mean/true nodes, Asc/MC, whole-sign / equal / Sripati / Placidus houses, polar rule, sunrise/sunset, pre-1972 UT1 handling.
* Seven ayanamsa models (Lahiri matches the Indian Astronomical Ephemeris).
* D1 chart; dignity, friendships, aspects, combustion, war, lordship, functional nature; D1–D60 vargas with 66 named rules.
* Vimshottari dasha (5–6 levels, year-length options).
* Shadbala, Bhava Bala, Ashtakavarga (Raman and BPHS profiles).
* Declarative yoga/dosha rule engine (75 rules).
* JSON output with provenance; `qae` CLI (chart, varga, dasha, strength, yogas, horoscope).
* CI: tests on Python 3.11–3.13, Swiss Ephemeris cross-check job (dev-only), licence allow-list, layer rules, CycloneDX SBOM.
