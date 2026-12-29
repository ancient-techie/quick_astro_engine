"""Divisional charts (vargas) D1-D60 with BPHS defaults and named variants.

Layer rule: ``vargas`` may import ``chart`` and ``sidereal``; ``chart`` never
imports ``vargas`` (docs/07_architecture.md).
"""

from .chart import VargaChart, VargaPlacement, varga_chart, varga_charts, varga_position
from .deities import D60_DEITIES, DeityNature, d30_lord, d30_trimsamsa, d60_deity
from .groups import DASHAVARGA, SAPTAVARGA, SHADVARGA, SHODASHAVARGA, VARGA_GROUPS, VARGA_NAMES
from .rules import (
    DIVISIONS,
    VARGA_REGISTRY,
    VargaConvention,
    VargaRule,
    conventions_for,
    get_rule,
    register_varga,
    varga_sign,
)

__all__ = [
    "D60_DEITIES",
    "DASHAVARGA",
    "DIVISIONS",
    "SAPTAVARGA",
    "SHADVARGA",
    "SHODASHAVARGA",
    "VARGA_GROUPS",
    "VARGA_NAMES",
    "VARGA_REGISTRY",
    "DeityNature",
    "VargaChart",
    "VargaConvention",
    "VargaPlacement",
    "VargaRule",
    "conventions_for",
    "d30_lord",
    "d30_trimsamsa",
    "d60_deity",
    "get_rule",
    "register_varga",
    "varga_chart",
    "varga_charts",
    "varga_position",
    "varga_sign",
]
