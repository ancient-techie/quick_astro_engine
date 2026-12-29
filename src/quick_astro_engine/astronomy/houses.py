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
import warnings


class PolarAscendantWarning(UserWarning):
    """Raised above the polar circles, where the ascendant formula needs a
    convention (Swiss Ephemeris: keep the ascendant in the eastern half)."""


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

    Beyond the polar circles (|latitude| > 90 - obliquity) the formula can
    return the intersection on the *western* horizon for part of the day.
    There the result is moved to the eastern hemisphere (the Swiss
    Ephemeris convention, docs/research/02 sec. 3.1) and a
    :class:`PolarAscendantWarning` is issued.
    """
    if abs(latitude) >= 90.0:
        raise ValueError("Ascendant is undefined at the poles")
    r, e, p = math.radians(ramc), math.radians(obliquity), math.radians(latitude)
    y = math.cos(r)
    x = -(math.sin(r) * math.cos(e) + math.tan(p) * math.sin(e))
    asc = _norm(math.degrees(math.atan2(y, x)))
    if abs(latitude) > 90.0 - obliquity:
        lam = math.radians(asc)
        ra = math.degrees(math.atan2(math.sin(lam) * math.cos(e), math.cos(lam)))
        if (ra - ramc) % 360.0 > 180.0:
            asc = _norm(asc + 180.0)
        warnings.warn(
            f"Latitude {latitude:.2f} is beyond the polar circle; the ascendant "
            "follows the eastern-hemisphere convention",
            PolarAscendantWarning,
            stacklevel=2,
        )
    return asc


def _ecliptic_from_ra(ra_deg: float, obliquity: float) -> float:
    r, e = math.radians(ra_deg), math.radians(obliquity)
    return _norm(math.degrees(math.atan2(math.sin(r), math.cos(r) * math.cos(e))))


def placidus_cusps(ramc: float, obliquity: float, latitude: float) -> list[float]:
    """Twelve Placidus cusps (used by KP as house starts).

    Cusps 11 and 12 trisect the diurnal semi-arc between MC and Asc; cusps 2
    and 3 trisect the nocturnal semi-arc between Asc and IC.  Each cusp's
    semi-arc depends on its own declination, so it is solved by fixed-point
    iteration (Swiss Ephemeris documentation sec. 6.2.1; docs/research/02
    sec. 3.2).  Undefined beyond the polar circles.
    """
    if abs(latitude) >= 90.0 - obliquity:
        raise ValueError("Placidus houses are undefined beyond the polar circles")
    e = math.radians(obliquity)
    tan_phi = math.tan(math.radians(latitude))

    def semi_arcs(lam: float) -> tuple[float, float]:
        dec = math.asin(math.sin(e) * math.sin(math.radians(lam)))
        ad = math.degrees(math.asin(max(-1.0, min(1.0, tan_phi * math.tan(dec)))))
        return 90.0 + ad, 90.0 - ad  # diurnal, nocturnal

    def solve(offset) -> float:
        lam = _ecliptic_from_ra(ramc + offset(90.0, 90.0), obliquity)
        for _ in range(100):
            sda, sna = semi_arcs(lam)
            new = _ecliptic_from_ra(ramc + offset(sda, sna), obliquity)
            if abs((new - lam + 180.0) % 360.0 - 180.0) < 1e-10:
                return new
            lam = new
        raise ArithmeticError("Placidus iteration did not converge")

    c11 = solve(lambda sda, sna: sda / 3.0)
    c12 = solve(lambda sda, sna: 2.0 * sda / 3.0)
    c2 = solve(lambda sda, sna: sda + sna / 3.0)
    c3 = solve(lambda sda, sna: sda + 2.0 * sna / 3.0)
    asc = ascendant(ramc, obliquity, latitude)
    mc = midheaven(ramc, obliquity)
    first = [asc, c2, c3, _norm(mc + 180.0), _norm(c11 + 180.0), _norm(c12 + 180.0)]
    return first + [_norm(c + 180.0) for c in first]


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
