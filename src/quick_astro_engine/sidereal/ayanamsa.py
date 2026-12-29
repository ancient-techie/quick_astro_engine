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
Anchors and sources: docs/research/02_ayanamsa_panchangam_houses.md sec. 1.
Star-based models (True Chitra, True Pushya) are evaluated in chart/ayanamsa.py.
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
    LAHIRI_ICRC = "lahiri_icrc"
    LAHIRI_1940 = "lahiri_1940"
    RAMAN = "raman"
    KP_OLD = "kp_old"
    YUKTESHWAR = "yukteshwar"
    FAGAN_BRADLEY = "fagan_bradley"
    # Star-based: evaluated with the ephemeris (chart/ayanamsa.py).
    TRUE_CHITRA = "true_chitra"
    TRUE_PUSHYA = "true_pushya"


def dms(d: int, m: int, s: float) -> float:
    return d + m / 60.0 + s / 3600.0


# (T) Each model is stored as its MEAN value at J2000.0 TT and propagated with
# the IAU 2006 p_A above ("J2000 anchor" method, docs/research/02 sec. 1.2).
# The anchors equal the models' historical definitions carried to J2000; they
# reproduce Swiss Ephemeris to <= 0.002 arcsec over 1700-2300.
# Lahiri's anchor matches the Indian Astronomical Ephemeris 2019 (p. 429):
# mean ayanamsa 2000 Jan 1 12h TT = 23 deg 51' 25.53".
_SE_DOC = "Swiss Ephemeris documentation sec. 2.8 and Appendix E"
MODELS: dict[Ayanamsa, AyanamsaModel] = {
    Ayanamsa.LAHIRI: AyanamsaModel(
        "lahiri",
        "Lahiri / Chitrapaksha (IAE, 23 deg 15' 00.658\" on 1956-03-21)",
        J2000,
        dms(23, 51, 25.5324),
        "Calendar Reform Committee 1955; Indian Astronomical Ephemeris (1985 revision, 2019 p. 429)",
    ),
    Ayanamsa.LAHIRI_ICRC: AyanamsaModel(
        "lahiri_icrc",
        "Lahiri ICRC original (23 deg 15' 00.0\" on 1956-03-21)",
        J2000,
        dms(23, 51, 24.4404),
        "Calendar Reform Committee 1955; " + _SE_DOC,
    ),
    Ayanamsa.LAHIRI_1940: AyanamsaModel(
        "lahiri_1940",
        "Lahiri 1940 (Panchanga Darpan, 22 deg 26' 45.50\" at J1900)",
        J2000,
        dms(23, 50, 32.3636),
        _SE_DOC,
    ),
    Ayanamsa.RAMAN: AyanamsaModel(
        "raman",
        "B.V. Raman",
        J2000,
        dms(22, 24, 38.8476),
        "B.V. Raman, Hindu Predictive Astrology; " + _SE_DOC,
    ),
    Ayanamsa.KP_OLD: AyanamsaModel(
        "kp_old",
        "Krishnamurti (KP Reader 1 table)",
        J2000,
        dms(23, 45, 36.8640),
        "K.S. Krishnamurti, KP Reader 1; " + _SE_DOC,
    ),
    Ayanamsa.YUKTESHWAR: AyanamsaModel(
        "yukteshwar",
        "Sri Yukteshwar (as implemented by Swiss Ephemeris)",
        J2000,
        dms(22, 28, 43.6908),
        "The Holy Science (1894); " + _SE_DOC,
    ),
    Ayanamsa.FAGAN_BRADLEY: AyanamsaModel(
        "fagan_bradley",
        "Fagan/Bradley (Western sidereal)",
        J2000,
        dms(24, 44, 25.0799),
        "Fagan & Bradley, SVP 335 deg 57' 28.64\" at 1950.0; " + _SE_DOC,
    ),
}


def tropical_to_sidereal(tropical_deg: float, ayanamsa_deg: float) -> float:
    return (tropical_deg - ayanamsa_deg) % 360.0
