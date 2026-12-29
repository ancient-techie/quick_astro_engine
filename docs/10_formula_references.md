# 10 · Formula references, conventions and recommended defaults

Deliverable 10. Formulas themselves are written out in the research notes and in source docstrings. This document has three parts:

* **the decisions** the project owner needs to approve;
* where Vedic conventions conflict;
* the reference list.

## A. Conventions needing owner approval

### Approved by the owner (29 Dec 2026)

| Setting | Decision |
|---|---|
| Ayanamsa (#1) | **Lahiri (IAE)** |
| Rahu/Ketu (#3) | **Mean nodes** (Jagannatha Hora default) |
| House system (#4) | **Whole-sign** (the house basis for Bhava Bala is decided in Phase 6) |
| Sunrise definition (#5) | **As used by the chosen Tamil Thirukanitha almanac**; provisional disc-centre rule until its pages are checked |
| Panchangam tables (#9, #10, Nalla Neram, Gowri, Soolam, Tamil yogam) | **As printed in the chosen almanac**; published defaults ship (Gowri: Pambu; Soolam and Tamil yogam: Thirukanitha sources, see `panchang/tamil_tables.py`) |
| Month system and samvatsara (#7, #8) | **Tamil solar months; Tamil year from Chithirai 1** (ADR 0006) |
| Workflow | Commit directly to `main` |

Rows #12–#27 (dasha year, vargas, strength, yogas) are still open; the recommendations below stand until approved.

### Full table

Each row is a named setting. The default is what the engine uses unless told otherwise. **Bold rows** change results that users notice.

| # | Setting | Options | Recommended default | Why | Ref |
|---|---|---|---|---|---|
| 1 | **Ayanamsa** | Lahiri (IAE), Lahiri-ICRC, Lahiri-1940, True Chitra, Raman, KP, Yukteshwar, Fagan-Bradley, Pushya-paksha, custom | **Lahiri (IAE)** | Indian national standard; matches IAE 2019 to 0.01″ | R2 §1 |
| 2 | Ayanamsa propagation | J2000 anchor + IAU 2006 p_A; SE-style epoch projection | J2000 anchor | Clean-room, ≤ 0.002″ from SE over 1700–2300 | R2 §1.2 |
| 3 | **Rahu/Ketu** | mean, true | **mean** | Jagannatha Hora default (stated by P.V.R. Narasimha Rao) | R2 §2 |
| 4 | **House system** | whole-sign, equal, Sripati, Placidus | **whole-sign** for the Rasi chart, Sripati for the Bhava chart (Bhava Bala, Dig Bala) | Parashari practice | R2 §3 |
| 5 | **Sunrise definition** | disc centre, no refraction ("Hindu"); upper limb + refraction (Drik/astronomical) | **disc centre, no refraction (provisional)** | Classical definition. To be confirmed against the chosen Thirukanitha almanac's printed sunrise times | R2 §4 |
| 6 | Elevation dip | off, on | off | Common almanac practice | R2 §4 |
| 7 | **Month system** | Tamil solar (sidereal sankranti), amanta lunar, purnimanta lunar | **Tamil solar months (Chithirai–Panguni) as the civil month; amanta lunar month also reported** | Owner decision 29 Dec 2026: Tamil Thirukanitha reference | R2 §5 |
| 8 | Samvatsara | Tamil (solar year from Chithirai 1), southern luni-solar, northern Jovian | **Tamil, from Chithirai 1** | Matches the Tamil reference | R2 §5 |
| 8a | Tamil month day-start rule | sankranti before sunset → same day; other regional rules | before sunset → same day (to verify against the almanac) | Commonly stated Tamil rule; unverified | — |
| 9 | Durmuhurtam table | two published variants | most-published table, configurable | Sources disagree for Thu/Fri | R2 §6 |
| 10 | Varjyam / Amrita duration | scaled to nakshatra length; fixed 96 min | scaled | Ghati logic is proportional | R2 §6 |
| 11 | Gulika / Mandi | start / middle of Saturn's portion | Gulika = start, Mandi = middle | BPHS 3.70; reported JH default | R2 §6 |
| 12 | **Dasha year** | 365.25, 365.2422, 365.25636, 360 | **365.25** | Most widely used. 360 differs by ~630 days over 120 years | R3 §2.4 |
| 13 | Varga conventions | BPHS; named variants for D2, D3, D24, D60 and others | **BPHS for all** | Textual default | R3 §1 |
| 14 | Moolatrikona ranges | per BPHS 3.51–54; variants | BPHS (Moon Taurus 3–30, Mercury Virgo 15–20) | Text | R3 §3.2 |
| 15 | Rahu/Ketu dignity and aspects | none; various | none by default | No primary citation found | R3 §3, §4 |
| 16 | Combustion | ecliptic distance with Surya Siddhanta orbs; kalamsha | ecliptic distance | Software norm | R3 §6 |
| 17 | Conjunction | same sign; orb | same sign (orb optional) | Parashari practice | R3 §7 |
| 18 | **Saptavargaja points** | BPHS 45/30/20/15/10/4/2; Raman 45/30/22.5/15/7.5/3.75/1.875 | **Raman**, BPHS as a profile | Matches most software and Raman's worked examples | R4 §1.1 |
| 19 | Drekkana Bala gender order | BPHS M-F-N; Raman M-N-F | Raman | Profile switch | R4 §1.1 |
| 20 | Cheshta Bala | seeghrochcha method; speed heuristic | seeghrochcha | Textual | R4 §1.4 |
| 21 | Ayana Bala obliquity | 24° (Raman), true ε | 24° (Raman profile: declination of the ecliptic point with ε = 24°, and Drik Bala takes a quarter of every aspect, which is needed to reproduce Raman's worked example; BPHS profile: true declination, full Jupiter/Mercury aspects) | Matches Raman tables | R4 §1.3 |
| 22 | Yuddha (planetary war) | BPHS vs Raman amount; winner by latitude vs brightness | Raman amount, northern latitude wins | Most common | R4 §1.3 |
| 23 | **Sun minimum Shadbala** | 6.5 rupas (BPHS), 5 (one reading of Raman) | **6.5** | BPHS and Phaladeepika | R4 §1.7 |
| 24 | Ashtakavarga Moon/Venus tables | variant A (Raman/Phaladeepika), variant B (BPHS) | **B for both profiles** | Verified 29 Dec 2026 against BPHS ch. 66 (Santhanam): the karana lists' complements reproduce Table B for the Moon and Venus cell by cell, and the per-house counts match for Mars, Jupiter and Saturn | R4 §3.2 |
| 25 | Pancha Mahapurusha reference | from Lagna only; also from Moon | Lagna only | BPHS, Phaladeepika | R4 §4 |
| 26 | Kuja dosha | houses {2,4,7,8,12} or {1,2,4,7,8,12}; from Lagna/Moon/Venus | {2,4,7,8,12} from Lagna; Moon and Venus reported separately | Later tradition; regional | R4 §4 |
| 27 | Kala Sarpa, Pitru dosha | report / omit | Kala Sarpa reported, tagged "later tradition"; **Pitru dosha off by default** (only newspaper-level sources found; one flag turns it on) | Not in BPHS | R4 §4 |

**Profiles.** Defaults are grouped into named profiles so users switch many settings at once: `parashari_default` (this table), `jagannatha_hora` (aimed at matching JH, to be confirmed with reference exports), `raman`, and `kp`.

## B. How conflicts are handled

1. **Never silently pick.** Every conflicting rule is a setting with a documented default.
2. **Results carry their settings**, so two different outputs can always be explained.
3. **Text vs. modern practice.** When BPHS and B.V. Raman differ, both are implemented and the default follows what users compare against (usually JH/Raman). The textual variant stays available.
4. **Later traditions** (for example Kala Sarpa) are labelled as such in output.
5. **Unverified items** (⚪ in 03_algorithm_inventory.md) block release of that feature, not the whole engine.

## C. References

### Astronomy and time
* Park, R.S., Folkner, W.M., Williams, J.G., Boggs, D.H. (2021). The JPL Planetary and Lunar Ephemerides DE440 and DE441. *AJ* 161:105. doi:10.3847/1538-3881/abd414
* Capitaine, N., Wallace, P.T., Chapront, J. (2003). Expressions for IAU 2000 precession quantities. *A&A* 412, 567 (p_A polynomial used for ayanamsa).
* Petit, G., Luzum, B. (eds.) (2010). *IERS Conventions (2010)*, IERS Technical Note 36 (eqs. 5.39–5.40).
* Chapront, J., Chapront-Touzé, M., Francou, G. (1998); as given in Meeus, J. (1998). *Astronomical Algorithms*, 2nd ed., Willmann-Bell, ch. 13, 14, 47 (mean node, ascendant).
* Rhodes, B. Skyfield documentation, https://rhodesmill.org/skyfield/
* NAIF rules for SPICE kernels, https://naif.jpl.nasa.gov/naif/rules.html

### Ayanamsa and Panchangam
* Report of the Calendar Reform Committee, Government of India (1955).
* *Indian Astronomical Ephemeris* (Positional Astronomy Centre, Kolkata), 2019 edition, p. 429 (Lahiri mean ayanamsa at J2000).
* Swiss Ephemeris documentation, §2.8 (ayanamsas) and §6 (house systems), Astrodienst. Read for definitions only.
* Burgess, E. (trans.) (1860). *Surya Siddhanta* (public domain), ch. 9 (combustion).

### Traditional rules
* *Brihat Parashara Hora Shastra*, trans. R. Santhanam (Ranjan Publications). Chapters cited in research notes (ch. 3, 6, 26–28, 34, 46, 66–69). Verse numbers need checking against a clean printed copy.
* Raman, B.V. *Graha and Bhava Balas*. Must be consulted directly (currently secondary sources only).
* Rao, P.V.R. Narasimha. *Vedic Astrology: An Integrated Approach*. Sagar Publications.
* Mantreswara. *Phaladeepika*, ch. 4, 6, 7.
* Jagannatha Hora documentation, vedicastrologer.org. Behaviour only.

### Software consulted for behaviour only (no code reused)
Swiss Ephemeris (AGPL-3.0), PyJHora (AGPL-3.0), drik-panchanga (AGPL-3.0), kerykeion (AGPL-3.0), VedAstro (MIT), Jagannatha Hora (closed).
