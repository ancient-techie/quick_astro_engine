# 06 · Ephemeris data assessment

Deliverable 6. Detail and sources: [research/01_astronomy_libraries_licensing.md](research/01_astronomy_libraries_licensing.md) §0, §3.

## Candidates

| Kernel | Span | Size | Use in this project |
|---|---|---|---|
| **DE440** | 1550 – 2650 | 114 MB | **Default.** Available offline from PyPI as `naif-de440` (unmodified NAIF file, MIT wrapper by B612 Asteroid Institute) |
| DE440s | 1849 – 2150 | 31 MB | Recommended lightweight option. Not on PyPI; obtain from NAIF/JPL and point `QAE_EPHEMERIS` at it |
| DE441 | 13201 BCE – 17191 CE | 2 × 1.5 GB | Optional, for historical research. Less accurate than DE440 for the current century (Park et al. 2021) |
| DE442 / DE442s | as DE440 / DE440s | 114 / 31 MB | Published by NAIF Feb 2025, "essentially an update" of DE440 (Uranus barycentre). Candidate for a later pin |
| DE421 | 1899 – 2053 | 17 MB | Fast CI and development via `skyfield-data` (MIT wrapper) |

All contain the Sun, Moon, Mercury, Venus, Earth and the barycentres of Mars to Pluto. For Mars to Saturn the barycentre is used; seen from Earth the offset from the planet's centre is below 0.1″.

## Accuracy

Park, Folkner, Williams & Boggs (2021), *AJ* 161:105, report fit residuals at the metre level for the inner planets and Moon (lunar laser ranging about 1.3 cm rms recently), sub-milliarcsecond VLBI ties for Mars, Jupiter and Saturn, and an ICRF3 frame tie of about 0.2 mas. DE440 and DE421 differ from each other by at most about 0.006″ in our measured comparison. **Ephemeris error is negligible for astrology.** The real error budget is ΔT for historical dates, the birth time itself, and convention choices.

## Licensing and redistribution

* JPL pages carry no licence statement for DE files.
* NAIF's rules page states that redistribution of SPICE kernels distributed by NAIF is permitted as long as they have not been modified, and that commercial use needs no fees or licensing.
* JPL is operated by Caltech, so the files are not automatically US-Government public domain. **We treat them as "freely redistributable unmodified, with attribution"** and never label them MIT or Apache.

Rules for this project:
1. Never modify, subset or rename a kernel we redistribute.
2. Record the source URL and checksum of every kernel we ship (planned `data/kernels.json`).
3. Credit "JPL/NAIF; Park et al. 2021" in NOTICE and documentation.
4. Use REUSE identifier `LicenseRef-JPL-NAIF-Redistribution` with the quoted NAIF wording.
5. Keep kernels out of the Apache-2.0 source tree (`*.bsp` is git-ignored); deliver them through an optional extra or a separate data package.

## Offline installation paths

| Path | Command | Network needed |
|---|---|---|
| PyPI extra (default) | `pip install "quick-astro-engine[ephemeris]"` | Only at install time (PyPI) |
| Own kernel | `export QAE_EPHEMERIS=/path/to/de440s.bsp` | None |
| Air-gapped | Copy wheel files + kernel; `pip install --no-index --find-links ./wheels` | None |

The engine never downloads anything at run time: Skyfield is created with `expire=False` and `builtin=True` time scales.

## Other time-dependent data

| Data | Source | Notes |
|---|---|---|
| Leap seconds, ΔT (past) | Bundled inside Skyfield | Results for recent dates change slightly when Skyfield updates its tables, so the Skyfield version is recorded with each result |
| ΔT (future) | Skyfield's prediction | Differs from Swiss Ephemeris' prediction by ~3 s by 2052; affects the ascendant of future charts by up to ~45″ |
| Pre-1972 civil time | Treated as UT1 (see 11_validation_strategy.md) | Up to 42 s difference otherwise |
| Time zones | IANA tz via `zoneinfo` + `tzdata` (Apache-2.0 wrapper, public-domain data) | Does not represent pre-1955 Bombay Time; curated override table planned |
| Star positions (True Chitra, Pushya-paksha) | Hipparcos (ESA) via Skyfield's catalogue reader, a handful of stars stored as constants | Phase 3 |

## Checksum observed in this workspace

`naif-de440` 2020.12.21.1 · `de440.bsp` MD5 `c9d581bfd84209dbeee8b1583939b148` (matches the MD5 shipped inside the package). This could not be compared with JPL's official checksum list because JPL hosts are blocked from the development sandbox. **Action:** verify against NAIF once from an unrestricted machine.
