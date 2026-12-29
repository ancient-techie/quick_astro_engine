"""Birth data: validation and conversion of local clock time to UTC.

Civil time is ambiguous in three ways the engine makes explicit instead of
guessing silently:

* a fixed UTC offset (``utc_offset_hours``) - what the birth record says;
* an IANA zone (``timezone``) - historical offsets and DST from tzdata;
* local mean time (``lmt=True``) - offset = longitude / 15 h, for old
  records kept in local solar time.

Exactly one of these must be given.  For IANA zones, clock times that do
not exist (spring-forward gap) are rejected and times that occur twice
(fall-back overlap) require ``fold`` to be set.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class BirthData:
    local_time: datetime  # naive wall-clock time
    latitude: float  # degrees, north positive
    longitude: float  # degrees, east positive
    timezone: str | None = None  # IANA name, e.g. "Asia/Kolkata"
    utc_offset_hours: float | None = None
    lmt: bool = False
    fold: int | None = None  # 0 or 1, only for repeated wall-clock times
    elevation_m: float = 0.0
    name: str = field(default="", compare=False)

    def __post_init__(self) -> None:
        if self.local_time.tzinfo is not None:
            raise ValueError("local_time must be naive; give the zone separately")
        if not -90.0 < self.latitude < 90.0:
            raise ValueError("latitude must be strictly between -90 and 90")
        if not -180.0 <= self.longitude <= 180.0:
            raise ValueError("longitude must be between -180 and 180")
        given = sum((self.timezone is not None, self.utc_offset_hours is not None, self.lmt))
        if given != 1:
            raise ValueError("give exactly one of timezone, utc_offset_hours or lmt=True")
        if self.utc_offset_hours is not None and not -14 <= self.utc_offset_hours <= 14:
            raise ValueError("utc_offset_hours must be within -14..14")

    def to_utc(self) -> datetime:
        if self.utc_offset_hours is not None:
            tz = timezone(timedelta(hours=self.utc_offset_hours))
            return self.local_time.replace(tzinfo=tz).astimezone(UTC)
        if self.lmt:
            tz = timezone(timedelta(hours=self.longitude / 15.0))
            return self.local_time.replace(tzinfo=tz).astimezone(UTC)
        zone = ZoneInfo(self.timezone)  # type: ignore[arg-type]
        earlier = self.local_time.replace(tzinfo=zone, fold=0)
        later = self.local_time.replace(tzinfo=zone, fold=1)
        if earlier.utcoffset() != later.utcoffset():
            # Either a gap (time skipped) or an overlap (time repeated).
            roundtrip = earlier.astimezone(UTC).astimezone(zone)
            if roundtrip.replace(tzinfo=None) != self.local_time:
                raise ValueError(f"{self.local_time} does not exist in {self.timezone} (DST gap)")
            if self.fold is None:
                raise ValueError(
                    f"{self.local_time} occurs twice in {self.timezone}; set fold=0 "
                    "for the first occurrence or fold=1 for the second"
                )
            chosen = later if self.fold == 1 else earlier
        else:
            chosen = earlier
        return chosen.astimezone(UTC)
