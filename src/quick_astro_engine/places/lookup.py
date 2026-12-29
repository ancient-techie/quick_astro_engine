"""Offline place lookup over the bundled GeoNames extract (M).

The data file (``data/cities15000.csv.gz``, built by :mod:`.build_data`)
holds every GeoNames populated place with population >= 15 000 (about
34 000 rows) with its IANA time zone.  Lookup is case-, accent- and
punctuation-insensitive and ranks candidates by match quality, then by
population:

=====  ==========================================================
rank   match
=====  ==========================================================
0      query equals the place's name (or its ASCII form)
1      query equals one of the kept alternate names (e.g. "Madras")
2      the name starts with the query
3      an alternate name starts with the query
4      the query occurs inside the name
=====  ==========================================================

``country`` filters by ISO 3166-1 alpha-2 code ("IN") or English country
name ("India").  A query of the form ``"Hyderabad, PK"`` or
``"Hyderabad, Pakistan"`` sets the country filter when ``country`` is not
given.  Coordinates and zones are those of GeoNames, which notes they may
be imprecise; a birth chart should use the exact birthplace when known.
"""

from __future__ import annotations

import csv
import gzip
import io
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources

CITIES_FILE = "cities15000.csv.gz"
COUNTRIES_FILE = "countries.csv.gz"

_PUNCT = re.compile(r"[^0-9a-z]+")


def ascii_fold(text: str) -> str:
    """(M) NFKD decomposition with combining marks and other non-ASCII dropped."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def normalize(text: str) -> str:
    """(M) Folded form used for matching: ASCII, lower case, punctuation as single spaces."""
    return _PUNCT.sub(" ", ascii_fold(text).casefold()).strip()


@dataclass(frozen=True, slots=True)
class Place:
    """One GeoNames populated place."""

    name: str
    country: str  # ISO 3166-1 alpha-2
    admin1: str  # GeoNames admin-1 code (names are not bundled)
    latitude: float
    longitude: float
    timezone: str  # IANA
    population: int
    country_name: str = ""
    geonameid: int = 0


@dataclass(frozen=True, slots=True)
class _Row:
    place: Place
    key: str
    alternates: tuple[str, ...]


def _read(name: str) -> list[list[str]]:
    blob = resources.files(__package__).joinpath("data", name).read_bytes()
    text = gzip.decompress(blob).decode("utf-8")
    lines = (ln for ln in io.StringIO(text) if not ln.startswith("#"))
    return list(csv.reader(lines))


@lru_cache(maxsize=1)
def countries() -> dict[str, str]:
    """ISO alpha-2 code -> English country name (GeoNames)."""
    return {iso: name for iso, name in _read(COUNTRIES_FILE)}


@lru_cache(maxsize=1)
def _rows() -> tuple[_Row, ...]:
    names = countries()
    out = []
    for gid, name, asciiname, cc, admin1, lat, lon, tz, pop, alts in _read(CITIES_FILE):
        place = Place(
            name=name,
            country=cc,
            admin1=admin1,
            latitude=float(lat),
            longitude=float(lon),
            timezone=tz,
            population=int(pop),
            country_name=names.get(cc, ""),
            geonameid=int(gid),
        )
        keys = {normalize(a) for a in alts.split("|") if a}
        out.append(_Row(place, normalize(asciiname or name), tuple(sorted(keys))))
    return tuple(out)


def _country_code(country: str) -> str:
    c = country.strip()
    if len(c) == 2 and c.upper() in countries():
        return c.upper()
    wanted = normalize(c)
    for iso, name in countries().items():
        if normalize(name) == wanted:
            return iso
    raise ValueError(f"unknown country {country!r}: give an ISO 3166-1 alpha-2 code or a name")


def _rank(row: _Row, q: str) -> int | None:
    if row.key == q:
        return 0
    if q in row.alternates:
        return 1
    if row.key.startswith(q):
        return 2
    if any(a.startswith(q) for a in row.alternates):
        return 3
    if q in row.key:
        return 4
    return None


def find_place(query: str, country: str | None = None, limit: int = 5) -> list[Place]:
    """(M) Places matching ``query``, best match first, then larger population first."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    text = query
    if country is None and "," in query:
        head, tail = query.rsplit(",", 1)
        try:
            country = _country_code(tail)
            text = head
        except ValueError:
            pass  # not a country: search for the whole text
    q = normalize(text)
    if not q:
        raise ValueError("empty query")
    code = _country_code(country) if country is not None else None
    hits = []
    for row in _rows():
        if code is not None and row.place.country != code:
            continue
        r = _rank(row, q)
        if r is not None:
            hits.append((r, -row.place.population, row.place.geonameid, row.place))
    hits.sort(key=lambda h: h[:3])
    return [h[3] for h in hits[:limit]]
