# 01 — Astronomy libraries, ephemeris data and licensing

Project: `ancient-techie/quick_astro_engine` (Apache-2.0), an offline Vedic astrology engine in Python.
Research date: 2026-12-29. Sandbox: Python 3.13.18, linux/aarch64.
Method: packages installed from PyPI and their `*.dist-info/METADATA` and `LICENSE` files read; PyPI JSON API (`https://pypi.org/pypi/<name>/json`) for versions and release dates; upstream pages fetched with WebFetch. Anything I could not confirm is marked **UNVERIFIED**.

---

## 0. Practical checks (results first)

### 0.1 Can this sandbox download DE files? No.

| Attempt | Result |
|---|---|
| `skyfield.api.Loader('.')('de440s.bsp')` (Skyfield builds the URL `https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440s.bsp`, see `skyfield/iokit.py` line 64 `_JPL = ...`) | `OSError ... Tunnel connection failed: 403 Forbidden (agent proxy: no rule or network setting allows this host)` |
| `curl https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440s.bsp` | `CONNECT tunnel failed, response 403` |
| `curl https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp` | `CONNECT tunnel failed, response 403` |

The agent proxy blocks both `ssd.jpl.nasa.gov` and `naif.jpl.nasa.gov`. PyPI (`pypi.org`, `files.pythonhosted.org`) is allowed. To fetch DE files directly, the user would have to add these hosts to the allowlist (claude.ai Settings > Capabilities), or download the file themselves and commit it or upload it.

### 0.2 PyPI packages that bundle JPL ephemerides (checked with `pip download --no-deps`)

| PyPI name | Version (upload date) | License (packaging) | Contents | Usable by Skyfield? |
|---|---|---|---|---|
| `skyfield-data` | 7.0.0 (2025-08-26) | MIT (`skyfield_data-7.0.0.dist-info/licenses/COPYING`, © 2019 Bruno Bord, PeopleDoc) | `skyfield_data/data/de421.bsp` (16,788,480 bytes) + `finals2000A.all` (3.69 MB, IERS). Its own expiry table says `finals2000A.all` expires 2026-10-18 and `de421.bsp` 2053-10-08 | **Yes**. Tested: `Loader(get_skyfield_data_path(), expire=False)('de421.bsp')` loads offline. Coverage 1899-07-28 to 2053-10-08 |
| `naif-de440` | 2020.12.21.1 (2025-04-22) | MIT (© 2025 B612 Asteroid Institute) | `naif_de440/de440.bsp` (119,799,808 bytes) + `de440.md5`. The project describes itself as an automated mirror, not an official NAIF package | **Yes**. Tested with `SpiceKernel(path)`. md5 `c9d581bfd84209dbeee8b1583939b148` matches the md5 file in the package. I could not compare it with JPL's own checksum list because JPL is blocked |
| `de421` | 2008.1 (2014-01-06) | MIT (Brandon Rhodes) | Old jplephem-1.x format: `.npy` arrays such as `jpl-moon.npy`. **No `.bsp`** | **No**. Legacy jplephem 1.x format only |
| `de405`, `de406`, `de422`, `de423` | 1997.1, 1997.1, 2009.1, 2010.1 (2014) | MIT | Same legacy `.npy` format (from PyPI metadata; I did not download them) | No (legacy) |
| `de440s`, `de440`, `de441`, `naif-de440s`, `naif-de441`, `naif-de421`, `jplephem-data` | — | — | **Do not exist on PyPI** (404 / "No matching distribution") | — |
| `naif-leapseconds`, `naif-eop-high-prec` | 2025.4.22, 2026.12.29 | MIT | Same B612 mirror family (other NAIF kernels) | n/a |

**Practical consequence.** In this sandbox, two real BSP files can be obtained offline through PyPI right now: **DE421** (`skyfield-data`) and **DE440** full (`naif-de440`, 114 MB). No PyPI package ships **DE440s** (31 MB).

Note on the packaging licenses: "MIT" in these packages is the packager's licence for the wrapper code. It does not relicense JPL's data. See §3.4.

### 0.3 Numerical sanity checks run in the sandbox

The check scripts were throwaway and are not part of the repository.

- **Apparent geocentric longitude, true ecliptic and equinox of date, 2000-01-01 12:00 UTC.**
  - Skyfield 1.55 + DE421: Sun 280.368923°, Moon 223.323800°.
  - pyswisseph 2.10.03 in **Moshier mode** (no `.se1` files; the returned flag is `4` = `SEFLG_MOSEPH`): Sun 280.368920° (Δ ≈ 0.01″), Moon 223.323775° (Δ ≈ 0.09″).
  - PyMeeus 0.5.12, `Sun.apparent_geocentric_position`: 280.368163° (Δ ≈ 2.7″).
- **True obliquity at the same instant.** Skyfield 23.4376768°; SE 23.4376767°. Mean obliquity agrees to about 1e-9°.
- **DE440 vs DE421 in Skyfield.** Apparent ecliptic longitudes of the Sun, Moon, Mars, Jupiter and Saturn on 1900, 1950, 2000, 2025 and 2050 differ by **≤ 0.006″**. For astrology the choice between DE421 and DE440 does not matter numerically. It matters only for date coverage.
- **Skyfield's built-in ΔT** (`load.timescale()`, which needs no network): 1800 → 18.37 s; 1900 → −1.98 s; 1947 → 27.89 s; 2000 → 63.83 s; 2025 → 69.14 s; 2050 → 71.44 s (extrapolated); 2100 → 95.93 s (extrapolated).

