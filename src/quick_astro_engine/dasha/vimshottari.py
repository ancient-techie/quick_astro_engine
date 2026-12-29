"""Vimshottari dasha (120-year cycle of nine lords).

Rules (R3 section 2; BPHS 46.12-16; PVR ch. 16):

* (M) janma nakshatra ``n = floor(L * 27 / 360)`` of the Moon's sidereal
  longitude ``L``; lord = ``VIMSHOTTARI_ORDER[n mod 9]``.
* (M) fraction traversed ``f = L * 27 / 360 - n``; balance at birth
  ``= years[lord] x (1 - f)``; the first mahadasha notionally began
  ``years[lord] x f`` dasha years before birth, so every boundary lies on the
  full-cycle grid.
* (M) sub-periods: parent length x child years / 120, starting from the
  parent's lord in Vimshottari order (to 5 levels by default).
* (T) year length: :class:`~quick_astro_engine.dasha.base.YearLength`,
  default 365.25 days.

All arithmetic is exact (``fractions.Fraction``) from the float Moon
longitude; see :mod:`quick_astro_engine.dasha.base`.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from types import MappingProxyType

from ..chart.rasi import RasiChart
from ..constants import NAKSHATRA_SPAN_DEG, Body
from .base import DashaSettings, DashaSystem, DashaTimeline, StartingPoint, dasha_timeline
from .parameters import VIMSHOTTARI_PARAMETERS


class VimshottariSystem(DashaSystem):
    """(T) Vimshottari parameters and starting rule (BPHS 46.12-16)."""

    name = "vimshottari"
    sequence: tuple[Body, ...] = VIMSHOTTARI_PARAMETERS.sequence
    years: Mapping[Body, Fraction] = MappingProxyType(
        {b: Fraction(y) for b, y in VIMSHOTTARI_PARAMETERS.years.items()}
    )

    def starting_point(self, moon_longitude: Fraction) -> StartingPoint:
        """(M) Lord of the Moon's nakshatra and the exact fraction traversed.

        Multiply before dividing (CONTRIBUTING): ``x = L * 27 / 360`` in exact
        rational arithmetic, so a Moon exactly on a nakshatra boundary starts
        the new nakshatra with its full period.
        """
        x = (Fraction(moon_longitude) % 360) * 27 / 360
        nak = math.floor(x)
        return StartingPoint(
            lord=self.sequence[nak % 9],
            fraction_elapsed=x - nak,
            nakshatra_index=nak,
        )


#: The Vimshottari system instance used by :func:`vimshottari`.
VIMSHOTTARI = VimshottariSystem()


def vimshottari_from_moon(
    moon_sidereal_longitude: float | Fraction,
    birth_utc: datetime,
    settings: DashaSettings | None = None,
) -> DashaTimeline:
    """(M/T) Vimshottari timeline from a sidereal Moon longitude and a UTC instant.

    Pure function (no ephemeris); useful for tests and for longitudes from
    another source.  ``birth_utc`` must be timezone-aware.
    """
    return dasha_timeline(VIMSHOTTARI, moon_sidereal_longitude, birth_utc, settings)


def vimshottari(chart: RasiChart, settings: DashaSettings | None = None) -> DashaTimeline:
    """(M/T) Vimshottari timeline for a :class:`RasiChart`.

    Uses ``chart.grahas[Body.MOON].sidereal.longitude`` (so the chart's
    ayanamsa and ephemeris apply) and ``chart.moment_utc``.  The result
    records both the dasha settings and the chart settings and ephemeris.
    """
    moon = chart.grahas[Body.MOON].sidereal
    return dasha_timeline(
        VIMSHOTTARI,
        moon.longitude,
        chart.moment_utc,
        settings,
        chart_settings=chart.settings,
        ephemeris=chart.ephemeris,
    )


@dataclass(frozen=True, slots=True)
class DashaSensitivity:
    """(M) How the Vimshottari boundaries respond to small input errors.

    Every boundary is ``t_birth - Y * years[lord] * f + const`` (Y = days per
    dasha year), so all of them move together:

    * ``days_per_birth_minute`` = ``(1 - Y * years[lord] * v / span) / 1440``
      days per minute of later birth time (``v`` Moon speed, deg/day;
      ``span`` = 13 deg 20 min).  Negative: a later birth moves the
      boundaries earlier.  R3 section 2.5 gives about 5.0 days for a Venus
      birth at mean Moon speed.
    * ``days_per_moon_arcminute`` = ``-Y * years[lord] / (span * 60)`` days
      per arcminute added to the Moon (e.g. an ayanamsa smaller by 1 arcmin);
      about -9.1 days for Venus (R3 section 2.5).
    * ``minutes_to_previous_lord`` / ``minutes_to_next_lord``: how much
      earlier / later the birth would have to be for the Moon to change
      nakshatra (and so the birth lord).  The derivatives above are only
      valid inside that window.
    """

    birth_lord: Body
    moon_speed_deg_per_day: float
    days_per_birth_minute: float
    days_per_moon_arcminute: float
    minutes_to_previous_lord: float
    minutes_to_next_lord: float


def vimshottari_sensitivity(
    chart: RasiChart, settings: DashaSettings | None = None
) -> DashaSensitivity:
    """(M) Boundary sensitivity for a chart, from the Moon's speed. See :class:`DashaSensitivity`."""
    settings = settings or DashaSettings()
    moon = chart.grahas[Body.MOON]
    return sensitivity_from_moon(moon.sidereal.longitude, moon.speed, settings)


def sensitivity_from_moon(
    moon_sidereal_longitude: float | Fraction,
    moon_speed_deg_per_day: float,
    settings: DashaSettings | None = None,
) -> DashaSensitivity:
    """(M) Pure form of :func:`vimshottari_sensitivity`."""
    settings = settings or DashaSettings()
    if moon_speed_deg_per_day <= 0:
        raise ValueError("the Moon's geocentric speed is always positive")
    sp = VIMSHOTTARI.starting_point(Fraction(moon_sidereal_longitude))
    y = float(settings.year_days)
    lord_years = float(VIMSHOTTARI.years[sp.lord])
    span = NAKSHATRA_SPAN_DEG
    v = moon_speed_deg_per_day
    f = float(sp.fraction_elapsed)
    return DashaSensitivity(
        birth_lord=sp.lord,
        moon_speed_deg_per_day=v,
        days_per_birth_minute=(1.0 - y * lord_years * v / span) / 1440.0,
        days_per_moon_arcminute=-y * lord_years / (span * 60.0),
        minutes_to_previous_lord=f * span / v * 1440.0,
        minutes_to_next_lord=(1.0 - f) * span / v * 1440.0,
    )
