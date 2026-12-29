"""Offline place lookup (name -> coordinates and IANA time zone).

Usage::

    from quick_astro_engine.places import find_place
    chennai = find_place("Chennai")[0]   # Place(name='Chennai', country='IN', ...)

Data: GeoNames ``cities15000`` (populated places with population >= 15 000),
bundled as ``places/data/cities15000.csv.gz`` and regenerated with
``python -m quick_astro_engine.places.build_data`` (see that module).
The data are not covered by the package's Apache-2.0 licence; see
:data:`ATTRIBUTION` and ``places/data/NOTICE.txt``.

This package is standalone: it imports nothing from the astrology layers.
"""

from .lookup import Place, countries, find_place, normalize

#: Required attribution for the bundled data (CC BY 4.0 section 3(a)).
ATTRIBUTION = (
    "Place names, coordinates, populations and time zones: GeoNames "
    "(https://www.geonames.org/), licensed under the Creative Commons Attribution 4.0 "
    "International licence (https://creativecommons.org/licenses/by/4.0/). Extracted "
    "unchanged except for column selection, ASCII folding of names and filtering of "
    "alternate names, from the cities15000 and countries files distributed in the "
    "geonamescache 3.0.2 package (MIT licence, (C) 2021 Ramiro Gomez). Provided 'as is', "
    "without warranty."
)

__all__ = ["ATTRIBUTION", "Place", "countries", "find_place", "normalize"]