---

## 1. Skyfield

- **Version:** 1.55, uploaded to PyPI 2026-08-07 (PyPI JSON). Actively maintained by Brandon Rhodes; repository `github.com/skyfielders/python-skyfield`.
- **License:** MIT. File `skyfield-1.55.dist-info/LICENSE` begins "Copyright © 2013–2018 Brandon Rhodes and available under the MIT license".
- **Runtime dependencies** (from `METADATA` Requires-Dist):

| Dependency | Version installed | License | Evidence |
|---|---|---|---|
| numpy | 2.6.0 | `BSD-3-Clause AND 0BSD AND MIT AND CC0-1.0`. Linux wheels also bundle OpenBLAS (BSD-3-Clause), LAPACK (BSD-3-Clause-Open-MPI) and the **GCC runtime (GPL-3.0-or-later WITH GCC-exception-3.1)** | PyPI JSON; `numpy-2.6.0.dist-info/licenses/LICENSE.txt` lines 40–135 |
| jplephem | 2.24 (2026-01-23) | MIT | `jplephem-2.24.dist-info/licenses/LICENSE.txt` |
| sgp4 | 2.27 (2026-07-03) | MIT | `sgp4-2.27.dist-info/licenses/LICENSE` |
| certifi | 2026.11.20 | **MPL-2.0** | PyPI classifier "Mozilla Public License 2.0" |

The certifi dependency is easy to miss: Skyfield's only non-permissive runtime dependency is MPL-2.0. Skyfield uses it for HTTPS downloads.

- **Data bundled in the wheel** (`skyfield/data/`):
  - `iers.npz`: daily ΔT and leap seconds. Keys `tt_jd_minus_arange, delta_t_1e7, leap_dates, leap_offsets`. The table covers **1973-01-01 → 2027-01-23** (19,745 days, including IERS predictions).
  - `delta_t.npz`: key `Table-S15.2020.txt`, the Morrison/Stephenson/Hohenkerk/Zawilski spline table.
  - `historic_deltat.npy`, `morrison_stephenson_deltat.npy`.
  - `nutation.npz`: IAU 2000A coefficients.
  - `constellations.npz/.gz`.

  **Hipparcos is not bundled.** `skyfield/data/hipparcos.py` downloads `https://cdsarc.cds.unistra.fr/ftp/cats/I/239/hip_main.dat`. No planetary ephemeris is bundled either. The licensing of IERS-derived arrays is not stated in the wheel: **UNVERIFIED**.

