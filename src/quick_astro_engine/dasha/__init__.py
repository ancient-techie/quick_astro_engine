"""Dasha engine (phase 5): Vimshottari plus an extensible ``DashaSystem`` interface.

Quick start::

    from quick_astro_engine.dasha import vimshottari
    tl = vimshottari(chart)              # chart = rasi_chart(birth)
    tl.mahadashas                         # level 1, one full 120-year cycle
    tl.mahadashas[0].sub_periods()        # antardashas, generated on demand
    tl.at(moment, depth=3)                # running Maha/Antar/Pratyantar chain
"""

from .base import (
    LEVEL_NAMES,
    MAX_LEVELS,
    YEAR_DAYS,
    DashaPeriod,
    DashaSettings,
    DashaSystem,
    DashaTimeline,
    StartingPoint,
    YearLength,
    birth_tzinfo,
    dasha_timeline,
    to_birth_timezone,
)
from .parameters import (
    ASHTOTTARI_PARAMETERS,
    VIMSHOTTARI_PARAMETERS,
    YOGINI_PARAMETERS,
    DashaParameters,
)
from .vimshottari import (
    VIMSHOTTARI,
    DashaSensitivity,
    VimshottariSystem,
    sensitivity_from_moon,
    vimshottari,
    vimshottari_from_moon,
    vimshottari_sensitivity,
)

__all__ = [
    "ASHTOTTARI_PARAMETERS",
    "LEVEL_NAMES",
    "MAX_LEVELS",
    "VIMSHOTTARI",
    "VIMSHOTTARI_PARAMETERS",
    "YEAR_DAYS",
    "YOGINI_PARAMETERS",
    "DashaParameters",
    "DashaPeriod",
    "DashaSensitivity",
    "DashaSettings",
    "DashaSystem",
    "DashaTimeline",
    "StartingPoint",
    "VimshottariSystem",
    "YearLength",
    "birth_tzinfo",
    "dasha_timeline",
    "sensitivity_from_moon",
    "to_birth_timezone",
    "vimshottari",
    "vimshottari_from_moon",
    "vimshottari_sensitivity",
]
