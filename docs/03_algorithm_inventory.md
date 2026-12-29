# 03 · Mathematical algorithm inventory

Deliverable 3. Every calculation the engine performs, tagged **A** (astronomical fact or standard model), **M** (mathematical definition) or **T** (traditional convention). Formula details, verse citations and variants are in the research notes: R1 = [astronomy & licensing](research/01_astronomy_libraries_licensing.md), R2 = [ayanamsa, Panchangam, houses](research/02_ayanamsa_panchangam_houses.md), R3 = [vargas, dasha, dignity](research/03_vargas_dasha_dignity.md), R4 = [strength, Ashtakavarga, yogas](research/04_strength_ashtakavarga_yogas.md).

Status: ✅ implemented and tested · 🟡 specified · ⚪ needs a source check before coding.

## Time and astronomy

| # | Algorithm | Tag | Method | Reference | Status |
|---|---|---|---|---|---|
| 1 | Civil time → UTC | M/T | IANA zone via `zoneinfo`, fixed offset, or LMT (lon/15 h); DST gap/overlap detection | R1 §8 | ✅ |
| 2 | UTC/UT1 → TT | A | Skyfield built-in leap seconds and ΔT; pre-1972 civil time read as UT1 | R1 §1; 11_validation | ✅ |
| 3 | Apparent geocentric planet positions | A | JPL DE440 via Skyfield: light-time, aberration, deflection, IAU 2006/2000A | Park et al. 2021; R1 §1 | ✅ |
| 4 | Ecliptic longitude/latitude of date + speeds | A/M | Rotation to true ecliptic and equinox of date; analytic rates | R1 §1 | ✅ |
| 5 | Nutation Δψ, Δε; mean and true obliquity | A | IAU 2000A; IAU 2006 obliquity (Skyfield) | IERS Conventions 2010 | ✅ |
| 6 | Greenwich apparent sidereal time | A | Skyfield `gast` | IERS 2010 | ✅ |
| 7 | Mean lunar node | A/M | Chapront et al. 1998 polynomial (Meeus 47.7) + Δψ | R2 §2 | ✅ |
| 8 | True (osculating) lunar node | M | Node of h = r × v of geocentric Moon | R2 §2 | ✅ |
| 9 | Ascendant, MC | M | atan2 formulas from RAMC, ε, φ; polar "ascendant in the east" rule | Meeus ch. 13–14; R2 §3 | ✅ incl. polar rule |
| 10 | Whole-sign, equal, Porphyry/Sripati houses | M/T | Formulas | R2 §3 | ✅ |
| 11 | Placidus houses (KP) | M | Iterative semi-arc trisection | R2 §3 | ✅ |
| 12 | Sunrise/sunset | A/T | Skyfield search with configurable horizon: centre geometric (Hindu) / upper limb + 34′ refraction | R1 §1, R2 §4 | ✅ backend; convention setting 🟡 |
| 13 | Moon phases, new/full moon, sankranti | A | Root-finding on elongation and sidereal solar longitude | R2 §5 | 🟡 |
| 14 | Retrograde / station | A | Sign of geocentric longitude speed; station = speed root | R3 §6 | ✅ retrograde flag |
| 15 | Combustion | T | Angular distance from Sun ≤ orb (Surya Siddhanta orbs; Mercury 12°/14°, Venus 8°/10° retro/direct) | R3 §6, R2 §7 | 🟡 (Moon 12° orb ⚪) |

## Sidereal layer

| # | Algorithm | Tag | Method | Reference | Status |
|---|---|---|---|---|---|
| 16 | Epoch-defined ayanamsas | T + M | Mean value at J2000 + IAU 2006 p_A; true = mean + Δψ | R2 §1 | ✅ Lahiri, Lahiri-ICRC, Lahiri-1940, Raman, KP-old, Yukteshwar, Fagan-Bradley |
| 17 | Star-based ayanamsas | T + A | True Chitra: λ(Spica) − 180°; Pushya-paksha: λ(δ Cnc) − 106° | R2 §1 | 🟡 |
| 18 | Sign, nakshatra, pada | M | floor(λ·n/360) with n = 12, 27, 108 | R2 §5 | ✅ |

## Panchangam

