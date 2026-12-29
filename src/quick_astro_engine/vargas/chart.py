"""Divisional charts built from a D1 :class:`~quick_astro_engine.chart.rasi.RasiChart`.

Each graha and the lagna are mapped with a registered rule
(:mod:`.rules`).  The varga sign of a body is a function of its D1 sign and
the degree inside it only; the D1 sign is taken from the chart's own
:class:`~quick_astro_engine.sidereal.nakshatra.SiderealPlacement`, so D1
identity holds exactly.  Houses in a varga are whole signs from the varga
lagna (T).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..chart.rasi import RasiChart
from ..chart.signs import sign_lord
from ..constants import SIGNS, Body
from ..sidereal.nakshatra import placement
from .deities import DeityNature, d30_trimsamsa, d60_deity
from .groups import SHODASHAVARGA
from .rules import VargaConvention, get_rule


@dataclass(frozen=True, slots=True)
class VargaPlacement:
    """Position of one body (or the lagna, ``body=None``) in a varga."""

    body: Body | None
    d1_longitude: float
    d1_sign_index: int
    part: int  # index of the division within the D1 sign (0-based)
    sign_index: int  # varga sign, 0 = Aries
    sign: str
    #: Longitude inside the varga sign (equal-part vargas: (d*n) mod 30);
    #: None where not meaningful (BPHS D30 with unequal parts).
    degree_in_sign: float | None
    house: int  # whole-sign house from the varga lagna (1..12)
    sign_lord: Body
    #: D60: shashtiamsa deity and its (UNVERIFIED) benefic/malefic label.
    #: D30: trimsamsa deity.  None for other vargas.
    deity: str | None = None
    deity_nature: DeityNature | None = None
    #: D30: lord of the trimsamsa part (Ma/Sa/Ju/Me/Ve).  None otherwise.
    part_lord: Body | None = None


@dataclass(frozen=True, slots=True)
class VargaChart:
    division: int
    convention: VargaConvention
    rule_description: str
    rule_source: str
    unverified: bool
    lagna: VargaPlacement
    grahas: dict[Body, VargaPlacement]

    def sign_of(self, body: Body) -> int:
        return self.grahas[body].sign_index

    def signs(self) -> dict[Body, int]:
        return {b: p.sign_index for b, p in self.grahas.items()}


def varga_position(
    longitude: float, division: int, convention: VargaConvention | None = None
) -> tuple[int, int, float | None]:
    """(T) ``(varga sign, part, degree in varga sign | None)`` for a sidereal longitude."""
    p = placement(longitude)
    return get_rule(division, convention).place(p.sign_index, p.degree_in_sign)


def _place(
    body: Body | None,
    lon: float,
    sign: int,
    deg: float,
    division: int,
    convention: VargaConvention,
    lagna_sign: int | None,
) -> VargaPlacement:
    vs, part, vdeg = get_rule(division, convention).place(sign, deg)
    deity = nature = lord = None
    if division == 60:
        d = d60_deity(sign, deg)
        deity, nature = d.name, d.nature
    elif division == 30:
        t = d30_trimsamsa(sign, deg)
        deity, lord = t.deity, t.lord
    house = 1 if lagna_sign is None else (vs - lagna_sign) % 12 + 1
    return VargaPlacement(
        body=body,
        d1_longitude=lon,
        d1_sign_index=sign,
        part=part,
        sign_index=vs,
        sign=SIGNS[vs],
        degree_in_sign=vdeg,
        house=house,
        sign_lord=sign_lord(vs),
        deity=deity,
        deity_nature=nature,
        part_lord=lord,
    )


def varga_chart(
    rasi_chart: RasiChart, division: int, convention: VargaConvention | None = None
) -> VargaChart:
    """(T) Divisional chart D``division`` (BPHS rule unless ``convention`` is given)."""
    conv = convention or VargaConvention.BPHS
    rule = get_rule(division, conv)
    lg = rasi_chart.lagna
    lagna = _place(None, lg.longitude, lg.sign_index, lg.degree_in_sign, division, conv, None)
    grahas = {
        b: _place(
            b,
            g.sidereal.longitude,
            g.sidereal.sign_index,
            g.sidereal.degree_in_sign,
            division,
            conv,
            lagna.sign_index,
        )
        for b, g in rasi_chart.grahas.items()
    }
    return VargaChart(
        division=division,
        convention=conv,
        rule_description=rule.description,
        rule_source=rule.source,
        unverified=rule.unverified,
        lagna=lagna,
        grahas=grahas,
    )


def varga_charts(
    rasi_chart: RasiChart,
    divisions: tuple[int, ...] = SHODASHAVARGA,
    conventions: dict[int, VargaConvention] | None = None,
) -> dict[int, VargaChart]:
    """(T) Several vargas at once; ``conventions`` overrides BPHS per division."""
    conv = conventions or {}
    return {n: varga_chart(rasi_chart, n, conv.get(n)) for n in divisions}
