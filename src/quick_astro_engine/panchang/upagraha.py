"""Gulika and Mandi as points (upagrahas), from the Saturn portion of the day.

(T) BPHS 3.70 and its commentaries: divide daytime (or night) into eight
portions ruled by the weekday lord and the following lords; the portion
ruled by Saturn is Gulika Kalam.  The *point* Gulika is the ascendant rising
at the start of Saturn's portion and Mandi the ascendant at its middle
(docs/10 row 11; reported Jagannatha Hora default, UNVERIFIED).  A birth by
day uses the daytime portion; a birth by night uses the night portion that
follows the same Vedic day's sunset.

This reuses the Panchangam's Gulika Kalam windows, so the sunrise
definition and the night-lord rule are the Panchangam settings.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from ..astronomy import houses
from ..astronomy.skyfield_backend import SkyfieldBackend, get_backend
from ..chart.ayanamsa import resolve
from ..chart.birth import BirthData
from ..sidereal.ayanamsa import tropical_to_sidereal
from ..sidereal.nakshatra import SiderealPlacement, placement
from .core import panchangam
from .settings import PanchangSettings


@dataclass(frozen=True, slots=True)
class Upagrahas:
    gulika: SiderealPlacement
    mandi: SiderealPlacement
    gulika_time: datetime  # UTC, start of Saturn's portion
    mandi_time: datetime  # UTC, middle of Saturn's portion
    by_day: bool


def _ascendant(be: SkyfieldBackend, when: datetime, birth: BirthData, settings) -> float:
    eo = be.earth_orientation(when)
    ramc = houses.ramc_degrees(eo.gast_hours, birth.longitude)
    asc = houses.ascendant(ramc, eo.true_obliquity, birth.latitude)
    ayan = resolve(settings.ayanamsa, be).true(eo.jd_tt, eo.nutation_longitude)
    return tropical_to_sidereal(asc, ayan)


def gulika_mandi(
    birth: BirthData,
    settings: PanchangSettings | None = None,
    backend: SkyfieldBackend | None = None,
) -> Upagrahas:
    """(T) Sidereal Gulika and Mandi for a birth."""
    be = backend or get_backend()
    when = birth.to_utc()
    offset = birth.longitude / 15.0 if birth.lmt else birth.utc_offset_hours
    kwargs = {
        "timezone": birth.timezone,
        "utc_offset_hours": offset,
        "elevation_m": birth.elevation_m,
        "settings": settings,
        "backend": be,
    }
    local_day = birth.local_time.date()
    pc = panchangam(local_day, birth.latitude, birth.longitude, **kwargs)
    if when < pc.sunrise:  # before sunrise: still the previous Vedic day
        pc = panchangam(local_day - timedelta(days=1), birth.latitude, birth.longitude, **kwargs)
    by_day = pc.sunrise <= when < pc.sunset
    window = pc.kuligai if by_day else pc.kuligai_night
    mid = window.start + (window.end - window.start) / 2
    st = pc.settings
    return Upagrahas(
        gulika=placement(_ascendant(be, window.start, birth, st)),
        mandi=placement(_ascendant(be, mid, birth, st)),
        gulika_time=window.start,
        mandi_time=mid,
        by_day=by_day,
    )
