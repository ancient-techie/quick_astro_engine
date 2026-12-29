"""Ascendant, Midheaven and quadrant house cusps (pure maths, no ephemeris).

Inputs are the right ascension of the meridian (RAMC = local apparent
sidereal time in degrees), the true obliquity of the ecliptic and the
geodetic latitude.  Outputs are *tropical* longitudes in the true ecliptic
of date; subtract the ayanamsa for sidereal values.

Formulas: standard spherical astronomy, e.g. Meeus, *Astronomical
Algorithms*, 2nd ed., ch. 13-14; Swiss Ephemeris documentation sec. 6
(house systems).
"""

from __future__ import annotations

import math


def _norm(deg: float) -> float:
    return deg % 360.0


def ramc_degrees(gast_hours: float, longitude_east: float) -> float:
    """Local apparent sidereal time expressed in degrees."""
    return _norm(gast_hours * 15.0 + longitude_east)


def midheaven(ramc: float, obliquity: float) -> float:
    """Ecliptic longitude of the upper meridian (MC)."""
    r, e = math.radians(ramc), math.radians(obliquity)
    return _norm(math.degrees(math.atan2(math.sin(r), math.cos(r) * math.cos(e))))


def ascendant(ramc: float, obliquity: float, latitude: float) -> float:
    """Ecliptic longitude rising on the eastern horizon (Lagna, tropical).

    Undefined at the poles and unstable where the ecliptic coincides with
    the horizon (|latitude| > 90 - obliquity at certain sidereal times);
    callers above the polar circles should treat results with care.
    """
    if abs(latitude) >= 90.0:
        raise ValueError("Ascendant is undefined at the poles")
    r, e, p = math.radians(ramc), math.radians(obliquity), math.radians(latitude)
    y = math.cos(r)
    x = -(math.sin(r) * math.cos(e) + math.tan(p) * math.sin(e))
    return _norm(math.degrees(math.atan2(y, x)))


def porphyry_cusps(asc: float, mc: float) -> list[float]:
    """Twelve Porphyry cusps: each quadrant split into three equal parts.

    In Sripati's Vedic system these are the bhava madhyas (house middles);
    see :func:`sripati_bhavas`.
    """
    ic = _norm(mc + 180.0)
    dsc = _norm(asc + 180.0)
    q1 = (ic - asc) % 360.0  # houses 1-3
    q2 = (dsc - ic) % 360.0  # houses 4-6
    cusps = [0.0] * 12
    for i, (start, span) in enumerate(((asc, q1), (ic, q2), (dsc, q1), (mc, q2))):
        for k in range(3):
            cusps[i * 3 + k] = _norm(start + span * k / 3.0)
    return cusps


def sripati_bhavas(asc: float, mc: float) -> tuple[list[float], list[float]]:
    """(bhava_madhyas, bhava_sandhis) for Sripati houses.

    Madhya of house n is the Porphyry cusp n; the sandhi (start) of house n
    is the midpoint between madhyas n-1 and n.
    """
    madhya = porphyry_cusps(asc, mc)
    sandhi = []
    for i in range(12):
        prev = madhya[i - 1]
        gap = (madhya[i] - prev) % 360.0
        sandhi.append(_norm(prev + gap / 2.0))
    return madhya, sandhi


def equal_cusps(asc: float) -> list[float]:
    """Equal 30 deg houses with the ascendant as the start of house 1."""
    return [_norm(asc + 30.0 * i) for i in range(12)]


def whole_sign_cusps(asc: float) -> list[float]:
    """Whole-sign houses: house 1 is the entire sign holding the ascendant."""
    start = math.floor(asc / 30.0) * 30.0
    return [_norm(start + 30.0 * i) for i in range(12)]
