# Changelog

## Unreleased

* Batch API: many instants in one vectorised call. `SkyfieldBackend.bodies_at`, `lunar_nodes_at`, `heliocentric_at`, `earth_orientation_at` (TT Julian Date arrays) and `jd_tt_from_utc_jd` / `utc_jd` (civil Julian Dates, the same pre-1972 UT1 rule as `time`); `chart.batch.sidereal_positions`, `ascendants`, `heliocentric_positions` with the settings' ayanamsa and node. Each element equals the scalar API to a few milliarcseconds.
* Fast nutation for arrays (`fast_nutation=True`, the default for 16+ instants): interpolated IAU 2000A for dense arrays, IAU 2000B for sparse ones.
* Moonrise and moonset: `SkyfieldBackend.moon_events`, apparent upper limb by default, or the ecliptic-point ("Hindu") rising with `ecliptic_point=True` (UNVERIFIED against a primary text).
* Transit search (`find_ingresses`, `find_stations`, `find_longitude_crossings`, Sade Sati) much faster: grids evaluated in one call each, every bracket narrowed in vectorised passes (all brackets in one call a pass) before the unchanged refinement. A century of Saturn's ingresses: ~11 s -> ~0.4 s; a decade of true-node ingresses ~32 s -> ~1.5 s.
* `panchangam()` ~5x faster (~500 -> ~110 ms a day): `panchang.sky.InterpolatedSky` serves the limb searches from cached vectorised samples; every field identical to the exact `Sky`, every instant within 0.03 s.

## 1.0.0 (30 Dec 2026)

* Tamil yogam (Amirtha / Siddha / Marana / Prabalarishta) on by default: the Thirukanitha weekday x nakshatra table (thirukanithapanchangam.com), cross-checked with a year of astrotamil.co.in daily pages (102 of 110 comparable cells agree; the 8 that differ are listed in `TAMIL_YOGAM_DISPUTED`).
* Soolam: Parigaram remedies and the Soola dosha window (nazhigai from sunrise) by default; two to three sources agree on each.
* Porutham rules checked against published tables: Mahendra now passes 4, 7, 10, 13, 16, 22, 25 (19 is an option); Scorpio's Vasya list adds Virgo; Dina, Mahendra and Rasi variants are options. Gana, Yoni, Rajju and Vedha tables confirmed.
* No fixed Nalla Neram table: the almanacs' daily times are not fixed per weekday, so Nalla Neram stays derived from the Gowri table.
* `qae panchang` text output now shows Nalla Neram, Tamil yogam and Soolam.
* Ashtakavarga: BPHS Table B is now the default for both strength profiles. Verified against BPHS ch. 66 (Santhanam): Moon and Venus tables cell by cell; Mars, Jupiter and Saturn per-house counts.
* Shadbala minimums confirmed against BPHS 27.32–33.
* Soolam directions by weekday ship by default.

## 0.9.1 (29 Dec 2026)

* Validated against 1,400 JPL Horizons positions (≤ 0.07″ after the frame-model offset) and a Thirukanitha Panchangam reference (Drik Panchang, Chennai, within 90 s).
* Gowri Panchangam table (Pambu, as published) by default; second Mula Varjyam on by default.
* New: lunar and solar eclipses, Choghadiya, Kuja dosha comparison for two charts, offline place lookup (GeoNames) and `--place` on every command.
* Swiss Ephemeris removed (ADR 0002); PyPI release workflow (trusted publishing).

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
