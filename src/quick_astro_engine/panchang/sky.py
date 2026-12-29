"""Memoised Sun/Moon state for one Panchangam computation (A/M).

All five limbs, the sankranti and the lunar month are functions of three
numbers at an instant: the apparent tropical longitudes of the Sun and the
Moon and the true ayanamsa.  :class:`Sky` evaluates them once per instant
and caches the result, so the grid samples shared by the tithi, karana,
nakshatra and yoga searches cost one ephemeris call each.

Sidereal longitude = apparent tropical longitude (true equinox of date)
- true ayanamsa (mean ayanamsa + nutation in longitude); see
:mod:`quick_astro_engine.sidereal.ayanamsa`.
"""

from __future__ import annotations

from datetime import datetime

from ..astronomy.backend import AstronomyBackend
from ..chart.ayanamsa import resolve
from ..constants import Body
from ..sidereal.ayanamsa import Ayanamsa


class Sky:
    """Cached Sun/Moon longitudes and ayanamsa for one backend and ayanamsa model."""

    def __init__(self, backend: AstronomyBackend, ayanamsa: Ayanamsa) -> None:
        self.backend = backend
        self.model = resolve(ayanamsa, backend)  # type: ignore[arg-type]
        self._cache: dict[datetime, tuple[float, float, float]] = {}
        self.evaluations = 0

    def state(self, moment: datetime) -> tuple[float, float, float]:
        """(sun tropical, moon tropical, true ayanamsa) in degrees."""
        hit = self._cache.get(moment)
        if hit is not None:
            return hit
        self.evaluations += 1
        sun = self.backend.body(moment, Body.SUN).longitude
        moon = self.backend.body(moment, Body.MOON).longitude
        eo = self.backend.earth_orientation(moment)
        aya = self.model.true(eo.jd_tt, eo.nutation_longitude)
        value = (sun, moon, aya)
        self._cache[moment] = value
        return value

    # Angle functions (degrees).  Each is an angle of time for the event search.

    def elongation(self, moment: datetime) -> float:
        """(M) Moon - Sun, [0, 360): tithi and karana.  Ayanamsa-independent."""
        sun, moon, _ = self.state(moment)
        return (moon - sun) % 360.0

    def moon_sidereal(self, moment: datetime) -> float:
        """(M) Sidereal Moon: nakshatra, pada, Moon sign."""
        _, moon, aya = self.state(moment)
        return (moon - aya) % 360.0

    def sun_sidereal(self, moment: datetime) -> float:
        """(M) Sidereal Sun: solar month (sankranti)."""
        sun, _, aya = self.state(moment)
        return (sun - aya) % 360.0

    def sun_tropical(self, moment: datetime) -> float:
        sun, _, _ = self.state(moment)
        return sun % 360.0

    def yoga_sum(self, moment: datetime) -> float:
        """(M) Sidereal Sun + sidereal Moon, [0, 360): nitya yoga (2 x ayanamsa enters)."""
        sun, moon, aya = self.state(moment)
        return (sun + moon - 2.0 * aya) % 360.0
