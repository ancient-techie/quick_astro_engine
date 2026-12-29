# User guide

`quick_astro_engine` computes Vedic (Parashari) astrology from first principles, fully offline. This guide shows how to install it, use the `qae` command, and call it from Python.

## 1. Install

```bash
pip install "quick-astro-engine[ephemeris]"     # engine + JPL DE440 (1550–2650), ~115 MB
```

* **Your own ephemeris file.** Point the engine at it (for example the lighter DE440s, 1849–2150): `export QAE_EPHEMERIS=/path/to/de440s.bsp`.
* **Air-gapped machines.** Copy the wheels and run `pip install --no-index --find-links ./wheels quick-astro-engine[ephemeris]`.
* **No network at run time.** Nothing is ever downloaded while the engine runs.

## 2. Command line

Every command takes the birth details:

* `--date YYYY-MM-DD` and `--time HH:MM[:SS]` (local clock time);
* `--lat` and `--lon` (north and east positive);
* exactly one of `--tz Asia/Kolkata`, `--offset 5.5` or `--lmt`.

Add `--json` for machine-readable output.

```bash
B="--date 1990-05-01 --time 10:30 --lat 13.0827 --lon 80.2707 --tz Asia/Kolkata"

qae chart $B                       # D1: lagna, grahas, nakshatra, pada, house
qae chart $B --houses placidus --nodes true --ayanamsa kp_old
qae varga $B -d 9                  # any of D1 D2 D3 D4 D7 D9 D10 D12 D16 D20 D24 D27 D30 D40 D45 D60
qae varga $B -d 2 --convention parivritti
qae dasha $B --depth 2             # Vimshottari, Maha + Antar
qae dasha $B --depth 3 --year savana_360
qae strength $B                    # Shadbala summary + Sarvashtakavarga
qae yogas $B                       # yogas/doshas with explanations (--all for every rule)
qae horoscope $B > me.json         # everything above as one JSON document
qae sadesati $B                    # Sade Sati and Ashtama Shani periods

qae panchang --date 2025-04-14 --lat 13.0827 --lon 80.2707 --tz Asia/Kolkata
qae ingress --body saturn --from 2025-01-01 --to 2026-12-31      # sidereal sign changes
qae match --bride-date 1992-02-10 --bride-time 06:15 --bride-lat 13.08 --bride-lon 80.27 --bride-tz Asia/Kolkata \
          --groom-date 1989-08-21 --groom-time 06:15 --groom-lat 13.08 --groom-lon 80.27 --groom-tz Asia/Kolkata
qae serve                          # local JSON API on http://127.0.0.1:8765/v1/...
qae chart --date 1990-05-01 --time 10:30 --place "Chennai"      # offline city lookup instead of lat/lon/tz
qae place Hyderabad --country PK
qae eclipses --from 2026-01-01 --to 2027-12-31
qae choghadiya --date 2025-04-13 --place Chennai
```

Births during a repeated daylight-saving hour need `--fold 0` (first occurrence) or `--fold 1` (second). Clock times skipped by daylight saving are rejected.

## 3. Python

```python
from datetime import datetime
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart
from quick_astro_engine.settings import Settings, NodeType, HouseSystem
from quick_astro_engine.sidereal.ayanamsa import Ayanamsa
from quick_astro_engine.constants import Body

birth = BirthData(datetime(1990, 5, 1, 10, 30), 13.0827, 80.2707, timezone="Asia/Kolkata")
chart = rasi_chart(birth, Settings(ayanamsa=Ayanamsa.LAHIRI, node_type=NodeType.MEAN,
                                   house_system=HouseSystem.WHOLE_SIGN))
moon = chart.grahas[Body.MOON]
print(chart.lagna.sign, moon.sidereal.sign, moon.sidereal.nakshatra, moon.sidereal.pada)
```

### Divisional charts

```python
from quick_astro_engine.vargas import varga_chart, VargaConvention, DIVISIONS
d9 = varga_chart(chart, 9)                                   # BPHS
d3 = varga_chart(chart, 3, VargaConvention.PARIVRITTI)       # named variant
```

### Dasha

```python
from quick_astro_engine.dasha import vimshottari, DashaSettings, YearLength
tl = vimshottari(chart, DashaSettings(year_length=YearLength.JULIAN_365_25))
tl.mahadashas[0].sub_periods()          # Antardashas, generated on demand
tl.at(datetime.now().astimezone(), depth=3)   # running Maha-Antar-Pratyantar
```

### Strength

```python
from quick_astro_engine.strength import shadbala, bhava_bala, ashtakavarga, StrengthSettings
sb = shadbala(birth, chart=chart)                       # Raman profile by default
sat = sb.planets[Body.SATURN]       # .sthana .dig .kala .cheshta .naisargika .drik
print(sat.total_rupas, sat.required_rupas, sat.ratio)
av = ashtakavarga(chart)                                # .bav, .sav (sums to 337), reductions
```

### Yogas and doshas

```python
from quick_astro_engine.rules import find_yogas
report = find_yogas(chart, strength={b: p.ratio for b, p in sb.planets.items()})
for m in report:
    print(m.name, m.status.value, m.tradition.value, m.explanation)
```

