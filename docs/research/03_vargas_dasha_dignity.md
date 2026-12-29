# 03 — Chart-level rules: Vargas, Vimshottari Dasha, Dignity, Aspects, Lordship, Combustion, Conjunction

Research note for an open-source, offline Parashari engine (Python). This note gives the **rules only**. No code was copied from any project. Third-party code was read only to check formulas against the texts.

**Labels:** (A) astronomical, meaning it depends on the ephemeris or physical sky. (M) mathematical, meaning a deterministic mapping or arithmetic. (T) traditional, meaning a textual or interpretive convention.
**Sign index:** 0 = Aries … 11 = Pisces. *Odd signs* (1-based) = indices 0,2,4,6,8,10. *Even signs* = 1,3,5,7,9,11.
**Modality:** movable (chara) = 0,3,6,9; fixed (sthira) = 1,4,7,10; dual (dvisvabhava) = 2,5,8,11.
**Element:** fire = 0,4,8; earth = 1,5,9; air = 2,6,10; water = 3,7,11.
**Input:** sidereal longitude `L` in [0,360). `s = floor(L/30)`, `d = L - 30*s` (degrees within the sign).

## 0. Sources used and their status

| Source | Use | Status / licence |
|---|---|---|
| BPHS, Santhanam-style English text (archive.org djvu text "BrihatParasharaHoraSastraVedicAstrologyEbook") | Ch.3 (dignity, friendship), Ch.6 (vargas), Ch.26 (drishti), Ch.27 (shadbala), Ch.34 (yogakarakas), Ch.46 (dasas) | The translator is not named in the file. It carries "Addition from Santhanam" notes. Sloka numbers below follow that file. **Santhanam and G.C. Sharma numbering may differ by a few slokas.** |
| BPHS Ch.6 Sanskrit with verse-by-verse gloss (enjoylearningsanskrit.com/scriptures/parashara/chapter-6) | Varga verses 5–40 | Verse numbering agrees with the file above |
| P.V.R. Narasimha Rao (PVR), *Vedic Astrology: An Integrated Approach*, Ch.6 (vargas), Ch.16 (Vimsottari), Table 6 | Cross-check | Book (free PDF, author-distributed) |
| PVR, "Parasara's D-24" (vedicastrologer.org/articles/para_d24.pdf) | D24 variant | Article |
| Surya Siddhanta Ch.9 (swaveda.com/texts/surya-siddhanta/9/) | Combustion / heliacal limits | Classical text |
| **PyJHora** (naturalstupid), v5.0.8.5 sdist from PyPI | Cross-check of JH-style options and constants | **AGPL-3.0-or-later** (LICENSE file and PyPI metadata). Read only, nothing copied. |
| **VedAstro** | Not read in depth | **MIT** (LICENSE.md, "Copyright (c) 2014–2022 VedAstro") |
| **kerykeion** (Western) | Not needed for these rules | **AGPL-3.0** (LICENSE) |
| **drik-panchanga** (webresh fork of bdsatish) | Not needed for these rules | **AGPL-3.0-or-later** (README "License" section and source header) |
| dekhopanchang.com/en/learn/dasha-year-length; roxyapi.com blog; shyamasundaradasa.com "How long is a year" | Year-length conventions | Secondary sources |
| Wikipedia "Shashtyamsha"; theastrosecrets.blogspot.com; barbarapijan.com D60 table | D60 names | Secondary sources. They conflict (see §1.5). |

The AGPL projects (PyJHora, kerykeion, drik-panchanga) must not be vendored or ported line by line if the engine is to carry a permissive licence. Re-deriving the rules from the texts, as done here, is the clean path.

---

## 1. Divisional charts (vargas)

### 1.1 Generic helpers (M)

```
part(d, n)          = floor(d * n / 30)          # 0..n-1; use half-open [a,b) parts
varga_deg(d, n)     = (d * n) mod 30             # longitude inside the varga sign
is_odd(s)           = (s % 2 == 0)               # 0-based index: Aries(0) is odd
modality(s)         = s % 3      # 0 movable, 1 fixed, 2 dual
element(s)          = s % 4      # 0 fire, 1 earth, 2 air, 3 water
```

**Boundary rule (M).** Every part is half-open, `[a, b)`. A body at exactly 15°00'00" of a sign is in the 2nd hora. Compute `d*n` with a robust floor. One way is to work in integer arc-seconds or milli-arcseconds: `part = (d_mas * n) // (30*3600*1000)`. Another is to add an epsilon guard. This avoids `14.999999999 → part 0` flips that come from float noise. Some implementations differ here: PyJHora's D30 table uses closed intervals and takes the first match. Treat exact-boundary cases as convention-sensitive in the test suite.

### 1.2 BPHS (Parashari) rules — BPHS Ch.6, verse numbers in brackets

`k = part(d, n)`. The result is the varga sign index.

