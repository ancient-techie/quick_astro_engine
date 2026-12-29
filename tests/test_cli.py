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


def test_panchang(capsys):
    args = ["panchang", "--date", "2025-04-14", "--lat", "13.0827", "--lon", "80.2707"]
    assert main([*args, "--tz", "Asia/Kolkata"]) == 0
    out = capsys.readouterr().out
    assert "Sunrise" in out and "Tithi" in out and "Rahu" in out
    assert main([*args, "--tz", "Asia/Kolkata", "--json"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["data"]["zone"] == "Asia/Kolkata"
    assert doc["data"]["tamil_date"]["day"] == 1  # Tamil New Year 2025


def test_ingress_sadesati_match(capsys):
    assert main(["ingress", "--body", "saturn", "--from", "2025-01-01", "--to", "2025-12-31"]) == 0
    assert "Pisces" in capsys.readouterr().out  # Saturn entered sidereal Pisces 2025-03-29
    assert main(["sadesati", *BIRTH, "--tz", "Asia/Kolkata"]) == 0
    assert "Sade Sati" in capsys.readouterr().out
    pair = []
    for who, d in (("bride", "1992-02-10"), ("groom", "1989-08-21")):
        pair += [
            f"--{who}-date",
            d,
            f"--{who}-time",
            "06:15",
            f"--{who}-lat",
            "13.08",
            f"--{who}-lon",
            "80.27",
            f"--{who}-tz",
            "Asia/Kolkata",
        ]
    assert main(["match", *pair]) == 0
    out = capsys.readouterr().out
    assert "Ashtakoota" in out and "Porutham" in out


def test_place_eclipses_choghadiya(capsys):
    assert main(["place", "Chennai"]) == 0
    assert "Asia/Kolkata" in capsys.readouterr().out
    assert main(["chart", "--date", "1990-05-01", "--time", "10:30", "--place", "Chennai"]) == 0
    assert "Lagna" in capsys.readouterr().out
    assert main(["eclipses", "--from", "2024-01-01", "--to", "2024-12-31"]) == 0
    out = capsys.readouterr().out
    assert "2024-04-08" in out and "solar" in out
    assert main(["choghadiya", "--date", "2025-04-13", "--place", "Chennai"]) == 0
    out = capsys.readouterr().out
    assert out.count("Day") == 8 and out.count("Night") == 8
    assert main(["chart", "--date", "1990-05-01", "--time", "10:30"]) == 2  # no place given
