"""Exact division arithmetic for vargas (M).

Every division is half-open ``[a, b)`` (research note
docs/research/03_vargas_dasha_dignity.md §1.1, "Boundary rule").  The part
index is computed in exact rational arithmetic (:class:`fractions.Fraction`
of the binary float, multiplying before dividing), so ``floor(d * n / 30)``
never suffers float noise.

Edges such as ``30/7`` or ``10/3`` deg are not representable as floats.  A
float that lies within :data:`EDGE_SNAP_DEG` of an exact edge ``30*m/n`` is
treated as lying *on* that edge, i.e. at the start of part ``m``.  The
tolerance (1e-9 deg = 3.6 micro-arcseconds) is far below any astronomical
precision but well above double-precision rounding of longitudes < 360 deg
(~6e-14 deg), so ``float(30*m/n)`` and values computed as ``30*m/n + 30*s``
land in part ``m`` deterministically.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from fractions import Fraction

#: (M) Snap tolerance in degrees for exact division edges (3.6 micro-arcseconds).
EDGE_SNAP_DEG = 1e-9

_SNAP = Fraction(EDGE_SNAP_DEG)
_THIRTY = Fraction(30)
_BELOW_30 = math.nextafter(30.0, 0.0)


def _check_degree(degree_in_sign: float) -> Fraction:
    if not (-EDGE_SNAP_DEG <= degree_in_sign < 30.0):
        raise ValueError(f"degree in sign must be in [0, 30), got {degree_in_sign}")
    return max(Fraction(degree_in_sign), Fraction(0))


def equal_part(degree_in_sign: float, n: int) -> tuple[int, Fraction]:
    """(M) Index ``k`` (0..n-1) of the 30/n-degree part, and the exact fraction
    of that part already traversed (``0 <= f < 1``)."""
    if n < 1:
        raise ValueError("division must be >= 1")
    d = _check_degree(degree_in_sign)
    x = d * n / _THIRTY
    m = round(x)
    if abs(x - m) * _THIRTY / n <= _SNAP:
        k, frac = int(m), Fraction(0)
    else:
        k = math.floor(x)
        frac = x - k
    if k >= n:  # within the snap tolerance of 30 deg: stay in the last part
        k = n - 1
        frac = min(x - k, Fraction(1) - Fraction(1, 10**15))
    return k, frac


def unequal_part(degree_in_sign: float, edges: Sequence[float]) -> int:
    """(M) Index of the half-open interval ``[edges[i], edges[i+1])`` holding the degree.

    ``edges`` must start at 0 and end at 30.  The same snap rule applies.
    """
    d = _check_degree(degree_in_sign)
    k = 0
    for i in range(1, len(edges) - 1):
        if d >= Fraction(edges[i]) - _SNAP:
            k = i
    return k


def degree_in_part(frac: Fraction) -> float:
    """(M) Longitude inside the varga sign, ``30 * frac``, clamped below 30."""
    v = float(frac * _THIRTY)
    return min(v, _BELOW_30)
