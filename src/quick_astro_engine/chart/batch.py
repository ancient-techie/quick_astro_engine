"""Sidereal positions for many instants at once (A/M).

:func:`~quick_astro_engine.chart.rasi.rasi_chart` answers for one instant;
a transit timeline, a sky animation or a search over decades asks for
thousands, and one chart per instant spends nearly all its time on the same
Skyfield set-up.  These functions take an array of instants and make one
vectorised backend call per body, with the same ayanamsa and node settings
as a chart, so element *i* equals the chart's value for instant *i*
(to a few milliarcseconds, see
:meth:`~quick_astro_engine.astronomy.skyfield_backend.SkyfieldBackend._times_tt`).

Instants are *civil* Julian Dates (``SkyfieldBackend.utc_jd`` of an aware
UTC datetime): the UTC calendar as a day count, read as UT1 before 1972 as
everywhere else in the engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from ..astronomy import houses
from ..astronomy.skyfield_backend import SkyfieldBackend, get_backend
from ..constants import NAVAGRAHA, Body
from ..settings import NodeType, Settings
from .ayanamsa import resolve


@dataclass(frozen=True, slots=True)
class SiderealArrays:
    """Sidereal longitude (deg, [0, 360)) and its daily rate, per instant."""

    longitude: Any  # numpy.ndarray
    speed: Any


def _true_ayanamsa(model, eo) -> np.ndarray:
    try:
        return np.asarray(model.true(eo.jd_tt, eo.nutation_longitude), dtype=float)
    except TypeError:  # an evaluator that takes one instant at a time (star-based)
        return np.array(
            [model.true(float(j), float(n)) for j, n in zip(eo.jd_tt, eo.nutation_longitude)]
        )


def sidereal_positions(
    utc_jd,
    bodies: tuple[Body, ...] = NAVAGRAHA,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
) -> dict[Body, SiderealArrays]:
    """(A/M) ``{body: SiderealArrays}`` at an array of civil Julian Dates.

    Rahu is the node ``settings.node_type`` names; Ketu is Rahu + 180 deg at
    Rahu's rate.  Speeds are the backend's tropical rates, as in a chart.
    """
    settings = settings or Settings()
    be = backend or get_backend()
    jd_tt = be.jd_tt_from_utc_jd(utc_jd)
    eo = be.earth_orientation_at(jd_tt)
    ayan = _true_ayanamsa(resolve(settings.ayanamsa, be), eo)
    out: dict[Body, SiderealArrays] = {}
    node = None
    for body in bodies:
        if body in (Body.RAHU, Body.KETU):
            if node is None:
                node = be.lunar_nodes_at(jd_tt, settings.node_type is NodeType.TRUE)
            shift = 180.0 if body is Body.KETU else 0.0
            lon, rate = node.longitude + shift, node.longitude_speed
        else:
            pos = be.bodies_at(jd_tt, body)
            lon, rate = pos.longitude, pos.longitude_speed
        out[body] = SiderealArrays((lon - ayan) % 360.0, np.asarray(rate, dtype=float))
    return out


def ascendants(
    utc_jd,
    latitude: float,
    longitude: float,
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
) -> np.ndarray:
    """(A/M) Sidereal Lagna (deg) at an array of civil Julian Dates for one
    place - the chart's own formula fed the vectorised sidereal time."""
    settings = settings or Settings()
    be = backend or get_backend()
    eo = be.earth_orientation_at(be.jd_tt_from_utc_jd(utc_jd))
    ayan = _true_ayanamsa(resolve(settings.ayanamsa, be), eo)
    out = np.empty(len(eo.jd_tt))
    for i in range(len(out)):
        ramc = houses.ramc_degrees(float(eo.gast_hours[i]), longitude)
        out[i] = (houses.ascendant(ramc, float(eo.true_obliquity[i]), latitude) - ayan[i]) % 360.0
    return out


def heliocentric_positions(
    utc_jd,
    bodies: tuple[Body, ...] = (Body.MERCURY, Body.VENUS, Body.MARS, Body.JUPITER, Body.SATURN),
    settings: Settings | None = None,
    backend: SkyfieldBackend | None = None,
):
    """(A/M) ``{body: EclipticArrays}`` seen from the Sun, with the
    longitude made sidereal by the settings' true ayanamsa."""
    settings = settings or Settings()
    be = backend or get_backend()
    jd_tt = be.jd_tt_from_utc_jd(utc_jd)
    eo = be.earth_orientation_at(jd_tt)
    ayan = _true_ayanamsa(resolve(settings.ayanamsa, be), eo)
    out = {}
    for body in bodies:
        h = be.heliocentric_at(jd_tt, body)
        out[body] = type(h)(
            (h.longitude - ayan) % 360.0,
            h.latitude,
            h.distance_au,
            h.longitude_speed,
            h.latitude_speed,
            h.distance_speed_au,
        )
    return out
