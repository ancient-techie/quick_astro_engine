"""Offline place lookup (places/).  Expected values: GeoNames records as bundled."""

from __future__ import annotations

import gzip
import io
from importlib import resources
from zoneinfo import ZoneInfo

import pytest

from quick_astro_engine.places import ATTRIBUTION, Place, countries, find_place, normalize
from quick_astro_engine.places.build_data import CITY_COLUMNS
from quick_astro_engine.places.lookup import CITIES_FILE, _rows


def test_chennai():
    p = find_place("Chennai")[0]
    assert isinstance(p, Place)
    assert (p.name, p.country, p.country_name, p.timezone) == (
        "Chennai",
        "IN",
        "India",
        "Asia/Kolkata",
    )
    assert p.latitude == pytest.approx(13.08, abs=0.02)
    assert p.longitude == pytest.approx(80.27, abs=0.02)
    assert p.population > 1_000_000


def test_hyderabad_ambiguity_and_country_filter():
    both = find_place("Hyderabad")
    assert [p.country for p in both[:2]] == ["IN", "PK"]  # exact matches, larger first
    pk = find_place("Hyderabad", country="PK")
    assert pk[0].country == "PK" and pk[0].timezone == "Asia/Karachi"
    assert pk[0].latitude == pytest.approx(25.4, abs=0.1)
    assert all(p.country == "PK" for p in pk)
    assert find_place("Hyderabad", country="Pakistan")[0] == pk[0]
    assert find_place("hyderabad, pakistan")[0] == pk[0]
    assert find_place("Hyderabad, IN")[0].timezone == "Asia/Kolkata"


def test_alternate_names_and_folding():
    assert find_place("Madras")[0].name == "Chennai"
    assert find_place("Bombay")[0].name == "Mumbai"
    assert find_place("Trichy")[0].name == "Tiruchirappalli"
    assert find_place("sao paulo")[0].name == "São Paulo"
    assert find_place("SÃO-PAULO")[0].name == "São Paulo"
    assert normalize("  Sāo  Paulo! ") == "sao paulo"


def test_ranking_exact_before_prefix_before_substring():
    names = [p.name for p in find_place("Kumbakonam", limit=3)]
    assert names[0] == "Kumbakonam"
    # "York": exact matches first (both 'York' entries), then prefix matches.
    ranked = find_place("York", limit=10)
    exact = [p for p in ranked if p.name == "York"]
    assert exact and ranked[: len(exact)] == exact
    pops = [p.population for p in exact]
    assert pops == sorted(pops, reverse=True)


def test_limit_and_errors():
    assert len(find_place("San", limit=7)) == 7
    with pytest.raises(ValueError):
        find_place("Chennai", limit=0)
    with pytest.raises(ValueError):
        find_place("  ")
    with pytest.raises(ValueError):
        find_place("Chennai", country="Atlantis")
    assert find_place("Qwxzzyq") == []
    # A trailing part that is not a country is searched as text.
    assert isinstance(find_place("Washington, D.C."), list)


def test_every_row_has_valid_zone_and_coordinates():
    zones = set()
    for row in _rows():
        p = row.place
        assert -90.0 <= p.latitude <= 90.0 and -180.0 <= p.longitude <= 180.0
        assert len(p.country) == 2 and p.name
        zones.add(p.timezone)
    assert "" not in zones
    for z in zones:
        ZoneInfo(z)  # every zone is a valid IANA name in this tzdata
    assert len(_rows()) > 30_000


def test_data_file_provenance_and_size():
    path = resources.files("quick_astro_engine.places").joinpath("data", CITIES_FILE)
    blob = path.read_bytes()
    assert len(blob) < 3_000_000
    head = io.StringIO(gzip.decompress(blob).decode("utf-8")).readlines()[:3]
    assert "GeoNames" in head[0] and "CC BY 4.0" in head[0]
    assert head[2].strip("# \n") == ",".join(CITY_COLUMNS)
    notice = resources.files("quick_astro_engine.places").joinpath("data", "NOTICE.txt")
    assert "CC BY 4.0" in notice.read_text(encoding="utf-8")
    assert "GeoNames" in ATTRIBUTION and "Attribution 4.0" in ATTRIBUTION


def test_countries_table():
    c = countries()
    assert c["IN"] == "India" and c["PK"] == "Pakistan"
    assert len(c) > 200


def test_place_feeds_birth_data():
    from datetime import datetime

    from quick_astro_engine.chart.birth import BirthData

    p = find_place("Chennai")[0]
    b = BirthData(datetime(2000, 1, 1, 6, 0), p.latitude, p.longitude, timezone=p.timezone)
    assert b.to_utc().utcoffset().total_seconds() == 0
    assert b.to_utc().hour == 0 and b.to_utc().minute == 30
