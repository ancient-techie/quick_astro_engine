# 04 — Strength (Shadbala, Bhava Bala), Ashtakavarga, Yogas & Doshas: rules for a Parashari engine

Status: research note for an open-source, offline Python engine. Every rule is labelled:
**(A)** astronomical input (must come from the ephemeris), **(M)** mathematical transform, **(T)** traditional/convention choice.
Anything I could not confirm in a primary text or a reliable secondary is marked **UNVERIFIED**.
No code was copied from any project; open-source code was only *read* to cross-check rules and tables, which are facts from the texts.

Units: 1 rupa = 60 virupas (also called shashtiamsas). All bala values below are in virupas unless stated.

## 0. Sources used and how far each can be trusted

| Tag | Source | Access | Reliability notes |
|---|---|---|---|
| BPHS-S | Brihat Parashara Hora Shastra, English (style matches R. Santhanam; chapter numbering 26 = Drishti, 27 = Strengths, 28 = Ishta/Kashta, 34 = Yogakarakas, 36–41 = Yogas, 66–72 = Ashtakavarga, 75 = Pancha-mahapurusha) | archive.org djvu text "BrihatParasharaHoraSastraVedicAstrologyEbook"; jyotishvidya.com/ch27.htm (same translation, Ch. 27) | OCR text, garbled in places; translator not named on the page (refers to "Addition from Santhanam" → likely Santhanam). The G.C. Sharma translation was **not** consulted (not accessible). |
| PD | Phaladeepika (Mantreswara), tr. V. Subrahmanya Sastri, 2nd ed. 1950 | wisdomlib.org chapter pages and OCR PDF | OCR marked "not proofread"; halves (½) are often lost (e.g. 6½ → 6). |
| BVR-GB | B.V. Raman, *Graha and Bhava Balas* | **Not available directly.** Known through (i) dirah.org/shadbala.htm (states it follows Raman), (ii) PyJHora code, which reproduces Raman's worked example ("BVRamanExample", 16 Oct 1918, 14:22:16, 13N, 77E35) and labels Raman-specific choices | Raman-specific claims are therefore "secondary-verified" only. |
| BVR-300 | B.V. Raman, *Three Hundred Important Combinations* | Via PyJHora docstrings, which number yogas "BVR-1 … BVR-300" | Secondary. |
| PVR | P.V.R. Narasimha Rao, *Vedic Astrology: An Integrated Approach*; Jagannatha Hora (JHora) | Via PyJHora notes ("PVR book") only. vedicastrologer.org/jh says JHora is "Free Vedic Astrology Software"; no license named; closed source | Secondary. |
| BS | Brihat Samhita ch. 17 (graha-yuddha), tr. N. Chidambaram Iyer 1884 | wisdomlib.org | Primary for planetary war. |
| Saravali | Kalyana Varma | **Not consulted directly** (only via secondary mentions) | — |

Open-source projects read for cross-checking (licenses):

