# quick_astro_engine

An open-source (Apache-2.0), fully offline Vedic astrology calculation engine in Python. Planet positions come from NASA JPL's DE440 ephemeris through [Skyfield](https://rhodesmill.org/skyfield/). Astronomy, mathematics and traditional rules are kept in separate layers, and every traditional choice is a named setting.

**Status: v0.9.0 (release candidate).** All Parashari features in the design are implemented and tested (1,260 tests). v1.0.0 follows once results are checked against the owner's reference data (Jagannatha Hora exports, Tamil Thirukanitha almanac pages, JPL Horizons fixtures). See [docs/13_roadmap.md](docs/13_roadmap.md).

## Features

| Area | What you get |
|---|---|
| Astronomy | JPL DE440 positions and speeds, mean/true Rahu-Ketu, ascendant, whole-sign/equal/Sripati/Placidus houses, sunrise/sunset, moon phases, sankrantis |
| Ayanamsa | Lahiri (IAE), Lahiri ICRC/1940, Raman, KP, Yukteshwar, Fagan-Bradley, True Chitra, True Pushya, or your own value |
| Panchangam | Tithi, vara, nakshatra, yoga, karana with start/end times; Tamil month/date and year; Rahu Kalam, Yamagandam, Kuligai, Abhijit, Durmuhurtam, Varjyam, Amrita Kalam, horas; Gulika/Mandi |
| Charts | D1 with dignity, friendships, aspects, combustion, planetary war, lordships, functional nature; D2–D60 (BPHS + 50 named variants) |
| Dasha | Vimshottari to 5 levels, selectable year length |
| Strength | Shadbala (every component), Ishta/Kashta, Bhava Bala, Ashtakavarga with reductions |
| Rules | 75 yoga/dosha rules with citations, variants and explanations |
| Transits | Ingresses, stations, natal conjunctions, Sade Sati, gochara, Ashtakavarga transits |
| Matching | Ashtakoota (36 points), Tamil 10 Porutham |
| Output | Typed results, JSON with provenance, `qae` CLI, optional local HTTP API |

Measured against JPL Horizons (1,400 positions, 1850–2150): within 0.07″ after the frame-model offset (0.37″ absolute). Earlier cross-checks against Swiss Ephemeris: ayanamsas within 0.03″, Placidus cusps within 0.0004″. A full horoscope takes about 40 ms. Details: [docs/11_validation_strategy.md](docs/11_validation_strategy.md), [docs/user_guide.md](docs/user_guide.md).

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
* Swiss Ephemeris (AGPL) was used only as a temporary development cross-check and has been removed; validation now relies on JPL Horizons and published almanac data.
