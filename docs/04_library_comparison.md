# 04 · Astronomical library comparison

Deliverable 4. Facts verified from installed packages and upstream pages; full evidence in [research/01_astronomy_libraries_licensing.md](research/01_astronomy_libraries_licensing.md). Accuracy and speed figures marked † were measured in this project's sandbox.

| Criterion | **Skyfield + JPL DE** (chosen) | Swiss Ephemeris (pyswisseph) | PyMeeus | Astropy + ERFA | Own VSOP87/ELP code |
|---|---|---|---|---|---|
| Licence | MIT (+ NAIF data terms) | AGPL-3.0 or paid | LGPL-3.0 | BSD-3 | Apache-2.0 (ours); VSOP87/ELP data from IMCCE (terms to check) |
| Commercial redistribution under Apache-2.0 | ✅ | ❌ without paid licence | ⚠️ dynamic-link only, avoid | ✅ | ✅ |
| Maintenance | Active; 1.55 released Aug 2026 | 2.10.3.2 (2023 on PyPI) | 0.5.12, low activity | Very active (8.0) | Ours to maintain |
| Ephemeris source | Numerically integrated JPL DE (state of the art) | SE files (compressed DE431-based) or Moshier analytic | Truncated VSOP87 / ELP | Built-in analytic or JPL DE via jplephem | Analytic series |
| Accuracy (planets, modern dates) | Sub-mas (DE440); reduction pipeline IAU 2006/2000A | ~0.001″ with SE files; Moshier ~0.3–3.5″ vs DE440 † | arcsecond level (truncated series) | Same as Skyfield when using DE | Depends on truncation |
| Nodes, ascendant, houses, ayanamsa | ❌ implement ourselves (done for nodes, Asc/MC, houses, ayanamsa †) | ✅ built in | partial | ❌ | ❌ |
| Rise/set | ✅ configurable horizon | ✅ incl. "Hindu" option | ✅ | ✅ | implement |
| Offline | ✅ kernel on disk, built-in ΔT | ✅ | ✅ | ✅ (needs IERS tables or offline mode) | ✅ |
| Install footprint | ~20 MB + kernel (31–114 MB) | C extension ~2 MB + data files | pure Python | ~40 MB + pyerfa | small |
| Speed | 1.25 ms/position scalar; 40 µs vectorised † | very fast (C) | slow (pure Python) | moderate | moderate |
| Memory | kernel memory-mapped; RSS ≈ 49 MB † | low | low | higher | low |
| Role here | **Production backend** | Dev-only cross-check, then removed | Optional dev cross-check | Optional dev cross-check (BSD, can stay) | Possible future second backend |

## Why Skyfield + JPL

1. Most accurate public ephemeris (JPL DE440), read directly, with no fitting or compression step.
2. MIT licence, pure Python on top of NumPy, actively maintained.
3. Modern reduction: IAU 2006 precession, IAU 2000A nutation, light-time, aberration and deflection. Its `ecliptic_frame` is the true ecliptic and equinox of date, which is the frame Vedic sidereal longitudes are derived from.
4. Built-in leap-second and ΔT tables: no network access at run time.
5. Vectorised over time, which suits Panchangam and transit searches.

## What we implement ourselves (and the evidence it works)

| Item | Method | Cross-check result † |
|---|---|---|
| Mean node | Chapront 1998 polynomial (Meeus 47.7) + Δψ | ≤ 0.11″ vs SE |
| True node | Osculating node from geocentric Moon state vector | ≤ 2.6″ when fed SE's Moon; ≤ 40″ vs SE-Moshier (Moshier's Moon velocity) |
| Ascendant / MC | Spherical formula from GAST, true obliquity and latitude | ≤ 5″ vs SE at equal UT1 |
| Porphyry / Sripati | Quadrant trisection | equals SE 'O' cusps to the same tolerance |
| Lahiri ayanamsa | J2000 anchor + IAU 2006 p_A + Δψ | ≤ 0.002″ vs SE; matches IAE 2019 values (tests) |

## Pitfalls found

* Skyfield `utc` before 1972 is atomic-UTC extended backwards, not civil time. The backend reads pre-1972 instants as UT1.
* Skyfield `position.ecliptic_latlon()` without arguments returns the **J2000** ecliptic. The engine uses `frame_latlon(ecliptic_frame)` (true ecliptic of date).
* Nutation and obliquity come from Skyfield private attributes (`_nutation_angles_radians`, `_mean_obliquity_radians`) so that planets, GAST and the ascendant share one model. A test pins this behaviour across Skyfield upgrades.
