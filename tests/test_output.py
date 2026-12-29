import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from fractions import Fraction

import pytest

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.constants import Body
from quick_astro_engine.output import to_data, to_json


@dataclass(frozen=True)
class _Demo:
    when: datetime
    span: timedelta
    frac: Fraction
    body: Body
    by_body: dict
    nan: float


def test_to_data_handles_core_types():
    d = to_data(
        _Demo(
            datetime(2000, 1, 1, tzinfo=UTC),
            timedelta(hours=1),
            Fraction(1, 4),
            Body.SUN,
            {Body.MOON: (1, 2)},
            float("nan"),
        )
    )
    assert d == {
        "when": "2000-01-01T00:00:00+00:00",
        "span": 3600.0,
        "frac": 0.25,
        "body": "Sun",
        "by_body": {"Moon": [1, 2]},
        "nan": None,
    }


def test_to_data_rejects_unknown_types():
    with pytest.raises(TypeError):
        to_data(object())


def test_rasi_chart_round_trips_to_json():
    chart = rasi_chart(
        BirthData(datetime(1990, 5, 1, 10, 30), 13.08, 80.27, timezone="Asia/Kolkata")
    )
    doc = json.loads(to_json(chart, "rasi_chart"))
    assert doc["schema"] == "qae/1"
    assert doc["kind"] == "rasi_chart"
    assert doc["provenance"]["ephemeris"].endswith(".bsp")
    assert doc["data"]["settings"]["ayanamsa"] == "lahiri"
    assert set(doc["data"]["grahas"]) >= {"Sun", "Moon", "Rahu", "Ketu"}
    assert doc["data"]["grahas"]["Moon"]["sidereal"]["nakshatra"]
    # deterministic: same input, same JSON
    assert to_json(chart) == to_json(chart)