| Project | License (as found) | What it was used for |
|---|---|---|
| PyJHora 5.0.8.5 (naturalstupid / Sundar Sundaresan) — PyPI wheel | **AGPL-3.0-or-later** (wheel METADATA `License-Expression`) | Cross-checking BAV tables, Shadbala conventions, yoga definitions and their variant parameters. Do not copy code: AGPL is copyleft. |
| VedAstro | **MIT** (GitHub sidebar/LICENSE.md) | How rules/events are represented (XML data + C# calculator methods) |
| drik-panchanga (bdsatish) | **AGPL-3.0-or-later** per README (GitHub API reports NOASSERTION) | Panchanga only; no Shadbala/AV/yogas |
| saravali.github.io | Site content **CC BY-SA 4.0** | Sthana bala and sphuta drishti tabulations |
| dirah.org (R. de Looff) | No license stated | Raman-method summary |

---

## 1. Shadbala (six-fold planetary strength), for Sun through Saturn only

Shadbala = Sthana + Dig + Kala (incl. Ayana and Yuddha) + Cheshta + Naisargika + Drik. Rahu and Ketu are excluded (BPHS-S 27, intro).

### 1.1 Sthana Bala (positional)

**Uchcha Bala** (BPHS-S 27.1). (A) sidereal longitude λ, (T) deep-debilitation points, (M) formula.
- d = |λ − deb| reduced to 0…180° (if > 180, d = 360 − d). **Uchcha = d / 3** virupas, which gives 60 at deep exaltation and 0 at deep debilitation. This is the same as 60 × d/180.
- Deep exaltation points (T, BPHS ch. 3; also in PyJHora constants): Sun Ar 10°, Moon Ta 3°, Mars Cp 28°, Mercury Vi 15°, Jupiter Cn 5°, Venus Pi 27°, Saturn Li 20°. Debilitation = exaltation + 180°.
- Conflict: PyJHora has a flag for a "PVR book formula" that scales the result to 20 × d/180. **UNVERIFIED.** Default to d/3.

**Saptavargaja Bala** (BPHS-S 27.2–4). (T)
- Uses 7 vargas: D1, D2 (hora), D3, D7, D9, D12, D30. In each varga, score the planet by its dignity in the occupied sign, then add the seven scores.
- Two value sets conflict:

| Dignity | BPHS-S 27.2–4 as printed | Raman (via dirah.org; PyJHora default) |
|---|---|---|
| Moolatrikona | 45 | 45 (D1 only) |
| Own sign (swakshetra) | 30 | 30 |
| Great friend (adhimitra) | 20 | 22.5 |
| Friend (mitra) | 15 | 15 |
| Neutral (sama) | 10 | 7.5 |
| Enemy (shatru) | 4 | 3.75 |
| Great enemy (adhishatru) | 2 | 1.875 |

- The Raman set is a halving series: 30 / 22.5 / 15 / 7.5 / 3.75 / 1.875. Your proposed values match the **Raman** set.
- Relationship used is the compound (panchadha) relationship: natural (naisargika) friendship combined with temporary (tatkalika) friendship. Temporary friends are in the 2, 3, 4, 10, 11, 12 from the planet.
- Open sub-conventions (T):
  1. Is temporary friendship taken from D1 positions, or recomputed inside each varga? saravali.github.io says opinions differ.
  2. Is moolatrikona D1-only (dirah/Raman; PyJHora) or judged by sign in every varga (saravali.github.io)?
  3. Is moolatrikona judged by sign, or by degree range? The common ranges (PyJHora constants): Sun Le 0–20, Moon Ta 3–30, Mars Ar 0–12, Mercury Vi 15–20, Jupiter Sg 0–10, Venus Li 0–15, Saturn Aq 0–20. PyJHora's Saptavargaja code checks the sign only.
  4. An exalted planet gets no separate value. It is scored by its relationship to the lord of the sign.

**Ojayugmarasyamsa Bala** (BPHS-S 27.4½). (T) Moon and Venus get 15 in an even rasi plus 15 in an even navamsa. Sun, Mars, Jupiter, Mercury and Saturn get 15 + 15 for odd rasi and odd navamsa. Maximum 30.

**Kendradi Bala** (BPHS-S 27.5). (T) Kendra (1, 4, 7, 10) = 60, panaphara (2, 5, 8, 11) = 30, apoklima (3, 6, 9, 12) = 15.
- Conflict: houses counted by sign from the lagna (PyJHora) or by bhava/cusp (Raman works in a bhava chart). **UNVERIFIED** which one Raman uses for Kendradi.
- PD 4 gives a different, non-Shadbala grading (1st full, 7th ¾, 10th ½, 4th ¼). Do not mix it in.

**Drekkana Bala** (BPHS-S 27.6). (T) 15 virupas when the planet's decanate matches its gender. The gender orders conflict:

| Convention | 1st decanate 0–10° | 2nd decanate 10–20° | 3rd decanate 20–30° |
|---|---|---|---|
| BPHS-S 27.6 | Male: Sun, Mars, Jupiter | Female: Moon, Venus | Neuter: Mercury, Saturn |
| Raman / dirah.org / PyJHora; said to follow Saravali 4.38 | Male | Neuter: Mercury, Saturn | Female: Moon, Venus |

### 1.2 Dig Bala (directional)

- BPHS-S 27.7: subtract the planet's point of **zero** strength from its longitude. Sun and Mars use the 4th (nadir, "Bandhu"). Jupiter and Mercury use the 7th (descendant, "Yuvati"). Moon and Venus use the 10th (MC, "Karma"). Saturn uses the lagna. Reduce the result to 0–180 and divide by 3.
- Maximum strength therefore falls in the 10th for Sun and Mars, the 1st for Jupiter and Mercury, the 4th for Moon and Venus, and the 7th for Saturn.
- (A) The reference points must come from the ephemeris and house computation.
- (T) Choice of reference point:
  - (i) true Asc / MC / Dsc / IC, as in the PyJHora alternate method; or
  - (ii) bhava madhya of houses 1/4/7/10 in the Sripati (Porphyry-like) bhava chart (Raman, per dirah.org).
- Recommended default: (ii) with Sripati, plus an option for true cusps. The two agree for 1/7 and 4/10 because the Sripati madhyas of those houses are the Asc/Dsc and MC/IC themselves (M). Differences arise only if another house system is chosen.

### 1.3 Kala Bala (temporal)

**Nathonnatha (Divaratri) Bala** (BPHS-S 27.8–9). (A) local apparent midnight and noon; (M) linear.
- Let u = ghatis elapsed from local midnight to birth (folded so that 0 ≤ u ≤ 30). Nata = 30 − u.
- Moon, Mars, Saturn: 2 × Nata. This is 60 at midnight and 0 at noon.
- Sun, Jupiter, Venus: 60 − 2 × Nata. This is 60 at noon.
- Mercury: always 60.
- The printed translation says "deduct Natha from 60" for the diurnal planets. That reading is dimensionally inconsistent: it would give 30 at midnight. Raman and dirah.org (and PyJHora) treat the two values as complementary. Use the complementary form. (Translation ambiguity: **UNVERIFIED** in Sanskrit.)

**Paksha Bala** (BPHS-S 27.10–11). (A) elongation; (T) benefic set.
- e = (Moon − Sun) reduced to 0–180°.
- Benefics get e/3. Malefics get 60 − e/3.
- (T) Benefics: Jupiter, Venus, well-associated Mercury, and (per Raman) the Moon. Malefics: Sun, Mars, Saturn, and afflicted Mercury.
- **Moon doubling:** Raman (dirah.org; PyJHora `pbp[moon]*=2`) doubles the Moon's Paksha Bala, so the Moon ranges 0–120. BPHS-S 27 contains no doubling. Instead BPHS-S 27.18 sets the Moon's Cheshta Bala equal to its Paksha Bala. See the equivalence note in §1.4.

**Tribhaga Bala** (BPHS-S 27.12). (A) sunrise and sunset.
- Daytime is split into 3 equal parts: Mercury gets 60 in the 1st, Sun in the 2nd, Saturn in the 3rd.
- Night is split the same way: Moon 1st, Venus 2nd, Mars 3rd.
- **Jupiter always gets 60.**
- All other planets get 0.

**Abda, Masa, Vara, Hora Bala** (BPHS-S 27.13). (T) The lord of the year, month, weekday and hora gets 15, 30, 45 and 60 respectively.
- Year and month lords follow the Surya-Siddhanta ahargana: the weekday lord of the first day of the current 360-day "year" and of the current 30-day "month" counted from the epoch. (M) Each 360-day year shifts the weekday by 3 and each 30-day month by 2. PyJHora implements exactly this, using Raman's 1951 tabulated base.
- Vara: lord of the Vedic weekday, which runs sunrise to sunrise. (A) sunrise.
- Hora: (T) conflict between equal 60-minute horas from sunrise (PyJHora's implementation) and unequal horas (day/12, night/12). **UNVERIFIED** which one Raman intends. Default to equal hours and expose an option.

**Ayana Bala** (BPHS-S 27.15–17 plus translator note; Raman). (A) **true declination δ** (equatorial, of date) from the ephemeris.
- BPHS-S formula (translator's note): Ayana = 60 × (23°27′ ± δ) / 46°54′.
- Raman form: (24° ± δ) × 1.25, since 60/48 = 1.25.
- Sign (T):
  - "+δ when north" for Sun, Mars, Jupiter, Venus.
  - "+δ when south" for Moon and Saturn.
  - **Mercury always +|δ|.**
  - The result is 30 at δ = 0.
- BPHS-S lists sine "khandas" 45, 33, 12 for computing δ by hand. A modern engine uses the ephemeris δ directly (A).
- **Sun doubling:** Raman doubles the Sun's Ayana Bala (dirah.org; varahamihira.blogspot; PyJHora). jyotishvidya's BPHS-S 27.15–17 has **no** doubling; instead 27.18 sets the Sun's Cheshta Bala = its Ayana Bala.
- Recommended default: use (24 ± δ) × 1.25 with Raman's 24° obliquity for reproducibility of Raman/JHora-style numbers. Offer an option for the true obliquity ε of date: 60 × (ε ± δ)/(2ε). This is (M), and the two differ slightly.

**Yuddha Bala (planetary war).**
- Participants (T): only the five tara-grahas Mars, Mercury, Jupiter, Venus, Saturn. Sun and Moon never take part. PyJHora returns zero if Sun or Moon is among the nearest pair.
- Trigger: geocentric separation < 1° in longitude (medium.com summary of Raman; PyJHora). **UNVERIFIED** in BPHS: its 27.20 gives no orb.
- Amount:
  - BPHS-S 27.20: the difference of the two planets' Shadbala totals is added to the winner and subtracted from the loser.
  - Raman (dirah.org; PyJHora): Yuddha = (difference of [Sthana + Dig + Kala up to Hora bala, i.e. excluding Ayana]) ÷ (difference of apparent disc diameters). It is added to the winner's Kala Bala and subtracted from the loser's.
  - Disc diameters (Raman/Surya-Siddhanta "bimba", arc-seconds): Mars 9.4, Mercury 6.6, Jupiter 190.4, Venus 16.6, Saturn 158.0.
- **Winner rule — conflicting** (T/A):
  - (a) BS 17.9–10: the planet that is southern, dim, small, or retrograde right after conjunction loses. A large, bright disc wins even if southern. Equal planets give "samagama" (a meeting, not a war).
  - (b) Karanaratna 8.22–23 (quoted in Subbarayappa, *Indian Astronomy*): the northern planet by ecliptic latitude wins. If both are north, the one with the greater latitude wins. Venus is said always to win.
  - (c) Common software practice: the planet with greater northern latitude or declination wins. **UNVERIFIED** as to which software does this.
  - Recommended default: (b), using ecliptic latitude from the ephemeris (A), with Venus-always-wins as an option.

### 1.4 Cheshta Bala (motional)

**Method 1, BPHS-S 27.21–25 (seeghrochcha / cheshta-kendra), Mars to Saturn.**
- Cheshta-kendra = seeghrochcha − ½ × (mean longitude + true longitude). Fold to 0–180, then divide by 3.
- Outer planets: seeghrochcha = **mean Sun**.
- Mercury and Venus: seeghrochcha = the planet's own heliocentric mean longitude, and the "mean longitude" term is the mean Sun. This is PyJHora's implementation, consistent with Surya-Siddhanta practice.
- (A)/(T) Mean longitudes come from Surya-Siddhanta mean-motion tables in Raman (PyJHora carries an "Ujjain epoch 1900 mean daily motion" table). A modern engine could instead use mean heliocentric longitudes from a modern theory. That is a convention choice that changes the numbers.
- BPHS-S 27.21–23 also lists named motion states. Vakra (retrograde) 60, Anuvakra 30, Vikala (stationary) 15, Manda 30, Mandatara 15, Sama 7.5, Chara 45, Atichara 30. The text does not give exact speed thresholds that define these states: **UNVERIFIED**.

**Method 2, speed-based (modern approximation, not classical).**
- dirah.org describes cheshta judged "relative to each planet's average speed". Slow and retrograde planets score high.
- No canonical formula was found. Any speed→virupa mapping (e.g. 60 × clip((v̄ − v)/(2v̄), 0, 1)) would be an engine invention. Label it as such and keep it off by default.

**Sun and Moon** (the two conventions differ only in bookkeeping):
- BPHS-S 27.18: Sun's Cheshta = its Ayana Bala; Moon's Cheshta = its Paksha Bala. No doubling.
- Raman: Sun's Ayana doubled and Moon's Paksha doubled inside Kala Bala, and Cheshta = 0 for both.
- (M) inference: the **totals are identical**, but the component tables differ. The engine should compute once and offer either presentation. This matters when checking the BPHS-S 27.34–36 minimums for Kala and Cheshta separately.

### 1.5 Naisargika Bala (natural, fixed)

BPHS-S 27.14: 1 rupa ÷ 7 × rank, with ranks Saturn 1, Mars 2, Mercury 3, Jupiter 4, Venus 5, Moon 6, Sun 7.

| Planet | Virupas (exact = 60k/7) |
|---|---|
| Sun | 60.00 |
| Moon | 51.43 |
| Venus | 42.86 |
| Jupiter | 34.29 |
| Mercury | 25.71 |
| Mars | 17.14 |
| Saturn | 8.57 |

Your figures 42.85, 34.28 and 25.70 are truncations. Store 60k/7 exactly and round only for display.

### 1.6 Drik Bala (aspectual)

**Sphuta drishti** (BPHS-S 26; degree tabulation as used by Raman). a = (aspected − aspecting) mod 360. (M)

| Range of a | Base value (virupas) |
|---|---|
| 0–30 | 0 |
| 30–60 | (a − 30)/2 |
| 60–90 | a − 45 |
| 90–120 | 30 + (120 − a)/2 |
| 120–150 | 150 − a |
| 150–180 | 2 × (a − 150) |
| 180–300 | (300 − a)/2 |
| 300–360 | 0 |

The base gives 60 at 180°, 45 at 90° and 270°, 30 at 120° and 240°, and 15 at 60° and 300°. These are the ¼–½–¾–full slabs of BPHS-S 26.2–5. Note that saravali.github.io prints 2×(150 − a) for the 150–180 band; that is a sign typo.

Special aspects — **two conventions** (T):
1. **Add-on (Raman; PyJHora `_drik_bala`, which reproduces Raman's worked example values):**
   - Saturn +45 for a in 60–90 and 270–300.
   - Mars +15 for 90–120 and 210–240.
   - Jupiter +30 for 120–150 and 240–270.
   - This gives exactly 60 at 60°/270° (Saturn), 90°/210° (Mars) and 120°/240° (Jupiter).
2. **Override curves (saravali.github.io; PyJHora `_pvr` variant; BPHS-S 26.9–12 as printed, garbled):**
   - Separate piecewise functions for Mars, Jupiter and Saturn, capped at 60.
   - They differ from (1) away from the exact special-aspect points.

Default to (1). Keep (2) as a variant.

**Drik Bala** (BPHS-S 27.19; Raman):
- Drishti pinda on a planet = Σ sphuta drishti it receives from the other six.
- Drik Bala = ¼ × (Σ from benefics − Σ from malefics). Range can be negative.
- "Add the full drishti of Mercury and Jupiter" (BPHS-S 27.19): their aspects count at full value, not ¼.
- PyJHora's `_drik_bala` quarters every aspect, Jupiter's and Mercury's included. Treat that as a deviation and expose it as a variant.
- Benefic/malefic classification is a convention (T): waxing/waning Moon, and Mercury by association.

### 1.7 Required minimums and the strength ratio

Total Shadbala required, Sun → Saturn (BPHS-S 27.32–33): 390, 360, 300, 420, 390, 330, 300 virupas.

| Planet | BPHS-S (rupas) | PD 4.21–23 (OCR) | dirah.org reading attributed to Raman |
|---|---|---|---|
| Sun | **6.5** | "6" (½ likely lost in OCR) | **5** |
| Moon | 6 | 6 | 6 |
| Mars | 5 | 5 | 5 |
| Mercury | 7 | 7 | 7 |
| Jupiter | 6.5 | "6" | 6.5 |
| Venus | 5.5 | "5" | 5.5 |
| Saturn | 5 | 5 | 5 |

- Your "Sun 5" matches only the dirah.org reading of Raman. BPHS gives **6.5**, and so do jagannathhora.com and varahamihira.blogspot.
- Default: **BPHS 6.5**. Record "Sun = 5 (Raman per dirah)" as **UNVERIFIED**.
- Component minimums (BPHS-S 27.34–36), in the order Sthana / Dig / Kala / Cheshta / Ayana:
  - Sun, Mercury, Jupiter: 165 / 35 / 50 / 112 / 30
  - Moon, Venus: 133 / 50 / 30 / 100 / 40
  - Mars, Saturn: 96 / 30 / 40 / 67 / 20
- Ratio = total ÷ minimum. A ratio ≥ 1 counts as "strong".

### 1.8 Ishta and Kashta Phala

**Raman form** (dirah.org):
- **Ishta = √(Uchcha × Cheshta)**.
- **Kashta = √((60 − Uchcha) × (60 − Cheshta))**.
- Both range 0–60.
- For this purpose only (dirah.org):
  - Sun's Cheshta = ((Sun longitude + 90°) folded to ≤ 180°)/3.
  - Moon's Cheshta = elongation/3.
  - **UNVERIFIED** whether the Sun's +90° uses sayana or nirayana longitude.

**BPHS-S 28 form** (OCR, partial):
- Uchcha-rasmi and Cheshta-rasmi are computed first.
- Subha-rasmi = their mean. Asubha-rasmi = 8 − Subha.
- Ishta-phala is derived from (rasmi − 1) × 10 terms, summed and halved. Kashta = 60 − Ishta.
- Subhanka points by dignity: 60, 45, 30, 22, 15, 8, 4, 2, 0, from exaltation down to debilitation.
- Exact formula: **UNVERIFIED** (OCR damage).

Default: Raman form.

---

## 2. Bhava Bala (house strength)

Bhava Bala = Bhavadhipati Bala + Bhava Dig Bala + Bhava Drishti Bala, plus the BPHS additions below (BPHS-S 27.26–31; PD 4.24 states "lord's strength + directional + aspectual").

1. **Bhavadhipati Bala (T):** total Shadbala of the house lord.
2. **Bhava Dig Bala:** depends on the sign type of the **bhava madhya**. Two conventions:
   - **BPHS-S 27.26–29** (via jyotishvidya.com) (M): subtract a reference point from the bhava madhya, fold to 0–180, divide by 3.
     - Gemini, Virgo, Libra, Aquarius and Sagittarius 0–15: subtract the descendant. Maximum is at the Lagna.
     - Aries, Taurus, Leo, Capricorn 0–15 and Sagittarius 15–30: subtract the nadir. Maximum is at the 10th.
     - **Cancer and Scorpio**: subtract the ascendant. Maximum is at the 7th.
     - Capricorn 15–30 and Pisces: subtract the meridian. Maximum is at the 4th.
   - **Raman (per PyJHora's implementation, UNVERIFIED in print):**
     - Nara (human) signs: Gemini, Virgo, Libra, Aquarius, Sagittarius 0–15. Strongest in the 1st.
     - Jalachara (watery) signs: **Cancer**, Pisces, Capricorn 15–30. Strongest in the 4th.
     - Chatushpada (quadruped) signs: Aries, Taurus, Leo, Sagittarius 15–30, Capricorn 0–15. Strongest in the 10th.
     - Keeta (insect) sign: Scorpio. Strongest in the 7th.
     - Value = 60 − 10 × (number of houses from the strongest house), giving 0 at the 7th from it.
     - Conflicts with BPHS-S: Cancer's group, and degree-continuous versus 10-step values.
3. **Bhava Drishti Bala:**
   - Sphuta drishti (§1.6) of each planet on the bhava madhya: +¼ from benefics, −¼ from malefics.
   - Jupiter's and Mercury's drishti is added in full.
4. **BPHS-S 27.30–31 additions:**
   - +60 for each of Jupiter and Mercury occupying the bhava.
   - −60 for each of Saturn, Mars and Sun occupying it.
   - +15 when the bhava is in a seershodaya sign and birth is by day. Seershodaya (T): Gemini, Leo, Virgo, Libra, Scorpio, Aquarius.
   - +15 for prishtodaya signs at night. Prishtodaya: Aries, Taurus, Cancer, Sagittarius, Capricorn.
   - +15 for the third group at twilight births. The OCR says "dual signs"; the classical ubhayodaya sign is Pisces. **UNVERIFIED**.
   - Raman's book reportedly omits the occupation and day/night additions: **UNVERIFIED**.
5. **Minimum Bhava Bala:** PyJHora uses 7 rupas. The source is not found: **UNVERIFIED**.

---

## 3. Ashtakavarga

### 3.1 Bhinnashtakavarga (BAV) benefic places

These are house numbers counted from each contributor (1 = the contributor's own sign) at which a bindu goes to the BAV of the planet named in the row.

Source: BPHS-S 66.43–60 (per-house lists in the OCR), PD Adh. XXII, Raman tables (astrobix), PyJHora `ashtaka_varga_dict`. All agree except the cells marked †.

**Sun's BAV — total 48** (PD XXII.3; BPHS-S 66.43–45)

| From | Houses | n |
|---|---|---|
| Sun | 1 2 4 7 8 9 10 11 | 8 |
| Moon | 3 6 10 11 | 4 |
| Mars | 1 2 4 7 8 9 10 11 | 8 |
| Mercury | 3 5 6 9 10 11 12 | 7 |
| Jupiter | 5 6 9 11 | 4 |
| Venus | 6 7 12 | 3 |
| Saturn | 1 2 4 7 8 9 10 11 | 8 |
| Lagna | 3 4 6 10 11 12 | 6 |

**Moon's BAV — total 49.** Variant rows are marked † (see §3.2).

| From | Table A: PD XXII.4 text, Raman/astrobix | Table B: BPHS-S 66.46–48 OCR, PyJHora "Parashari" default | n |
|---|---|---|---|
| Sun | 3 6 7 8 10 11 | same | 6 |
| Moon † | 1 3 6 7 10 11 | 1 3 6 7 **9** 10 11 | 6 / 7 |
| Mars † | 2 3 5 6 **9** 10 11 | 2 3 5 6 10 11 | 7 / 6 |
| Mercury | 1 3 4 5 7 8 10 11 | same | 8 |
| Jupiter † | 1 4 7 8 10 11 **12** (PD footnote: Varahamihira's reading; Raman) | 1 **2** 4 7 8 10 11 (PD main text; BPHS-S) | 7 |
| Venus | 3 4 5 7 9 10 11 | same | 7 |
| Saturn | 3 5 6 11 | same | 4 |
| Lagna | 3 6 10 11 | same | 4 |

**Mars's BAV — total 39** (BPHS-S 66.49–50)

| From | Houses | n |
|---|---|---|
| Sun | 3 5 6 10 11 | 5 |
| Moon | 3 6 11 | 3 |
| Mars | 1 2 4 7 8 10 11 | 7 |
| Mercury | 3 5 6 11 | 4 |
| Jupiter | 6 10 11 12 | 4 |
| Venus | 6 8 11 12 | 4 |
| Saturn | 1 4 7 8 9 10 11 | 7 |
| Lagna | 1 3 6 10 11 | 5 |

astrobix prints Mars-from-Mars without the 7th, which gives 38. That is a typo: the BPHS-S per-house list has Mars in the 7th.

**Mercury's BAV — total 54** (BPHS-S 66.51–52)

| From | Houses | n |
|---|---|---|
| Sun | 5 6 9 11 12 | 5 |
| Moon | 2 4 6 8 10 11 | 6 |
| Mars | 1 2 4 7 8 9 10 11 | 8 |
| Mercury | 1 3 5 6 9 10 11 12 | 8 |
| Jupiter | 6 8 11 12 | 4 |
| Venus | 1 2 3 4 5 8 9 11 | 8 |
| Saturn | 1 2 4 7 8 9 10 11 | 8 |
| Lagna | 1 2 4 6 8 10 11 | 7 |

**Jupiter's BAV — total 56** (BPHS-S 66.53–55)

| From | Houses | n |
|---|---|---|
| Sun | 1 2 3 4 7 8 9 10 11 | 9 |
| Moon | 2 5 7 9 11 | 5 |
| Mars | 1 2 4 7 8 10 11 | 7 |
| Mercury | 1 2 4 5 6 9 10 11 | 8 |
| Jupiter | 1 2 3 4 7 8 10 11 | 8 |
| Venus | 2 5 6 9 10 11 | 6 |
| Saturn | 3 5 6 12 | 4 |
| Lagna | 1 2 4 5 6 7 9 10 11 | 9 |

astrobix's page heading says "Jupiter (52)", but its own lists add up to 56.

**Venus's BAV — total 52** (BPHS-S 66.56–58). Variant row marked †.

| From | Houses | n |
|---|---|---|
| Sun | 8 11 12 | 3 |
| Moon | 1 2 3 4 5 8 9 11 12 | 9 |
| Mars † | Table A (Raman; tempora.ltd): 3 **5** 6 9 11 12. Table B (BPHS-S OCR; PyJHora default): 3 **4** 6 9 11 12 | 6 |
| Mercury | 3 5 6 9 11 | 5 |
| Jupiter | 5 8 9 10 11 | 5 |
| Venus | 1 2 3 4 5 8 9 10 11 | 9 |
| Saturn | 3 4 5 8 9 10 11 | 7 |
| Lagna | 1 2 3 4 5 8 9 11 | 8 |

**Saturn's BAV — total 39** (BPHS-S 66.59–60)

| From | Houses | n |
|---|---|---|
| Sun | 1 2 4 7 8 10 11 | 7 |
| Moon | 3 6 11 | 3 |
| Mars | 3 5 6 10 11 12 | 6 |
| Mercury | 6 8 9 10 11 12 | 6 |
| Jupiter | 5 6 11 12 | 4 |
| Venus | 6 11 12 | 3 |
| Saturn | 3 5 6 11 | 4 |
| Lagna | 1 3 4 6 10 11 | 6 |

**Totals check** (M; I recomputed these with an independent script): 48 + 49 + 39 + 54 + 56 + 52 + 39 = **337**, and the per-contributor counts add up exactly. Both variant tables keep every total: Moon 49, Venus 52, SAV 337. So the totals cannot tell the variants apart. Unit tests need cell-level fixtures for each variant.

BPHS-S 66.65–68 also gives a Lagna's own Ashtakavarga. It is not part of the 337 SAV and is used only by some techniques.

### 3.2 Known variants

PyJHora names these as six toggle rules (A–F):
- Moon's AV: the 9th from the Moon versus the 9th from Mars, and the 2nd versus the 12th from Jupiter.
- Venus's AV: the 4th versus the 5th from Mars.

Recommended: ship **both** tables, with Table A ("Raman/Varahamihira") and Table B ("Parashari/BPHS-S reading"). Pick a default per profile:
- Profile "jhora-compat": B. PyJHora's default is B; that JHora itself defaults to B is **UNVERIFIED**.
- Profile "raman": A.

The printed Santhanam reading still needs checking against a clean copy: **UNVERIFIED** beyond the OCR.

### 3.3 Sarvashtakavarga (SAV)

SAV[sign] = Σ over the seven BAVs (Sun…Saturn) of the bindus in that sign. Lagna's BAV is excluded. The SAV total is always 337 (M).

### 3.4 Trikona Shodhana (BPHS-S 67; Raman; PVR)

Apply this to each planet's BAV, over the triplicities {Ar, Le, Sg}, {Ta, Vi, Cp}, {Ge, Li, Aq}, {Cn, Sc, Pi}:
1. If any of the three signs has 0, make no change.
2. If all three are equal, set all to 0.
3. Otherwise subtract the minimum of the three from each.

The standard form of rule 3 is used by PyJHora, following PVR. The BPHS-S OCR wording of rule 3 is garbled: "the sign with fewer gets (larger − own)". **UNVERIFIED** reading. Default to "subtract the minimum".

### 3.5 Ekadhipatya Shodhana (BPHS-S 68), after Trikona Shodhana

Applies only to the five sign pairs owned by Mars, Mercury, Jupiter, Venus and Saturn. Cancer and Leo are exempt. "Occupied" means a graha (Sun…Saturn) is in the sign. Whether Rahu, Ketu or the Lagna count as occupants is **UNVERIFIED**; the default is grahas only.
1. If either sign is 0, make no change.
2. If both signs are occupied, make no change.
3. If neither sign is occupied: equal values → both 0; unequal → both take the smaller value.
4. If one sign is occupied and the other is empty, the occupied sign is never changed. The empty sign changes as follows:
   - empty < occupied → empty = 0
   - empty = occupied → empty = 0. This case is not stated in PVR's book; PyJHora adds it from secondary sources.
   - empty > occupied → **conflict**:
     - (a) empty = occupied value (PVR/PyJHora: "set equal").
     - (b) empty = empty − occupied (BPHS-S OCR: "reduce … by the occupied sign's value").
     - Default to (a), because it reproduces PVR's worked Chart 7 per PyJHora. Mark (b) as a variant.

### 3.6 Shodhya Pinda (BPHS-S 69)

- Rasi Pinda = Σ over signs of (reduced bindus × rasi multiplier).
- Graha Pinda = Σ over Sun…Saturn of (reduced bindus in the sign occupied by that planet × graha multiplier).
- Shodhya Pinda = Rasi Pinda + Graha Pinda. Compute it per planet's reduced BAV.

| Rasi multiplier (gunakara) | Ar | Ta | Ge | Cn | Le | Vi | Li | Sc | Sg | Cp | Aq | Pi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Common (Raman; Horosoft; PyJHora default) | 7 | 10 | 8 | 4 | 10 | **5** | 7 | 8 | 9 | 5 | 11 | 12 |
| PVR book (per PyJHora) | 7 | 10 | 8 | 4 | 10 | **6** | 7 | 8 | 9 | 5 | 11 | 12 |

| Graha multiplier (gunakara) | Sun | Moon | Mars | Mercury | Jupiter | Venus | Saturn |
|---|---|---|---|---|---|---|---|
| Common (BPHS-S table; Raman) | 5 | 5 | 8 | 5 | 10 | 7 | 5 |

The BPHS-S OCR verse prose disagrees with its own table: it gives Capricorn and Virgo 6, Mars 3, and the other planets 6. Treat this as OCR damage. **UNVERIFIED** against the Sanskrit.

---

## 4. Yogas and doshas: machine-checkable definitions

Shared definitions (T), which the engine should make configurable:
- **Kendra** = houses 1, 4, 7, 10 from the reference point. **Trikona** = 1, 5, 9. **Dusthana** = 6, 8, 12.
- Houses are counted **by sign** (whole-sign from the reference point) unless stated otherwise.
- **Own** = the sign is ruled by the planet. Moolatrikona is optional; see §1.1.
- **Conjunction** = same sign (default) or within an orb (variant).
- **Aspect** = Parashari graha drishti: every planet aspects the 7th. Mars also aspects the 4th and 8th, Jupiter the 5th and 9th, Saturn the 3rd and 10th. Variant: Jaimini rasi drishti.
- **Natural benefics** = Jupiter, Venus, Mercury (unafflicted), waxing Moon. **Natural malefics** = Sun, Mars, Saturn, Rahu, Ketu, waning Moon.
  - The waxing/waning boundary is variable: tithi ≤ 15 in PyJHora, versus elongation thresholds in other conventions.
- Unless stated otherwise, the "planets" counted are the seven grahas. Nodes are excluded from Sunapha, Anapha, Durudhara and Kemadruma. The classical counts of 31 Sunapha and 31 Anapha combinations = 2⁵ − 1 imply only Mars through Saturn count. That count is recalled from Saravali and BPHS: **UNVERIFIED**.

| # | Yoga | Status | Machine definition (default) | Variants |
|---|---|---|---|---|
| 1 | **Pancha Mahapurusha**: Ruchaka (Mars), Bhadra (Mercury), Hamsa (Jupiter), Malavya (Venus), Sasa (Saturn) | Classical: BPHS-S 75.1–2; PD 6.1–4 | P ∈ {Ma, Me, Ju, Ve, Sa}; sign(P) ∈ own(P) ∪ {exalt(P)}; house_from(Lagna, P) ∈ {1, 4, 7, 10} | V1: also count kendras from the Moon (later tradition; not in BPHS-S 75 or PD 6). V2: include moolatrikona. V3: some later authors cancel the yoga if P is conjunct Sun or Moon (**UNVERIFIED**, not in BPHS-S 75 visible text). |
| 2 | **Gaja Kesari** | Classical: BPHS-S 36.3–4 | house_from(Moon, Ju) ∈ kendra **or** house_from(Lagna, Ju) ∈ kendra; Jupiter is conjunct or aspected by a benefic; Jupiter is not debilitated, combust, or in an enemy sign | V-BVR (300 IC #1): Moon-based kendra only, plus the same conditions. V-simple (common software): Jupiter in a kendra from the Moon only. V-PD "Kesari" (6.14): Moon in a kendra from Jupiter, which is geometrically the same as V-simple. |
| 3 | **Chandra-Mangala** | Later or compiled: BVR-300 #6 per PyJHora. Not found in BPHS-S 36–41 or PD 6 | Moon and Mars in the same sign | V: mutual 7th-house aspect. Classical source **UNVERIFIED**. |
| 4 | **Budha-Aditya** ("Nipuna") | Not found in BPHS-S 36–41 or PD 6; later tradition (**UNVERIFIED** source) | Sun and Mercury in the same sign | V: Mercury not combust; V: within an orb. |
| 5 | **Raja Yoga (kendra–trikona)** | Classical: BPHS-S 34.11–13, 34.15, 40.28; PD 6.37 (9th + 10th lords conjunct in a good house) | For lords L_k of {1, 4, 7, 10} and L_t of {1, 5, 9} with L_k ≠ L_t: any of (a) conjunction; (b) mutual full aspect; (c) sign exchange; (d) L_k in a trikona or L_t in a kendra (BPHS-S 34.11). A single planet owning both a kendra and a trikona is a yogakaraka (34.13). | BPHS-S 34.15: no Raja Yoga if the lord also owns a dusthana; implement as an exclusion flag. V: the Lagna lord counts as both kendra and trikona lord (it is house 1). V: count from the stronger of Lagna or Moon (Mansagari, per Wikipedia). |
| 6 | **Dhana Yoga** | Partly classical: BPHS-S 41 (Ch. "Combinations for wealth") gives mostly placement-based yogas; 41.16 concerns 5th/9th lords | Default (PVR/Raman-style; **UNVERIFIED** as exact BPHS wording): any pair from lords of {1, 2, 5, 9, 11} linked by conjunction, mutual aspect or exchange | Keep the strict BPHS-S 41 enumerations as separate rules later. |
| 7 | **Vipareeta Raja Yoga** | Classical but differently defined. BPHS-S 39.19–20, 28: lords of 6/8/12 debilitated, in enemy signs or combust, aspecting Lagna, with the Lagna lord in own or exaltation sign. The popular "dusthana lords in dusthanas" form is from Uttara Kalamrita IV.22 (per Wikipedia), **UNVERIFIED** directly | VRY-UK: each of the 6th, 8th and 12th lords placed in 6/8/12, with no other house lords involved | VRY-BPHS as above. Separate rules: Harsha, Sarala, Vimala (next row). |
| 8 | **Harsha / Sarala / Vimala** | Classical: PD 6.57–69 (12 "bhava-lord-in-dusthana" yogas; Harsha 6.63, Sarala 6.65, Vimala 6.69) | Harsha: lord(6) in {6, 8, 12}. Sarala: lord(8) in {6, 8, 12}. Vimala: lord(12) in {6, 8, 12}. | V-BVR (300 IC #105–107 per PyJHora): lord in its own house only (6 in 6, etc.). V-BPL: lord in another dusthana, not its own. The exact PD sloka wording of the definition is **UNVERIFIED**; the effect verses were read. |
| 9 | **Neecha Bhanga Raja Yoga** | Classical: PD 7.26–30. Not found by name in BPHS-S | Emit each condition as its own rule. **NB-PD26**: debilitated P; lord(sign(P)) or lord(exalt_sign(P)) in a kendra from Lagna or Moon. **NB-PD27**: lord(sign(P)) and lord(exalt_sign(P)) in mutual kendras. **NB-PD28**: P aspected by lord(sign(P)); "foremost king" if P is not in 6/8/12. **NB-PD29**: overlaps 26 in the OCR. **NB-PD30**: OCR unreadable; secondary sources suggest the planet exalted in P's debilitation sign, placed in a kendra (**UNVERIFIED**). | Later/secondary (aaps.space; modern lists; **UNVERIFIED** classical): P in sign exchange; P conjunct a planet exalted there; P conjunct its dispositor or exaltation lord; two debilitated planets in mutual aspect; P exalted in navamsa; P retrograde (H.R. Seshadri Iyer, per aaps.space). Tag these as `tradition: modern`. |
| 10 | **Kemadruma** | Classical: BPHS-S 37.11–13; PD 6.5–7 | No graha (excluding Sun; nodes excluded) in the 2nd or 12th from the Moon, **and** none conjunct the Moon, **and** none in a kendra from Lagna (BPHS-S reading) | V-BVR-5 (per PyJHora): nothing except the Sun in 1/2/12 from the Moon, and nothing except the Moon in kendras from Lagna. V-PD: a kendra **from the Moon** occupied, or the Moon conjunct a planet, cancels it ("some hold", PD 6.5). |
| 11 | **Sunapha / Anapha / Durudhara** | Classical: BPHS-S 37.7–10; PD 6.5–7 | Sunapha: ≥ 1 of {Ma, Me, Ju, Ve, Sa} in the 2nd from the Moon. Anapha: in the 12th. Durudhara: both. | V: include nodes (non-classical). |
| 12 | **Adhi Yoga** | Classical: BPHS-S 37.5 (from the Moon); PD 6.42–43 (from the Moon **or Lagna**) | Natural benefics (Me, Ju, Ve) occupy the 6th, 7th, 8th from the Moon; every benefic in the group is in one of these houses, and ≥ 1 is present | V-strict: each of 6, 7, 8 occupied by a benefic. V-PD: also from Lagna. Whether "all three houses" is required is **UNVERIFIED**. |
| 13 | **Lakshmi Yoga** | Classical: BPHS-S 36.27–28; PD 6.21, 6.24 | BPHS-S: lord(9) in a kendra **and** in own, moolatrikona or exaltation sign, **and** Lagna lord strong (default: Shadbala ratio ≥ 1, an engine choice) | V-BVR (300 IC #27): lord(9) in own or exaltation sign in a kendra **or trikona**. V-PD: lord(9) **and Venus** in own or exaltation, in a kendra or trikona. |
| 14 | **Parivartana** (exchange) | Classical: PD 6.32–34 (66 exchanges classified) | lord(h1) in sign of h2 and lord(h2) in sign of h1. **Dainya** (30): either house ∈ {6, 8, 12}. **Khala** (8): one house = 3 and the other ∈ {1, 2, 4, 5, 7, 9, 10, 11}. **Maha** (28): both ∈ {1, 2, 4, 5, 7, 9, 10, 11}. | (M) check: C(12,2) = 66 = 30 + 8 + 28. Uttara Kalamrita IV.22 (per Wikipedia) treats exchanges among the 6/8/12 lords as VRY (good). Store a `variant` flag. |
| 15 | **Vesi / Vasi / Ubhayachari** | Classical: BPHS-S 38.1–4; PD 6.8–10 | Graha other than the Moon (nodes excluded) in the 2nd / 12th / both from the Sun; benefic or malefic sub-type | — |

**Doshas** (all *later tradition*; none found in BPHS-S or PD):

| Dosha | Status | Default definition | Variants (each a separate flag) |
|---|---|---|---|
| **Kuja / Mangal dosha** | Later and regional. No classical verse located. Sanjay Rath (srath.com) cites "ancient seers" without a verse. | Mars in house ∈ {2, 4, 7, 8, 12} from Lagna | Reference point: Lagna, Moon or Venus (each a flag). Include the 1st house: some traditions add it, others add it and drop the 2nd (srath.com). Rath says Lagna is excluded "as lagna is the seat of the praise-worthy one". From the Moon: {1, 4, 7, 8, 12}. The 2nd house is a South-Indian inclusion (PyJHora note). **Cancellations** (Raman, per PyJHora; all **UNVERIFIED** in print), each its own rule: Mars in Leo or Aquarius; 2nd house in Gemini or Virgo; 4th in Aries or Scorpio; 7th in Cancer or Capricorn; 8th in Sagittarius or Pisces; 12th in Taurus or Libra; Mars conjunct or aspected by Jupiter or Saturn; Mars retrograde, combust or in rasi-sandhi; Mars is Lagna lord; Cancer or Leo Lagna (Mars a yogakaraka); Mars in own, exaltation or friend's sign; Mars in a movable sign; Mars conjunct Jupiter or Venus; Jupiter or Venus in Lagna; both partners manglik (popular belief, per Wikipedia "Manglik"). |
| **Kala Sarpa** | Not in BPHS or Phaladeepika (dekhopanchang). Some cite Manasagari (**UNVERIFIED**). Modern/later tradition. | All seven grahas within the arc from Rahu to Ketu, or from Ketu to Rahu, counted by sign (PyJHora: every graha within 7 signs of a node) | Strict (by longitude) vs by sign. Direction (Rahu→Ketu = "Kala Sarpa", Ketu→Rahu = "Kala Amrita" in some schools; **UNVERIFIED**). Partial (one planet outside). Lagna inclusion. 12 named types by Rahu's house: Ananta, Kulika, Vasuki, Shankhapala, Padma, Mahapadma, Takshaka, Karkotaka, Shankhachuda, Ghataka, Vishadhar, Sheshanaga. |
| **Pitru dosha** | No classical source found. PyJHora's own docstring cites a newspaper (*Times of India*) for its rules. | Do not ship by default. If shipped, tag `tradition: popular-modern` with conditions such as Sun, Moon or Rahu in the 9th; Ketu in the 4th; Sun or Moon conjunct a node | — |

---

## 5. Rules-engine design notes

**How existing software represents yogas:**
- **PyJHora (AGPL):** one hand-written Python function per yoga, with "BVR-n" docstrings (Raman 300 IC numbering). Variants are function parameters, e.g. `lakshmi_yoga(method=1 PVR | 2 Raman)` and `manglik(reference, include_lagna, include_2nd, apply_exceptions)`. Definitions are inside imperative code, so they are hard to audit.
- **VedAstro (MIT):** an XML data file (`HoroscopeDataList.xml` / `EventDataList.xml`) holds names and descriptions. An `EventNames` enum maps each name to a C# static calculator method in `EventCalculatorMethods.cs`. The text is data, but the logic is still code.
- **JHora:** freeware, closed source. Whether it has a user-defined yoga language is **UNVERIFIED**.

**Recommended design (declarative):**

1. **Compute the chart once** into an immutable "facts" object:
   - Per graha: sign, degree, house from Lagna/Moon/any reference, nakshatra, varga signs, dignity, speed, retrograde, combust (with an orb table), declination, latitude.
   - Per house: lord.
   - Graha-drishti and rasi-drishti matrices, sphuta drishti matrix, Shadbala/Bhava Bala results, BAV/SAV.
   - Every derived fact records the convention profile used.
2. **Predicate vocabulary:** a small, typed, pure set of functions over the facts:
   - `house_of(P, from=REF)`, `sign_of(P)`, `lord_of(H, from=REF)`
   - `in_houses(P, [..], from=REF)`, `dignity(P) in [own, exalt, mt, debil, friend, ...]`
   - `conjunct(A, B, basis=sign|orb:deg)`, `aspects(A, B, system=graha|rasi)`, `exchange(A, B)`
   - `combust(P)`, `retrograde(P)`, `is_benefic(P, scheme=natural|raman_moon)`
   - `strength_ratio(P) >= x`, `count(planets where …) >= n`, and the combinators `all`, `any`, `none`, `not`.
3. **Rule files in YAML** (data, not code), one rule per variant:

```yaml
- id: gaja_kesari.bphs
  name: Gaja Kesari
  variant_of: gaja_kesari
  tradition: classical            # classical | later | regional | popular-modern
  sources:
    - {text: BPHS, translation: Santhanam, chapter: 36, verses: "3-4", status: verified-ocr}
  when:
    all:
      - any:
          - in_houses: {planet: Ju, houses: [1,4,7,10], from: Moon}
          - in_houses: {planet: Ju, houses: [1,4,7,10], from: Lagna}
      - any:
          - conjunct: {a: Ju, b: {benefic: natural}}
          - aspects:  {by: {benefic: natural}, to: Ju, system: graha}
      - not: {dignity: {planet: Ju, in: [debilitated]}}
      - not: {combust: Ju}
      - not: {dignity: {planet: Ju, in: [enemy, great_enemy]}}
  default_enabled: true
```

4. **Profiles** select variant IDs and conventions together, e.g. `profile: bphs | raman | jhora-compat`. Each profile sets:
   - Saptavargaja point set and Drekkana gender order
   - Moon/Venus AV table and Ekadhipatya rule 4c
   - Rasi multiplier for Virgo
   - Special-aspect mode
   - Hora type and Yuddha winner rule
   - Kuja dosha reference and houses
5. **Explainability:** every match returns the rule ID, the variant, its sources, and the list of satisfied sub-predicates with the facts used. Doshas also return which cancellation rules fired, kept separate from the base condition.
6. **Validation:**
   - A JSON-Schema for the rule files.
   - CI fixtures: Raman's 1918 example chart for Shadbala, PVR's Chart 7 for Shodhya Pinda (as PyJHora uses), and cell-level BAV fixtures for both variant tables.
   - Invariant tests: SAV = 337; Paksha (benefic) + Paksha (malefic) = 60; the Naisargika values; 66 = 30 + 8 + 28.
7. **Keep strength numerics in Python** (Shadbala and Ashtakavarga are arithmetic, not predicates). Put only their *constants and convention choices* in data files.

---

## 6. Conflicting conventions & recommended defaults

| Topic | Options | Recommended default | Label |
|---|---|---|---|
| Saptavargaja values | BPHS-S 45/30/20/15/10/4/2 vs Raman 45/30/22.5/15/7.5/3.75/1.875 | Raman (common in software); BPHS as a profile | T |
| Moolatrikona in Saptavargaja | D1 only vs all vargas; by sign vs degree range | D1 only, by degree range | T |
| Temporary friendship in vargas | From D1 vs per varga | From D1 | T |
| Drekkana gender order | BPHS M-F-N vs Raman/Saravali M-N-F | Raman (profile switch) | T |
| Kendradi basis | Sign houses vs bhava | Sign houses from Lagna; **UNVERIFIED** for Raman | T |
| Dig Bala reference | True cusps vs Sripati bhava madhya | Sripati madhya (1/4/7/10 equal the cusps anyway) | A/T |
| Nathonnatha diurnal formula | "60 − Nata" (text) vs complementary 60 − 2·Nata | Complementary | M |
| Moon Paksha doubling / Sun Ayana doubling | Raman doubles in Kala Bala vs BPHS puts them in Cheshta | Raman presentation; totals identical | T |
| Ayana obliquity | 24° (Raman) vs 23°27′ (BPHS note) vs true ε | 24° (Raman); option for true ε | T/A |
| Hora | Equal 60-minute vs unequal day/12 | Equal hours (**UNVERIFIED**) | T |
| Yuddha amount | Shadbala difference (BPHS) vs (Sthana+Dig+Kala≤hora)/Δdiameter (Raman) | Raman | T |
| Yuddha winner | Brihat Samhita brightness/size vs northern latitude (Karanaratna) | Northern ecliptic latitude, Venus-wins option | A/T |
| Cheshta | Seeghrochcha (BPHS/Raman, Surya-Siddhanta means) vs speed heuristic | Seeghrochcha; speed method off by default | A/T |
| Special aspects in sphuta drishti | Add-on +15/+30/+45 vs override curves | Add-on (Raman) | T |
| Jupiter/Mercury in Drik Bala | Full value (BPHS-S 27.19) vs quartered (PyJHora) | Full value | T |
| Sun minimum Shadbala | 6.5 rupas (BPHS, PD) vs 5 (dirah reading of Raman) | 6.5 | T |
| Ishta/Kashta | √(U·C) (Raman) vs rasmi method (BPHS-S 28) | Raman | T |
| Bhava Dig Bala | BPHS degree/3 with Cancer→7th vs Raman 10-steps with Cancer→4th | BPHS-S; Raman as profile | T |
| Bhava Bala additions | BPHS ±60 occupation, +15 day/night vs not applied | Apply (BPHS) | T |
| Moon BAV | Table A (Moon 1,3,6,7,10,11; Mars +9; Jupiter +12) vs Table B (Moon +9; Mars −9; Jupiter 2 not 12) | Table B for "bphs" profile, A for "raman" | T |
| Venus BAV from Mars | 3,5,6,9,11,12 (A) vs 3,4,6,9,11,12 (B) | As above | T |
| Trikona Shodhana | Subtract the minimum vs OCR reading | Subtract the minimum | T |
| Ekadhipatya, empty > occupied | Set equal (PVR) vs subtract (BPHS-S OCR) | Set equal | T |
| Virgo rasi multiplier | 5 vs 6 (PVR) | 5 | T |
| Pancha Mahapurusha reference | Lagna only (BPHS, PD) vs also Moon | Lagna only | T |
| Gaja Kesari | BPHS full conditions vs simple Moon-kendra | BPHS full; simple as variant | T |
| Harsha/Sarala/Vimala | Lord in any dusthana (PD) vs own house only (BVR per PyJHora) | PD | T |
| Kuja dosha | Houses {2,4,7,8,12} vs {1,…}; reference Lagna/Moon/Venus | {2,4,7,8,12} from Lagna; report Moon and Venus separately | T (regional) |
| Kala Sarpa | Sign-based vs longitude-based; both directions | Report, tag "later tradition", sign-based, both directions | T (modern) |

---

## 7. Unverified list (needs a clean printed source before release)

1. G.C. Sharma's BPHS translation: not consulted. All BPHS citations are to the Santhanam-style OCR text or jyotishvidya.com, and verse numbers may differ by edition.
2. Raman's *Graha and Bhava Balas* was not read directly. Raman-specific claims come from dirah.org and PyJHora:
   - the 22.5/7.5/3.75/1.875 series
   - the M-N-F Drekkana order
   - the doubled Sun Ayana and Moon Paksha
   - the Yuddha formula and disc diameters
   - the add-on special aspects
   - √(U·C) Ishta and Kashta
   - Sun minimum 5 rupas
   - Bhava Dig Bala in 10-steps
   - whether the Bhava Bala additions are omitted
   - Kendradi basis and hora type
3. Whether PVR's book uses a different Uchcha Bala scale (20 × d/180).
4. The 1° orb for graha-yuddha in a Parashari text.
5. Thresholds for the eight motion states (Vakra … Atichara).
6. The BPHS-S Ch. 28 Ishta/Kashta rasmi formula (OCR damage).
7. BPHS-S 27.31: which sign group gets +15 at twilight.
8. The source of the 7-rupa minimum Bhava Bala.
9. The printed BPHS reading of the Moon and Venus BAV variant cells (Table B is from OCR plus PyJHora only).
10. BPHS-S Ch. 67 Trikona and Ch. 68 Ekadhipatya exact wording; Ch. 69 multipliers (prose and table conflict).
11. Whether Rahu, Ketu or the Lagna count as "occupants" in Ekadhipatya.
12. Classical sources for Chandra-Mangala and Budha-Aditya.
13. The exact PD 6.57 definition of Harsha/Sarala/Vimala, and BVR-300's "own house only" version.
14. PD 7.30 (OCR unreadable), and the classical basis of the modern extra Neecha Bhanga conditions.
15. The exact BPHS wording for Dhana Yoga as lord-pair combinations.
16. Adhi Yoga: whether all three houses must be occupied.
17. Pancha Mahapurusha cancellation by Sun or Moon conjunction.
18. Kala Sarpa in Manasagari; the "Kala Amrita" direction naming.
19. Any classical source for Kuja dosha, its house set, or the Raman cancellation list.
20. The Pitru dosha source.
21. Saravali not read directly, including the 4.38 Drekkana order and the 31/31/180 Sunapha/Anapha/Durudhara counts.
22. Whether JHora's default Moon/Venus AV table is A or B, and whether JHora has a custom-yoga language.