| Varga | Part size | BPHS rule (algorithm) | Notes |
|---|---|---|---|
| D1 Rasi | 30° | `s` | — |
| D2 Hora [5–6] | 15° | Odd sign: k=0 → Leo(4) (Sun), k=1 → Cancer(3) (Moon). Even sign: k=0 → Cancer, k=1 → Leo. | (T) Only Leo and Cancer appear. Verse 6 also says the 24 horas are "counted from Aries". This phrase is the textual hook for the cyclic (parivritti) variant. |
| D3 Drekkana [7–8] | 10° | `(s + 4k) mod 12` (1st, 5th, 9th from the sign) | Verse 7 also mentions 36 drekkanas "in three cycles from Aries". This is the hook for parivritti-traya. Deities: Narada / Agastya / Durvasa. |
| D4 Chaturthamsa [9] | 7°30' | `(s + 3k) mod 12` (1st, 4th, 7th, 10th) | Deities: Sanaka, Sananda, Kumara, Sanatana |
| D7 Saptamsa [10–11] | 4°17'8.57" | Odd: `(s + k) mod 12`. Even: `(s + 6 + k) mod 12` | Verse 11 gives the 7 "juices" (salt-water … pure water), reversed in even signs |
| D9 Navamsa [12] | 3°20' | Movable: from s. Fixed: from the 9th of s. Dual: from the 5th of s → `(start + k) mod 12`. Equivalent by element: fire → Aries, earth → Capricorn, air → Libra, water → Cancer. | **(M) identity:** `D9 = floor(L / (10/3)) mod 12`. In other words, BPHS navamsa equals "cyclic from Aries". |
| D10 Dasamsa [13–14] | 3° | Odd: `(s + k)`. Even: `(s + 8 + k)` (from the 9th) | Deities: the 10 dikpalas, Indra … Ananta, reversed in even signs |
| D12 Dwadasamsa [15] | 2°30' | `(s + k) mod 12` | Deities: Ganesha, Ashvini-kumaras, Yama, Ahi (Sarpa), repeating |
| D16 Shodasamsa [16] | 1°52'30" | Movable: Aries + k. Fixed: Leo + k. Dual: Sagittarius + k | Deities: Brahma, Vishnu, Shiva, Surya (reversed in even signs) |
| D20 Vimsamsa [17–21] | 1°30' | Movable: Aries + k. **Fixed: Sagittarius + k. Dual: Leo + k** | Note that the fixed/dual starts are the reverse of D16. Separate lists of feminine deities for odd and even signs. |
| D24 Chaturvimsamsa / Siddhamsa [22–23] | 1°15' | Odd: Leo(4) + k. Even: Cancer(3) + k | Deities: Skanda … Bhima (reversed in even signs) |
| D27 Bhamsa / Nakshatramsa [24–26] | 1°6'40" | Fire: Aries + k. Earth: Cancer + k. Air: Libra + k. Water: Capricorn + k | **(M) identity:** `D27 = floor(L / (30/27)) mod 12`, which is cyclic from Aries |
| D30 Trimsamsa [27–28] | unequal | Odd: [0,5) Mars→Aries(0); [5,10) Saturn→Aquarius(10); [10,18) Jupiter→Sagittarius(8); [18,25) Mercury→Gemini(2); [25,30) Venus→Libra(6). Even (reversed): [0,5) Venus→Taurus(1); [5,12) Mercury→Virgo(5); [12,20) Jupiter→Pisces(11); [20,25) Saturn→Capricorn(9); [25,30) Mars→Scorpio(7) | Lords: Ma, Sa, Ju, Me, Ve over 5,5,8,7,5 degrees. Deities: Agni, Vayu, Indra, Kubera, Varuna (reversed for even). The sign mapping (odd signs to the lord's odd sign, even signs to its even sign) matches PVR Ch.6. |
| D40 Khavedamsa [29–30] | 0°45' | Odd: Aries + k. Even: Libra + k | — |
| D45 Akshavedamsa [31–32] | 0°40' | Movable: Aries + k. Fixed: Leo + k. Dual: Sagittarius + k | Deities: Brahma, Shiva, Vishnu cycling (order depends on modality) |
| D60 Shashtiamsa [33–40] | 0°30' | Verse 33: drop the sign, double the degrees, divide by 12, and count the remainder + 1 **from the sign itself** → `(s + floor(2d)) mod 12` | PVR Ch.6 also says "starts at the rasi itself". Deity order is reversed in even signs (verse 40). |

`(start + k) mod 12` is implied everywhere.

### 1.3 Alternative conventions (as exposed by JH-style software)

These names come from PyJHora's option enums and docstrings, which state that they mirror Jagannatha Hora (JH). The exact wording of JH's own menus is **UNVERIFIED**. All are (T) conventions with (M) mappings.

**Generic families (M):**
- **Parivritti (cyclic):** `D_n = (n*s + k) mod 12`. Counting runs continuously from Aries through all 12n parts. D9 and D27 BPHS rules equal this exactly. D60 "from Aries" is the same as cyclic, because `60s mod 12 = 0`.
- **Parivritti even-reverse:** same continuous count, but within even signs the parts are taken in reverse order. PyJHora calls its D2 version "Parasara / Uma-Shambhu variation".
- **Somanatha (parivritti-alternate):** odd signs take increasing signs from Aries onward, continuing across odd signs. Even signs take decreasing signs from Pisces backward, continuing across even signs. Examples: hora Aries → (Ar, Ta); Taurus → (Pi, Aq); Gemini → (Ge, Cn); Cancer → (Cp, Sg).

**Specific variants:**

| Varga | Variants (names) | Definition |
|---|---|---|
| D2 | Parivritti-dwaya (cyclic hora); Kashinatha hora; Raman hora ("1st/11th, day/night"); Somanatha; Parasara even-reverse | Kashinatha: each 15° half goes to one of the two signs owned by the sign's lord, ordered by odd/even (Sun→Leo, Leo; Moon→Cancer, Cancer; Mars→Scorpio/Aries; Mercury→Virgo/Gemini; Jupiter→Pisces/Sagittarius; Venus→Libra/Taurus; Saturn→Aquarius/Capricorn). Raman's exact rule is **UNVERIFIED**. |
| D3 | Parivritti-traya (cyclic); **Jagannatha drekkana**; Somanatha; even-reverse | Jagannatha: the three drekkanas go to the **movable sign of the sign's element**, then its 5th, then its 9th. Example: Taurus (earth) → Capricorn, Taurus, Virgo. |
| D4, D16, D20, D40, D45 | cyclic, even-reverse, Somanatha | As in the generic families |
| D7 | (a) even starts at the 7th and goes forward (BPHS); (b) even starts at the 7th and goes backward; (c) even reversed so that it ends in the 7th; plus cyclic, even-reverse, Somanatha | — |
| D9 | Krishna Mishra / "uniform" even-reverse navamsa; Kalachakra navamsa (nakshatra-pada table); Rangacharya / Sanjay Rath "nadi navamsa"; Somanatha | Kalachakra navamsa uses a 27×4 table, not a formula. That table is **not reproduced here (UNVERIFIED)**. |
| D10 | (a) even starts at the 9th and goes forward (BPHS); (b) even starts at the 9th and goes backward; (c) even from the reverse 9th, going backward; cyclic (attributed to "Ojha"); Somanatha | — |
| D12 | BPHS; BPHS with even-sign reversal; cyclic; Somanatha | — |
| D24 | BPHS (odd Leo→, even Cancer→ forward); **PVR "corrected"**: even signs Cancer, Gemini, Taurus … i.e. `(3 − k) mod 12`, exactly the reverse of the odd list; "double reverse" (even signs also start from Leo) | PVR (para_d24.pdf) argues that *vilomena* (reverse) applies to the signs as well as to the deities |
| D27 | BPHS; even-reverse; Somanatha | — |
| D30 | BPHS unequal (default); cyclic trimsamsa (`(s + floor(d)) mod 12`); "Shashtiamsa-like"; even-reverse; Somanatha | — |
| D60 | BPHS from the sign (default); from Aries (cyclic); even-reverse from Aries; even-reverse from the sign | — |

**Recommendation:** implement the three generic families once as functions of `n`. Express every varga as `{rule_id → mapping}`, with BPHS as the default and the others as named options.

### 1.4 Summary table

| Varga | Size | BPHS rule (start) | Common variants |
|---|---|---|---|
| D2 | 15° | Odd: Leo, Cancer. Even: Cancer, Leo | cyclic, Kashinatha, Raman, Somanatha, even-reverse |
| D3 | 10° | s, s+4, s+8 | Jagannatha, cyclic (parivritti-traya), Somanatha |
| D4 | 7.5° | s, s+3, s+6, s+9 | cyclic, even-reverse, Somanatha |
| D7 | 30/7° | odd s; even s+6 | even-backward, end-in-7th, cyclic |
| D9 | 3°20' | mov s / fixed s+8 / dual s+4 (= cyclic) | uniform even-reverse (Krishna Mishra), Kalachakra, nadi |
| D10 | 3° | odd s; even s+8 | even-backward, cyclic (Ojha) |
| D12 | 2.5° | s | even-reverse, cyclic |
| D16 | 1.875° | Ar / Le / Sg (mov/fix/dual) | even-reverse, cyclic |
| D20 | 1.5° | Ar / Sg / Le (mov/fix/dual) | even-reverse, cyclic |
| D24 | 1.25° | odd Le; even Cn (forward) | PVR even-backward from Cn; double-reverse |
| D27 | 1°6'40" | Ar / Cn / Li / Cp (by element) (= cyclic) | even-reverse |
| D30 | 5,5,8,7,5 | Ma–Sa–Ju–Me–Ve (odd), reversed (even) | cyclic, even-reverse |
| D40 | 0.75° | odd Ar; even Li | even-reverse, cyclic |
| D45 | 0.667° | Ar / Le / Sg (mov/fix/dual) | even-reverse, cyclic |
| D60 | 0.5° | s + floor(2d) | from Aries, even-reverse |

### 1.5 D60 Shashtiamsa deity names (T)

These are the names for **odd signs**, parts 1→60 (part = floor(2d)+1). **Even signs use the reverse order** (part p ↔ name 61−p). The names follow the BPHS list as reproduced by theastrosecrets.blogspot.com (citing BPHS verses 33–41) and barbarapijan.com (citing Sarga 6, slokas 35–41). Those two sources agree on the order. B/M labels are from theastrosecrets.

1 Ghora M · 2 Rakshasa M · 3 Deva B · 4 Kubera B · 5 Yaksha B · 6 Kinnara B · 7 Bhrashta M · 8 Kulaghna M · 9 Garala M · 10 Vahni M · 11 Maya M · 12 Purishaka M · 13 Apampati B · 14 Marutvan B · 15 Kala M · 16 Sarpa M · 17 Amrita B · 18 Indu B · 19 Mridu B · 20 Komala B · 21 Heramba B · 22 Brahma B · 23 Vishnu B · 24 Maheshvara B · 25 Deva B · 26 Ardra B · 27 Kalinasha B · 28 Kshitisha B · 29 Kamalakara B · 30 Gulika M · 31 Mrityu M · 32 Kala M · 33 Davagni M · 34 Ghora M · 35 Yama M · 36 Kantaka M · 37 Sudha B · 38 Amrita B · 39 Purnachandra B · 40 Vishadagdha M · 41 Kulanasha M · 42 Vamshakshaya M · 43 Utpata M · 44 Kala M · 45 Saumya B · 46 Komala B · 47 Shitala B · 48 Karaladamshtra M · 49 Chandramukhi B · 50 Pravina B · 51 Kalapavaka M · 52 Dandayudha M · 53 Nirmala B · 54 Saumya B · 55 Krura M · 56 Atishitala B · 57 Amrita B · 58 Payodhi B · 59 Bhramana M · 60 Chandrarekha (Indurekha) B

**Conflicts:**
- Wikipedia's "Shashtyamsha" table has a *different* list. For example, #5 is "Rakshogana", #12 "Yama", #42 "Mukhya", and #56 is labelled "Ashubha" yet marked benefic. It looks like a garbled transmission. Do not use it.
- barbarapijan's two tables disagree with each other at #13 (Apampathi vs Amrita) and #57 (Amrita vs Apampati).
- Benefic/malefic labels are the **least certain** part. BPHS states the krura/saumya split in prose, and editions differ. Dandayudha (#52) is marked M here, but some lists treat it differently.
- The theastrosecrets page notes that BPHS, Sarvartha Chintamani and Jataka Tattva differ in names and order.
- **Store the B/M labels as data with a source tag. Do not hard-code them.**

---

## 2. Vimshottari dasha

### 2.1 Parameters (T) — BPHS Ch.46 sl.12–16

- **Order and years:** Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7, Rahu 18, Jupiter 16, Saturn 19, Mercury 17. Total 120.
- BPHS counts from Krittika with Sun first. That is the same cycle as Ashwini = Ketu.
- **Nakshatra lord (M):** `nak = floor(L_moon / (40/3))` (0 = Ashwini … 26 = Revati). `lord = SEQ[nak mod 9]`, where `SEQ = [Ke, Ve, Su, Mo, Ma, Ra, Ju, Sa, Me]`.

### 2.2 Balance at birth (M) — BPHS 46.16; PVR Ch.16

```
span       = 360/27                      # 13°20'
f_elapsed  = (L_moon mod span) / span    # fraction of the nakshatra already traversed
balance_yr = YEARS[lord] * (1 - f_elapsed)
MD_start   = t_birth - YEARS[lord]*f_elapsed*Y      # notional start of the 1st MD (before birth)
```

Y is days per dasha year (see §2.4). Compute every boundary from the notional `MD_start`. Use cumulative sums in exact rational years, such as `fractions.Fraction` or integer units of 1/120 year. Convert to a Julian Day only at the end. This avoids drift from accumulated rounding.

### 2.3 Sub-periods (M) — PVR Ch.16; BPHS antardasha chapters

```
def subperiods(lord, length_years, depth):
    # sequence starts at the period's own lord, then follows SEQ cyclically
    i0 = SEQ.index(lord)
    t = 0
    for j in range(9):
        sub = SEQ[(i0+j) % 9]
        sub_len = length_years * YEARS[sub] / 120      # e.g. AD = MD_years * AD_years / 120
        yield (sub, t, t+sub_len, recurse(sub, sub_len, depth-1) if depth>1 else None)
        t += sub_len
```

The levels are MD → Antar (AD/bhukti) → Pratyantar → Sookshma → Prana → (Deha). Each level is the same recursion with the parent length. Example: Venus–Venus AD = 20×20/120 = 3 y 4 m (PVR).

### 2.4 Year length (A/T) — the main source of date differences

| Convention | Days | Notes |
|---|---|---|
| Julian / "solar" | 365.25 | Secondary sources (dekhopanchang; roxyapi) say this is the de-facto standard. dekhopanchang claims JH, Parashara's Light and KP software default to it. **The JH default is UNVERIFIED.** |
| Gregorian | 365.2425 | PVR (Integrated Approach, Ch.16) calls this the "solar year" |
| Tropical (mean) | 365.24219 | PyJHora lists 365.242190 as the "JHora value". PyJHora's own default is "TRUE_TROPICAL_YEAR". |
| Sidereal | 365.256363 | PyJHora: "365.256364 # From JHora" |
| Savana | 360 | **PVR uses savana years in his book** ("Savana years will be used with nakshatra dasas in all the calculations given in this book"). He says this is not meant as a recommendation, and notes that most scholars, including Sanjay Rath, use solar years. |
| "True" solar return | variable | Phaladeepika 19.4 (cited by shyamasundaradasa) defines a year as the Sun's return to the same position. This is an (A) computation: find the instant when the Sun's sidereal longitude returns. |

**Effect over 120 years (M):**
- Savana vs Julian: 120 × 5.25 = **630 days**. About 94.5 days over an 18-year Rahu MD.
- Julian vs tropical: 120 × 0.0078 ≈ **0.94 day**.
- Julian vs sidereal: 120 × 0.00636 ≈ **0.76 day**.
- Julian vs Gregorian: 120 × 0.0075 ≈ **0.9 day**.

For any year length other than savana, the conventions differ by less than a day per MD boundary late in life. Ayanamsa and birth-time errors swamp that.

### 2.5 Precision and sensitivity (A/M)

- The Moon moves about 11.8–15.4°/day (mean 13.176°/day), which is about **0.55′ of arc per minute of clock time** (0.49–0.64′).
- One minute of birth time changes `f_elapsed` by ≈ 0.55′/800′ ≈ 6.9×10⁻⁴. Every later dasha boundary therefore shifts by ≈ `YEARS[lord_at_birth] × 365.25 × 6.9×10⁻⁴` days, in the **opposite** direction to the birth-time change (plus the 1-minute change itself, which is negligible):

| Birth lord | Ke 7 | Ve 20 | Su 6 | Mo 10 | Ma 7 | Ra 18 | Ju 16 | Sa 19 | Me 17 |
|---|---|---|---|---|---|---|---|---|---|
| Shift per minute of birth time (days, mean Moon speed) | 1.8 | 5.0 | 1.5 | 2.5 | 1.8 | 4.5 | 4.0 | 4.8 | 4.3 |

  Scale by ×0.9 to ×1.17 for the actual Moon speed.
- **Ayanamsa:** 1′ of ayanamsa difference shifts all boundaries by `YEARS[lord]×365.25/800` ≈ **9.1 days per arcminute** for a Venus birth. Roxyapi gives about 55 days for 6′ on Venus, which agrees. This makes ayanamsa choice the largest practical source of dasha disagreement.
- **Time zone and DST:** convert to UT before computing the Moon. A one-hour error is about 30′ of Moon longitude, which is about 150 days for a Venus birth.
- **Rounding:** store instants as JD (TT or UT, chosen explicitly). Round only for display. When rounding to whole seconds, any display policy is fine as long as boundaries are computed unrounded.
- **Nakshatra-boundary births:** if the Moon is within roughly ±0.1′ of a 13°20′ multiple, flag "dasha lord ambiguous under birth-time uncertainty".

### 2.6 Extensibility parameters (T)

- **Ashtottari (BPHS 46.17–22):** 108 years. Sun 6, Moon 15, Mars 8, Mercury 17, Saturn 10, Jupiter 19, Rahu 12, Venus 21. Ketu is excluded. Nakshatra groups start from Ardra in alternating runs of 4 and 3 (Sun 4, Moon 3, Mars 4, Mercury 3, …). The usual scheme includes Abhijit (28 nakshatras); the Abhijit span used is a convention.
  - Applicability condition: Rahu in a kendra or trikona from the lagna lord, and not in the lagna. The OCR text is garbled here, so this is **UNVERIFIED wording**.
  - PyJHora notes that JH starts Ashtottari bhuktis from the dasa lord, while PVR's book says otherwise.
- **Yogini:** 36 years. Mangala (Moon) 1, Pingala (Sun) 2, Dhanya (Jupiter) 3, Bhramari (Mars) 4, Bhadrika (Mercury) 5, Ulka (Saturn) 6, Siddha (Venus) 7, Sankata (Rahu) 8. Start = (janma nakshatra number + 3) mod 8, with 1 = Mangala and 0 → Sankata. **UNVERIFIED against a primary text.** BPHS 46.6–11 lists Yogini among dasas, and the summary of that passage was garbled.
- **Chara (Jaimini) dasa:** sign-based, 12 periods. Direction depends on the sign (savya or apasavya group, by the 9th-house/pada rule). Years = signs counted from the dasa sign to its lord − 1. Own sign = 12. Some schools add +1 if the lord is exalted and −1 if debilitated. Dual lords (Scorpio: Mars/Ketu; Aquarius: Saturn/Rahu) are resolved by a strength rule. **Variants (K.N. Rao vs PVR/JH) differ. UNVERIFIED in detail.**
- A generic engine needs: `seq`, `years`, `start_rule(chart)`, `sub_start_rule`, `year_length`, `levels`.

---

## 3. Planetary dignity

### 3.1 Exaltation and debilitation (T) — BPHS 3.49–50

| Planet | Exalt sign | Deep exalt | Debil sign | Deep debil |
|---|---|---|---|---|
| Sun | Aries | 10° (abs 10°) | Libra | 10° (190°) |
| Moon | Taurus | 3° (33°) | Scorpio | 3° (213°) |
| Mars | Capricorn | 28° (298°) | Cancer | 28° (118°) |
| Mercury | Virgo | 15° (165°) | Pisces | 15° (345°) |
| Jupiter | Cancer | 5° (95°) | Capricorn | 5° (275°) |
| Venus | Pisces | 27° (357°) | Virgo | 27° (177°) |
| Saturn | Libra | 20° (200°) | Aries | 20° (20°) |

PyJHora's deep-exaltation array is [10, 33, 298, 165, 95, 357, 200], which agrees. Debilitation = exaltation + 180° (M).

**Rahu/Ketu (conflict):**
- **View A:** Rahu exalted in Taurus, Ketu in Scorpio. Widespread in modern Indian practice.
- **View B:** Rahu in Gemini, Ketu in Sagittarius. PVR's *Integrated Approach* Table 6 lists Gemini/Sagittarius (the fetched copy was hard to read, so verify). The Arabic/medieval tradition gives 3° Gemini / 3° Sagittarius, per Wikipedia "Exaltation (astrology)".
- Al-Biruni reported that Hindu astrologers of his time did not recognise node exaltations.
- Moolatrikona and own signs for the nodes vary: Rahu Virgo/Aquarius, Ketu Pisces/Scorpio. PVR treats Rahu as co-lord of Aquarius and Ketu as co-lord of Scorpio, using the stronger of the two lords.
- PyJHora's dignity table marks Rahu exalted in Taurus *and* Gemini, debilitated in Scorpio *and* Sagittarius, and the reverse for Ketu.
- **Make this configurable. Default: no dignity for the nodes, or View A, with a flag.**

### 3.2 Moolatrikona (T) — BPHS 3.51–54

| Planet | MT sign | MT range | Alternatives seen |
|---|---|---|---|
| Sun | Leo | 0–20° | — |
| Moon | Taurus | 3–30° (after the first 3°, which are the exaltation portion) | 4–30° and 4–20° appear in secondary sources (**UNVERIFIED attribution**). PyJHora uses 3–30. |
| Mars | Aries | 0–12° | — |
| Mercury | Virgo | 15–20° (the 5° after the 15° exaltation zone) | 16–20° (**UNVERIFIED attribution**). PyJHora uses 15–20. |
| Jupiter | Sagittarius | 0–10° (first third) | — |
| Venus | Libra | 0–15° (first half) | 0–5° (**UNVERIFIED attribution**) |
| Saturn | Aquarius | 0–20° | — |

**Precedence within a sign (M):**
- Moon in Taurus: [0,3) exalted, [3,30) MT.
- Mercury in Virgo: [0,15) exalted, [15,20) MT, [20,30) own.
- Other planets: MT range first, then own sign for the rest of the sign.

### 3.3 Own signs (T)

Sun: Leo. Moon: Cancer. Mars: Aries, Scorpio. Mercury: Gemini, Virgo. Jupiter: Sagittarius, Pisces. Venus: Taurus, Libra. Saturn: Capricorn, Aquarius.
Sign lords by index: `[Ma, Ve, Me, Mo, Su, Me, Ve, Ma, Ju, Sa, Sa, Ju]`.

### 3.4 Natural friendship (naisargika maitri) (T) — BPHS 3.55

**Rule.** For planet P with moolatrikona sign M, the lords of the 2nd, 4th, 5th, 8th, 9th and 12th signs from M, plus the lord of P's exaltation sign, count as friends. The lords of the other signs count as enemies. A planet counted as both friend and enemy is neutral.

I applied the rule programmatically. It reproduces the standard table **exactly**:

| Planet | Friends | Neutral | Enemies |
|---|---|---|---|
| Sun | Moon, Mars, Jupiter | Mercury | Venus, Saturn |
| Moon | Sun, Mercury | Mars, Jupiter, Venus, Saturn | — |
| Mars | Sun, Moon, Jupiter | Venus, Saturn | Mercury |
| Mercury | Sun, Venus | Mars, Jupiter, Saturn | Moon |
| Jupiter | Sun, Moon, Mars | Saturn | Mercury, Venus |
| Venus | Mercury, Saturn | Mars, Jupiter | Sun, Moon |
| Saturn | Mercury, Venus | Jupiter | Sun, Moon, Mars |

Rahu/Ketu friendships are not in this BPHS passage. They are school-dependent (**UNVERIFIED**).

### 3.5 Temporary (tatkalika) and compound (panchadha) friendship (M/T) — BPHS 3.56–58

```
h = ((sign(Q) - sign(P)) mod 12) + 1          # house of Q counted from P
temp_friend(P,Q) = h in {2,3,4,10,11,12}      # otherwise temporary enemy (incl. 1,5,6,7,8,9)
```

This relation is symmetric, because h and 14−h fall in the same set.

**Compound relationship:**

| Natural \ Temporary | Friend | Enemy |
|---|---|---|
| Friend | Adhi-mitra (great friend) | Sama (neutral) |
| Neutral | Mitra (friend) | Shatru (enemy) |
| Enemy | Sama (neutral) | Adhi-shatru (great enemy) |

### 3.6 Dignity states (T) and associated weights

The usual order is: deep exaltation (exactly at the degree, or within a configurable orb; PyJHora uses ±1°) > exaltation > moolatrikona > own > great friend > friend > neutral > enemy > great enemy > debilitation > deep debilitation.

**Saptavargaja bala values (BPHS 27, this edition):** MT 45, own 30, great friend 20, friend 15, neutral 10, enemy 4, great enemy 2 virupas.
**Conflict:** B.V. Raman-derived tables use 45 / 30 / 22.5 / 15 / 7.5 / 3.75 / 1.875.

**Uccha bala (BPHS 27):**
```
x = (L - deep_debilitation) mod 360
if x > 180: x = 360 - x
uccha_bala = x / 3          # virupas, range 0..60
```

---

## 4. Aspects (drishti)

### 4.1 Graha drishti by house (T) — BPHS 26.2–5

All planets aspect the 7th house fully. In addition:

| Planet | Special full aspects |
|---|---|
| Mars | 4th, 8th |
| Jupiter | 5th, 9th |
| Saturn | 3rd, 10th |

**Partial aspects for every planet:**

| Houses | Strength |
|---|---|
| 3rd / 10th | ¼ |
| 5th / 9th | ½ |
| 4th / 8th | ¾ |
| 7th | full |

A special aspect raises its pair to full strength for that planet.

```
h = ((target_sign - planet_sign) mod 12) + 1
```

**Rahu/Ketu (conflict):**
1. No graha drishti. PVR Ch.10 gives special aspects only for Mars, Jupiter and Saturn, and BPHS Ch.26 covers only Sun–Saturn.
2. 7th only.
3. 5th, 7th, 9th (Jupiter-like). Popular, but no primary citation was found (**UNVERIFIED**).
4. Additionally the 2nd or 12th (**UNVERIFIED**).

Default: none, with options 2 and 3 configurable.

### 4.2 Sphuta (degree-based) drishti in virupas (M) — BPHS 26.6–12 and the B.V. Raman tabulation

```
def drishti_virupa(aspecting_lon, aspected_lon, planet):
    a = (aspected_lon - aspecting_lon) % 360
    if   a <  30: v = 0
    elif a <  60: v = (a - 30) / 2
    elif a <  90: v = (a - 60) + 15          # = a - 45
    elif a < 120: v = (120 - a) / 2 + 30
    elif a < 150: v = 150 - a
    elif a < 180: v = (a - 150) * 2
    elif a < 300: v = (300 - a) / 2          # BPHS: ">6 signs: subtract from 10 signs, halve"
    else:         v = 0
    # Special-aspect additions (Raman convention):
    if planet == SATURN  and (60 <= a < 90  or 270 <= a < 300): v += 45
    if planet == MARS    and (90 <= a < 120 or 210 <= a < 240): v += 15
    if planet == JUPITER and (120<= a < 150 or 240 <= a < 270): v += 30
    return v   # 0..60
```

**Check (M):**
- The base curve is continuous: 0 at 30°, 15 at 60°, 45 at 90°, 30 at 120°, 0 at 150°, 60 at 180°, 0 at 300°.
- With the additions, each special aspect peaks at exactly 60 at its angle: Saturn at 60° and 270°, Mars at 90° and 210°, Jupiter at 120° and 240°.
- Note that the 4th/8th-house angles in this curve are not symmetric, because the scheme is lopsided by design.

**Conflict.** A "BPHS-literal" reading of sl.9–12 *replaces* the curve for the special planets instead of adding a constant. For Saturn, 30–60° becomes 2(a−30) and 60–90° becomes 60 − (a−60)/2, so Saturn peaks at 60° and tapers to 45 at 90°. PyJHora implements both versions (`__drik_bala_calc_1` add-on vs `__drik_bala_calc_1_pvr` override). Its Mars and Jupiter override curves do not peak at the expected angles. The OCR'd sloka text for Mars and Jupiter is ambiguous (**UNVERIFIED**). Default to the Raman add-on version and offer the other as an option.

**Drik bala (BPHS 27, this edition):** the net of benefic minus malefic drishti received. The commonly used formula is Drik bala = (Σ benefic aspects − Σ malefic aspects)/4. Benefic/malefic status depends on the Moon's phase and on Mercury's associations. The full drishti of Mercury and Jupiter is added. Raman's and PVR's exact bookkeeping differ (**partially UNVERIFIED**).

### 4.3 Rasi drishti (Jaimini) — extension (T) — BPHS 8.4–5 (this edition); PVR Ch.10

```
movable sign  -> aspects the three fixed signs except the adjacent one (the 2nd from it)
fixed sign    -> aspects the three movable signs except the adjacent one (the 12th from it)
dual sign     -> aspects the other three dual signs
```

Planets in a sign aspect whatever that sign aspects. All rasi aspects are mutual and full.

---

## 5. House lordship and functional nature

### 5.1 House groups (T)

| Group | Houses |
|---|---|
| Kendra | 1, 4, 7, 10 |
| Trikona | 1, 5, 9 |
| Dusthana / trik | 6, 8, 12 |
| Upachaya | 3, 6, 10, 11 |
| Panaphara | 2, 5, 8, 11 |
| Apoklima | 3, 6, 9, 12 |
| Maraka | Lords of the 2nd and 7th (12th from the longevity houses 3 and 8), plus planets placed there (BPHS Ch.44) |

House lords use whole-sign lordship from the lagna sign.

### 5.2 Principles (T) — BPHS 34.2–17 (this edition); Laghu Parashari principles

- Trikona lords are auspicious, and the lagna lord especially so.
- Lords of 3, 6 and 11 give evil results.
- Lords of 2 and 12 (and 8) depend on their associations. The 8th lord is not auspicious because the 8th is the 12th from the 9th.
- Kendra lordship: natural benefics lose beneficence and natural malefics lose malefic results (kendradhipati dosha).
- A planet owning both a kendra and a trikona is a yogakaraka (34.13). A malefic kendra lord becomes good only if it also owns a trikona (34.14). If such lords also own an evil house, no raja yoga results (34.15).
- Rahu or Ketu in a kendra or trikona, associated with a trikona or kendra lord, can act as yogakaraka (34.16–17).
- Natural benefics: Jupiter and Venus; the Moon is middling and Mercury neutral (34.8–10). Natural malefics: Sun, Mars, Saturn.
- "The 8th lord is fine if it is also the lagna lord" and "Sun and Moon carry no 8th-lordship blemish" are Laghu Parashari-era rules. They were **not found in this BPHS text (UNVERIFIED source attribution)**.

### 5.3 Per-lagna lists (T) — BPHS 34.19–44 (this edition)

| Lagna | Malefic | Auspicious | Yogakaraka |
|---|---|---|---|
| Aries | Sa, Me, Ve | Ju, Su | — (Mars, the lagna lord, supports benefics) |
| Taurus | Ju, Ve, Mo (Me mildly) | Sa, Su | **Saturn** (9+10) |
| Gemini | Ma, Ju, Su | Ve | — |
| Cancer | Ve, Me | Ma, Ju, Mo | **Mars** (5+10) |
| Leo | Me, Ve, Sa | Ma, Ju, Su | **Mars** (4+9) |
| Virgo | Ma, Ju, Mo | Me, Ve | — |
| Libra | Ju, Su, Ma | Sa, Me | **Saturn** (4+5) |
| Scorpio | Ve, Me, Sa | Ju, Mo | Sun and Moon (per this text) |
| Sagittarius | Ve | Ma, Su | — (some say the Sun–Mars combination) |
| Capricorn | Ma, Ju, Mo | Ve, Me | **Venus** (5+10) |
| Aquarius | Ju, Mo, Ma | Ve, Sa | **Venus** (4+9) |
| Pisces | Sa, Ve, Su, Me | Ma, Mo | — (some say Mars and Jupiter) |

**Conflicts:**
- The lists vary across translations and across Laghu Parashari commentaries. A common example: Venus is often counted as malefic for Sagittarius because it owns the 6th and 11th.
- **Recommendation:** compute functional nature *algorithmically* from §5.2 scores. Ship the BPHS table as a reference dataset for regression tests.
- Yogakarakas by the kendra+trikona rule (M) are exactly: Taurus and Libra → Saturn; Cancer and Leo → Mars; Capricorn and Aquarius → Venus. Lagna lords own both house 1 (kendra and trikona) for every sign and are usually excluded from the yogakaraka designation.

---

## 6. Combustion (asta) (A/T)

| Planet | Orb (direct) | Orb (retrograde) | Source |
|---|---|---|---|
| Moon | 12° | — | Common software value. Not found in Surya Siddhanta (SS) Ch.9 (**UNVERIFIED source**) |
| Mars | 17° | — | SS 9.6 |
| Mercury | 14° | 12° | SS 9.8 ("12 when retrograde, 14 when advancing") |
| Jupiter | 11° | — | SS 9.6 |
| Venus | 10° | 8° | SS 9.7 states it by **direction** (8° for setting in the west and rising in the east, 10° for the opposite). Software maps this to retrograde = 8° and direct = 10°. |
| Saturn | 15° | — | SS 9.6 |

The Sun and the nodes are not subject to combustion.

**Conflict (A).** SS values are *kalamsha* (time-degrees, SS 9.9 and 9.16), meant for heliacal visibility. Strictly, they need conversion to ecliptic degrees. Nearly all software applies them as plain ecliptic-longitude separation from the Sun. PyJHora's arrays have an inconsistent comment order (indexing appears swapped for Jupiter/Venus), so do not trust its ordering.

**Default:** separation in ecliptic longitude `|Δλ|`, measured across sign boundaries, with retrograde orbs for Mercury and Venus. Offer an optional "heliacal (A)" mode later.

---

## 7. Conjunction conventions (T/M)

- **Parashari default:** same rasi (sign). Two planets in one sign are conjunct regardless of degrees. This is used for yogas, lordship association and sambandha.
- **Degree-based:** within an orb. Options include a fixed orb, or Tajika *deeptamsa* (Sun 15, Moon 12, Mars 8, Mercury 7, Jupiter 9, Venus 7, Saturn 9, per PyJHora's Tajika constants; **UNVERIFIED against the Tajika Neelakanthi text**). The Tajika orb is usually the mean of the two planets' orbs.
- **Graha yuddha (planetary war):** two of Mars–Saturn (Sun and Moon excluded) within 1° of longitude, per Surya Siddhanta Ch.7 (**UNVERIFIED verse**).
- **Sandhi:** a planet in the last or first ~1° of a sign. Its conjunctions across the sign cusp do not count under the sign rule.
- **Recommendation:** expose `conjunct(p,q, mode="sign"|"orb", orb=…)` and report degree separation in either mode.

---

## Conflicting conventions & recommended defaults

| Topic | Options | Recommended default | Why |
|---|---|---|---|
| D2 hora | BPHS Sun/Moon only; cyclic; Kashinatha; Raman; Somanatha | BPHS | Textual default; PVR Ch.6 uses it |
| D3 | BPHS 1/5/9; Jagannatha; parivritti-traya; Somanatha | BPHS | Same |
| D9 | BPHS (= cyclic); Krishna Mishra uniform; Kalachakra; nadi | BPHS | Universal |
| D24 | BPHS even-forward from Cancer; PVR even-backward; double-reverse | BPHS, with PVR as an option | Conservative |
| D60 | from the sign (BPHS); from Aries; even-reverse | From the sign | BPHS 6.33; PVR |
| D60 benefic/malefic | several lists | theastrosecrets/barbarapijan order, labels source-tagged | Two sources agree on names |
| Part boundaries | half-open vs closed | Half-open `[a,b)`, integer arc-sec arithmetic | Deterministic |
| Dasha year | 365.25 / 365.2425 / 365.2422 / 365.2564 / 360 / true solar | **365.25**, configurable | Widest adoption (secondary sources). The JH default is unverified. PVR's book uses 360. |
| Dasha timestamp | UT vs TT; rounding | JD (UT) internal, rounded only at display | Reproducibility |
| Rahu/Ketu exaltation | Taurus/Scorpio; Gemini/Sagittarius | Off by default; option A (Taurus/Scorpio) | No primary citation located |
| Moon MT | 3–30 / 4–30 / 4–20 | 3–30 | BPHS 3.51 |
| Mercury MT | 15–20 / 16–20 | 15–20 | BPHS 3.52 |
| Saptavargaja values | 45/30/20/15/10/4/2 (BPHS) vs 45/30/22.5/15/7.5/3.75/1.875 (Raman) | BPHS, with the Raman option | Text |
| Sphuta drishti specials | Raman add-on vs BPHS-literal override | Raman add-on | Continuous, peaks at the special angles |
| Node graha drishti | none / 7th / 5-7-9 / +2nd or 12th | None | PVR and BPHS Ch.26 are silent |
| Functional nature | BPHS 34 table vs algorithmic | Algorithmic, with the table as test data | Translations differ |
| Combustion | ecliptic Δλ vs kalamsha (heliacal) | Ecliptic Δλ with SS orbs (Mercury 12 and Venus 8 when retrograde) | Matches common software |
| Conjunction | same sign vs orb | Same sign, with optional orb | Parashari practice |
| Deep exaltation orb | exact vs ±1° | Report the exact distance; ±1° flag | PyJHora uses ±1° |

## Unverified

1. Jagannatha Hora's **default** dasha-year length. dekhopanchang says 365.25. PyJHora constants cite JH values for the sidereal (365.256364) and tropical (365.242190) years. The default was not confirmed from JH documentation.
2. Exact JH menu names for varga variants. Taken from PyJHora's enums, which claim to mirror JH.
3. Raman-hora (D2) rule; Kalachakra-navamsa table; "nadi navamsa" rule.
4. BPHS-literal special-aspect formulas for Mars and Jupiter (OCR ambiguous). Drik bala bookkeeping details (benefic/malefic determination, the Mercury/Jupiter full addition).
5. Rahu/Ketu exaltation, moolatrikona and own signs, and the attribution of each view to specific texts. The PVR Table 6 reading (Gemini/Sagittarius) came from a hard-to-read copy.
6. Rahu/Ketu graha drishti (5/7/9, 2nd/12th): no primary citation found.
7. Alternative moolatrikona ranges (Moon 4–20 or 4–30, Mercury 16–20, Venus 0–5) and their attribution to Saravali, Phaladeepika and others.
8. D60 benefic/malefic labels (edition-dependent), and the correct names at #13 and #57.
9. Moon combustion orb 12° (no classical verse located). Graha-yuddha 1° rule (SS Ch.7 verse not checked). Tajika deeptamsa values.
10. Yogini dasha start formula `(nakshatra + 3) mod 8`. Ashtottari applicability wording. Chara-dasha year exceptions.
11. Laghu Parashari rules (8th lord = lagna lord exception; Sun and Moon exempt from 8th-lordship blemish): not located in the BPHS text used.
12. Exact Santhanam and G.C. Sharma sloka numbers. All sloka numbers here are from the archive.org djvu text and the enjoylearningsanskrit gloss. Santhanam's numbering may be offset in places.
