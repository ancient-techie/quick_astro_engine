# 14 · Risk and feasibility assessment

Deliverable 14.

## Feasibility verdict: **feasible**, with the astronomy risk already retired

The prototype shows the hardest technical part already works with fully permissive dependencies:

* JPL DE440 positions;
* nodes, ascendant, houses and seven ayanamsa models;
* civil-time handling, including the pre-1972 UT1 issue.

Measured accuracy is far inside astrological needs, and a D1 chart takes about 8 ms. The remaining risk is **not** astronomy; it is the **traditional rules**. Many tables and formulas exist in competing versions, and some could only be read from OCR scans or secondary sources during research.

## Risk register

| # | Risk | Likelihood | Impact | Mitigation | Owner action needed |
|---|---|---|---|---|---|
| R1 | Traditional tables taken from OCR or secondary sources are wrong in individual cells (Ashtakavarga variants, Durmuhurtam, Amrita Kalam, D60 labels) | Medium | High (wrong results that look plausible) | Each table cites its source; blocked (⚪) items need a clean printed source; cell-level tests against JH exports | Provide or approve printed sources: Santhanam BPHS, Raman *Graha and Bhava Balas* |
| R2 | JH defaults are undocumented, so "matches JH" is ambiguous | High | Medium | Owner exports reference charts with every JH option recorded; build a `jagannatha_hora` profile from them | Export 10–20 charts |
| R3 | Users compare with Drik-style websites that use other conventions (sunrise, ayanamsa variant, Varjyam table) | High | Medium (perceived bugs) | Conventions shown in every output; documented comparison guide | Reference chosen: Tamil Thirukanitha. Name the publisher and supply sample pages |
| R4 | JPL kernel redistribution terms are informal (NAIF rules page, no SPDX licence) | Low | Medium | Ship unmodified, attribute, keep out of the Apache tree; users can supply their own file | None |
| R5 | Skyfield private attributes (nutation, obliquity) change in a future release | Low | Medium | Pinned version range; a test asserts known J2000 values | None |
| R6 | ΔT tables in Skyfield update between versions, shifting recent and future charts by a fraction of a second | Medium | Low | Record Skyfield version and ΔT in result provenance | None |
| R7 | Historical Indian time zones (Bombay Time until about 1955, wartime +6:30) are not fully in the IANA database | High for pre-1955 charts | High (lagna shifts by degrees) | Curated, sourced override table; require explicit offset when uncertain; warning in output | Confirm sources |
| R8 | High-latitude charts (> 66°): ascendant unstable, Placidus undefined, sunrise may not occur | Low | Medium | Polar ascendant rule, explicit errors and warnings, tests | None |
| R9 | Floating-point edges at sign, nakshatra and varga boundaries | Medium | Medium | Multiply-before-divide indexing (done), integer arc-second arithmetic for vargas, boundary sweep tests | None |
| R10 | AGPL code influence (Swiss Ephemeris, PyJHora, drik-panchanga read during research) | Low | High (licence contamination) | Clean-room rule: behaviour and constants from primary sources only; no code copied; SE removed after validation; grep gate in CI | None |
| R11 | Scope creep in yogas/doshas (hundreds of named yogas) | High | Medium | v1.0 limited to the list in 02_feature_inventory.md; rules are data, so more can be added later without code changes | Approve the v1.0 list |
| R12 | Birth-time uncertainty dominates real-world accuracy (1 min moves the lagna ~15′ and dasha dates by days) | Certain | Medium | Sensitivity report option (±N minutes) | None |
| R13 | Shadbala breakdowns differ between BPHS and Raman even when totals agree | High | Low–Medium | Both breakdowns available; tests at component level with profile named | Choose default profile (recommended: Raman) |
| R14 | Development sandbox cannot reach JPL Horizons or NAIF | Certain | Low | Horizons fixtures captured once from an unrestricted machine and committed (JPL data, not AGPL) | Run a provided script once, or allow the hosts |

## Open items blocking specific features (⚪)

From the research notes' "Unverified" lists, consolidated:

1. **JH defaults:** dasha year, ayanamsa variant, sunrise, Mandi, polar lagna, Ashtakavarga table A/B.
2. **Panchangam tables:** Durmuhurtam (Thu/Fri and Tuesday night), Amrita Kalam, Mula Varjyam (56 vs 20 + 56), night Rahu Kalam, Mandi ghati verse.
3. **Moon combustion orb:** 12° not found in Surya Siddhanta ch. 9.
4. **Vargas:** D60 benefic/malefic labels; Raman hora, Kalachakra and nadi navamsa rules.
5. **Ashtakavarga:** ~~Moon/Venus variant cells~~ resolved (BPHS ch. 66, Table B); still open: shodhana wording; Virgo multiplier (5 vs 6).
6. **Raman's *Graha and Bhava Balas*,** read directly: Saptavargaja series, Drekkana order, Yuddha formula, Bhava Dig Bala, Sun minimum.
7. **Yoga sources:** classical sources for Chandra-Mangala and Budha-Aditya; Phaladeepika 7.30 Neecha Bhanga condition; Kuja dosha house set.
8. **Rahu/Ketu dignity and aspects:** no primary citation; off by default.
9. **Pre-1955 Indian time zones:** primary sources.
10. **DE440 checksum:** check once against NAIF's official list.
11. **Tamil Thirukanitha conventions:** sunrise definition, month day-start rule, ayanamsa variant, Nalla Neram and Gowri Nalla Neram tables, Soolam directions, Tamil yogam (Amirtha/Siddha/Marana) table. Confirm from the chosen almanac.
12. **Vakya Panchangam is out of scope.** It uses traditional verse formulas, not modern astronomy, and will not match this engine.

