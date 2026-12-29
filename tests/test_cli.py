import json

from quick_astro_engine.cli import main

BIRTH = ["--date", "1990-05-01", "--time", "10:30", "--lat", "13.0827", "--lon", "80.2707"]


def test_chart_text(capsys):
    assert main(["chart", *BIRTH, "--tz", "Asia/Kolkata"]) == 0
    out = capsys.readouterr().out
    assert "Lagna" in out and "Moon" in out and "Ketu" in out


def test_chart_json(capsys):
    assert main(["chart", *BIRTH, "--offset", "5.5", "--json", "--houses", "placidus"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["kind"] == "rasi_chart"
    assert doc["data"]["settings"]["house_system"] == "placidus"


def test_bad_input_is_an_error(capsys):
    args = ["chart", "--date", "2021-03-14", "--time", "02:30", "--lat", "40.7", "--lon", "-74"]
    assert main([*args, "--tz", "America/New_York"]) == 2
    assert "does not exist" in capsys.readouterr().err


def test_dasha_text_and_json(capsys):
    assert main(["dasha", *BIRTH, "--tz", "Asia/Kolkata", "--depth", "2"]) == 0
    out = capsys.readouterr().out
    assert "Balance at birth" in out and "Saturn-Saturn" in out
    assert main(["dasha", *BIRTH, "--offset", "5.5", "--json", "--depth", "3"]) == 0
    doc = json.loads(capsys.readouterr().out)
    periods = doc["data"]["periods"]
    assert len(periods) == 9
    assert len(periods[0]["sub_periods"]) == 9
    assert len(periods[0]["sub_periods"][0]["sub_periods"]) == 9


def test_varga(capsys):
    assert main(["varga", *BIRTH, "--tz", "Asia/Kolkata", "-d", "9"]) == 0
    assert "D9" in capsys.readouterr().out
    assert main(["varga", *BIRTH, "--tz", "Asia/Kolkata", "-d", "60", "--json"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["data"]["division"] == 60


def test_strength_yogas_horoscope(capsys):
    assert main(["strength", *BIRTH, "--tz", "Asia/Kolkata"]) == 0
    out = capsys.readouterr().out
    assert "Sarvashtakavarga" in out and "= 337" in out
    assert main(["yogas", *BIRTH, "--tz", "Asia/Kolkata", "--all"]) == 0
    assert capsys.readouterr().out.strip()
    assert main(["horoscope", *BIRTH, "--tz", "Asia/Kolkata"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["kind"] == "horoscope"
    assert set(doc["data"]) >= {"chart", "vargas", "dasha", "shadbala", "ashtakavarga", "yogas"}
