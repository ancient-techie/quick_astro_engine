from datetime import date

from quick_astro_engine.panchang import panchangam
from quick_astro_engine.panchang.settings import PanchangSettings, SunriseDefinition
from quick_astro_engine.panchang.tamil_tables import GOWRI_DAY, GOWRI_NIGHT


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
