# 11 · Accuracy validation strategy

Deliverable 11. Accuracy is the core requirement, so every number the engine produces needs an independent reference and a written tolerance. A disagreement is classified before it is fixed: **error** (ours is wrong), **convention** (both are right under different settings) or **reference error** (the reference is less precise).

## Reference sources, by layer

| Layer | Primary reference | Secondary / cross-check | Notes |
|---|---|---|---|
| Planet positions | JPL Horizons (same DE kernels, independent code) | Swiss Ephemeris (dev-only), Astropy/ERFA | Horizons values captured once into fixture files with query parameters recorded |
| Time scales | IERS Bulletins, USNO ΔT tables | Skyfield's built-in tables | Pre-1972 civil time is read as UT1 (see below) |
| Solstices, equinoxes, phases | USNO / HM Nautical Almanac Office published times | Skyfield almanac | Astronomical facts with published minutes |
| Sunrise / sunset | USNO, Rashtriya Panchang (Positional Astronomy Centre) | Jagannatha Hora | Convention-dependent: limb, refraction, elevation |
| Ayanamsa | ICRC 1956 definition, Indian Astronomical Ephemeris annual values | Swiss Ephemeris, JH | Mean vs true (nutation) stated per value |
| Panchangam | **A Tamil Thirukanitha (Drik) almanac** (owner decision); Rashtriya Panchang for the shared astronomical elements | JH; Drik-style sites for spot checks only (proprietary, not redistributed) | End-times compared in minutes |
| D1, vargas, dasha, Shadbala, Ashtakavarga | Jagannatha Hora exports (reference charts) | Worked examples in B.V. Raman's *Graha and Bhava Balas*, BPHS | Conventions set to match JH options when comparing |
| Yogas | Hand-verified charts with written reasoning | JH yoga list | Rule-by-rule, citing the text |

Jagannatha Hora is free but closed source and Windows-only. It is used only as a comparison oracle: its exported numbers become test fixtures, and no JH code or data tables are copied.

## Tolerances (acceptance criteria)