## Open items found during implementation (Phases 4–7)

All are implemented as options with the stated default and marked `UNVERIFIED` in code.

* **Vargas:** D10 "reverse 9th" reading; D60 benefic/malefic labels (#13, #57 disputed); Kashinatha and Raman hora, Kalachakra and nadi navamsa not implemented (no sourced definition); varga-group verse numbers.
* **Dignity and status:** alternative moolatrikona ranges; Rahu/Ketu dignity and aspect variants; Moon combustion orb 12°; 1° planetary-war rule; deeptamsa orbs; Laghu Parashari 8th-lord exemptions (off by default).
* **Functional nature:** computed from BPHS 34 principles; 54 of 59 BPHS classifications match. The 5 differences (Cancer–Jupiter, Virgo–Mercury, Libra–Mars, Capricorn–Mercury, Capricorn–Moon) are documented convention differences.
* **Aspect strength:** whether Raman caps the special-aspect add-on at 60 virupas (Saturn 60–90° reaches 90 uncapped).
* **Dasha:** Yogini table and start rule; Ashtottari start rule and applicability.
* **Shadbala:** Raman's Cheshta mean-longitude tables (Mercury differs by ~4 virupas from his example); which planets make Mercury malefic; twilight rule (off); 7-rupa Bhava minimum; equal vs unequal horas; whether Raman folds Dig Bala (his example shows 64.30 > 60).
* **Ashtakavarga:** benefic-place tables verified against BPHS ch. 66 (Santhanam) on 29 Dec 2026 (Moon and Venus every cell; Mars, Jupiter and Saturn per-house counts); still open: who counts as an occupant in Ekadhipatya shodhana (default: seven planets).
* **Yogas:** Kuja dosha cancellations reported but not applied; Neecha Bhanga PD 7.26 reading of "kendra from the Moon"; Adhi yoga reading; Raja-yoga dusthana exclusion applied by default; Pitru dosha off by default; Kuja rasi-sandhi, "both partners manglik", Budha-Aditya orb, Vesi/Vasi sub-types not implemented.

## Open items found during implementation (Phases 3 and 8)

* **Panchangam:** Gowri table (Pambu, via Drik Panchang; Saturday-night row as published), Soolam (direction, Parigaram and duration; two to three sources agree) and the Thirukanitha Tamil yogam table (thirukanithapanchangam.com; 8 cells differ from a Vakya site, listed in `TAMIL_YOGAM_DISPUTED`; the 7 Prabalarishta cells are single-source) ship by default (30 Dec 2026). There is no fixed Nalla Neram table: published daily times differ from week to week for the same weekday, so Nalla Neram stays derived from Gowri. Still open: month-start rule confirmed by a Thirukanitha source; samvatsara anchor (1987 = Prabhava); ritu pairing and Tamil spellings; Amrita Kalam table (single source); Mula Varjyam (56 vs 20); second Durmuhurtam table; night Gulika/Yama rule; lunar-month naming citation.
* **Transits and matching:** Gana and Yoni star tables, enemy yonis, Rajju, Vedha, Vasya lists and the Stree Deergha, Rasi, Rasi Adhipathi and Mahendra rules were checked against published tables on 30 Dec 2026 (source differences are options). Still open: the Ashtakoota point tables (Varna, Vashya groups and points, Yoni 1/2/3 cells, Gana points, Graha Maitri scale); Phaladeepika gochara/vedha table; Sade Sati/Kantaka house sets; parihara rules. Male/female yoni is not implemented. The Kuja "both partners have it → balanced" rule (no classical source) is opt-in; Choghadiya good/neutral/bad labels are unverified. The web search tool returned no table text, so these need a printed Muhurta Chintamani/Phaladeepika or the owner's almanac.

## Owner decision, 30 Dec 2026: Jagannatha Hora comparison skipped

Jagannatha Hora runs only on Windows and the owner's machine is a Mac, so the planned comparison against its output (R2) is not done. Coverage instead:

* Ashtakavarga tables are verified against BPHS ch. 66 itself.
* Shadbala minimums are verified against BPHS 27.32–33.
* Dasha, vargas and most Shadbala components agree with PyJHora, an independent implementation of Jagannatha Hora's methods.

Two known Shadbala differences remain, each about 1 virupa: Mercury's Cheshta (mean-longitude tables) and the Dig Bala cap at 60. Both are documented and accepted.

## Effort and confidence

About 20–24 engineer-weeks to v1.0 (see 13_roadmap.md). Confidence:

* **high** for Phases 2–5;
* **medium** for Phase 6 (Shadbala conventions) and Phase 7 (rule curation, which needs an astrologer reviewer).
