"""Parameter tables for nakshatra-based dasha systems (T).

Only the *parameters* (sequence of lords and their years) live here.  The
Vimshottari parameters drive :mod:`quick_astro_engine.dasha.vimshottari`.
Ashtottari and Yogini are recorded for later implementation; their starting
rules are NOT implemented yet (see the ``TODO`` notes below and
``docs/research/03_vargas_dasha_dignity.md`` section 2.6).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ..constants import VIMSHOTTARI_ORDER, Body


@dataclass(frozen=True, slots=True)
class DashaParameters:
    """(T) Sequence and period lengths of a dasha system.

    ``sequence`` is the order of the mahadashas; ``years`` the length of each
    lord's mahadasha in dasha years; ``names`` optional display labels (for
    example the Yogini names).  ``verified`` is False when the table has not
    been confirmed against a clean primary text.
    """

    name: str
    sequence: tuple[Body, ...]
    years: Mapping[Body, int]
    source: str
    verified: bool
    names: Mapping[Body, str] | None = None
    notes: str = ""

    @property
    def total_years(self) -> int:
        """(M) Length of one full cycle."""
        return sum(self.years[b] for b in self.sequence)


#: (T) Vimshottari: BPHS ch. 46 sl. 12-16 (archive.org djvu text, Santhanam-style
#: translation; R3 section 2.1); cross-checked with P.V.R. Narasimha Rao,
#: *Vedic Astrology: An Integrated Approach*, ch. 16.  BPHS counts from
#: Krittika with the Sun first; that is the same cycle as Ashwini = Ketu.
VIMSHOTTARI_PARAMETERS = DashaParameters(
    name="vimshottari",
    sequence=VIMSHOTTARI_ORDER,
    years=MappingProxyType(
        {
            Body.KETU: 7,
            Body.VENUS: 20,
            Body.SUN: 6,
            Body.MOON: 10,
            Body.MARS: 7,
            Body.RAHU: 18,
            Body.JUPITER: 16,
            Body.SATURN: 19,
            Body.MERCURY: 17,
        }
    ),
    source="BPHS 46.12-16; PVR, Integrated Approach, ch. 16",
    verified=True,
)

#: (T) Ashtottari (108 years): BPHS ch. 46 sl. 17-22 as summarised in R3
#: section 2.6.  Order as listed there: Sun 6, Moon 15, Mars 8, Mercury 17,
#: Saturn 10, Jupiter 19, Rahu 12, Venus 21; Ketu has no period.
#: TODO (not implemented): starting rule (nakshatra groups from Ardra in runs
#: of 4 and 3, with Abhijit; the Abhijit span is a convention), the
#: applicability condition (OCR-garbled, UNVERIFIED wording) and the bhukti
#: start rule (JH starts from the dasa lord; PVR's book differs - UNVERIFIED).
ASHTOTTARI_PARAMETERS = DashaParameters(
    name="ashtottari",
    sequence=(
        Body.SUN,
        Body.MOON,
        Body.MARS,
        Body.MERCURY,
        Body.SATURN,
        Body.JUPITER,
        Body.RAHU,
        Body.VENUS,
    ),
    years=MappingProxyType(
        {
            Body.SUN: 6,
            Body.MOON: 15,
            Body.MARS: 8,
            Body.MERCURY: 17,
            Body.SATURN: 10,
            Body.JUPITER: 19,
            Body.RAHU: 12,
            Body.VENUS: 21,
        }
    ),
    source="BPHS 46.17-22 (R3 section 2.6); verse wording partly garbled in the OCR text",
    verified=True,
    notes="Years and order sourced; starting and sub-period rules not implemented (TODO).",
)

#: (T) Yogini (36 years).  UNVERIFIED against a primary text: BPHS 46.6-11
#: lists Yogini among the dasas but the summary available was garbled; the
#: table below is from secondary sources (R3 section 2.6).
#: TODO (not implemented): starting rule, reported as
#: ``(janma nakshatra number + 3) mod 8`` with 1 = Mangala and 0 -> Sankata
#: (UNVERIFIED).
YOGINI_PARAMETERS = DashaParameters(
    name="yogini",
    sequence=(
        Body.MOON,
        Body.SUN,
        Body.JUPITER,
        Body.MARS,
        Body.MERCURY,
        Body.SATURN,
        Body.VENUS,
        Body.RAHU,
    ),
    years=MappingProxyType(
        {
            Body.MOON: 1,
            Body.SUN: 2,
            Body.JUPITER: 3,
            Body.MARS: 4,
            Body.MERCURY: 5,
            Body.SATURN: 6,
            Body.VENUS: 7,
            Body.RAHU: 8,
        }
    ),
    names=MappingProxyType(
        {
            Body.MOON: "Mangala",
            Body.SUN: "Pingala",
            Body.JUPITER: "Dhanya",
            Body.MARS: "Bhramari",
            Body.MERCURY: "Bhadrika",
            Body.SATURN: "Ulka",
            Body.VENUS: "Siddha",
            Body.RAHU: "Sankata",
        }
    ),
    source="Secondary sources summarised in R3 section 2.6 (UNVERIFIED)",
    verified=False,
    notes="UNVERIFIED table; starting rule not implemented (TODO).",
)
