# quick_astro_engine

An open-source (Apache-2.0), fully offline Vedic astrology calculation engine in Python. Planet positions come from NASA JPL's DE440 ephemeris through [Skyfield](https://rhodesmill.org/skyfield/). Astronomy, mathematics and traditional rules are kept in separate layers, and every traditional choice is a named setting.

**Status:** Phase 1 design is under review ([docs/](docs/README.md)). Phase 2 has a working, cross-checked prototype of the astronomical core and the D1 chart.

## What works today

* Apparent geocentric positions and speeds for the Sun, Moon and planets (true ecliptic of date).
* Rahu/Ketu as mean or true nodes.
* Ascendant, MC, and whole-sign, equal and Sripati houses.
* Seven ayanamsa models, including Lahiri as defined by the Indian Astronomical Ephemeris.
* Sign, nakshatra, pada and nakshatra lord.
* Birth time from an IANA time zone, a fixed offset or local mean time, with DST checks.
* Sunrise and sunset.

Measured against Swiss Ephemeris over 1901–2050: Sun and planets within 0.8″, Lahiri ayanamsa within 0.002″. Details: [docs/11_validation_strategy.md](docs/11_validation_strategy.md).

## Install (development)

```bash
pip install -e ".[dev,ephemeris]"   # ephemeris = JPL DE440 (1550–2650) from PyPI
pytest -q
```

To use your own kernel (for example de440s.bsp), set `QAE_EPHEMERIS=/path/to/de440s.bsp`. Nothing is downloaded at run time.

## Example

```python
from datetime import datetime
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.settings import Settings, NodeType, HouseSystem

birth = BirthData(datetime(1985, 3, 10, 14, 20), 17.385, 78.4867, timezone="Asia/Kolkata")
chart = rasi_chart(birth, Settings(node_type=NodeType.MEAN, house_system=HouseSystem.WHOLE_SIGN))

print(chart.lagna.sign, round(chart.lagna.degree_in_sign, 2))
for g in chart.grahas.values():
    print(g.body.value, g.sidereal.sign, round(g.sidereal.degree_in_sign, 2),
          g.sidereal.nakshatra, g.sidereal.pada, "R" if g.retrograde else "")
```

## Licensing

* Apache-2.0 (see [LICENSE](LICENSE) and [NOTICE](NOTICE)).
* Runtime dependencies are permissive. See [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) and [docs/05_licensing_audit.md](docs/05_licensing_audit.md).
* JPL ephemeris files are not part of this source tree. They are redistributed unmodified under NAIF's terms.
* Swiss Ephemeris (AGPL) appears only in an optional, temporary cross-check test and is never imported by the engine.
