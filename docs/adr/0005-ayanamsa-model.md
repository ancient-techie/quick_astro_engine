# ADR 0005 · Ayanamsa as J2000 anchor + IAU 2006 precession

**Status:** accepted (technical); the default model (Lahiri/IAE) awaits owner approval.

**Decision:** Each epoch-defined ayanamsa is stored as its mean value at J2000.0 TT and propagated with the IAU 2006 general precession in longitude p_A (Capitaine et al. 2003). The true ayanamsa is the mean value plus Δψ. Sidereal longitude is the apparent tropical longitude (true equinox) minus the true ayanamsa.

**Evidence:**
* Lahiri reproduces the Indian Astronomical Ephemeris 2019 mean value at J2000 (23°51′25.53″) and the true value on 2019-01-01 (24°07′05.99″) within 0.1″.
* All models agree with Swiss Ephemeris within 0.002″ for 1700–2300.

Star-based models (True Chitra, Pushya-paksha) are computed from the star's apparent position instead (Phase 3).