| # | Algorithm | Tag | Method | Reference | Status |
|---|---|---|---|---|---|
| 19 | Tithi | M | (λ☾ − λ☉)/12°; independent of ayanamsa | R2 §5 | 🟡 |
| 20 | Nakshatra (Moon) | M | sidereal λ☾ / 13°20′ | R2 §5 | 🟡 |
| 21 | Yoga | M | (sidereal λ☉ + λ☾)/13°20′ | R2 §5 | 🟡 |
| 22 | Karana | M/T | half-tithi; 7 movable cycling + 4 fixed (Shakuni, Chatushpada, Naga, Kimstughna) | R2 §5 | 🟡 |
| 23 | Vara | T | weekday of the sunrise that begins the Vedic day | R2 §4 | 🟡 |
| 24 | Element end-times | M | bracket on a grid, refine with Brent/secant to < 1 s | R2 §5 | 🟡 |
| 25 | Lunar month, adhika/kshaya, samvatsara | T | amanta (default) / purnimanta; month named by sidereal Sun at new moon; southern 60-year cycle | R2 §5 | 🟡 (Jovian samvatsara ⚪) |
| 26 | Rahu Kalam, Yamagandam, Gulika Kalam | T | day ÷ 8, weekday segment table | R2 §6 | 🟡 |
| 27 | Abhijit, Durmuhurtam | T | day ÷ 15 muhurtas; weekday table | R2 §6 | 🟡 (Durmuhurtam table ⚪) |
| 28 | Varjyam, Amrita Kalam | T | nakshatra-specific ghati offset scaled to actual nakshatra length | R2 §6 | 🟡 (Amrita table ⚪) |
| 29 | Gulika / Mandi (points) | T | ascendant at start (Gulika) / middle (Mandi) of Saturn's portion | R2 §6 | 🟡 |
| 30 | Hora (planetary hours) | T | Chaldean order from the day lord | R2 §6 | 🟡 |

## Charts

| # | Algorithm | Tag | Method | Reference | Status |
|---|---|---|---|---|---|
| 31 | D1 assembly | M | combine 3–18 | — | ✅ |
| 32 | D2–D60 vargas, BPHS rules | T | per-division mapping functions; half-open boundaries in integer arc-seconds | R3 §1 | 🟡 |
| 33 | Varga variants (D2, D3, D24, D60 and others) | T | named alternative mappings | R3 §1.3 | 🟡 (some ⚪) |
| 34 | Exaltation / debilitation / moolatrikona / own | T | BPHS 3.49–54 tables | R3 §3 | 🟡 |
| 35 | Natural, temporary, compound friendship | T/M | BPHS 3.55–58 | R3 §3 | 🟡 |
| 36 | Graha drishti (house-based) | T | 7th for all; Mars 4/8, Jupiter 5/9, Saturn 3/10; nodes none by default | R3 §4 | 🟡 |
| 37 | Sphuta drishti (virupas) | M/T | piecewise linear by angular distance; Raman add-on for specials | R3 §4.2 | 🟡 |
| 38 | Lordship, functional nature, yogakaraka | T | algorithmic from BPHS 34 principles; table as test data | R3 §5 | 🟡 |

## Dasha

| # | Algorithm | Tag | Method | Reference | Status |
|---|---|---|---|---|---|
| 39 | Vimshottari balance | M/T | (1 − fraction of Moon's nakshatra traversed) × lord's years | R3 §2.2 | 🟡 |
| 40 | Sub-periods to 5 levels | M | parent × lord years / 120, starting from parent lord | R3 §2.3 | 🟡 |
| 41 | Year length | T | 365.25 d default; 360, 365.2422, 365.25636 options | R3 §2.4 | 🟡 |

## Strength

| # | Algorithm | Tag | Method | Reference | Status |
|---|---|---|---|---|---|
| 42 | Sthana Bala (5 parts) | T/M | Uchcha, Saptavargaja, Ojayugma, Kendradi, Drekkana | R4 §1.1 | 🟡 |
| 43 | Dig Bala | M/T | distance from powerless point / 3 | R4 §1.2 | 🟡 |
| 44 | Kala Bala (9 parts) | A/T | Nathonnatha, Paksha, Tribhaga, Abda, Masa, Vara, Hora, Ayana (declination), Yuddha | R4 §1.3 | 🟡 |
| 45 | Cheshta Bala | A/T | seeghrochcha / cheshta kendra from mean and true longitudes; speed method optional | R4 §1.4 | 🟡 |
| 46 | Naisargika, Drik Bala | T/M | fixed values; aspect virupas | R4 §1.5–1.6 | 🟡 |
| 47 | Ishta / Kashta Phala | M/T | √(Uchcha × Cheshta) (Raman) | R4 §1.8 | 🟡 |
| 48 | Bhava Bala | T | lord strength + bhava dig + bhava drishti + additions | R4 §2 | 🟡 |
| 49 | Ashtakavarga BAV/SAV | T | benefic-place tables; totals 48/49/39/54/56/52/39 = 337 | R4 §3 | 🟡 (Moon/Venus variant cells ⚪) |
| 50 | Trikona / Ekadhipatya shodhana, Shodhya Pinda | T | reduction rules, multipliers | R4 §3.4–3.6 | 🟡 (wording ⚪) |

## Rules

| # | Algorithm | Tag | Method | Reference | Status |
|---|---|---|---|---|---|
| 51 | Yoga / dosha detection | T | declarative predicates over computed charts; each rule cites a source and names its variant | R4 §4–5 | 🟡 |

**Total:** 51 algorithm families. 16 are implemented in the prototype (fully or in part). Every 🟡 has a written formula in the research notes. Every ⚪ needs a clean printed source or an owner decision before release (list in 14_risks_feasibility.md).
