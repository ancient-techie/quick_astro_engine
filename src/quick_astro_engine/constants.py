"""Fixed reference tables used across the engine.

Everything here is either a mathematical definition (M) or a traditional
convention (T).  Nothing in this module depends on the ephemeris.
"""

from __future__ import annotations

from enum import Enum


class Body(str, Enum):
    """Bodies the engine can place in a chart."""

    SUN = "Sun"
    MOON = "Moon"
    MARS = "Mars"
    MERCURY = "Mercury"
    JUPITER = "Jupiter"
    VENUS = "Venus"
    SATURN = "Saturn"
    RAHU = "Rahu"
    KETU = "Ketu"
    # Outer planets: not used by Parashari rules, offered for completeness.
    URANUS = "Uranus"
    NEPTUNE = "Neptune"
    PLUTO = "Pluto"


#: The seven classical grahas plus the nodes, in traditional order.
NAVAGRAHA: tuple[Body, ...] = (
    Body.SUN,
    Body.MOON,
    Body.MARS,
    Body.MERCURY,
    Body.JUPITER,
    Body.VENUS,
    Body.SATURN,
    Body.RAHU,
    Body.KETU,
)

#: (M) Rasi names, index 0 = Aries (Mesha).
SIGNS: tuple[str, ...] = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)

SIGNS_SANSKRIT: tuple[str, ...] = (
    "Mesha",
    "Vrishabha",
    "Mithuna",
    "Karka",
    "Simha",
    "Kanya",
    "Tula",
    "Vrishchika",
    "Dhanu",
    "Makara",
    "Kumbha",
    "Meena",
)

#: (M) 27 nakshatras of 13 deg 20 min each, starting at 0 deg sidereal Aries.
NAKSHATRAS: tuple[str, ...] = (
    "Ashwini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigashira",
    "Ardra",
    "Punarvasu",
    "Pushya",
    "Ashlesha",
    "Magha",
    "Purva Phalguni",
    "Uttara Phalguni",
    "Hasta",
    "Chitra",
    "Swati",
    "Vishakha",
    "Anuradha",
    "Jyeshtha",
    "Mula",
    "Purva Ashadha",
    "Uttara Ashadha",
    "Shravana",
    "Dhanishta",
    "Shatabhisha",
    "Purva Bhadrapada",
    "Uttara Bhadrapada",
    "Revati",
)

#: (T) Vimshottari lords repeat every 9 nakshatras starting from Ashwini.
VIMSHOTTARI_ORDER: tuple[Body, ...] = (
    Body.KETU,
    Body.VENUS,
    Body.SUN,
    Body.MOON,
    Body.MARS,
    Body.RAHU,
    Body.JUPITER,
    Body.SATURN,
    Body.MERCURY,
)

NAKSHATRA_SPAN_DEG = 360.0 / 27.0  # 13 deg 20 min
PADA_SPAN_DEG = NAKSHATRA_SPAN_DEG / 4.0  # 3 deg 20 min
