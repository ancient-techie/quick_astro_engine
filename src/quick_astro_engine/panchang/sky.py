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

import math
import threading
from datetime import datetime
from typing import ClassVar

import numpy as np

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


class InterpolatedSky(Sky):
    """(M) :class:`Sky` served from cached, evenly spaced samples.

    A Panchangam's searches ask for the Sun and Moon at a hundred or more
    instants, one ephemeris call each.  This evaluates them a block at a time
    (:data:`BLOCK_SAMPLES` instants :data:`STEP_DAYS` apart, one vectorised
    call per block) and answers any instant inside with the cubic Hermite
    through the two samples around it, each slope a five-point central
    difference of the samples.  Blocks are kept per kernel and ayanamsa, so
    consecutive days (a calendar, a muhurta search) share them.

    Against :class:`Sky` (tests/test_batch.py): every field of a
    Panchangam identical, every instant within 0.03 s (the searches' own
    tolerance is of that order).  Needs a backend
    with the batch API (``bodies_at``); :func:`~.core.panchangam` falls back
    to :class:`Sky` for any other.
    """

    STEP_DAYS = 1.0 / 48.0
    BLOCK_SAMPLES = 96
    _BLOCKS: ClassVar[dict] = {}
    _ORDER: ClassVar[list] = []
    _MAX_BLOCKS = 4000
    _LOCK = threading.Lock()

    def __init__(self, backend: AstronomyBackend, ayanamsa: Ayanamsa) -> None:
        super().__init__(backend, ayanamsa)
        self._key = (
            str(getattr(backend, "ephemeris_path", backend)),
            getattr(self.model, "key", ayanamsa),
        )

    def _block(self, k: int):
        key = (*self._key, k)
        hit = self._BLOCKS.get(key)
        if hit is not None:
            return hit
        be = self.backend
        span = self.STEP_DAYS * self.BLOCK_SAMPLES
        jd0 = 2451545.0 + k * span
        utc_jd = jd0 + self.STEP_DAYS * np.arange(-2, self.BLOCK_SAMPLES + 3)
        jd_tt = be.jd_tt_from_utc_jd(utc_jd)
        eo = be.earth_orientation_at(jd_tt)
        try:
            aya = np.asarray(self.model.true(eo.jd_tt, eo.nutation_longitude), dtype=float)
        except TypeError:  # an evaluator that takes one instant at a time
            aya = np.array(
                [
                    self.model.true(float(j), float(n))
                    for j, n in zip(eo.jd_tt, eo.nutation_longitude)
                ]
            )
        rows = []
        for series in (
            be.bodies_at(jd_tt, Body.SUN).longitude,
            be.bodies_at(jd_tt, Body.MOON).longitude,
            aya,
        ):
            y = np.degrees(np.unwrap(np.radians(np.asarray(series, dtype=float))))
            slope = (y[:-4] - 8.0 * y[1:-3] + 8.0 * y[3:-1] - y[4:]) / (12.0 * self.STEP_DAYS)
            rows.append((y[2:-2], slope))
        block = (jd0, rows)
        with self._LOCK:
            if key not in self._BLOCKS:
                self._BLOCKS[key] = block
                self._ORDER.append(key)
                while len(self._ORDER) > self._MAX_BLOCKS:
                    self._BLOCKS.pop(self._ORDER.pop(0), None)
        return block

    def state(self, moment: datetime) -> tuple[float, float, float]:
        hit = self._cache.get(moment)
        if hit is not None:
            return hit
        self.evaluations += 1
        jd = self.backend.utc_jd(moment)
        span = self.STEP_DAYS * self.BLOCK_SAMPLES
        jd0, rows = self._block(math.floor((jd - 2451545.0) / span))
        i = min(int((jd - jd0) // self.STEP_DAYS), self.BLOCK_SAMPLES - 1)
        u = (jd - (jd0 + i * self.STEP_DAYS)) / self.STEP_DAYS
        u2, u3 = u * u, u * u * u
        h00, h10, h01, h11 = 2 * u3 - 3 * u2 + 1, u3 - 2 * u2 + u, -2 * u3 + 3 * u2, u3 - u2
        out = []
        for y, m in rows:
            v = (
                h00 * y[i]
                + h10 * m[i] * self.STEP_DAYS
                + h01 * y[i + 1]
                + h11 * m[i + 1] * self.STEP_DAYS
            )
            out.append(float(v))
        value = (out[0] % 360.0, out[1] % 360.0, out[2])
        self._cache[moment] = value
        return value
