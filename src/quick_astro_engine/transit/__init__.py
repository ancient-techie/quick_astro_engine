"""Transits and compatibility (Phase 8).

* :mod:`.search` (A/M): sign/nakshatra/pada ingresses, stations, exact
  crossings of natal longitudes, sign periods.
* :mod:`.gochara` (T): transit positions relative to a natal chart, Gochara
  from the Moon with Vedha, Ashtakavarga transit bindus.
* :mod:`.sadesati` (T): Sade Sati, Ashtama and Kantaka Shani.
* :mod:`.matching` (T): Ashtakoota (36 points) and Tamil 10 Porutham.

Layer rule: ``transit`` may import ``chart``, ``strength`` and lower layers;
it does not import ``panchang`` (docs/07_architecture.md).
"""

from .gochara import (
    GOCHARA_VEDHA,
    AshtakavargaTransit,
    GocharaEntry,
    GocharaResult,
    TransitPosition,
    TransitSnapshot,
    ashtakavarga_transit,
    gochara,
    gochara_from_houses,
    transit_positions,
)
from .matching import (
    AshtakootaOptions,
    AshtakootaResult,
    GanaTable,
    KootaScore,
    MoonFacts,
    PariharaMode,
    PoruthamItem,
    PoruthamOptions,
    PoruthamResult,
    ashtakoota,
    moon_facts,
    porutham,
)
from .sadesati import (
    KantakaHouses,
    SadeSatiPhase,
    SadeSatiWindow,
    SaturnSpan,
    SaturnTransitReport,
    ShaniPeriod,
    saturn_transits,
    saturn_transits_for_chart,
)
from .search import (
    Crossing,
    Ingress,
    IngressKind,
    SignPeriod,
    Station,
    StationFrame,
    StationKind,
    division_index,
    division_name,
    division_periods,
    find_ingresses,
    find_longitude_crossings,
    find_natal_conjunctions,
    find_stations,
    sidereal_longitude,
)

__all__ = [
    "GOCHARA_VEDHA",
    "AshtakavargaTransit",
    "AshtakootaOptions",
    "AshtakootaResult",
    "Crossing",
    "GanaTable",
    "GocharaEntry",
    "GocharaResult",
    "Ingress",
    "IngressKind",
    "KantakaHouses",
    "KootaScore",
    "MoonFacts",
    "PariharaMode",
    "PoruthamItem",
    "PoruthamOptions",
    "PoruthamResult",
    "SadeSatiPhase",
    "SadeSatiWindow",
    "SaturnSpan",
    "SaturnTransitReport",
    "ShaniPeriod",
    "SignPeriod",
    "Station",
    "StationFrame",
    "StationKind",
    "TransitPosition",
    "TransitSnapshot",
    "ashtakavarga_transit",
    "ashtakoota",
    "division_index",
    "division_name",
    "division_periods",
    "find_ingresses",
    "find_longitude_crossings",
    "find_natal_conjunctions",
    "find_stations",
    "gochara",
    "gochara_from_houses",
    "moon_facts",
    "porutham",
    "saturn_transits",
    "saturn_transits_for_chart",
    "sidereal_longitude",
    "transit_positions",
]
