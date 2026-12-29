"""Fixed stars used by star-based ayanamsas (A).

Catalogue values are ICRS at epoch J2000.0 with Hipparcos proper motions and
parallaxes (van Leeuwen 2007, A&A 474, 653; as listed by SIMBAD).  The J2000
positions agree with the Swiss Ephemeris star catalogue to 0.03 arcsec
(cross-checked in tests/test_validation_swisseph.py).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FixedStar:
    name: str
    ra_deg: float  # ICRS, epoch J2000.0
    dec_deg: float
    pm_ra_mas_per_year: float  # mu_alpha * cos(delta)
    pm_dec_mas_per_year: float
    parallax_mas: float
    radial_km_per_s: float
    source: str


#: Spica, alpha Virginis (HIP 65474) - Chitra yogatara.
SPICA = FixedStar(
    "Spica (alpha Vir)",
    201.29824736,
    -11.16131949,
    -42.35,
    -30.67,
    13.06,
    1.0,
    "Hipparcos (van Leeuwen 2007) via SIMBAD",
)

#: Asellus Australis, delta Cancri (HIP 42911) - Pushya yogatara.
DELTA_CANCRI = FixedStar(
    "Asellus Australis (delta Cnc)",
    131.17125041,
    18.15430892,
    -17.67,
    -228.81,
    23.97,
    17.1,
    "Hipparcos (van Leeuwen 2007) via SIMBAD",
)
