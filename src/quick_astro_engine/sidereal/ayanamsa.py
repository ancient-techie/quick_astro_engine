"""Ayanamsa models and tropical-to-sidereal conversion.

(A) The ayanamsa is the angle between the tropical zero point (vernal
equinox of date) and a sidereal zero point fixed to the stars.
(T) Where that sidereal zero point sits is a convention: each model fixes it
by a reference value at a reference epoch.

(M) For an epoch-defined model the *mean* ayanamsa grows with the general
precession in longitude p_A:

    ayanamsa_mean(t) = A0 + p_A(t) - p_A(t0)

with p_A from the IAU 2006 precession (Capitaine, Wallace & Chapront 2003,
A&A 412, 567; IERS Conventions 2010 eq. 5.39).  The *true* ayanamsa adds the
nutation in longitude, so that

    sidereal longitude = apparent tropical longitude (true equinox) - true ayanamsa
                       = mean-equinox longitude - mean ayanamsa.

This is the convention used by Swiss Ephemeris and Jagannatha Hora.
Reference values are documented in docs/research and cross-checked in tests.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

J2000 = 2451545.0


def general_precession_arcsec(jd_tt: float) -> float:
    """IAU 2006 general precession in longitude p_A since J2000, arcseconds."""
    t = (jd_tt - J2000) / 36525.0
    return (
        5028.796195 * t
        + 1.1054348 * t**2
        + 0.00007964 * t**3
        - 0.000023857 * t**4
        - 0.0000000383 * t**5
    )


@dataclass(frozen=True, slots=True)
class AyanamsaModel:
    """An epoch-defined ayanamsa: mean value ``value_deg`` at ``epoch_jd_tt``."""

    key: str
    name: str
    epoch_jd_tt: float
    value_deg: float  # MEAN ayanamsa at the epoch (nutation removed)
    source: str

    def mean(self, jd_tt: float) -> float:
        dp = general_precession_arcsec(jd_tt) - general_precession_arcsec(self.epoch_jd_tt)
        return self.value_deg + dp / 3600.0

    def true(self, jd_tt: float, nutation_longitude_deg: float) -> float:
        return self.mean(jd_tt) + nutation_longitude_deg


class Ayanamsa(str, Enum):
    LAHIRI = "lahiri"


# (T) Lahiri / Chitrapaksha as adopted by the Indian Calendar Reform
# Committee (1955): 23 deg 15' 00.658" on 1956 March 21, 0h TT (JD 2435553.5).
# That published figure includes nutation (16.77" at the epoch), so the
# mean value is 23.250182778 - 0.004658035 deg, exactly as Swiss Ephemeris
# stores it (sweph.h / swephlib.c ayanamsa table, SE_SIDM_LAHIRI).
MODELS: dict[Ayanamsa, AyanamsaModel] = {
    Ayanamsa.LAHIRI: AyanamsaModel(
        key="lahiri",
        name="Lahiri (Chitrapaksha, ICRC 1956)",
        epoch_jd_tt=2435553.5,
        value_deg=23.250182778 - 0.004658035,
        source="Report of the Calendar Reform Committee (1955); Swiss Ephemeris SE_SIDM_LAHIRI",
    ),
}


def tropical_to_sidereal(tropical_deg: float, ayanamsa_deg: float) -> float:
    return (tropical_deg - ayanamsa_deg) % 360.0
