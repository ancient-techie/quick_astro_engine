"""Panchangam: Tamil solar calendar, lunar month, muhurta windows and Tamil daily items."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from quick_astro_engine.panchang import (
    AyanaRule,
    DurmuhurtamTable,
    Gowri,
    MonthStartRule,
    NallaNeramRule,
    PanchangSettings,
    TamilAlmanacTables,
    VarjyamDuration,
    panchangam,
)
from quick_astro_engine.panchang import muhurta as mu
from quick_astro_engine.panchang.calendar import SAMVATSARA_EPOCH_YEAR
from quick_astro_engine.panchang.names import SAMVATSARA_NAMES, SAMVATSARA_TAMIL

CHENNAI = {"latitude": 13.0827, "longitude": 80.2707, "timezone": "Asia/Kolkata"}


def close(a, b, ms: float = 1.0) -> bool:
    """Instants equal to within ``ms`` milliseconds (timedelta rounding, search paths)."""
    return abs((a - b).total_seconds()) <= ms / 1000.0


@pytest.fixture(scope="module")
def backend():
    from quick_astro_engine.astronomy.skyfield_backend import get_backend

    return get_backend()


def day(backend, d: date, **settings):
    return panchangam(d, **CHENNAI, settings=PanchangSettings(**settings), backend=backend)


# -- Tamil solar month -------------------------------------------------------------------


def test_late_evening_sankranti_sunset_rule(backend):
    """Mesha sankranti on 13 April 2024 fell in the evening, after Chennai sunset.

    Sunset rule: 13 April stays Panguni (31st) and Chithirai 1 is 14 April,
    the date on which Tamil New Year 2024 was observed (public holiday,
    Sunday 14 April 2024).
    """
    d13 = day(backend, date(2024, 4, 13))
    d14 = day(backend, date(2024, 4, 14))
    (sank,) = d13.sankrantis
    assert sank.sign_index == 0
    assert d13.sunset < sank.instant < d13.next_sunrise
    assert d13.local(sank.instant).date() == date(2024, 4, 13)
    assert (d13.tamil_date.month, d13.tamil_date.day) == ("Panguni", 31)
    assert (d14.tamil_date.month, d14.tamil_date.day) == ("Chithirai", 1)
    assert d14.tamil_date.month_start == date(2024, 4, 14)
    assert close(d14.tamil_date.sankranti.instant, sank.instant)


def test_late_evening_sankranti_alternative_rules(backend):
    """Same sankranti: rules whose critical instant is after it give 13 April = day 1."""
    within = MonthStartRule.SANKRANTI_WITHIN_VEDIC_DAY
    midnight = MonthStartRule.SANKRANTI_BEFORE_MIDNIGHT_SAME_DAY
    afternoon = MonthStartRule.SANKRANTI_BEFORE_AFTERNOON_SAME_DAY
    for rule, expected in ((within, 1), (midnight, 1), (afternoon, 31)):
        p = day(backend, date(2024, 4, 13), month_start_rule=rule)
        assert p.tamil_date.day == expected, rule
        assert p.tamil_date.rule is rule


def test_pre_dawn_sankranti(backend):
    """Mesha sankranti 2025 fell before sunrise of 14 April (after the 13th's sunset),
    so under the sunset rule 14 April 2025 is Chithirai 1 (Tamil New Year 2025)."""
    d13 = day(backend, date(2025, 4, 13))
    d14 = day(backend, date(2025, 4, 14))
    (sank,) = d13.sankrantis  # inside the Vedic day of the 13th
    assert d13.local(sank.instant).date() == date(2025, 4, 14)
    assert sank.instant < d14.sunrise
    assert d13.tamil_date.month == "Panguni"
    assert (d14.tamil_date.month, d14.tamil_date.day) == ("Chithirai", 1)


def test_thai_one_2025_is_pongal(backend):
    """Makara sankranti 14 Jan 2025 in the morning: Thai 1 = 14 Jan (Pongal 2025)."""
    p = day(backend, date(2025, 1, 14))
    assert (p.tamil_date.month, p.tamil_date.day) == ("Thai", 1)
    assert p.ayana.name == "Uttarayana"
    prev = day(backend, date(2025, 1, 13))
    assert prev.tamil_date.month == "Margazhi"
    assert prev.ayana.name == "Dakshinayana"


def test_month_day_count_consistent(backend):
    a = day(backend, date(2024, 4, 20))
    b = day(backend, date(2024, 5, 9))
    assert a.tamil_date.month == b.tamil_date.month == "Chithirai"
    assert b.tamil_date.day - a.tamil_date.day == 19


# -- samvatsara, ayana, ritu ------------------------------------------------------------


def test_samvatsara_cycle_and_anchor():
    assert len(SAMVATSARA_NAMES) == len(SAMVATSARA_TAMIL) == 60
    assert SAMVATSARA_NAMES[0] == "Prabhava" and SAMVATSARA_NAMES[-1] == "Akshaya"
    assert SAMVATSARA_NAMES[2024 - SAMVATSARA_EPOCH_YEAR] == "Krodhi"
    assert SAMVATSARA_NAMES[2025 - SAMVATSARA_EPOCH_YEAR] == "Vishvavasu"


@pytest.mark.parametrize(
    "when,name",
    [
        (date(2024, 4, 13), "Sobakruthu"),  # last day of the 2023-24 year
        (date(2024, 4, 14), "Krodhi"),  # Chithirai 1, 2024
        (date(2025, 1, 10), "Krodhi"),  # Margazhi in January belongs to 2024-25
        (date(2025, 4, 14), "Visuvavasu"),
    ],
)
def test_samvatsara_changes_on_chithirai_1(backend, when, name):
    assert day(backend, when).samvatsara.tamil == name


def test_ritu_and_tropical_ayana(backend):
    p = day(backend, date(2024, 4, 14))
    assert p.ritu.name == "Vasanta"  # Chithirai
    # Tropical rule: 14 April is after the March equinox, before the June solstice.
    q = day(backend, date(2024, 4, 14), ayana_rule=AyanaRule.TROPICAL_SOLSTICE)
    assert q.ayana.name == "Uttarayana"
    r = day(backend, date(2024, 7, 5), ayana_rule=AyanaRule.TROPICAL_SOLSTICE)
    assert r.ayana.name == "Dakshinayana"
    # Sidereal rule: 5 July 2024 is still Aani (before Karka sankranti, ~16 July).
    assert day(backend, date(2024, 7, 5)).ayana.name == "Uttarayana"


# -- amanta lunar month ----------------------------------------------------------------------


def test_lunar_month_chaitra_2024(backend):
    """The month opened by the 8 Apr 2024 new moon (Sun in Meena) is Chaitra."""
    p = day(backend, date(2024, 4, 13))
    lm = p.lunar_month
    assert lm.name == "Chaitra" and not lm.adhika
    assert lm.sun_sign_at_start == 11 and lm.sun_sign_at_end == 0
    assert lm.start < p.sunrise < lm.end


def test_adhika_shravana_2023(backend):
    """2023 had an adhika Shravana (amanta, 18 Jul - 16 Aug 2023): no sankranti inside."""
    adhika = day(backend, date(2023, 7, 25)).lunar_month
    nija = day(backend, date(2023, 8, 25)).lunar_month
    assert adhika.name == nija.name == "Shravana"
    assert adhika.adhika and not adhika.nija
    assert nija.nija and not nija.adhika
    assert adhika.sun_sign_at_start == adhika.sun_sign_at_end
    assert adhika.display_name == "Adhika Shravana"
    assert nija.display_name == "Nija Shravana"
    assert close(adhika.end, nija.start)


# -- kalams, muhurtas, hora ----------------------------------------------------------------------


def test_lord_portion_reproduces_published_columns():
    # Yamagandam (Jupiter) and Gulika (Saturn) day columns, docs/research/02 sec 6.1.
    assert [mu.lord_portion(4, w) for w in range(7)] == [5, 4, 3, 2, 1, 7, 6]
    assert [mu.lord_portion(6, w) for w in range(7)] == [7, 6, 5, 4, 3, 2, 1]
    # Night Gulika by the BPHS fifth-lord rule.
    assert [mu.lord_portion(6, w, night=True) for w in range(7)] == [3, 2, 1, 7, 6, 5, 4]


@pytest.mark.parametrize("offset", range(7))
def test_kalams_every_weekday(backend, offset):
    p = day(backend, date(2024, 4, 14) + timedelta(days=offset))  # 14 Apr 2024 = Sunday
    w = p.vara.index
    assert w == offset
    eighth = p.day_length / 8
    assert close(p.rahu_kalam.start, p.sunrise + (mu.RAHU_KALAM_PORTION[w] - 1) * eighth)
    assert close(p.rahu_kalam.end, p.rahu_kalam.start + eighth)
    assert close(p.kuligai.start, p.sunrise + (mu.lord_portion(6, w) - 1) * eighth)
    night_eighth = p.night_length / 8
    assert close(p.kuligai_night.start, p.sunset + (mu.lord_portion(6, w, True) - 1) * night_eighth)
    # Hora: first = weekday lord; the 25th would be the next weekday's lord.
    assert p.horas[0].lord == mu.WEEKDAY_LORDS[w]
    first = mu.CHALDEAN_ORDER.index(p.horas[0].lord)
    assert mu.CHALDEAN_ORDER[(first + 24) % 7] == mu.WEEKDAY_LORDS[(w + 1) % 7]
    assert p.horas[12].start == p.sunset and p.horas[-1].end == p.next_sunrise
    # Abhijit = 8th of 15: symmetric about the middle of the day.
    mid = p.sunrise + p.day_length / 2
    assert abs(((p.abhijit.start + p.abhijit.duration / 2) - mid).total_seconds()) < 1e-3
    assert (p.abhijit.note != "") == (w == 3)
    # Durmuhurtam count from the table.
    assert len(p.durmuhurtam) == len(mu.DURMUHURTAM[DurmuhurtamTable.COMMON][w])


def test_durmuhurtam_tuesday_night_and_variant(backend):
    tue = day(backend, date(2024, 4, 16))
    assert tue.vara.name == "Tuesday"
    night = [w for w in tue.durmuhurtam if "night" in w.note]
    assert len(night) == 1
    assert close(night[0].start, tue.sunset + 6 * tue.night_length / 15)
    var = day(backend, date(2024, 4, 16), durmuhurtam_table=DurmuhurtamTable.VARIANT_PYJHORA)
    vnight = [w for w in var.durmuhurtam if "night" in w.note]
    assert close(vnight[0].start, tue.sunset + 4 * tue.night_length / 15)


# -- Varjyam / Amrita ----------------------------------------------------------------------------


def test_varjyam_scaled_to_nakshatra(backend):
    p = day(backend, date(2024, 4, 13))  # Mrigashira at sunrise (G = 14)
    nak = p.nakshatras[0]
    assert nak.name == "Mrigashira"
    (v,) = [w for w in p.varjyam if "Mrigashira" in w.note]
    length = nak.end - nak.start
    assert close(v.start, nak.start + length * 14 / 60)
    assert close(v.end, v.start + length * 4 / 60)
    (a,) = [w for w in p.amrita_kalam if "Mrigashira" in w.note]
    assert close(a.start, nak.start + length * 38 / 60)


def test_varjyam_fixed_96_minutes(backend):
    p = day(backend, date(2024, 4, 13), varjyam_duration=VarjyamDuration.FIXED_96_MIN)
    (v,) = [w for w in p.varjyam if "Mrigashira" in w.note]
    assert v.duration == timedelta(minutes=96)
    assert v.start == p.nakshatras[0].start + timedelta(minutes=14 * 24)


def test_varjyam_tables_shape():
    assert len(mu.VARJYAM_GHATI) == len(mu.AMRITA_GHATI) == 27
    assert mu.VARJYAM_GHATI[0] == 50 and mu.VARJYAM_GHATI[18] == 56
    assert all(g + mu.VARJYAM_LENGTH_GHATI <= 60 for g in mu.VARJYAM_GHATI + mu.AMRITA_GHATI)


# -- Tamil daily items --------------------------------------------------------------------------


def test_chandrashtamam(backend):
    # (M) The 8th sign from Aries is Scorpio, so the Moon in Scorpio -> Aries natives.
    assert mu.chandrashtamam_rasi(7) == 0
    assert mu.chandrashtamam_rasi(0) == 5  # Moon in Aries: 8th from Virgo
    p = day(backend, date(2024, 4, 13))
    assert p.chandrashtamam[0].start <= p.sunrise
    assert p.chandrashtamam[-1].end >= p.next_sunrise
    for c in p.chandrashtamam:
        assert (c.natal_rasi_index + 7) % 12 == c.moon_sign_index
    assert p.chandrashtamam[0].moon_sign_index == p.moon_at_sunrise.sign_index


def test_default_tamil_tables(backend):
    # Default tables: Pambu Gowri, Soolam with Parigaram and duration, and
    # the Thirukanitha Tamil yogam.  Saturday 13 Apr 2024: Mrigashira then
    # Ardra, both Siddha on a Saturday; Soolam East, curd, 8 nazhigai.
    p = day(backend, date(2024, 4, 13))
    assert len(p.gowri) == 16 and p.nalla_neram
    assert [y.name for y in p.tamil_yogam] == ["Siddha", "Siddha"]
    s = p.soolam
    assert s is not None and (s.direction, s.parigaram, s.ghatis) == ("East", "Curd", 8)
    assert s.start == p.sunrise and (s.end - s.start).total_seconds() == 8 * 24 * 60
    assert not any("not supplied" in n for n in p.notes)


# Synthetic tables: they test the MECHANISM only and are not almanac data.
_SEQ = tuple(g.value for g in Gowri)
SYNTHETIC = TamilAlmanacTables(
    gowri_day=tuple(_SEQ for _ in range(7)),
    gowri_night=tuple(_SEQ[::-1] for _ in range(7)),
    soolam=tuple((f"dir{w}", f"remedy{w}") for w in range(7)),
    nalla_neram_fixed=tuple((("07:30", "08:30"),) for _ in range(7)),
    tamil_yogam=tuple(tuple("Siddha" if n % 2 else "" for n in range(27)) for _ in range(7)),
    source="synthetic test table",
)


def test_supplied_tamil_tables_mechanism(backend):
    p = day(backend, date(2024, 4, 13), tamil_tables=SYNTHETIC)
    assert len(p.gowri) == 16
    assert p.gowri[0].start == p.sunrise and p.gowri[7].end == p.sunset
    assert p.gowri[8].start == p.sunset and p.gowri[-1].end == p.next_sunrise
    good = [g for g in p.gowri if g.good]
    assert len(good) == 10  # 5 good names, day and night
    assert [w.start for w in p.nalla_neram] == [g.start for g in good]
    assert p.soolam.direction == "dir6" and p.soolam.parigaram == "remedy6"  # Saturday
    # Mrigashira (5, index 4) -> "", Ardra (6, index 5) -> "Siddha".
    assert [y.nakshatra for y in p.tamil_yogam] == ["Ardra"]
    assert p.tamil_yogam[0].end == p.next_sunrise


def test_nalla_neram_fixed_table(backend):
    p = day(
        backend,
        date(2024, 4, 13),
        tamil_tables=SYNTHETIC,
        nalla_neram_rule=NallaNeramRule.FIXED_TABLE,
    )
    (w,) = p.nalla_neram
    assert p.local(w.start).strftime("%H:%M") == "07:30"
    assert w.duration == timedelta(hours=1)


def test_tamil_tables_validate_shape():
    with pytest.raises(ValueError):
        TamilAlmanacTables(gowri_day=(("Amirtham",) * 8,) * 6)
    with pytest.raises(ValueError):
        TamilAlmanacTables(tamil_yogam=(("",) * 26,) * 7)
    with pytest.raises(ValueError):
        TamilAlmanacTables(nalla_neram_fixed=((),) * 3)