### Panchangam (Tamil Thirukanitha style)

```python
from datetime import date
from quick_astro_engine.panchang import panchangam
pc = panchangam(date(2025, 4, 14), 13.0827, 80.2707, timezone="Asia/Kolkata")
print(pc.tamil_date.month, pc.tamil_date.day, pc.samvatsara.name, pc.vara.name)
for t in pc.tithis:
    print(t.name, t.start, t.end)
print(pc.rahu_kalam.start, pc.rahu_kalam.end)
```

The Tamil daily tables ship with published defaults (`panchang.tamil_tables.THIRUKANITHA_DEFAULT`): Gowri (Pambu), Soolam with Parigaram and its time window, and the Thirukanitha Tamil yogam. Nalla Neram is derived from Gowri. To use your own almanac's tables, pass a `TamilAlmanacTables` in `PanchangSettings(tamil_tables=...)`. Gulika and Mandi as points: `quick_astro_engine.panchang.upagraha.gulika_mandi(birth)`.

### Transits and matching

```python
from datetime import datetime, UTC
from quick_astro_engine.transit import find_ingresses, saturn_transits_for_chart, ashtakoota, porutham
ing = find_ingresses(Body.JUPITER, datetime(2025, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC))
ss = saturn_transits_for_chart(chart, datetime(2020, 1, 1, tzinfo=UTC), datetime(2040, 1, 1, tzinfo=UTC))
ak = ashtakoota(chart, chart)                                # bride, groom: charts or Moon longitudes
print(ak.total, [(k.name, k.points) for k in ak.kootas])
print(porutham(chart, chart).matched_count)
```

### Many instants at once

A timeline, an animation or a search over decades asks for thousands of
positions; one chart per instant spends nearly all its time on set-up. The
batch functions take an array of instants and make one vectorised call per
body (each element equal to the chart's value to a few milliarcseconds):

```python
import numpy as np
from datetime import datetime, UTC
from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.chart.batch import sidereal_positions, ascendants
from quick_astro_engine.constants import Body

be = get_backend()
start = be.utc_jd(datetime(2026, 1, 1, tzinfo=UTC))      # civil Julian Date
days = start + np.arange(366)                            # a year, daily
pos = sidereal_positions(days, (Body.SATURN, Body.RAHU))
print(pos[Body.SATURN].longitude[:3], pos[Body.SATURN].speed[:3])
lagna = ascendants(days, 13.0827, 80.2707)               # Chennai
```

Moonrise and moonset: `be.moon_events(start_utc, end_utc, lat, lon)` (the
apparent upper limb), or `ecliptic_point=True` for the "Hindu" rising of the
Moon's ecliptic point.

### Star-based and custom ayanamsas

```python
from quick_astro_engine.sidereal.ayanamsa import Ayanamsa, AyanamsaModel
rasi_chart(birth, Settings(ayanamsa=Ayanamsa.TRUE_CHITRA))   # Spica fixed at 180°
mine = AyanamsaModel("mine", "My ayanamsa", 2451545.0, 23.85, "my source")  # value at J2000 TT
rasi_chart(birth, Settings(ayanamsa=mine))
```

### Everything at once, and JSON

```python
from quick_astro_engine.report import horoscope
from quick_astro_engine.output import to_json
h = horoscope(birth)
open("me.json", "w").write(to_json(h, "horoscope"))
```

Every JSON document has the envelope `{"schema": "qae/1", "kind", "provenance", "data"}`. `provenance` records the engine, Skyfield and NumPy versions and the ephemeris file, so results can be reproduced.

## 4. Conventions and settings

Every traditional choice is a setting, and results record the settings used. Defaults and alternatives with sources are listed in [10_formula_references.md](10_formula_references.md).

| Area | Default | Change with |
|---|---|---|
| Ayanamsa | Lahiri (Indian Astronomical Ephemeris) | `Settings(ayanamsa=...)`, `--ayanamsa` |
| Rahu/Ketu | mean node | `NodeType.TRUE`, `--nodes true` |
| Houses | whole sign | `HouseSystem.EQUAL/SRIPATI/PLACIDUS`, `--houses` |
| Vargas | BPHS rules | `VargaConvention`, `--convention` |
| Dasha year | 365.25 days | `YearLength`, `--year` |
| Strength | B.V. Raman's method | `StrengthSettings(profile=StrengthProfile.BPHS)` |
| Yogas | classical + labelled later-tradition doshas | `find_yogas(profile="all" / "classical")` |

Items marked `UNVERIFIED` in code and in [14_risks_feasibility.md](14_risks_feasibility.md) are implemented, but await confirmation from a clean printed source.

## 5. Accuracy

* Planetary positions come from NASA JPL DE440.
* Compared with Swiss Ephemeris over 1901–2050:
  * Sun and planets agree within 0.8″;
  * Lahiri ayanamsa within 0.002″, and it matches the Indian Astronomical Ephemeris;
  * Placidus houses within 0.0004″.
* Birth times before 1972 are treated as UT1 (civil time then followed the Earth's rotation).

For perspective, a one-minute error in the birth time moves the lagna by about 15′ and dasha dates by days. See [11_validation_strategy.md](11_validation_strategy.md).