- **What Skyfield provides that we need** (verified in the source):
  - **Apparent positions.** `observe().apparent()` applies light-time, aberration and gravitational deflection. Default deflectors are Sun, Jupiter and Saturn (`positionlib.py` line 728).
  - **Ecliptic of date.** `skyfield.framelib.ecliptic_frame` is documented as the "Reference frame of the true ecliptic and equinox of date". It rotates by the true obliquity, which is mean obliquity plus Δε (`framelib.py` lines 148–160).
  - **Precession:** Capitaine et al. 2003 (P03) 4-angle formulation, with ε₀ = 84381.406″ (`precessionlib.py`).
  - **Mean obliquity:** Capitaine et al. 2003, eqs. 37 and 39 (`nutationlib.py` line 71).
  - **Nutation:** full **IAU 2000A**, 687 lunisolar and 687 planetary terms (`timelib.py` line 789 calls `iau2000a_radians`). `iau2000b_radians` also exists. The docs confirm that "Skyfield uses the IAU 2000A precession-nutation model" ([accuracy-efficiency](https://rhodesmill.org/skyfield/accuracy-efficiency.html)).
  - **Sidereal time:** `t.gast` and `t.gmst` (GAST includes the equation of the equinoxes and its complementary terms).
  - **ΔT outside the table** (`timelib.build_delta_t`, docstring):
    - Before 1973 it uses the S15 splines (720 BC–AD 2015).
    - Beyond those, it uses the long-term parabola of Stephenson, Morrison and Hohenkerk (2016).
    - After the end of the daily table (2027-01-23 in v1.55), a spline joins the last year's slope smoothly to the parabola.
    - **Consequence:** ΔT for future dates is a prediction, and it changes when Skyfield is upgraded. Pin the Skyfield version, or inject our own ΔT through `load.timescale(delta_t=...)`, if results must be reproducible.
  - **Topocentric positions:** `wgs84.latlon(...)` observers; `altaz(temperature_C, pressure_mbar)` with optional refraction (`earthlib.refraction`).
  - **Almanac** (`almanac.py`): `seasons`, `moon_phase(s)`, `moon_nodes` (see below), `oppositions_conjunctions`, `meridian_transits`, `sunrise_sunset`, `dark_twilight_day`, `risings_and_settings`, `find_risings`, `find_settings`, `find_transits`; `searchlib.find_discrete/minima/maxima`; `eclipselib.lunar_eclipses`; `elementslib.osculating_elements_of`.

- **How sunrise is defined** (`almanac.py` lines 352–377):
  - The code comment says: "Per https://aa.usno.navy.mil/faq/RST_defs we estimate 34 arcminutes of atmospheric refraction and 16 arcminutes for the radius of the Sun."
  - **Sun:** the centre is at −50′ = **−0.8333°**, which means the upper limb is on the horizon with standard refraction.
  - **Moon:** horizon = −34′ minus the Moon's angular radius, computed from its actual distance (radius 1737.4 km). This is the upper limb.
  - **Other bodies:** −34′.
  - `find_risings/find_settings(..., horizon_degrees=X)` overrides the target altitude for the **centre**. For example, `horizon_degrees=0` gives the centre on the geometric horizon without refraction, as some Panchang traditions use.
  - No dip correction for observer elevation is applied automatically. We would add it ourselves through `horizon_degrees`.
  - `sunrise_sunset()` (legacy API) also uses a fixed −0.8333°.

- **What Skyfield does NOT provide**, so we must implement it:
  - **Ayanamsa:** none of Lahiri, Raman, KP, etc.
  - **Sidereal zodiac conversion.**
  - **Lunar node longitudes (Rahu/Ketu).** `almanac.moon_nodes` returns only a boolean (Moon above or below the ecliptic) for finding the *times* of node passage. It does not give the mean or true node *longitude*. A true (osculating) node can be derived with `elementslib.osculating_elements_of(moon_rel_earth, reference_frame=...)`. The mean node needs the Meeus/Chapront polynomial.
  - **Ascendant, MC and house cusps:** derive them from GAST/LAST, true obliquity and latitude.
  - **Vedic divisional charts, nakshatra, tithi, yoga, karana, dasha.**
  - **Solar eclipses.** Only `lunar_eclipses` exists in `eclipselib`.

- **Documented accuracy.**
  - The Skyfield home page says: "Its results should agree with the positions generated by the United States Naval Observatory and their Astronomical Almanac" to a stated tolerance ([rhodesmill.org/skyfield](https://rhodesmill.org/skyfield/)).
  - **UNVERIFIED (exact figure):** WebFetch reported the figure as 0.00001″. I remember older wording of "0.0005 arcseconds". Re-read the page before quoting a number.
  - This is computational agreement with NOVAS/USNO. The physical accuracy comes from the DE file.
  - I found no published Skyfield-vs-Horizons figure: **UNVERIFIED**. We should build our own Horizons regression fixtures.
  - The planets page ([planets.html](https://rhodesmill.org/skyfield/planets.html)) lists DE440s (2020) for 1849–2150 at 32 MB, DE440 for 1550–2650 at 114 MB, and DE441 for −13200 to 17191 at 3.1 GB. It notes that short-term ephemerides (DE430/DE440) are more accurate than DE431/DE441 because of the lunar-core damping issue.

## 2. jplephem

- Version 2.24, MIT (`jplephem-2.24.dist-info/licenses/LICENSE.txt`). Its only dependency is numpy.
- Role: it reads SPICE SPK/DAF (`.bsp`) files and evaluates Chebyshev segments. Skyfield's `SpiceKernel` builds on it.
- It is pure Python plus numpy, so we could use it directly. Astropy also uses it for `solar_system_ephemeris='de440'` (`astropy/coordinates/solar_system.py` lines 73 and 169).

## 3. JPL Development Ephemerides

### 3.1 Coverage, size and provenance

| File | Coverage (from NAIF `aa_summaries.txt`, ET) | Size (NAIF listing) | Notes |
|---|---|---|---|
| de421.bsp | 1899-07-28 → 2053-10-08 (as loaded by Skyfield from skyfield-data) | 16.8 MB | Folkner, Williams & Boggs 2009, IPN PR 42-178. Not in the current NAIF `planets/` directory, only in `a_old_versions/` |
| de440s.bsp | 1849 DEC 26 → 2150 JAN 22 | 31 MB | Short subset of DE440 |
| de440.bsp | 1549 DEC 31 → 2650 JAN 25 | 114 MB | |
| de441_part-1/2.bsp | 13201 BC MAY 06 → 1969 JUL 30 / 1969 JUN 28 → 17191 MAR 15 | 1.5 GB + 1.5 GB | Long span, with no lunar core/mantle damping |
| **de442.bsp / de442s.bsp** | Same spans as de440 and de440s | 114 MB / 31 MB | **New (NAIF 2025-02-06).** Integrated 2024-05-13. "Essentially an update" of DE440: adds Uranus occultations, more Mars and Juno ranging; its main purpose is the Uranus barycentre. No accuracy statement ([de442_tech-comments.txt](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de442_tech-comments.txt)) |

All of these files contain barycentres 1–9, Sun (10), Mercury (199), Venus (299), Moon (301) and Earth (399). Sources: [NAIF planets dir](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/), [aa_summaries.txt](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/aa_summaries.txt), [SSD eph_export](https://ssd.jpl.nasa.gov/planets/eph_export.html) (DE440 JED 2287184.5–2688976.5; DE441 −13200 AUG 15 to 17191 MAR 15).

### 3.2 Accuracy

Source: Park, Folkner, Williams & Boggs (2021), *The JPL Planetary and Lunar Ephemerides DE440 and DE441*, AJ 161:105, doi:10.3847/1538-3881/abd414 ([PDF](https://ssd.jpl.nasa.gov/doc/Park.2021.AJ.DE440.pdf), [ADS](https://ui.adsabs.harvard.edu/abs/2021AJ....161..105P)).

- The paper reports fit residuals, not formal orbit uncertainties:
  - **Mercury:** MESSENGER range ~0.7 m rms.
  - **Venus:** Venus Express ~8 m.
  - **Mars:** orbiters ~0.7–2 m; VLBI ~0.2–0.25 mas.
  - **Moon:** LLR ~1.3 cm rms for recent data and ~20 cm for 1970–80.
  - **Jupiter:** Juno range ~13 m; VLBA ~0.4–0.6 mas.
  - **Saturn:** Cassini range ~3 m; VLBA ~0.35–0.8 mas.
  - **Pluto:** occultations ~8–11 mas.
- **Frame:** inner-planet orientation is tied to ICRF3 at about 0.2 mas.
- **DE441 vs DE440:** planetary orbits differ by **< 1 m** over 1550–2650. The lunar orbit differs by < 2 m over the LLR span and grows outside it. "DE441 is less accurate than DE440 for the current century."
- **Paper licence:** the paper itself is CC BY 4.0 ("© 2021 The Author(s)").
- **For astrology:** all of these errors are far below the 1″ level. Our own error budget will be dominated by ΔT for historical charts, the ayanamsa definition, and node, house and sunrise conventions.

### 3.3 Redistribution status

- **JPL SSD pages** (eph_export, de440_de441.html) contain **no license, copyright or terms-of-use statement** for the ephemeris files.
- **NAIF's rules page** ([naif.jpl.nasa.gov/naif/rules.html](https://naif.jpl.nasa.gov/naif/rules.html)) is the clearest statement found:
  - It says: "Redistribution of SPICE kernels distributed by NAIF is permitted as long as they have not been modified."
  - If a kernel is modified, the producer attribution must be replaced and the file renamed.
  - Commercial use: "No fees or licensing are required."
  - SPICE is designated "Technology and Software Publicly Available" (TSPA).
  - Acknowledgement is encouraged.
  - By contrast, the *Toolkit* may not be mirrored without clearance. That does not affect us; we do not use the SPICE Toolkit.
- **Copyright basis is ambiguous.** JPL is operated by Caltech, a contractor, so JPL staff output is not automatically a "U.S. Government work" under 17 U.S.C. §105. I found **no explicit public-domain dedication**. Treat the files as "freely redistributable unmodified per NAIF rules", **not** as public domain or as any SPDX licence. **UNVERIFIED:** whether JPL/Caltech asserts copyright on DE files. No statement was found either way.
- **How others handle it:**
  - **Skyfield** and **Astropy** download at runtime by default. Skyfield uses the `ssd.jpl.nasa.gov/ftp/eph/planets/bsp/` URL; Astropy uses `naif.jpl.nasa.gov/.../spk/planets/`.
  - **skyfield-data** and **naif-de440** (B612) re-ship unmodified `.bsp` files on PyPI under an MIT wrapper.
  - Brandon Rhodes's legacy `de4xx` packages ship converted `.npy` arrays.
  - **UNVERIFIED (Stellarium):** I recall it offers DE430/431/440/441 as optional user downloads, but did not check this.
  - **UNVERIFIED (Debian):** a debian-legal thread (2018) on JPL data appeared in search results, but its content could not be fetched because of a bot-check page.

### 3.4 Implication for us

Shipping an **unmodified** `de440s.bsp` (or de442s) with the project, as a separate data wheel or a release asset, is consistent with the NAIF rules. We should:

1. Not modify, subset or rename the file. If we ever subset it with `spkmerge`, we must follow NAIF's rules for modified kernels.
2. Record its SHA-256 and the NAIF/JPL source URL in a `DATA_LICENSES`/NOTICE file and in REUSE metadata, using `LicenseRef-JPL-NAIF-Redistribution` with the quoted NAIF wording, not "MIT" or "Apache-2.0".
3. Credit "JPL/NAIF, Park et al. 2021".

## 4. Swiss Ephemeris and pyswisseph

- **License: dual AGPL / Swiss Ephemeris Professional License.**
  - Source: the header in [astro.com/ftp/swisseph/LICENSE](https://www.astro.com/ftp/swisseph/LICENSE), © 1997–2021 Astrodienst AG; the same text appears in PyPI `pysweph` metadata.
  - The licence requires the developer to pick AGPL or the professional licence before distributing software that contains Swiss Ephemeris code, or before launching a public service built on it.
  - Choosing the AGPL means placing "the whole software project under the AGPL or a compatible license".
  - The header also forbids using the names of the authors or of Astrodienst to promote derived products.
- **Professional License:**
  - Price: "CHF 700, is valid for 6 years and covers an unlimited number of their projects" ([swephinfo_e.htm](https://www.astro.com/swisseph/swephinfo_e.htm)).
  - The contract terms are not published on that page: **UNVERIFIED**.
- **When it became AGPL:**
  - PyPI evidence: `pyswisseph 2.08.00-1` (2020-04-26) carries the classifier "GNU General Public License (GPL)". `pyswisseph 2.10.x` carries "GNU Affero General Public License v3", and its wheel ships `LICENSE.txt` = AGPL-3.0 (`pyswisseph-2.10.3.2.dist-info/licenses/LICENSE.txt`).
  - Astrodienst's pages do not state the change date or version.
  - Conclusion: "AGPL since 2.10" is consistent with the evidence but **not confirmed** by an official changelog (**UNVERIFIED**). The pre-2.10 licence was the GPL-like "Swiss Ephemeris Public License"; I only know this from memory: **UNVERIFIED**.
- **Maintenance:**
  - `pyswisseph` latest release is 2.10.3.2 (2023-06-04).
  - A community fork, `pysweph` 2.10.3.6, was released 2026-02-19.
  - Astrodienst says SE2 "receives only security fixes" and that new development happens in "Swiss Ephemeris 3". No SE3 version or release date is given.
  - The GitHub README ([aloistr/swisseph](https://github.com/aloistr/swisseph)) says the data files were rebuilt from DE441 on 2026-04-14.
- **Data files** (`sepl*.se1`, `semo*.se1`, `seas*.se1`):
  - About 0.9 MB per 600-year planetary file and 1.3 MB per lunar file. Totals: planets 47.5 MB, Moon 70.2 MB, main asteroids 6.9 MB. Range about 13000 BCE–17000 CE.
  - **No separate data licence is stated.** Astrodienst frames the dual licence as covering "any part of Swiss Ephemeris", so assume the `.se1` files are AGPL/Professional too.
  - The pyswisseph wheel ships **no** `.se1` files (`RECORD` lists only the `.so` and metadata). Without them it falls back to Moshier; verified, the returned flag was `SEFLG_MOSEPH`.
- **Moshier fallback:** built into the C library. Covers 3000 BCE–3000 CE. A semi-analytic fit to DE404 with "deviation from JPL ... below 1 arc second with the planets and a few arc seconds with the Moon" ([swisseph.htm](https://www.astro.com/swisseph/swisseph.htm)). The compressed `.se1` files deviate from DE441 by 0.04–0.21 mas on average, at most 1.7 mas for the Moon.
- **Using it only as a test-time or dev dependency in an Apache-2.0 project:**
  - The AGPL attaches when we *distribute* a work that contains SE, or offer it as a network service.
  - A test that `import swisseph`s, run locally or in CI, and never ships in our sdist, wheel or container, does not make our distributed code a derivative.
  - Required hygiene:
    1. Do not vendor SE source or `.se1` files into the repo.
    2. Keep it out of `install_requires` and runtime extras. Put it in a separate optional dev group, e.g. `[dependency-groups] crosscheck = ["pyswisseph"]`.
    3. Never import it from package code under `src/`; only from `tests/crosscheck/` or `tools/`.
    4. Do not ship the cross-check scripts in wheels.
    5. Do not use SE output as golden fixtures that we then redistribute. **Open question:** whether committing SE-derived numeric tables creates a licence question. Prefer JPL Horizons-derived fixtures.
  - Under the ASF's policy logic, AGPL is "Category X", allowed only for optional features the user obtains separately ([apache.org/legal/resolved.html](https://www.apache.org/legal/resolved.html)).

## 5. PyMeeus

- Version 0.5.12, released 2022-12-11, so not actively released since then.
- **License: LGPL-3.0** (`pymeeus-0.5.12.dist-info/licenses/LICENSE.txt` and `COPYING.LESSER`; PyPI classifier LGPLv3).
- **Accuracy:**
  - The Sun uses the **full VSOP87** series, not Meeus's abridged tables. The code comment in `pymeeus/Sun.py` line 216 says "this software uses the complete set of VSOP87C terms, instead of the abridged version in Meeus' book".
  - The "coarse" Sun functions are documented at about 0.01°.
  - The Moon uses Meeus ch. 47 tables 47.A/47.B, a truncated ELP-2000/82.
  - Measured: Sun apparent longitude differs from Skyfield/DE421 by about 2.7″.
- **Usefulness:** a genuinely independent algorithm (analytic theory, not JPL numerical integration). Useful for coarse cross-checks of about 1–10″ and for unit-test oracles of Meeus worked examples. Not precise enough for sub-arcsecond regression.
- As a dev-only, unmodified dependency, LGPL raises no issue. Do not copy its source into our tree.

## 6. Astropy / ERFA

- **astropy** 8.0.3 (2026-11-17), BSD-3-Clause. It bundles third-party licences under `astropy-8.0.3.dist-info/licenses/licenses/*` (WCSLIB, expat, jQuery, PLY, ...).
  - Dependencies: numpy, **pyerfa** 2.0.1.5 (BSD-3-Clause, `pyerfa-2.0.1.5.dist-info/LICENSE.rst`), **astropy-iers-data** (BSD-3-Clause), packaging, PyYAML, sortedcontainers.
- **ERFA:**
  - "Licensed under a three-clause BSD license" and "based on the SOFA library" (currently SOFA 20210512) ([liberfa/erfa](https://github.com/liberfa/erfa)).
  - ERFA renamed routines with an `era` prefix. SOFA's own licence ([SPDX: SOFA](https://spdx.org/licenses/SOFA.html)) forbids derived routines from using the `iau`/`sofa` prefixes, requires all changes to be marked, and requires a statement that the work is not SOFA-endorsed.
  - So **use ERFA/pyerfa, not raw SOFA.**
- **As an independent cross-check:**
  - Astropy uses ERFA's IAU 2006/2000A precession-nutation, but can use the same DE440 file through jplephem.
  - It is independent in its *reduction pipeline* (frames, aberration, nutation implementation, ΔT via IERS tables). It is **not** independent in the planetary theory when using DE.
  - With `solar_system_ephemeris='builtin'` it uses ERFA's `epv00` (VSOP-based) for Earth and Sun and a simplified Moon model, which is truly independent but lower accuracy. **UNVERIFIED:** the exact accuracy of the builtin ephemeris.
  - Astropy is heavy, but fine as a dev-only dependency.

## 7. Other algorithm and data sources

- **Meeus, *Astronomical Algorithms* (2nd ed., Willmann-Bell 1998):** the text and printed tables are copyrighted. Algorithms and physical constants are not copyrightable as such. Reproducing coefficient tables raises a separate question.
  - **UNVERIFIED:** I have no legal confirmation. The safe route is to implement algorithms from the *original* theories and papers (Chapront ELP, Bretagnon VSOP87, Capitaine 2003, IERS Conventions) and cite them.
- **VSOP87** (Bretagnon & Francou 1988): files distributed by IMCCE/CDS VizieR (catalogue VI/81). **UNVERIFIED:** I found no explicit licence.
- **ELP/MPP02** (Chapront & Francou 2003): files at IMCCE. **UNVERIFIED:** licence not found.
- **IERS Conventions 2010:** free technical note. **UNVERIFIED:** licence text.
- **IERS EOP / finals2000A:** **UNVERIFIED** licence; widely redistributed by skyfield-data and astropy-iers-data.

## 8. Timezones and geography

- **Python stdlib `zoneinfo` + `tzdata`:**
  - `tzdata` 2026.6 (2026-10-28) is Apache-2.0 (`tzdata-2026.6.dist-info/licenses/LICENSE`, "© 2020 Paul Ganssle (Google), © 2026 Stan Ulbrych") and carries IANA **2026f** (`tzdata/zoneinfo/tzdata.zi` header).
  - The IANA data itself is public domain: "Unless specified below, all files in the tz code and data ... are in the public domain" ([tz LICENSE](https://raw.githubusercontent.com/eggert/tz/main/LICENSE)).
  - Depend on `tzdata` explicitly so results do not depend on the OS database, and pin it for reproducibility.
- **India history in IANA** (`Asia/Kolkata`, verified with zoneinfo):

| Period | Offset | Name |
|---|---|---|
| until 1854-06-28 | +05:53:28 | LMT |
| until 1870 | +05:53:20 | HMT (Howrah/Calcutta) |
| until 1906 | +05:21:10 | MMT (Madras/railway) |
| from 1906 | +05:30 | IST |
| 1941-10 → 1942-05-15 | +06:30 | war time |
| 1942-05-15 → 1942-09 | +05:30 | IST |
| 1942-09 → 1945-10-15 | +06:30 | war time |
| from 1945-10-15 | +05:30 | IST |

- **The IANA tz database is insufficient for pre-1955 Indian birth charts.**
  - IANA keeps **one zone** for India and uses *railway time* for 1870–1941 "because it was better documented". It calls Shanks "our only (and dubious) source for the 1941-1945 data" and says "Good luck trying to nail down old timekeeping records in India" ([tz `asia` file](https://raw.githubusercontent.com/eggert/tz/main/asia)).
  - It notes that Bombay and Calcutta resisted the 1906 change ("Battle of the Clocks", lasting nearly half a century).
  - So **Bombay Time and Calcutta Time used locally until about 1948/1955 are not represented.** The exact offsets and end dates (Bombay about +4:51, Calcutta about +5:53:20) are from memory: **UNVERIFIED**.
  - The engine needs an "override offset / LMT" input mode and a curated India-specific historical table with sources.
  - The same caveat applies to pre-1971 Pakistan and Bangladesh zones and to princely states.
- **GeoNames:**
  - Licence: "Creative Commons Attribution 4.0 License" ([about](https://www.geonames.org/about.html)).
  - Export terms: "commercial usage is allowed", credit GeoNames "with a link or another reference", and data provided "as is" ([export](https://www.geonames.org/export/)).
  - CC BY 4.0 is ASF Category B ("label appropriately and include only in binary form").
  - Practical requirement: ship a NOTICE and in-app attribution.
- **Natural Earth:** public domain; "Crediting the authors is unnecessary"; commercial use invited ([terms](https://www.naturalearthdata.com/about/terms-of-use/)).
- **OpenStreetMap:** ODbL. If you "alter or build upon our data, you may distribute the result only under the same license" ([osm.org/copyright](https://www.openstreetmap.org/copyright)).
  - This share-alike applies to *derived databases*. Avoid bundling OSM-derived tables in the Apache-2.0 package. Ship them separately with an ODbL notice, or avoid them.
- **lat/lon → tz lookup:**
  - `timezonefinder` 9.2.0 code is MIT, but its data ships in a separate `timezonefinder-data` distribution "licensed under the ODbL" (from timezone-boundary-builder).
  - `tzfpy` 2.2.0 is MIT; data licence **UNVERIFIED**, likely the same ODbL source.
  - `geonamescache` 3.0.2 is MIT wrapper code over CC BY GeoNames data.
  - `reverse_geocoder` is LGPL and was last released in 2016. Avoid it.
  - Simpler option: store `tz` per city from the GeoNames `cities*` dumps, which already contain an IANA timezone column. That column's presence in `cities15000` comes from memory: **UNVERIFIED**.

## 9. Python support libraries (versions and licences verified via PyPI JSON / dist-info)

| Package | Version (date) | License | Note |
|---|---|---|---|
| pydantic | 2.14.4 (2026-11-19) | MIT | Requires pydantic-core==2.50.5, typing-extensions, annotated-types, typing-inspection |
| pydantic-core | 2.50.5 | MIT | Rust extension. **UNVERIFIED:** the licences of embedded Rust crates |
| annotated-types | 0.9.0 (2026-12-28) | MIT | |
| typing-extensions | 4.16.0 | PSF-2.0 | ASF Category A |
| typing-inspection | 0.4.5 | MIT | |
| numpy | 2.6.0 (2026-12-28) | BSD-3-Clause AND 0BSD AND MIT AND CC0-1.0 (+ bundled OpenBLAS BSD, GCC runtime GPL-3.0+ WITH GCC-exception-3.1) | The runtime exception makes linking fine |
| scipy | 1.18.1 (2026-08-21) | BSD-3-Clause (+ bundled libgfortran, OpenBLAS in `scipy.libs/`) | Probably not needed at runtime |
| pytest | 9.2.0 | MIT | dev |
| hypothesis | 6.179.0 (2026-12-25) | **MPL-2.0** | dev. File-level copyleft: obligations arise only if we *distribute modified Hypothesis source files*. Using it unmodified in tests imposes nothing on our code |
| pytest-benchmark | 5.3.1 | BSD-2-Clause | Depends on `py-cpuinfo2` 10.1.1 (MIT) |
| ruff | 0.17.8 | MIT | dev |
| mypy | 2.5.0 | MIT | dev |
| cyclonedx-bom (cyclonedx-py) | 9.0.2 | Apache-2.0 | SBOM generation (CycloneDX) |
| pip-licenses | 6.0.2 | MIT | Licence report |
| reuse | 6.3.0 | Apache-2.0 AND CC0-1.0 AND CC-BY-SA-4.0 AND **GPL-3.0-or-later** | A dev *tool*. Running a GPL tool imposes nothing on our code. Do not vendor it |
| certifi | 2026.11.20 | MPL-2.0 | Transitive runtime dependency via Skyfield |

## 10. Apache-2.0 for the project

- **Patent grant and termination:** Apache-2.0 §3 grants a patent licence from each contributor and terminates it for anyone who sues alleging the work infringes a patent. This is a benefit over MIT. Contributors' patent rights are licensed automatically, so no CLA is required. A DCO is commonly used.
- **NOTICE:** §4(d) requires us to propagate NOTICE files from Apache-2.0 dependencies only when we redistribute them. tzdata and cyclonedx are Apache-2.0; tzdata is a runtime dependency but is installed by pip rather than vendored.
- **Compatibility of the runtime stack with distributing an Apache-2.0 package** (dependencies installed via pip, not vendored):

| Licence | Packages | Status |
|---|---|---|
| MIT / BSD / PSF / Apache | most of the stack | Fully compatible (ASF Category A) |
| MPL-2.0 | certifi (runtime), hypothesis (dev) | Compatible. If we ever build a *bundled* artefact (PyInstaller exe, Docker image, Pyodide bundle), include their licence texts and point to their source. Do not modify their files |
| LGPL-3.0 | PyMeeus | Fine as an unmodified, separately installed dev dependency. If ever bundled, LGPL relinking/replacement rights apply. Avoid it at runtime |
| AGPL-3.0 | pyswisseph / Swiss Ephemeris | Never in runtime or extras that we ship. Dev or CI only, never vendored. Network use of an AGPL program in a hosted API would trigger source obligations; this is another reason to keep it out of any deployed service |
| GPL-3.0+ | reuse (tool) | Tool use only |
| Data | DE files (NAIF unmodified-redistribution rule), GeoNames (CC BY 4.0), IANA tz (public domain), Natural Earth (public domain), OSM/tz-boundary (ODbL, share-alike on derived DBs) | None of these are relicensed by Apache-2.0. Track each with REUSE `LicenseRef-*` / SPDX identifiers and a `DATA_LICENSES.md` |

## Summary table

| Component | Version | License | Role | Commercial redistribution OK? | Evidence |
|---|---|---|---|---|---|
| Skyfield | 1.55 (2026-08-07) | MIT | runtime | Yes | `skyfield-1.55.dist-info/LICENSE`; pypi.org/project/skyfield |
| jplephem | 2.24 | MIT | runtime | Yes | `jplephem-2.24.dist-info/licenses/LICENSE.txt` |
| sgp4 | 2.27 | MIT | runtime (via Skyfield, unused) | Yes | `sgp4-2.27.dist-info/licenses/LICENSE` |
| certifi | 2026.11.20 | MPL-2.0 | runtime (transitive) | Yes, unmodified, with notices | PyPI classifier |
| numpy | 2.6.0 | BSD-3 et al. (+GCC RLE) | runtime | Yes | `numpy-2.6.0.dist-info/licenses/LICENSE.txt` |
| pydantic / pydantic-core | 2.14.4 / 2.50.5 | MIT | runtime | Yes | PyPI JSON |
| annotated-types / typing-extensions / typing-inspection | 0.9.0 / 4.16.0 / 0.4.5 | MIT / PSF-2.0 / MIT | runtime | Yes | PyPI JSON |
| tzdata (IANA 2026f) | 2026.6 | Apache-2.0 (data public domain) | runtime data | Yes | `tzdata-2026.6.dist-info/licenses/LICENSE`; tz LICENSE |
| DE440s / DE440 / DE442(s) | 2020 / 2024 | No SPDX licence; NAIF: "Redistribution ... permitted as long as they have not been modified" | runtime data | Yes, unmodified, with attribution (copyright status ambiguous) | naif.jpl.nasa.gov/naif/rules.html |
| DE421 via skyfield-data | 7.0.0 | MIT wrapper + NAIF/JPL data | runtime data (offline fallback) | Yes (as above) | `skyfield_data-7.0.0.dist-info/licenses/COPYING` |
| naif-de440 | 2020.12.21.1 | MIT wrapper + NAIF data | dev/data source | Yes (as above) | pypi.org/project/naif-de440 |
| Swiss Ephemeris / pyswisseph | 2.10.03 / 2.10.3.2 | AGPL-3.0 or paid Professional (CHF 700 / 6 yr) | dev-only cross-check | **No** (not without AGPL-ing or buying a licence) | `pyswisseph-2.10.3.2.dist-info/licenses/LICENSE.txt`; astro.com/ftp/swisseph/LICENSE |
| PyMeeus | 0.5.12 | LGPL-3.0 | dev-only cross-check | Avoid bundling | `pymeeus-0.5.12.dist-info/licenses/LICENSE.txt` |
| astropy / pyerfa | 8.0.3 / 2.0.1.5 | BSD-3 / BSD-3 | dev-only cross-check | Yes | dist-info LICENSE.rst |
| GeoNames | live | CC BY 4.0 | runtime data (cities) | Yes, with attribution | geonames.org/about.html, /export |
| Natural Earth | — | Public domain | optional data | Yes | naturalearthdata.com/about/terms-of-use |
| OSM / timezone-boundary-builder (timezonefinder-data) | — | ODbL | optional data | Yes, but share-alike on derived DB | osm.org/copyright; pypi timezonefinder |
| pytest / hypothesis / pytest-benchmark | 9.2.0 / 6.179.0 / 5.3.1 | MIT / MPL-2.0 / BSD-2 | dev | n/a (not shipped) | PyPI JSON |
| ruff / mypy | 0.17.8 / 2.5.0 | MIT / MIT | dev | n/a | PyPI JSON |
| cyclonedx-bom / pip-licenses / reuse | 9.0.2 / 6.0.2 / 6.3.0 | Apache-2.0 / MIT / Apache-2.0+GPL-3.0+ (tool) | dev (SBOM/compliance) | n/a | PyPI JSON |

## Recommendations

1. **Engine:** Skyfield 1.55 (pin `skyfield==1.55.*`) + jplephem + numpy.
   - Default kernel **DE440s**: 1849–2150, 31 MB, covers essentially every living person's chart plus a forecast horizon.
   - Support **DE440** (1550–2650) as an option and **DE441** for historical work.
   - Track **DE442s** (2025) as a candidate. DE442 is "essentially an update" of DE440, so either is fine; pick one and pin its hash.
2. **Offline data delivery:**
   - Ship the DE file *unmodified* in a separate data distribution (e.g. `quick-astro-engine-data`) or as a GitHub release asset, with a SHA-256 manifest and a NAIF attribution/NOTICE.
   - Never download at runtime by default. Use `Loader(path, expire=False)`.
   - In this sandbox, use `naif-de440` (PyPI) for development now, or ask the user to allowlist `naif.jpl.nasa.gov` / `ssd.jpl.nasa.gov` so we can fetch de440s.bsp directly.
3. **ΔT and time:**
   - Use Skyfield's built-in tables (`builtin=True`), which need no network.
   - Expose an injectable ΔT model, and record the Skyfield version and ΔT value in chart metadata, because future ΔT changes when the library is upgraded.
4. **Implement ourselves:**
   - ayanamsa (Lahiri/Chitrapaksha etc., with explicit definitions);
   - mean and true node (Rahu/Ketu);
   - ascendant and house cusps from GAST, true obliquity and latitude;
   - sunrise with a configurable convention (upper limb + 34′ refraction, Skyfield default; or centre, geometric), with elevation dip.
5. **Cross-check tiers:**
   - (a) JPL Horizons fixtures. Generate them once and commit them: Horizons output is JPL data, not AGPL.
   - (b) Astropy/ERFA (BSD) for the reduction pipeline.
   - (c) PyMeeus (LGPL, dev-only) for coarse independent checks.
   - (d) pyswisseph (AGPL) only in an isolated, optional CI job. Never in `src/`, never in distributed artefacts, never as committed golden data. Remove it after engine sign-off, as planned.
6. **Timezones:**
   - Use `zoneinfo` + pinned `tzdata`.
   - Add a curated, sourced override table for pre-1955 Indian local times (Bombay/Calcutta/LMT) and require an explicit UTC-offset input when the database is unreliable.
7. **Geography:**
   - GeoNames `cities15000` (CC BY 4.0) with attribution, possibly plus Natural Earth (public domain).
   - Avoid bundling ODbL-derived tz polygons in the Apache-2.0 package. If needed, make them an optional separately-licensed extra.
8. **Compliance:**
   - REUSE-compliant repo (`LICENSES/Apache-2.0.txt`, `LicenseRef-*` for data).
   - CycloneDX SBOM in CI.
   - pip-licenses allow-list that fails CI on GPL/AGPL/LGPL in the runtime dependency closure.

## Open questions / unverified

- Skyfield's exact stated agreement figure with USNO/NOVAS: WebFetch said 0.00001″; I remember 0.0005″. Re-check the page before quoting.
- Whether JPL/Caltech asserts copyright over DE files, and whether any explicit public-domain or open licence exists. Only the NAIF "unmodified redistribution permitted" rule was found.
- The exact Swiss Ephemeris version and date of the switch to AGPL (evidence points to 2.10, from the PyPI classifiers 2.08→GPL and 2.10→AGPL), and whether `.se1` data files carry separate terms.
- The terms of the Swiss Ephemeris Professional License contract.
- Licences of VSOP87, ELP/MPP02 data files, IERS EOP data, and the IERS-derived arrays bundled in Skyfield.
- Stellarium's handling of DE files; the content of the debian-legal 2018 thread (bot-check blocked).
- Historical Bombay/Calcutta time offsets and end dates (about 1948/1955), which need primary sources.
- Whether GeoNames `cities15000` includes an IANA timezone column (believed yes).
- The data licence of `tzfpy`.
- No independent published accuracy comparison of Skyfield vs JPL Horizons was found. We should produce our own.
- The sha256/md5 of de421.bsp from skyfield-data and de440.bsp from naif-de440 could not be checked against JPL's official checksum list (JPL hosts blocked).
