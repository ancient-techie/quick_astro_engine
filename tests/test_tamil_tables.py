from datetime import date

from quick_astro_engine.panchang import panchangam
from quick_astro_engine.panchang.settings import PanchangSettings, SunriseDefinition
from quick_astro_engine.panchang.tamil_tables import (
    GOWRI_DAY,
    GOWRI_NIGHT,
    SOOLAM,
    SOOLAM_GHATIS,
    TAMIL_YOGAM,
    TAMIL_YOGAM_DISPUTED,
)


def test_each_row_has_eight_known_names():
    names = {"Amirtham", "Uthi", "Laabam", "Dhanam", "Sugam", "Rogam", "Soram", "Visham"}
    for row in GOWRI_DAY + GOWRI_NIGHT:
        assert len(row) == 8 and set(row) <= names
    # Every day row uses each of the eight names once.
    assert all(len(set(r)) == 8 for r in GOWRI_DAY)


def test_gowri_on_tamil_new_year_2025_matches_published_page():
    # Drik Panchang, Chennai, Monday 14 Apr 2025 (upper-limb sunrise 05:57):
    # day starts with Amirdha, night with Sugam.
    st = PanchangSettings(sunrise=SunriseDefinition.UPPER_LIMB_REFRACTED)
    pc = panchangam(date(2025, 4, 14), 13.0827, 80.2707, timezone="Asia/Kolkata", settings=st)
    names = [g.name.value for g in pc.gowri]
    assert names[0] == "Amirtham" and names[8] == "Sugam"
    assert pc.nalla_neram  # derived from the good Gowri segments


def test_mula_second_varjyam_default():
    # Drik Panchang (Thirukanitha), Chennai 2024-11-05: Varjyam 18:10-19:51
    # during Mula (20 ghatis into the nakshatra).
    st = PanchangSettings(sunrise=SunriseDefinition.UPPER_LIMB_REFRACTED)
    pc = panchangam(date(2024, 11, 5), 13.0827, 80.2707, timezone="Asia/Kolkata", settings=st)
    starts = [w.start.astimezone(pc.zone).strftime("%H:%M") for w in pc.varjyam]
    assert any(s.startswith("18:1") for s in starts), starts


def test_soolam_default_directions():
    # Drik Panchang (Thiru Ganita), Chennai, Monday 14 Apr 2025: Disha Shool East.
    pc = panchangam(date(2025, 4, 14), 13.0827, 80.2707, timezone="Asia/Kolkata")
    assert pc.soolam is not None
    assert "East" in str(pc.soolam)


def test_soolam_parigaram_and_duration():
    # thirukanithapanchangam.com and calendar.tamildot.com agree on all seven.
    assert [r for _, r in SOOLAM] == ["Jaggery", "Curd", "Milk", "Milk", "Oil", "Jaggery", "Curd"]
    assert SOOLAM_GHATIS == (12, 8, 12, 16, 20, 12, 8)


def test_tamil_yogam_table_shape_and_counts():
    # Category counts per weekday as on thirukanithapanchangam.com
    # (Siddha, Amirtha, Marana, Prabalarishta), Sunday first.
    expected = [(15, 6, 5, 1), (16, 4, 6, 1), (18, 4, 4, 1), (16, 6, 4, 1),
                (16, 4, 6, 1), (18, 3, 5, 1), (18, 3, 5, 1)]  # fmt: skip
    for row, exp in zip(TAMIL_YOGAM, expected, strict=True):
        got = tuple(row.count(k) for k in ("Siddha", "Amirtha", "Marana", "Prabalarishta"))
        assert got == exp


def test_tamil_yogam_published_days():
    # tamil.oneindia.com, Wednesday 30 Dec 2026: Uthiram Amirtha, then
    # Astham Marana.  astrotamil.co.in, Sunday 6 Dec 2026: Swathi Siddha,
    # then Visakam Marana.
    assert TAMIL_YOGAM[3][11] == "Amirtha" and TAMIL_YOGAM[3][12] == "Marana"
    assert TAMIL_YOGAM[0][14] == "Siddha" and TAMIL_YOGAM[0][15] == "Marana"
    # Prabalarishta: Sunday Bharani, Monday Chitra (one per weekday).
    assert TAMIL_YOGAM[0][1] == "Prabalarishta" and TAMIL_YOGAM[1][13] == "Prabalarishta"
    for w, n, other in TAMIL_YOGAM_DISPUTED:
        assert TAMIL_YOGAM[w][n] != other


def test_tamil_yogam_in_panchangam():
    pc = panchangam(date(2026, 12, 30), 13.0827, 80.2707, timezone="Asia/Kolkata")
    names = [(y.nakshatra, y.name) for y in pc.tamil_yogam]
    assert ("Uttara Phalguni", "Amirtha") in names and ("Hasta", "Marana") in names
