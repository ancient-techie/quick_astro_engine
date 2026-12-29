"""Mean longitudes for Cheshta Bala and the Surya Siddhanta ahargana.

Two sources, selected by :class:`~.settings.MeanElements`:

* **MODERN** (A, default): mean heliocentric longitudes referred to the mean
  equinox of date, from Meeus, *Astronomical Algorithms*, 2nd ed. (1998),
  Table 31.A, which tabulates the VSOP87-based mean elements of Simon,
  Bretagnon, Chapront et al. (1994), A&A 282, 663.  Polynomial in Julian
  centuries ``T`` from J2000.0 (TT).  The mean geocentric Sun is the Earth's
  mean heliocentric longitude + 180 deg.  These are tropical, so they are
  combined with the chart's *tropical* true longitudes.  Nutation and
  aberration in the apparent true longitudes (< 40") are ignored: < 0.004
  virupa.  ``tests/test_strength_cheshta.py`` checks the transcription
  against Simon et al.'s J2000 constants plus the IAU 2006 precession.

* **SURYA_SIDDHANTA** (T): mean motions from the revolutions per Mahayuga of
  Surya Siddhanta 1.29-34 and the civil days per Mahayuga of 1.37 (Burgess
  1860), with no bija correction.  The SS mean planets are all at 0 deg at the
  start of the Kali Yuga (each revolution count x 0.75 is an integer, see
  :data:`SS_AHARGANA_AT_KALI`), i.e. midnight at Ujjain beginning Friday
  18 Feb 3102 BCE (Julian).  They are sidereal in the SS frame and are
  combined with the chart's sidereal true longitudes, as Raman does.

The **ahargana** (count of civil days) also gives the lords of the year and
month for Abda and Masa Bala (R4 §1.3): see :func:`ss_ahargana`.
"""

from __future__ import annotations

from ..constants import Body

J2000 = 2451545.0
DAYS_PER_CENTURY = 36525.0

#: (A) Meeus (1998) Table 31.A, mean longitude L (deg) referred to the mean
#: equinox of date: (L0, L1, L2, L3) with L = L0 + L1 T + L2 T^2 + L3 T^3.
#: Key ``Body.SUN`` holds the Earth's heliocentric values (geocentric mean Sun
#: = Earth + 180).  The T^2/T^3 terms contribute < 0.003 deg over 1800-2200.
MODERN_MEAN_LONGITUDE: dict[Body, tuple[float, float, float, float]] = {
    Body.MERCURY: (252.250906, 149474.0722491, 0.00030350, 0.000000018),
    Body.VENUS: (181.979801, 58519.2130302, 0.00031014, 0.000000015),
    Body.SUN: (100.466457, 36000.7698278, 0.00030322, 0.000000020),  # Earth
    Body.MARS: (355.433275, 19141.6964746, 0.00031097, -0.000000015),
    Body.JUPITER: (34.351484, 3036.3027889, 0.00022374, 0.000000025),
    Body.SATURN: (50.077471, 1223.5110141, 0.00051952, -0.000000003),
}

#: (T) Surya Siddhanta 1.29-34 (Burgess 1860): sidereal revolutions in a
#: Mahayuga of 4,320,000 years.  Mercury's and Venus's figures are their
#: sighrochcha (heliocentric) revolutions.
SS_REVOLUTIONS: dict[Body, int] = {
    Body.SUN: 4_320_000,
    Body.MOON: 57_753_336,
    Body.MARS: 2_296_832,
    Body.MERCURY: 17_937_060,
    Body.JUPITER: 364_220,
    Body.VENUS: 7_022_376,
    Body.SATURN: 146_568,
}
#: (T) Civil (savana) days in a Mahayuga, Surya Siddhanta 1.37.
SS_CIVIL_DAYS_PER_MAHAYUGA = 1_577_917_828
SS_YEARS_PER_MAHAYUGA = 4_320_000
#: (T) Years elapsed from the start of planetary motion (after the creation
#: period of 47,400 divine years, SS 1.24) to the start of the Kali Yuga,
#: from SS 1.45-47: 6 Manus x 71 Mahayugas + 7 sandhis of 1,728,000 years +
#: 27 Mahayugas + Krita (1,728,000) + Treta (1,296,000) + Dvapara (864,000)
#: - 17,064,000 = 1,955,880,000 years.
SS_YEARS_TO_KALI = 1_955_880_000
#: (M) Ahargana at the start of the Kali Yuga = 1,955,880,000 / 4,320,000 =
#: 452.75 Mahayugas x 1,577,917,828 days (an integer).
SS_AHARGANA_AT_KALI = SS_YEARS_TO_KALI * SS_CIVIL_DAYS_PER_MAHAYUGA // SS_YEARS_PER_MAHAYUGA
#: (A/T) Julian Day Number (noon-based) of the civil day 18 Feb 3102 BCE
#: (Julian), the first day of the Kali Yuga, a Friday.
KALI_EPOCH_JDN = 588466
#: (T) SS prime meridian: Ujjain/Lanka, 75 deg 46 min E (SS 1.62).  The Kali
#: epoch is local midnight there: JD(UT) 588465.5 - 75.7667/360.
UJJAIN_LONGITUDE_DEG = 75.0 + 46.0 / 60.0
KALI_EPOCH_JD_UT = 588465.5 - UJJAIN_LONGITUDE_DEG / 360.0


