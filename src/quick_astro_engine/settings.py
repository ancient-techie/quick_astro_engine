"""Calculation settings.

Every traditional choice that changes a result is a named setting, never a
hidden constant, and every result carries the settings that produced it.
Defaults are provisional until the conventions review in docs/ is approved.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .sidereal.ayanamsa import Ayanamsa, AyanamsaModel


class NodeType(str, Enum):
    MEAN = "mean"
    TRUE = "true"


class HouseSystem(str, Enum):
    WHOLE_SIGN = "whole_sign"
    EQUAL = "equal"  # ascendant degree = start of house 1
    SRIPATI = "sripati"  # Porphyry madhyas, sandhis at midpoints
    PLACIDUS = "placidus"  # KP; cusps are house starts


@dataclass(frozen=True, slots=True)
class Settings:
    ayanamsa: Ayanamsa | AyanamsaModel = Ayanamsa.LAHIRI  # or a custom model
    node_type: NodeType = NodeType.MEAN
    house_system: HouseSystem = HouseSystem.WHOLE_SIGN
    include_outer_planets: bool = False
