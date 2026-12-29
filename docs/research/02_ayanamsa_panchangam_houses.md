# 02 — Astronomical-to-Traditional Conversion Layer
## Ayanamsa, Nodes, Lagna/Bhava, Sunrise, Panchangam, Muhurta Windows, Combustion

Target: an MIT-licensed, offline Parashari engine on **Skyfield + JPL DE440**.
Labels: **(A)** astronomical fact · **(M)** mathematical definition · **(T)** traditional convention.
"SE" = Swiss Ephemeris. It is AGPL or commercially licensed, so **do not copy its code**. Its documentation and constant tables are quoted here as facts, and SE (via `pyswisseph`) is used only as an *external cross-check oracle*.
Every numeric test value below marked "SE-computed" was produced locally with `pyswisseph 2.10.03` (Moshier mode; ayanamsa values do not depend on the planetary ephemeris).

### Key source URLs (referred to below by short tag)
| Tag | URL |
|---|---|
| SE-DOC | https://www.astro.com/swisseph/swisseph.htm (mirror: https://github.com/aloistr/swisseph/blob/master/doc/swisseph.htm) §2.2, §2.8, §6, Appendix E (§10.5) |
| SE-PRG | https://www.astro.com/swisseph/swephprg.htm (mirror: https://github.com/aloistr/swisseph/blob/master/doc/swephprg.htm) §7.12.1, §11.2 |
| SE-H | https://github.com/aloistr/swisseph/blob/master/sweph.h (ayanamsa table `struct aya_init ayanamsa[]`) |
| SE-C | https://github.com/aloistr/swisseph/blob/master/sweph.c (`swi_get_ayanamsa_ex`, `get_aya_correction`) |
| SE-HOUSE | https://github.com/aloistr/swisseph/blob/master/swehouse.c (`Asc1/Asc2`, Porphyry, Sripati) |
| ERFA-P06E | https://github.com/liberfa/erfa/blob/master/src/p06e.c (IAU 2006 general precession p_A, BSD-3) |
| ERFA-OM | https://github.com/liberfa/erfa/blob/master/src/faom03.c (mean node Ω, IERS 2003) |
| IERS5 | https://iers-conventions.obspm.fr/content/chapter5/icc5.pdf (eq. 5.40 obliquity) |
| BHATNAGAR | https://cambridge.org/core/journals/symposium-international-astronomical-union/article/effect-of-the-new-equinox-definition-on-the-zeropoint-of-longitude-of-the-indian-calendar/93E5CF48518F9C350FB67FFC82E27187 |
| USNO | https://aa.usno.navy.mil/faq/RST_defs |
| DRIK-SR | https://www.drikpanchang.com/panchang/sunrise/panchang-sunrise.html |
| DRIK-TY | https://www.drikpanchang.com/tutorials/panchang-utilities/nakshatra-thyajyam.html |
| DRIK-AB | https://www.drikpanchang.com/muhurat/daily/abhijit-muhurat.html |
| DRIK-CH | https://www.drikpanchang.com/tutorials/muhurat/daily/choghadiya-muhurat.html |
| JH-FEAT | https://www.vedicastrologer.org/jh/features.htm |
| JH-NODE | https://www.indiadivine.org/content/topic/1423595-jagannath-hora-showing-rahu-still-in-capricorn/ (P.V.R. Narasimha Rao post) |
| BPHS | https://archive.org/stream/ParasharaHoraSastra/BrihatParasharaHoraSastraVedicAstrologyEbook_djvu.txt (ch. 3 vv. 61–70) |
| SS2 / SS9 | https://www.swaveda.com/texts/surya-siddhanta/2/ and /9/ (Burgess 1860 translation) |
| PYJH | PyJHora 5.0.8.5 wheel, https://pypi.org/project/PyJHora/ (`jhora/const.py`, `jhora/panchanga/drik.py`, `surya_sidhantha.py`). This is a secondary source: a Python re-implementation inspired by JH. |
| SKY | Skyfield 1.55 `skyfield/framelib.py`, `positionlib.py`, `almanac.py` (https://rhodesmill.org/skyfield/) |

---

## 1. Ayanamsa

### 1.1 Basic relation (M)
`λ_sid = λ_trop − A(t)` (SE-DOC §2.8.1). A(t) is the ayanamsa: the longitude of the tropical vernal point measured from sidereal 0° Aries.

**Mean vs true.** In this note, *mean ayanamsa* A_mean is measured from the **mean** equinox of date, and *true ayanamsa* A_true = A_mean + Δψ, where Δψ is nutation in longitude (IAE: "True Ayanamsa = Mean Ayanamsa + Nutation in Longitude", quoted in SE-DOC App. E). It follows that:

```
λ_sid = λ_apparent(true equinox of date) − A_true   ≡   λ(mean equinox of date) − A_mean
```

Nutation in longitude cancels exactly, and ecliptic latitude is unaffected (M). **Rule: never mix the two frames.** Mixing them gives an error of up to about 17″ (|Δψ| < 17″, SE-DOC §2.1 glossary). At J2000.0, Δψ = −13.93″ (SE-computed).

**What SE does by default (A, documented behaviour):**
- `swe_calc*(…SEFLG_SIDEREAL)` silently adds `SEFLG_NONUT`. Sidereal positions are therefore *mean-equinox position − mean ayanamsa*. This is equivalent to the true/true form above. (SE-PRG: "With … sidereal calculations (SEFLG_SIDEREAL), the no-nutation flag (SEFLG_NONUT) is added".)
- `swe_get_ayanamsa()` returns the value **without** nutation. `swe_get_ayanamsa_ex()` includes nutation unless `SEFLG_NONUT` is set. SE recommends displaying the value *with* nutation (SE-PRG §11.2).
- Precession model: Vondrák 2011 (default since v1.78). Nutation: IAU 2006/2000 (SE-DOC §2.1.2.4, glossary).
- SE's default ayanamsa algorithm (SE-C `swi_get_ayanamsa_ex`) works as follows. It takes the vernal point of date, precesses it to t0, and converts it to ecliptic-of-t0 longitude. Then A = ayan_t0 − that longitude. The result is measured on the ecliptic of t0; the code comments call this "not logical but default". An optional `SE_SIDBIT_ECL_DATE` measures it on the ecliptic of date instead.
- `get_aya_correction` (SE-C) adds a constant offset so that ayanamshas defined under an older precession model (`prec_offset`: Newcomb, IAU 1976) keep the sidereal positions their originators intended between t0 and J2000.

**Skyfield (A, code fact, SKY):** `framelib.ecliptic_frame` is documented as the "true ecliptic and equinox of date". **Pitfall:** `position.ecliptic_latlon()` with no argument returns the **J2000** ecliptic. Use `ecliptic_latlon(epoch='date')` or `frame_latlon(ecliptic_frame)`. Skyfield uses IAU 2006 precession and IAU 2000A nutation, which is consistent with the p_A formula below.

### 1.2 Clean-room algorithm for the MIT engine (M), verified
IAU 2006 general precession in longitude (ERFA-P06E, Capitaine et al. 2003), where T is TT Julian centuries from J2000.0:

```
p_A(T) ["] = 5028.796195 T + 1.1054348 T² + 0.00007964 T³ − 0.000023857 T⁴ − 0.0000000383 T⁵
A_mean(T) = A_mean(J2000) + p_A(T)/3600      [deg]
A_true(T) = A_mean(T) + Δψ(T)                 [Δψ from Skyfield's IAU2000A nutation]
```

**Verification (SE-computed):** Anchor Lahiri at A_mean(J2000) = 23.857092333°. The formula above then reproduces SE `SE_SIDM_LAHIRI` (mean) to ≤ 0.0008″ for 1800–2200. Raman, KP (table), Fagan/Bradley, Yukteshwar, Lahiri-ICRC and Lahiri-1940 reproduce to ≤ 0.002″ for 1700–2300. KP-VP291 and Surya-Siddhanta (#21) reproduce to ≤ 0.1″, because SE propagates those from ancient t0 with Vondrák precession.
**Recommendation:** store each ayanamsa as a J2000 mean anchor plus the IAU 2006 p_A. Optionally also store its "defining" epoch and value for documentation.

### 1.3 Definitions and test values

| Ayanamsa | Definition (T) | SE anchor (t0 JD, value) [SE-H] | A_mean @ J2000.0 TT | A_true @ J2000.0 TT |
|---|---|---|---|---|
| **Lahiri (Chitrapaksha, ICRC/IAE)** SE #1 | ICRC 1955: A = 23°15′00″ **true** on 1956-03-21 0h ET. Revised in IAE 1985 to **23°15′00.658″** (SE-DOC §2.8.5; IAE 1989 p. 556 footnote, quoted there). | 2435553.5, 23.250182778 − 0.004658035 (Wahr nutation removed). prec_offset = IAU 1976. | **23.85709233° = 23°51′25.5324″** | 23°51′11.6008″ |
| Lahiri ICRC (pre-1985) SE #46 | 23°15′00.0″ true, 1956-03-21 0h TDT | 2435553.5, 23.25 − 0.00464207; Newcomb | 23°51′24.4404″ | 23°51′10.5088″ |
| Lahiri 1940 (Panchanga Darpan) SE #43 | 22°26′45.50″ at J1900 (mean) | J1900, 22.44597222; Newcomb | 23°50′32.3636″ | — |
| Lahiri VP285 SE #44 | Zero at mean equinox, 285-03-22 (Lahiri 1972 "Tables of the Sun") | 1825235.2458513 | 23°51′48.5323″ | — |
| **True Chitrapaksha** SE #27 | Spica at exactly 180° (ecliptic of date, not polar). Computed from the star's position each date: A = λ_Spica(t) − 180°. | star-based | 23°50′24.0538″ | 23°50′10.1223″ |
| **Raman** SE #3 | B.V. Raman, *Hindu Predictive Astrology*; zero year 389 CE. SE says it "cannot reproduce precisely" Raman's table. | J1900, 360 − 338.98556 (= 21.01444°); Newcomb | **22°24′38.8476″** | 22°24′24.9161″ |
| **Krishnamurti (KP, "old")** SE #5 | Fitted to KP Reader 1 table, p. 58 (from Hand/"Nova"). Zero year 291 CE. | J1900, 22.363889; Newcomb | **23°45′36.8640″** | 23°45′22.9325″ |
| KP "new" (Senthilathiban, VP291) SE #45 | A = 0 at equinox 291-03-21 06:10:29 TT | 1827424.752255678, 0 | 23°46′49.3138″ | — |
| Yukteshwar SE #7 | *Holy Science*: 20°54′36″ in 1893/94. SE calls its own implementation "seems to be wrong". | J1900, 360 − 338.917778 | 22°28′43.6908″ | — |
| Fagan/Bradley SE #0 | SVP 335°57′28.64″ at 1950.0 (A = 24°02′31.36″, 1 Jan 1950) | 2433282.42346, 24.042044444; Newcomb | 24°44′25.0799″ | — |
| **Pushya-paksha** (True Pushya) SE #29 | δ Cancri at exactly 106° (P.V.R. Narasimha Rao, 2013). Star-based. | star-based | 22°43′37.5296″ | — |
| Surya Siddhanta SE #21 | A = 0 when mean Sun at mean equinox, 499-03-21 07:30:31.57 UT (Ujjain) | 1903396.8128654, 0 | 20°53′42.2119″ | — |
| SS-Citra SE #26 | Spica at *polar* longitude 180° in 499 CE | 1903396.8128654, 2.11070444 | 23°00′20.7479″ | — |
| True Revati SE #28 | ζ Psc at 359°50′ | star-based | 20°02′42.5927″ | — |

**Independent (non-SE) checks for Lahiri:**
- **IAE 2019 p. 429 mean ayanamsa at 2000 Jan 1 12h TT = 23°51′25.53″.** This matches SE to 0.00″ (SE-DOC App. E). Use it as the **primary regression test**.
- **IAE 2019 true ayanamsa, 2019-01-01 0h UT = 24°07′05.99″**. SE reproduces 24°07′05.9864″ with the IAU1976/Wahr option (`-sidbit8192`). With modern models SE gives 24°07′05.9213″ (SE-computed). **Tolerance for tests: 0.1″.**
- 1956-03-21 0h TT, SE true Lahiri with modern models = 23°15′00.7963″. The defined value is .658″. The 0.14″ difference comes from IAU 1976/Wahr versus modern precession and nutation (A).
- 2025-01-01 0h TT, SE Lahiri: mean 24°12′22.8350″, true 24°12′23.0331″ (SE-computed).

**Conflicts on Lahiri (all documented in SE-DOC §2.8.5 / App. E):**
1. Epoch time scale. SE-DOC and SE-H use 0h **ET/TDT**. Bhatnagar (BHATNAGAR, Positional Astronomy Centre, 1990) says **0h UT**. ΔT in 1956 was about 31 s, which changes A by about 0.0004″, so the difference is negligible.
2. The 0.658″ revision is described in IAE as "mean ayanamsa". SE argues it must be **true**, because the published true values reproduce only under that assumption. IAE 2019 p. 385 still prints 23°15′00″.
3. With standard Lahiri, Spica sits about 1′ short of 180°. SE-DOC states both 179°58′58″ and 179°59′04″ for 2000 in different paragraphs. From the table above, Lahiri − True Citra = 61.5″, so Spica is at about 179°58′58.5″. "True Chitrapaksha" fixes Spica at 180° and differs from Lahiri by about 1′.
4. JH offers "Lahiri" and star-based variants. Its v8.0 notes distinguish "ayanamsas NOT based on the exact longitude of a fixed star (e.g. traditional Lahiri, Krishnamurthy, Raman)" (https://www.vedicastrologer.org/jh/update_8.0.htm). **JH's default ayanamsa: UNVERIFIED.** The feature list names Lahiri first (JH-FEAT).
5. **Unverified third-party claim:** JH computes the sidereal lagna as *true* tropical ascendant − *mean* ayanamsa, giving about 12.6″ offsets (https://github.com/maniya81/swiss-ephemeris-mcp-server/pull/7). If true, matching JH exactly would need a "jh_compat" flag.

---

## 2. Lunar nodes (Rahu/Ketu)

**Mean node (A/M).** Mean longitude of the ascending node, referred to the mean equinox of date:
- Meeus/ELP-2000-82 (Meeus *Astronomical Algorithms* 2nd ed. eq. 47.7):
  `Ω = 125.0445479 − 1934.1362891 T + 0.0020754 T² + T³/467441 − T⁴/60616000` (deg).
  `pymeeus` (https://pymeeus.readthedocs.io/en/latest/_modules/pymeeus/Moon.html) prints the divisor as **476441**, so one of the two has a typo. The effect is below 1 mas for |T| < 3.
- IERS 2003 / Simon et al. 1994 (ERFA-OM, BSD):
  `Ω["] = 450160.398036 − 6962890.5431 T + 7.4722 T² + 0.007702 T³ − 0.00005939 T⁴`.
- SE-computed check: both formulas agree with SE `MEAN_NODE` within 0.2″ for 1900–2100. SE derives its mean node from Moshier's ELP2000-85 adjustment (SE-DOC §2.2.1).

`Rahu_sid = Ω − A_mean` and `Ketu = Rahu + 180°`.

**True (osculating) node (M).** SE-DOC §2.2.2 defines it as the intersection of the Moon's *momentary* (osculating) orbital plane with the ecliptic of date. From the geocentric Moon position **r** and velocity **v** in the ecliptic-of-date frame (Skyfield `frame_xyz_and_velocity(ecliptic_frame)`):

```
h = r × v ;   Ω_true = atan2(h_x, −h_y)    (ascending node direction n = ẑ × h)
```

Its oscillation about the mean node has an amplitude of about 1.5° (A). SE-computed true − mean: +1.08° (1900), −1.09° (2000), −0.58° (2025).

Meeus instead gives "true node = mean node + periodic terms": −1.4979 sin 2(D−F) − 0.1500 sin M − 0.1226 sin 2D + 0.1176 sin 2F − 0.0801 sin 2(M′−F) (per pymeeus). This is an approximation, not the osculating node.

Open question: should r and v be geometric or apparent? SE's choice is UNVERIFIED. Light-time for the Moon is about 1.3 s, so the effect is ≪ 1″.

**Tradition (T):** "Jagannatha Hora defaults to mean nodes" (P.V.R. Narasimha Rao, JH-NODE). JH supports both (JH-FEAT). PyJHora defaults to *true* (`_use_true_nodes_for_rahu_ketu = True`, PYJH const.py). **Recommended default: mean** (JH parity and Parashari practice); true as an option.

---

## 3. Lagna, MC and Bhava systems

### 3.1 Ascendant and MC (M), verified
θ = local sidereal time (degrees), equal to ARMC; φ = geographic latitude; ε = obliquity.

```
MC  = atan2( sin θ , cos θ · cos ε )
Asc = atan2( cos θ , −( sin ε · tan φ + cos ε · sin θ ) )
```

This is the atan2 form of Meeus's `tan λ = −cos θ / (sin ε tan φ + cos ε sin θ)`. It is equivalent to SE-HOUSE `Asc2` with x = ARMC + 90°.
**Verified:** max |Δ| = 5e-13° against `swe.houses_armc` over 20,000 random cases with |φ| < 66°.

**Frame consistency (M):**
- Use GAST + east longitude with **true** obliquity ε = ε_A + Δε, then subtract A_true.
- Or use GMST with mean ε_A, then subtract A_mean.
- Mean obliquity, IAU 2006 (IERS5 eq. 5.40): ε_A = 84381.406″ − 46.836769″T − 0.0001831″T² + 0.00200340″T³ − 0.000000576″T⁴ − 0.0000000434″T⁵. At J2000 SE gives mean 23.4392794°; true at J2000 is 23.4376767° (SE-computed).
- Skyfield provides GAST via `t.gast` and the nutation values.

**Polar regions (|φ| ≥ 90° − ε ≈ 66.56°) (A/T):** the formula above picks the ecliptic/horizon intersection that is crossing upward, and that point can lie *west* of the meridian. SE "make[s] sure that the ascendant is always in the eastern hemisphere" (SE-DOC §6.4). The two conventions differ by exactly 180° for part of the sidereal day; tested at φ = 70°, 13 of 72 sampled ARMCs differed. SE also switches Placidus/Koch to Porphyry beyond the polar circle.
**Recommendation:** follow SE's eastern-hemisphere rule, raise a `PolarAscendantWarning`, and disallow Placidus there. JH's polar behaviour: UNVERIFIED.

### 3.2 Bhava systems
JH lists: "rasi houses, equal 30 deg houses, … Sripathi/Porphyry, Krishnamoorthy/Placidus, Koch, Regiomontanus, Campanus, …". The ascendant "can be configured as the start or middle of first house", and houses can be computed from lagna, Moon or Sun (JH-FEAT).

| System | Definition (M), λ in sidereal degrees | Label / source |
|---|---|---|
| Whole-sign (Rasi = Bhava) | Bhava n = sign (sign(Asc) + n − 1) mod 12, i.e. [30·k, 30·k+30). "still used in Hindu astrology" (SE-DOC §6.2.5.4) | T |
| Equal, lagna = **bhava madhya** | madhya_n = Asc + 30(n−1); sandhi (start) = madhya − 15. Same as SE "Vehlow" ('V') (SE-DOC §6.2.5.3) | T (common Parashari reading) |
| Equal, lagna = **start** | cusp_n = Asc + 30(n−1). SE 'E' | T |
| **Sripati** | Step 1, Porphyry: q₁ = (IC − Asc) mod 360 = 180 − (Asc − MC); cusp 2 = Asc + q₁/3, cusp 3 = Asc + 2q₁/3; cusp 11 = MC + (Asc − MC)/3, cusp 12 = MC + 2(Asc − MC)/3; opposites + 180°. Step 2, Sripati: the Porphyry cusps are the **bhava madhyas**, and bhava starts (sandhis) are the midpoints between consecutive madhyas. SE 'S' returns the **sandhis** as cusps, so SE's "cusp 1" ≠ Asc (SE-HOUSE comments; SE-DOC §6.2.6.2) | T |
| **Placidus** (KP) | Cusp 11/12: the ecliptic point whose RA = ARMC + f·SDA(δ), f = 1/3, 2/3. Cusp 2/3: RA = ARMC + SDA + f·SNA, f = 1/3, 2/3. Here SDA = 90° + AD, SNA = 90° − AD, AD = asin(tan φ tan δ), δ = asin(sin ε sin λ), λ = atan2(sin RA, cos RA cos ε). Iterate to convergence. Cusp 1 = Asc, cusp 10 = MC; opposites + 180° (SE-DOC §6.2.1) | M. **Verified** vs SE 'P' to 1.1e-7° (|φ| < 60°) |

Conflict (T): Parashari texts and JH users differ on whether planets near a sandhi "belong" by madhya or by start. KP uses Placidus cusps as house *starts*. The engine should return start, madhya and end for every bhava, and let the consumer choose.

---

## 4. Sunrise/sunset and the Vedic day

**Astronomical standard (A):** a rise occurs when the Sun's **centre** is at geometric altitude **−0.8333°** (−50′). This is 34′ mean horizontal refraction plus a 16′ mean semi-diameter, at which point the upper limb appears tangent to a sea-level horizon (USNO). Moonrise uses 34′ + apparent radius − horizontal parallax. USNO warns that refraction alone makes computed times uncertain by about 1 min or more.

**Hindu definition (T), as SE documents it:** in Hindu astrology and calendars the Sun rises or sets when the *centre* of its disc is exactly on the horizon, and atmospheric refraction is ignored. It also uses the geocentric position and ignores the Sun's ecliptic latitude. SE implements this as `SE_BIT_HINDU_RISING = DISC_CENTER | NO_REFRACTION | GEOCTR_NO_ECL_LAT` (SE-PRG §7.12.1). That is, geometric altitude of the centre = 0°.

**Drik Panchang (T):** "uses upper edge of sun along with refraction". Elevation is off by default. Drik states that "middle limb" timing "is considered as Hindu Sunrise" and lets users switch (DRIK-SR).

**JH (T):** three options: "true rise of center", "true rise of tip", "apparent rise of tip" (JH-FEAT). JH's default is **UNVERIFIED**. "True" presumably means without refraction and "apparent" with refraction (inference). PyJHora defaults to centre, no refraction (`RISE_SET_USE_DISC_CENTER_FOR_RISING = True`, `RISE_SET_USE_REFRACTION = False`).

**Size of the effect (SE-computed, Ujjain 23.1765N 75.7885E, 2025-01-01, IST):**

| Convention | Sunrise (IST) |
|---|---|
| Upper limb + refraction | 07:08:12.6 |
| Centre + refraction | 07:09:30.6 |
| Upper limb, no refraction | 07:10:53.8 |
| Centre, no refraction (Hindu) | 07:12:11.2 |

The spread is about 4 minutes. That is enough to change the tithi or nakshatra "at sunrise" and every Rahu-kalam boundary.

**Implementation with Skyfield (M):** use `almanac.find_risings(observer, sun, t0, t1, horizon_degrees=h)`.
- Hindu: h = 0.0, centre, no refraction.
- Drik/astronomical: h = −0.8333.
- Centre + refraction: h = −0.5667.
- Observer elevation H (m): add a dip correction, h −= dip. A common approximation is dip ≈ 1.76′·√H(m) including terrestrial refraction, or about 1.93′·√H geometric. **The coefficients are UNVERIFIED here; they come from nautical-almanac convention.**
- Skyfield computes rises topocentrically. SE's Hindu mode is geocentric. The solar parallax is 8.8″, which shifts the time by less than about 1 s. Negligible.

**Vedic day / vara (T):** the day (ahorātra) runs from sunrise to the next sunrise. The vara at instant t is the weekday of the civil date of the most recent sunrise s_k ≤ t. Civil weekday = floor(JD₀ʰ + 1.5) mod 7, with 0 = Sunday (Meeus ch. 7). JH alternatively allows "hora and weekdays … start at sunrise or 6 am LMT" (JH-FEAT).

Dinamana = sunset − sunrise; rātrimāna = next sunrise − sunset. All day divisions in §6 use these actual values, **not** fixed 06:00–18:00 clock times. The 6-to-6 tables are only a memory aid (https://hindutone.com/astrology/rahu-kalam-yamagandam-gulika-kalam-explained/).

---

## 5. Panchangam: five limbs

Let λ☉, λ☾ be geocentric apparent longitudes and λ′ = λ − A the sidereal ones. The elongation E = (λ☾ − λ☉) mod 360 is **ayanamsa-independent**.

| Limb | Definition (M) | Depends on ayanamsa? | Source |
|---|---|---|---|
| **Tithi** | i = floor(E/12°) + 1, i ∈ 1..30. 1–15 Shukla (15 = Pūrṇimā), 16–30 Krishna (30 = Amāvāsyā) | No | SS2 v.64, 66 (720′ per tithi) |
| **Karana** | k = floor(E/6°), k ∈ 0..59 (see list below) | No | SS2 v.67–69; Wikipedia *Karaṇa (pañcāṅga)* |
| **Nakshatra** | n = floor(λ′☾ / 13°20′) + 1 (800′); pada = floor((λ′☾ mod 13°20′)/3°20′) + 1 | Yes | SS2 v.64 |
| **Yoga** | y = floor(((λ′☉ + λ′☾) mod 360)/13°20′) + 1 | **Yes, and doubly** (2A enters the sum) | SS2 v.65; https://en.wikipedia.org/wiki/Nityayoga |
| **Vara** | weekday of the last sunrise (§4) | No (depends on the sunrise convention) | T |

**Karana mapping (M/T):**
- k = 0 (first half of Shukla 1) → **Kimstughna**.
- k = 1..56 → movable, cycling with (k−1) mod 7: Bava, Bālava, Kaulava, Taitila, Gara, Vaṇija, Viṣṭi (Bhadra). Each occurs 8 times.
- k = 57 (second half of Krishna 14) → **Śakuni**.
- k = 58 (first half of Amāvāsyā) → **Catuṣpāda**.
- k = 59 (second half of Amāvāsyā) → **Nāga**.

This is the modern order, per Wikipedia *Karaṇa (pañcāṅga)*, citing Sewell & Dikshit 1896 and Balachandra Rao 2000: https://en.wikipedia.org/wiki/Kara%E1%B9%87a_(pa%C3%B1c%C4%81%E1%B9%85ga).
**Conflict:** Surya Siddhanta 2.67 as transliterated reads "śakunir nāgaṃ tṛtīyaṃ tu catuṣpadam … kiṃstughnaṃ", which lists Nāga before Catuṣpāda (SS2). Make the order a configuration item, defaulting to modern.

**Yoga names (T)**, in order: Viṣkambha, Prīti, Āyuṣmān, Saubhāgya, Śobhana, Atigaṇḍa, Sukarmā, Dhṛti, Śūla, Gaṇḍa, Vṛddhi, Dhruva, Vyāghāta, Harṣaṇa, Vajra, Siddhi, Vyatīpāta, Varīyān, Parigha, Śiva, Siddha, Sādhya, Śubha, Śukla, Brahma, Indra, Vaidhṛti (Nityayoga article).

**Abhijit (T):** there are two schemes, with 27 nakshatras of 13°20′ or with 28 nakshatras. In the 28 scheme, Abhijit = 276°40′–280°53′20″ sidereal, i.e. 6°40′–10°53′20″ Capricorn (https://en.wikipedia.org/wiki/Abhijit_(nakshatra)). That is the last pada of Uttarāṣāḍhā plus the first 1/15 of Śravaṇa. It is used only in muhurta schemes (e.g. Ānandādi yoga ordering in PYJH const.py, which inserts Abhijit after Uttarāṣāḍhā). **Default: 27.** Expose `nakshatra28()` separately.

**End-time search (M):** each limb is a step function of a smooth angle f(t) (E, λ′☾, or λ′☉ + λ′☾). Boundaries are where f(t) = k·Δ.
- Rates: E advances about 10–16°/day and λ′☾ about 11.8–15.4°/day, so roots are well separated.
- Use Skyfield `searchlib.find_discrete(t0, t1, lambda t: floor(f(t)/Δ) mod N)`, or Newton/secant on f(t) − kΔ with unwrapped angles. Target ≤ 1 s precision; the Moon moves about 0.5″/s.
- Report every boundary inside [sunrise, next sunrise). There can be 0 or 2.
- **Kshaya** tithi/nakshatra: one that both starts and ends between two sunrises, so no sunrise falls in it.
- **Adhika/vriddhi:** one that spans two sunrises.
- The "tithi of the day" is the udaya tithi, the one current at sunrise (T).

**Lunar month (T):**
- **Amanta:** new moon to new moon. Following Calendrical Calculations, Reingold & Dershowitz (UNVERIFIED citation, not fetched), name the month from the sidereal rāśi r₀ of the Sun at the opening new moon: name index = (r₀ + 1) mod 12, with Mesha = 0 and Chaitra = 0. So a month that opens with the Sun in Mīna and contains the Mesha saṅkrānti is **Chaitra**. This is consistent with Wikipedia *Hindu calendar* ("the lunar month in which the Sun transits into Mesha is named Chaitra"; its Vikrami table pairs Caitra–Mīna): https://en.wikipedia.org/wiki/Hindu_calendar.
- **Adhika** māsa: the month contains no saṅkrānti (r₀ = r₁). It takes the name of the *following* month with the prefix "adhika".
- **Kṣaya** māsa: the month contains two saṅkrāntis. Kṣaya months are rare (Bhāskara II is credited with first describing them). In kṣaya years an adhika month occurs on both sides (saṃsarpa / aṃhaspati). Same Wikipedia source.
- **Pūrṇimānta** (north of the Vindhyas, Nepal): the month ends at the full moon, so the Krishna paksha carries the *next* amanta name. Adhika handling still follows amanta boundaries (T, details UNVERIFIED).
- Saṅkrānti uses the **sidereal** Sun, so month names depend on ayanamsa (rarely matters).

**Samvatsara (T):** 60 names starting Prabhava, Vibhava, Śukla, … ending Krodhana, Akṣaya (https://en.wikipedia.org/wiki/Samvatsara).
- **Southern (luni-solar, no expunction since Śaka 828/831):** index₀ = (Y − 1987) mod 60. Y is the Gregorian year in which the lunar year (Chaitra Śukla 1) begins. This is derived from the article's table, VS 2044 = 1987–88 Prabhava. Check: 2024–25 → 37 → Krodhī ✔.
- **Northern/Bārhaspatya (Jovian):** one samvatsara per mean-Jupiter sign transit (≈ 361.027 d per SS). One name is expunged about every 85 years. Exact epoch formula: **UNVERIFIED**.
- The current North–South name offset: **UNVERIFIED**.

---

## 6. Day-division windows (muhurta layer)

D = dinamana, N = rātrimāna. A "portion" is D/8 (or N/8). Segments are numbered 1–8 from sunrise.

### 6.1 Weekday table (T)

| Weekday | Rahu Kalam | Yamagandam | Gulika Kalam | Durmuhurtam (of 15 day muhurtas)† | Choghadiya day first | night first |
|---|---|---|---|---|---|---|
| Sun | 8 | 5 | 7 | 14 | Udveg | Shubh |
| Mon | 2 | 4 | 6 | 9, 12 | Amrit | Char |
| Tue | 7 | 3 | 5 | 4 (day) + 7th night muhurta | Rog | Kaal |
| Wed | 5 | 2 | 4 | 8 | Labh | Udveg |
| Thu | 6 | 1 | 3 | 6, 12 | Shubh | Amrit |
| Fri | 4 | 7 | 2 | 4, 9 | Char | Rog |
| Sat | 3 | 6 | 1 | 1, 2 | Kaal | Labh |

**Sources for the table:**
- Rahu: https://en.wikipedia.org/wiki/R%C4%81huk%C4%81la.
- Rahu/Yama/Gulika: hindutone (above). PYJH `drik.trikalam` offsets agree: Rahu [7/8, 1/8, 6/8, 4/8, 5/8, 3/8, 2/8]·D, Gulika [6/8 … 0], Yama [4/8, 3/8, 2/8, 1/8, 0, 6/8, 5/8].
- Choghadiya: DRIK-CH.
- † Durmuhurtam: https://astrosight.ai/dur-muhurtam. **Conflict:** PYJH v5 uses Thu 4 & 7, Fri 2 & 9, and Tue night = 5th night muhurta. The classical primary source (e.g. Muhūrta-Cintāmaṇi) is **UNVERIFIED**.

**Derivation that confirms Gulika and Yamagandam (M from T):** BPHS 3.66–69 divides the day into 8 portions. Portion 1 is ruled by the weekday lord and the rest follow in weekday order; the 8th is lord-less. **Saturn's portion = Gulika, Jupiter's = Yamaghaṇṭaka, Sun's = Kāla, Mars' = Mṛtyu, Mercury's = Ardhaprahara** (BPHS). With W = 0 (Sunday) … 6 (Saturday) and lord index L (Sun 0 … Sat 6), the day portion number is p = ((L − W) mod 7) + 1. This gives exactly the Gulika (L = 6) and Yamagandam (L = 4) columns above.
- **Night:** BPHS says the night sequence starts from "the Lord of the 5th (by) week", so p_night = ((L − (W + 4)) mod 7) + 1. Night Gulika kalam: Sun 3, Mon 2, Tue 1, Wed 7, Thu 6, Fri 5, Sat 4 (computed from this rule).
- Rahu Kalam does **not** follow the lord scheme. It is a separate convention, so a **night Rahu Kalam table is UNVERIFIED**.
- The choghadiya night-first column also follows the 5th-lord rule (Sun → Jupiter = Shubh, etc.; verified against DRIK-CH).

**Choghadiya sequences (T, PYJH const tables; DRIK-CH):**
- Day: Udveg(☉) → Char(♀) → Labh(☿) → Amrit(☽) → Kaal(♄) → Shubh(♃) → Rog(♂), starting at the weekday lord. The 8th segment equals the 1st.
- Night (Sunday): Shubh, Amrit, Char, Rog, Kaal, Labh, Udveg, Shubh. Rotate for other nights.
- Each segment is D/8 or N/8.

**Hora (T/A):** 12 day horas of D/12 and 12 night horas of N/12. The first day hora is ruled by the weekday lord. Successive horas follow the descending "Chaldean" order ♄ ♃ ♂ ☉ ♀ ☿ ☽, which generates the weekday order (https://en.wikipedia.org/wiki/Planetary_hours). JH option: start at 6 am LMT (JH-FEAT).

**Abhijit muhurta (T):** the 8th of 15 day muhurtas, [sunrise + 7D/15, sunrise + 8D/15], symmetric about local apparent noon. Drik marks it unsuitable on **Wednesday** (DRIK-AB). Drik's worked example on that page (11:40–12:20 for a 6–18 day) is internally inconsistent; the formula gives 11:36–12:24.

### 6.2 Varjyam (Tyājyam) and Amṛta Kālam (T)
**Rule:** each nakshatra has a start offset G (ghaṭīs out of a nominal 60-ghaṭī nakshatra). Varjyam lasts 4 ghaṭīs. **Scaled rule (PYJH, citing "Panchangam Calculations, Karanam Ramakumar"):**

```
start = T_nak_start + (G/60)·(T_nak_end − T_nak_start)
duration = (4/60)·(T_nak_end − T_nak_start)
```

Amṛta Kālam uses the same rule with its own G table.

**Conflicts:**
- Several sites quote a *fixed* 4 ghaṭīs = 96 min (https://bhaktibharat.org/learn-panchangam/what-is-varjyam; DRIK-TY, "approximately 1 hour and 36 minutes").
- One API claims Amṛta = Varjyam + 12 ghaṭīs, 48 min (https://divyastroapi.pages.dev/docs/reference/panchang/panchang__amrit-kalam/). This is **inconsistent with the table below** and should be rejected.

**Recommendation:** scaled (proportional) as default; fixed-duration as an option.

| # | Nakshatra | Varjyam G (PYJH) | Varjyam G (DRIK-TY) | Amṛta G (PYJH only) |
|---|---|---|---|---|
| 1 | Aśvinī | 50 | 50 | 42 |
| 2 | Bharaṇī | 24 | 24 | 48 |
| 3 | Kṛttikā | 30 | 30 | 54 |
| 4 | Rohiṇī | 40 | 40 | 52 |
| 5 | Mṛgaśirā | 14 | 14 | 38 |
| 6 | Ārdrā | 21 | 21 | 35 |
| 7 | Punarvasu | 30 | 30 | 54 |
| 8 | Puṣya | 20 | 20 | 44 |
| 9 | Āśleṣā | 32 | 32 | 56 |
| 10 | Maghā | 30 | 30 | 54 |
| 11 | P. Phalgunī | 20 | 20 | 44 |
| 12 | U. Phalgunī | 18 | 18 | 42 |
| 13 | Hasta | 21 | 21 | 45 |
| 14 | Citrā | 20 | 20 | 44 |
| 15 | Svātī | 14 | 14 | 38 |
| 16 | Viśākhā | 14 | 14 | 38 |
| 17 | Anurādhā | 10 | 10 | 34 |
| 18 | Jyeṣṭhā | 14 | 14 | 38 |
| 19 | Mūla | **20 and 56** | **56** (but its time column shows 08:24 = 21) | 44 |
| 20 | P. Āṣāḍhā | 24 | 24 | 48 |
| 21 | U. Āṣāḍhā | 20 | 20 | 44 |
| 22 | Śravaṇa | 10 | 10 | 34 |
| 23 | Dhaniṣṭhā | 10 | 10 | 34 |
| 24 | Śatabhiṣā | 18 | 18 | 42 |
| 25 | P. Bhādrapadā | 16 | 16 | 40 |
| 26 | U. Bhādrapadā | 24 | 24 | 48 |
| 27 | Revatī | 30 | 30 | 54 |

**How the columns were derived:**
- PYJH stores the values as hours-of-24 (e.g. Aśvinī (16.8, 20)). G = hours × 2.5.
- DRIK-TY gives 1-based ghaṭī ranges ("51–54"), so G = first − 1. Its clock column (Aśvinī 20:00 = 50 × 24 min) confirms this.
- The two independent Varjyam sources agree on 26 of 27 nakshatras. Mūla is in conflict: implement both windows, flagging the 20-ghaṭī one as a "PyJHora/Ramakumar" option.
- The Amṛta table has a single (secondary) source: **partially UNVERIFIED**.

### 6.3 Gulika / Māndi as upagraha points (T)
Do not confuse these with *Gulika Kalam*, which is a time window.
- **Gulika (BPHS 3.70):** "The degree, ascending at the time of start of Gulik's portion … will be the longitude of Gulik": λ_Gulika = sidereal Asc(t_start of Saturn's portion). Use the day portion for a day birth and the night portion (5th-lord rule) for a night birth.
- **Māndi conventions:**
  - (a) Asc at the **middle** of Saturn's portion. Reported as JH's default by https://jagannathhora.com/gulika-and-mandi/, a site with no stated affiliation to PVR, so **UNVERIFIED** for JH.
  - (b) Kerala/Praśna-mārga ghaṭī rule. Māndi rises 26, 22, 18, 14, 10, 6, 2 ghaṭīs after sunrise for day births on Sun…Sat, scaled to the actual day length (same site; the classical verse citation is UNVERIFIED).
  - (c) Māndi treated as identical to Gulika.
- JH options: map to "Saturn's portion or the lordless 8th portion", and "rise at the start/middle/end" of the portion (JH-FEAT).
- **Default:** Gulika = start, Māndi = middle of Saturn's portion. Expose all options.
- Other BPHS upagrahas from the Sun (BPHS 3.61–64): Dhūma = ☉ + 133°20′; Vyatīpāta = 360° − Dhūma; Pariveṣa = Vyatīpāta + 180°; Indracāpa = 360° − Pariveṣa; Upaketu = Indracāpa + 16°40′.

---

## 7. Combustion (Mauḍhya / Asta) and retrogression

**Orbs (T)**, as commonly attributed to the Surya Siddhanta (https://astrobix.com/astrosight/1391-combust-planets-in-astrology-asta-moudhya-degrees-and-effects.html), checked against SS9 where possible:

| Planet | Direct | Retrograde | SS9 check |
|---|---|---|---|
| Moon | 12° | — | not in SS 9.6–9.8 (**UNVERIFIED** source) |
| Mars | 17° | 17° | SS 9.6 ✔ |
| Mercury | 14° | 12° | SS 9.8: "twelve or fourteen degrees" ✔ (pairing by verse order) |
| Jupiter | 11° | 11° | SS 9.6 ✔ |
| Venus | 10° | 8° | SS 9.7: 8° when setting in the west / rising in the east (near inferior conjunction = retrograde) ✔ |
| Saturn | 15° | 15° | SS 9.6 ✔ |

**Conflicts:**
1. SS gives these as **kālāṃśa (time-degrees, oblique ascension)**, not ecliptic longitude (SS 9.5, 9.9, 9.16). Modern software uses |λ_planet − λ☉| (geocentric longitude).
2. Variant values: Saturn 16°, retrograde Mars 8° (attributed to Santhanam's BPHS note), and Mercury 13°, Venus 9° (same astrobix page). **BPHS's own orbs: UNVERIFIED.**

**Default:** the SS values, applied to ecliptic longitude difference; the kālāṃśa mode is a future option.

**Retrograde detection (A/M):** retrograde ⇔ dλ/dt < 0 for the geocentric apparent ecliptic longitude of date. Use Skyfield `position.frame_latlon_and_rates(ecliptic_frame)` (SKY), which gives an analytic rate with no finite differencing. The sidereal rate differs only by −dA/dt ≈ −0.1377″/day, which matters only within seconds of a station. Also report a "stationary" flag when |dλ/dt| < ε (e.g. 0.01°/day; T, arbitrary). Rahu/Ketu are always retrograde (mean node); the true node has short direct spells (A).

---

## 8. Conflicting conventions & recommended defaults

| Setting | Options | Recommended default | Reason | Source |
|---|---|---|---|---|
| Ayanamsa | Lahiri (IAE 1985 .658″), Lahiri-ICRC, Lahiri-1940, True Chitra, Raman, KP old/new, Yukteshwar, Fagan, Pushya-paksha, SS, custom | **Lahiri (IAE)** | Indian national standard; matches IAE 2019 at J2000 to 0.00″ | SE-DOC §2.8.5, App. E |
| Ayanamsa propagation | (a) J2000 anchor + IAU 2006 p_A; (b) SE-style projection on ecliptic of t0 with prec_offset; (c) ecliptic of date | **(a)** | Clean-room; ≤ 0.002″ vs SE 1700–2300 | ERFA-P06E; local test |
| Mean vs true ayanamsa | true-equinox λ − A_true ≡ mean-equinox λ − A_mean; or a mixed form | **Consistent pairs only**; display A_true | Nutation must cancel; SE recommends displaying true | SE-PRG §11.2 |
| Star-based ayanamsas | apparent vs true (geometric) star position | apparent | Matches SE default flags | SE-PRG §11.2 |
| Rahu/Ketu | mean / true (osculating) | **mean** | JH default per PVR | JH-NODE |
| Lagna in polar regions | eastern-hemisphere rule / pure formula | eastern rule + warning | SE parity | SE-DOC §6.4 |
| Bhava system | whole-sign, equal-madhya, equal-start, Sripati, Placidus (KP), others | **whole-sign** for rasi; **Sripati** for bhava chart; Placidus for KP | Parashari practice; JH offers all | JH-FEAT; SE-DOC §6.2 |
| Lagna as bhava | madhya / start | **madhya** (Sripati/equal) | Traditional bhava-madhya | JH-FEAT |
| Sunrise | centre/no refraction (Hindu); upper limb + refraction (Drik/astronomical); centre + refraction; tip without refraction | **centre, no refraction** (SE "Hindu") | Classical definition; SE and PyJHora use it; Drik available as an option | SE-PRG §7.12.1; DRIK-SR |
| Elevation/dip | off / on | **off** | Drik default; USNO advises against it routinely | DRIK-SR; USNO |
| Vara/hora start | sunrise / 6 am LMT / midnight | **sunrise** | Vedic day | JH-FEAT |
| Karana fixed order | Śakuni, Catuṣpāda, Nāga, Kiṃstughna / SS literal (Nāga before Catuṣpāda) | **modern** | Universal in panchangs | Wikipedia Karaṇa; SS2 |
| Nakshatra scheme | 27 / 28 (Abhijit) | **27**; 28 for muhurta functions only | Standard | Wikipedia Abhijit |
| Lunar month | amanta / pūrṇimānta | **amanta** (pūrṇimānta flag) | Simplest consistent rule; name by sidereal Sun at new moon | Wikipedia Hindu calendar |
| Samvatsara | southern luni-solar / northern Jovian | **southern** (Jovian as option) | Deterministic formula | Wikipedia Samvatsara |
| Rahu/Yama/Gulika kalam | actual sunrise–sunset / fixed 6–18 | **actual** | Standard computation | hindutone; Wikipedia Rāhukāla |
| Night kalams | Gulika/Yama via BPHS 5th-lord rule; Rahu night = none | Gulika/Yama night per BPHS; omit Rahu night | Rahu-night source not found | BPHS |
| Durmuhurtam | astrosight table / PyJHora v5 table | astrosight (configurable) | Most commonly published | astrosight; PYJH |
| Varjyam/Amṛta duration | scaled to nakshatra length / fixed 96 min | **scaled** | Ghaṭī logic is proportional | PYJH; DRIK-TY |
| Mūla Varjyam | 56 only / 20 and 56 | **56 + optional 20** | Sources disagree | DRIK-TY; PYJH |
| Gulika / Māndi | start / middle / end of Saturn portion; lordless 8th; Kerala ghaṭī rule | **Gulika = start, Māndi = middle** | BPHS 3.70 for Gulika; reported JH default for Māndi | BPHS; jagannathhora.com |
| Combustion metric | ecliptic longitude / kālāṃśa | **longitude**, SS orbs | Software norm | SS9; astrobix |
| Abhijit on Wednesday | show / mark inauspicious | mark inauspicious | Drik | DRIK-AB |

---

## 9. Unverified / open items
1. **JH defaults** for ayanamsa, sunrise option, Māndi convention, and polar lagna. Only "mean nodes" is confirmed (PVR).
2. Claim that JH computes lagna as *true* ascendant − *mean* ayanamsa (12.6″ offset). Source: a third-party GitHub PR.
3. Exact ICRC epoch time scale (ET per SE vs UT per Bhatnagar). Negligible effect.
4. Raman ayanamsa: SE's own note says it cannot reproduce Raman's published values. The KP "table" ayanamsa origin is unknown (Hand/Nova). Yukteshwar is flagged as dubious by SE.
5. Meeus mean-node T³ divisor: 467441 (Meeus/Chapront) vs 476441 (pymeeus). The book was not consulted directly.
6. Whether the osculating node should use geometric or apparent Moon state vectors (SE practice unknown; effect ≪ 1″).
7. Dip-of-horizon coefficient (1.76′√H vs 1.93′√H) and how Drik/JH apply elevation.
8. Primary classical source for the **Durmuhurtam** table, the Tuesday night slot, and the Thu/Fri disagreements.
9. **Amṛta Kālam** ghaṭī table (single secondary source: PyJHora citing K. Ramakumar). Mūla double Varjyam. Drik's Mūla time column is inconsistent.
10. Night Rahu Kalam table (none found).
11. Māndi ghaṭī rule (26/22/…/2): classical verse citation not verified; night values not collected.
12. Moon combustion orb of 12° (not found in SS ch. 9). BPHS orbs. Variant Saturn 16° and retrograde Mars 8°.
13. Northern (Jovian) samvatsara epoch formula and the current North/South name offset.
14. Calendrical Calculations (Reingold & Dershowitz) month-naming formula: cited from memory, not fetched. Pūrṇimānta adhika-month placement details.
15. Spica (True Chitra) and δ Cnc (Pushya-paksha) astrometry: take from the Hipparcos 2007 reduction or SIMBAD when implementing. Values are not recorded here.
16. The IAE 2020 true-ayanamsa table shows ±0.1″ rounding anomalies (SE-DOC App. E). Use 2019 values for regression.

**Licensing note:** PyJHora and SE were read only for constants and behaviour. Tables of traditional values are facts, but re-derive all code independently.
