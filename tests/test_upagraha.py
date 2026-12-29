from datetime import datetime

from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.panchang import panchangam
from quick_astro_engine.panchang.upagraha import gulika_mandi


def test_day_birth_uses_day_portion():
    b = BirthData(datetime(2025, 4, 14, 12, 0), 13.0827, 80.2707, timezone="Asia/Kolkata")
    pc = panchangam(b.local_time.date(), b.latitude, b.longitude, timezone="Asia/Kolkata")
    u = gulika_mandi(b)
    assert u.by_day
    assert u.gulika_time == pc.kuligai.start
    assert pc.kuligai.start < u.mandi_time < pc.kuligai.end


def test_night_birth_before_sunrise_uses_previous_vedic_day():
    b = BirthData(datetime(2025, 4, 14, 3, 0), 13.0827, 80.2707, timezone="Asia/Kolkata")
    prev = panchangam(
        b.local_time.date().replace(day=13), b.latitude, b.longitude, timezone="Asia/Kolkata"
    )
    u = gulika_mandi(b)
    assert not u.by_day
    assert u.gulika_time == prev.kuligai_night.start
    assert prev.sunset <= u.gulika_time < prev.next_sunrise


def test_mandi_after_gulika_in_zodiac():
    # The ascendant moves forward ~1 deg per 4 min; Mandi is ~45-50 min of
    # rising later than Gulika, so it is 5-25 deg further along.
    b = BirthData(datetime(2025, 4, 14, 12, 0), 13.0827, 80.2707, timezone="Asia/Kolkata")
    u = gulika_mandi(b)
    gap = (u.mandi.longitude - u.gulika.longitude) % 360
    assert 5 < gap < 25