| Quantity | Tolerance vs JPL Horizons | vs Swiss Ephemeris (Moshier) | vs JH |
|---|---|---|---|
| Sun, Mercury–Saturn longitude | ≤ 0.1″ | ≤ 1.5″ | ≤ 1″ (display precision) |
| Moon longitude | ≤ 0.1″ | ≤ 5″ (Moshier's error) | ≤ 1″ |
| Latitude | ≤ 0.1″ | ≤ 3″ | — |
| Mean node | ≤ 0.1″ (formula) | ≤ 0.5″ | ≤ 1″ |
| True node | — | ≤ 3″ using SE's own Moon state; ≤ 60″ against SE Moshier output | ≤ 1′ |
| Lahiri ayanamsa | ≤ 0.1″ vs IAE 2019 | ≤ 0.01″ | ≤ 1″ |
| Ascendant / MC | ≤ 1″ given the same UT1 | ≤ 5″ at UT1 | ≤ 1″ |
| Sunrise / sunset | ≤ 10 s vs USNO (same definition) | — | ≤ 1 min (convention noted) |
| Panchangam end-times | — | — | ≤ 1 min |
| Varga signs | exact | — | exact (same convention) |
| Vimshottari dates | — | — | ≤ 1 min at the same year length |
| Shadbala components | — | — | ≤ 0.5 virupa per component; flag larger as convention questions |
| Ashtakavarga | exact | — | exact |

Planetary tolerances are far tighter than astrology needs: a 1-minute birth-time error moves the Moon about 30″ and the ascendant about 15′.

## Measured against JPL Horizons (29 Dec 2026)

1,400 positions (Sun, Moon, Mercury–Saturn × 200 instants, 1850–2150) from the JPL Horizons API, in `tests/fixtures/horizons.json`:

| Quantity | Result |
|---|---|
| Absolute longitude difference | ≤ 0.37″ (1850), ≤ 0.10″ in 1970–2030 |
| Same, after removing the common frame offset (Horizons uses IAU 1976/1980 precession-nutation, Skyfield IAU 2006/2000A) | Moon 0.012″, Mercury/Venus/Mars ≤ 0.005″, Jupiter 0.072″, Saturn 0.051″ (barycentre vs planet centre) |
| Latitude | ≤ 0.07″ |

## Panchangam vs a Thirukanitha reference (29 Dec 2026)

Compared with Drik Panchang's Tamil (Thiru Ganita) daily pages for Chennai on 8 dates in 2024–2026, using our `UPPER_LIMB_REFRACTED` sunrise (the definition Drik uses). Drik prints whole minutes, so a difference of 0–59 s means the same printed minute. Drik is a proprietary site, so its values were compared but not committed.

| Element | Compared | Result |
|---|---|---|
| Tithi / Karana ends | 28 | all within 90 s (most within the printed minute) |
| Nakshatra ends | 8 | all within 61 s |
| Yoga ends | 9 | all within 90 s |
| Sunrise / sunset | 16 | all within 32 s |
| Rahu Kalam, Amrita Kalam, Varjyam starts | 27 | within 60 s, once Mula's second Varjyam (20 ghatis) is on, now the default |

The residual ~30 s on some tithi/karana ends is consistent with a different aberration convention (to confirm against the printed almanac).

Also confirmed from the same source: the Tamil month starts the same day when the sankranti is before sunset, otherwise the next day, which is our default.

## Measured so far (prototype on DE440, 300 random instants, 1901–2050)

Maximum absolute differences against Swiss Ephemeris in Moshier mode (pyswisseph 2.10.3, no SE data files):

| Quantity | Max diff |
|---|---|
| Sun | 0.26″ |
| Mercury / Venus / Mars | 0.42″ / 0.70″ / 0.55″ |
| Jupiter / Saturn | 0.79″ / 0.60″ |
| Moon | 3.5″ (Moshier lunar theory) |
| Mean node | 0.11″ |
| True node | 39.5″; **2.6″** when our formula is fed SE's own Moon state vector, so the method matches and the gap is Moshier's Moon velocity |
| Lahiri (true) ayanamsa | 0.002″ (J2000-anchor model); also matches IAE 2019 published values within 0.1″ (tests) |
| Placidus cusps | 0.0004″ (3,000 random cases, \|φ\| < 60°) |
| Polar ascendant (67°–80°) | identical (eastern-hemisphere rule) |
| Ascendant / MC | 38″ / 35″ at UTC; the gap is SE treating UTC as UT1 (up to 0.9 s) and SE's different ΔT forecast after 2026 (3 s by 2052). It drops below 5″ at the same UT1 |

### Finding: pre-1972 time scale

Skyfield's `utc` scale extends atomic UTC backwards (TAI − 10 s). Civil time before 1972 followed the Earth's rotation (UT1), so treating an old birth time as Skyfield-UTC shifts it by up to 42 s around 1900. That is 25″ for the Moon and 10′ for the ascendant. The backend now reads pre-1972 instants as UT1. Regression test: `test_pre_1972_time_is_ut1`.

## Test types

| Type | What | Where |
|---|---|---|
| Unit | Pure maths: placement boundaries, house formulas, node formulas, ayanamsa epoch value, time-zone edge cases | `tests/test_pure_math.py` |
| Integration | Backend + chart assembly against astronomical facts (solstice instants, sunrise) | `tests/test_ephemeris.py` |
| Validation | Comparison with external reference data | `tests/test_validation_horizons.py` (1,400 JPL Horizons positions); IAE ayanamsa values in `tests/test_ephemeris.py`. The Swiss Ephemeris cross-check tests were removed on 29 Dec 2026 (ADR 0002); their results are recorded below |
| Regression | Frozen JSON outputs for ~50 reference charts; any change must be explained in the PR | `tests/regression/` (Phase 2–4) |
| Boundary | Instants within ±1 s of sign, nakshatra, pada, tithi and dasha changes; DST gaps/overlaps; dates near kernel limits; high latitudes (> 66°) | throughout |
| Historical | Charts from 1850–1950 with LMT and pre-standard zones (Bombay/Calcutta time) | Phase 3 |
| Property-based | Invariants such as "Ketu = Rahu + 180°", "sum of Vimshottari = 120 y", "SAV = 337" (Hypothesis, MPL-2.0, dev-only) | Phase 4+ |

## Reference chart set (needed from the project owner)

10–20 charts exported from Jagannatha Hora with all settings recorded (ayanamsa, node type, house system, varga options, dasha year), using public-figure or synthetic birth data only. Each fixture stores: input, settings, JH version, and every value to compare.

## Classifying disagreements

```
difference > tolerance
  ├─ reproducible with matching settings?  no → convention (document in 10_formula_references.md)
  ├─ reference less precise (e.g. Moshier Moon)? → reference error (document, keep tolerance)
  └─ otherwise → engine error (fix, add regression test)
```

## Tamil table and Porutham checks (30 Dec 2026)

Tables read from public web pages and compared; no page data is stored in the repository apart from the rule tables themselves, with their sources named in code.

| Table | Default from | Checked against | Result |
|---|---|---|---|
| Tamil yogam (7 × 27) | thirukanithapanchangam.com weekday table | astrotamil.co.in daily pages, 1 Jan – 28 Dec 2026 (Vakya, three categories); tamil.oneindia.com 30 Dec 2026 | 102 of 110 comparable cells agree; 8 differ (`TAMIL_YOGAM_DISPUTED`); 7 Prabalarishta cells single-source |
| Soolam direction | Drik Panchang daily pages | thirukanithapanchangam.com, 27 Dec 2026 – 2 Jan 2027 | 7 of 7 agree |
| Soolam Parigaram | thirukanithapanchangam.com | calendar.tamildot.com (7 of 7), astroica.com (2 of 2 shown) | agree |
| Soolam duration (nazhigai) | thirukanithapanchangam.com | astroica.com (Wednesday 16, Saturday 8) | agree |
| Fixed Nalla Neram | none | astrotamil.co.in, tamil.oneindia.com | not a fixed weekday table (times change week to week); not added |
| Porutham: Gana, Yoni, enemy yonis, Rajju, Vedha | engine tables | findyourfate.com, hindutone.com | agree |
| Porutham: Mahendra | without 19 | findyourfate.com and a porutham PDF (without 19); hindutone.com (with 19) | default changed; 19 is an option |
| Porutham: Vasya lists | engine table + Virgo for Scorpio | astroved.com (12 of 12 after the change) | findyourfate.com differs on 4 rows (regional) |
| Porutham: Dina, Rasi | remainder rule; {1, 7, 9, 10, 11} | hindutone.com agrees; findyourfate.com differs | alternatives are options |
