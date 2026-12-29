"""Lunar nodes (Rahu = ascending node, Ketu = Rahu + 180 deg).

(A) The nodes are where the Moon's orbit crosses the ecliptic.
(M) Two standard definitions:

* Mean node: smooth polynomial for the mean longitude of the ascending node,
  referred to the mean equinox of date.  Coefficients from Chapront,
  Chapront-Touze & Francou (1998), as given in Meeus, *Astronomical
  Algorithms*, 2nd ed., eq. 47.7.
* True (osculating) node: node of the instantaneous Keplerian orbit
  computed from the Moon's geocentric position and velocity.

(T) Which one Rahu/Ketu use is a convention; it is a setting, not a fact.
"""

from __future__ import annotations

import math

J2000 = 2451545.0


def mean_node_longitude(jd_tt: float) -> float:
    """Mean ascending node, mean equinox of date, degrees in [0, 360)."""
    t = (jd_tt - J2000) / 36525.0
    omega = 125.0445479 - 1934.1362891 * t + 0.0020754 * t**2 + t**3 / 467441.0 - t**4 / 60616000.0
    return omega % 360.0


def true_node_from_state(
    position: tuple[float, float, float] | list[float],
    velocity: tuple[float, float, float] | list[float],
) -> float:
    """Osculating ascending node from a geocentric ecliptic state vector.

    The orbit normal is h = r x v; the ascending node lies along z x h,
    so its longitude is atan2(h_x, -h_y).
    """
    x, y, z = (float(c) for c in position)
    vx, vy, vz = (float(c) for c in velocity)
    hx = y * vz - z * vy
    hy = z * vx - x * vz
    return math.degrees(math.atan2(hx, -hy)) % 360.0
