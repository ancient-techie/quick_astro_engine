"""Resolve an ayanamsa setting to something that can be evaluated.

Epoch-defined models (:data:`quick_astro_engine.sidereal.ayanamsa.MODELS`)
are pure maths.  Star-based models need the star's position, so they are
evaluated here, where the ephemeris backend is available:

    true ayanamsa = longitude of the star (true equinox of date) - anchor

(T) True Chitrapaksha fixes Spica at 180 deg; True Pushya (P.V.R. Narasimha
Rao) fixes delta Cancri at 106 deg.  docs/research/02 sec. 1.

A user can also pass any :class:`AyanamsaModel` (for example a custom value
at a chosen epoch) wherever an :class:`Ayanamsa` is accepted.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..astronomy.skyfield_backend import SkyfieldBackend
from ..astronomy.stars import DELTA_CANCRI, SPICA, FixedStar
from ..sidereal.ayanamsa import MODELS, Ayanamsa, AyanamsaModel


class AyanamsaEvaluator(Protocol):
    key: str

    def true(self, jd_tt: float, nutation_longitude_deg: float) -> float: ...

    def mean(self, jd_tt: float) -> float: ...


@dataclass(frozen=True)
class StarAyanamsa:
    key: str
    name: str
    star: FixedStar
    anchor_deg: float
    source: str
    backend: SkyfieldBackend
    apparent: bool = True  # include aberration (docs/11: matches Swiss Ephemeris)

    def true(self, jd_tt: float, nutation_longitude_deg: float) -> float:
        lon = self.backend.star_longitude_jd_tt(jd_tt, self.star, self.apparent)
        return (lon - self.anchor_deg + 180.0) % 360.0 - 180.0

    def mean(self, jd_tt: float) -> float:
        return self.true(jd_tt, 0.0) - self.backend.nutation_longitude_jd_tt(jd_tt)


_STAR_MODELS = {
    Ayanamsa.TRUE_CHITRA: (
        "True Chitrapaksha (Spica at 180 deg)",
        SPICA,
        180.0,
        "Chitrapaksha principle; Swiss Ephemeris SE_SIDM_TRUE_CITRA",
    ),
    Ayanamsa.TRUE_PUSHYA: (
        "True Pushya (delta Cancri at 106 deg)",
        DELTA_CANCRI,
        106.0,
        "P.V.R. Narasimha Rao; Swiss Ephemeris SE_SIDM_TRUE_PUSHYA",
    ),
}


def resolve(
    ayanamsa: Ayanamsa | AyanamsaModel | AyanamsaEvaluator, backend: SkyfieldBackend
) -> AyanamsaEvaluator:
    """Return an object with ``true(jd_tt, dpsi)`` and ``mean(jd_tt)``."""
    if not isinstance(ayanamsa, Ayanamsa):
        return ayanamsa  # a custom AyanamsaModel or evaluator
    if ayanamsa in _STAR_MODELS:
        name, star, anchor, source = _STAR_MODELS[ayanamsa]
        return StarAyanamsa(ayanamsa.value, name, star, anchor, source, backend)
    return MODELS[ayanamsa]
