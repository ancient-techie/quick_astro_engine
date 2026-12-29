"""One-call horoscope: D1, vargas, dasha, strength, Ashtakavarga and yogas.

This is a convenience layer on top of the calculation packages.  It adds no
rules of its own; every part can also be computed on its own.
"""

from __future__ import annotations

from dataclasses import dataclass

from .astronomy.skyfield_backend import SkyfieldBackend
from .chart.birth import BirthData
from .chart.rasi import RasiChart, rasi_chart
from .dasha import DashaSettings, DashaTimeline, vimshottari
from .rules import YogaReport, find_yogas
from .settings import Settings
from .strength import (
    AshtakavargaResult,
    BhavaBalaResult,
    ShadbalaResult,
    StrengthSettings,
    ashtakavarga,
    bhava_bala,
    shadbala,
)
from .vargas import DIVISIONS, VargaChart, varga_chart


@dataclass(frozen=True)
class Horoscope:
    birth: BirthData
    chart: RasiChart
    vargas: dict[int, VargaChart]
    dasha: DashaTimeline
    shadbala: ShadbalaResult
    bhava_bala: BhavaBalaResult
    ashtakavarga: AshtakavargaResult
    yogas: YogaReport

    @property
    def ephemeris(self) -> str:
        return self.chart.ephemeris


def horoscope(
    birth: BirthData,
    settings: Settings | None = None,
    *,
    strength_settings: StrengthSettings | None = None,
    dasha_settings: DashaSettings | None = None,
    divisions: tuple[int, ...] | None = None,
    backend: SkyfieldBackend | None = None,
) -> Horoscope:
    chart = rasi_chart(birth, settings, backend)
    sb = shadbala(birth, settings, strength_settings, backend, chart=chart)
    bb = bhava_bala(birth, settings, strength_settings, backend, chart=chart)
    ratios = {body: p.ratio for body, p in sb.planets.items()}
    return Horoscope(
        birth=birth,
        chart=chart,
        vargas={d: varga_chart(chart, d) for d in (divisions or DIVISIONS)},
        dasha=vimshottari(chart, dasha_settings),
        shadbala=sb,
        bhava_bala=bb,
        ashtakavarga=ashtakavarga(chart, strength_settings),
        yogas=find_yogas(chart, strength=ratios),
    )