def modern_mean_longitude(body: Body, jd_tt: float) -> float:
    """(A) Mean heliocentric longitude (tropical, mean equinox of date), deg.

    For ``Body.SUN`` this is the *geocentric* mean Sun (Earth + 180 deg).
    """
    try:
        l0, l1, l2, l3 = MODERN_MEAN_LONGITUDE[body]
    except KeyError:
        raise ValueError(f"no modern mean longitude for {body.value}") from None
    t = (jd_tt - J2000) / DAYS_PER_CENTURY
    lon = l0 + t * (l1 + t * (l2 + t * l3))
    if body is Body.SUN:
        lon += 180.0
    return lon % 360.0


def modern_mean_daily_motion(body: Body) -> float:
    """(A) Mean daily motion in deg/day (linear term / 36525).

    For Mercury and Venus the *geocentric* mean motion equals the Sun's, so
    callers that need geocentric rates should use ``Body.SUN`` for them.
    """
    return MODERN_MEAN_LONGITUDE[body][1] / DAYS_PER_CENTURY


def ss_mean_longitude(body: Body, jd_ut: float) -> float:
    """(T) Surya Siddhanta mean (sidereal, SS frame) longitude in degrees.

    ``revolutions * days_since_kali / civil_days`` modulo 1, x 360.  The
    integer part of the day count is handled exactly so the result does not
    lose precision over 5000 years.
    """
    try:
        revs = SS_REVOLUTIONS[body]
    except KeyError:
        raise ValueError(f"no Surya Siddhanta mean motion for {body.value}") from None
    days = jd_ut - KALI_EPOCH_JD_UT
    whole = int(days // 1)
    frac = days - whole
    c = SS_CIVIL_DAYS_PER_MAHAYUGA
    turns = (revs * whole) % c / c + revs * frac / c
    return (turns % 1.0) * 360.0


def ss_ahargana(jdn: int) -> int:
    """(T) Surya Siddhanta ahargana (civil days since the start of planetary
    motion) of the civil day with Julian Day Number ``jdn``.

    Day 0 is a Sunday (SS 1.51-52: weekday lords are counted from the Sun), so
    ``ss_ahargana(jdn) % 7`` is the weekday with 0 = Sunday; at the Kali epoch
    this gives Friday, matching the historical weekday (a consistency check of
    :data:`SS_AHARGANA_AT_KALI`).
    """
    return SS_AHARGANA_AT_KALI + (jdn - KALI_EPOCH_JDN)


def abda_weekday(ahargana: int) -> int:
    """(T) Weekday (0 = Sunday) of the first day of the current 360-day year.

    SS 1.51-52 / R4 §1.3: the year lord is the weekday lord of day
    ``360 * floor(A / 360)``; each 360-day year advances the weekday by 3.
    """
    return (360 * (ahargana // 360)) % 7


def masa_weekday(ahargana: int) -> int:
    """(T) Weekday (0 = Sunday) of the first day of the current 30-day month.

    Each 30-day month advances the weekday by 2 (R4 §1.3).
    """
    return (30 * (ahargana // 30)) % 7
