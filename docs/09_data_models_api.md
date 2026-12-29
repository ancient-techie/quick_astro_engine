# 09 · Data models and API contracts

Deliverable 9. The core uses frozen standard-library dataclasses (no runtime dependency, fast, immutable). Pydantic v2 (MIT) is used only in the optional API layer, to validate requests and generate the JSON Schema for responses. That keeps the calculation core installable with three runtime dependencies.

## Conventions for every model

| Rule | Value |
|---|---|
| Angles | degrees, float64; longitudes normalised to [0, 360) |
| Speeds | degrees per day |
| Instants | timezone-aware `datetime` in UTC at the API boundary; Julian Date (TT) internally |
| Durations | `timedelta`; dasha boundaries rounded to the second only for display |
| Indices | sign 0 = Aries, nakshatra 0 = Ashwini, house 1..12, pada 1..4 |
| Names | English keys plus Sanskrit labels; localisation is a presentation concern |
| Provenance | every top-level result has `engine_version`, `ephemeris`, `settings` |

## Input models

### `BirthData` (implemented: `chart/birth.py`)

| Field | Type | Rule |
|---|---|---|
| `local_time` | naive `datetime` | wall-clock time as recorded |
| `latitude` | float | −90 < φ < 90, north positive |
| `longitude` | float | −180..180, east positive |
| `timezone` | IANA name, optional | exactly one of `timezone`, `utc_offset_hours`, `lmt` |
| `utc_offset_hours` | float, optional | −14..14 |
| `lmt` | bool | local mean time = longitude / 15 h |
| `fold` | 0/1, optional | required when a wall-clock time occurs twice (DST fall-back) |
| `elevation_m` | float | used for sunrise dip and topocentric options |

Validation errors are raised and never silently corrected: a DST-gap time is rejected, and an overlapping time without `fold` is rejected.

### `Settings` (implemented: `settings.py`; extended per phase)

| Setting | Values | Default (provisional) |
|---|---|---|
| `ayanamsa` | lahiri, true_chitra, raman, kp_old, kp_new, fagan_bradley, yukteshwar, … | lahiri |
| `node_type` | mean, true | mean |
| `house_system` | whole_sign, equal, sripati, placidus (KP) | whole_sign |
| `varga_conventions` | map division → convention id | Parashari for all |
| `dasha_year_days` | 365.25, 365.2422, 365.25636, 360 | 365.25 |
| `sunrise_definition` | centre_geometric ("Hindu"), upper_limb_refracted, centre_refracted | centre_geometric |
| `include_outer_planets` | bool | false |

## Result models

### `RasiChart` (implemented)

```text
RasiChart
  moment_utc: datetime
  jd_tt: float
  settings: Settings
  ayanamsa_deg: float
  lagna: SiderealPlacement
  midheaven_sidereal: float
  house_starts[12], house_middles[12]: float
  grahas: {Body: GrahaPosition}
  ephemeris: str                      # e.g. "de440s.bsp"

GrahaPosition
  body, tropical_longitude, latitude, speed, retrograde: bool
  sidereal: SiderealPlacement
  house: int

SiderealPlacement
  longitude, sign_index, sign, degree_in_sign,
  nakshatra_index, nakshatra, pada, nakshatra_lord, fraction_traversed
```

### Planned (later phases)

```text
Panchangam                     # one civil day at one place
  date, place, sunrise, sunset, next_sunrise, vara
  tithi[]: {index, name, paksha, start, end}       # every element that occurs that day
  nakshatra[], yoga[], karana[]
  rahu_kalam, yamagandam, gulika_kalam, abhijit, durmuhurtam[], varjyam[], amrita_kalam[]
  conventions: {sunrise_definition, month_system, ...}

VargaChart
  division: int, convention: str
  placements: {Body|"Lagna": sign_index}

DashaPeriod (recursive)
  lord: Body, level: 1..5, start: datetime, end: datetime
  sub_periods: [DashaPeriod]      # generated lazily on request

ShadbalaResult
  per planet: sthana{uchcha, saptavargaja, ojayugma, kendradi, drekkana},
              dig, kala{nathonnatha, paksha, tribhaga, abda, masa, vara, hora, ayana, yuddha},
              cheshta, naisargika, drik, total_virupas, total_rupas, required_rupas, ratio
  ishta_phala, kashta_phala

Ashtakavarga
  bav: {Body: [12 ints]}, sav: [12 ints], reductions: {...}

YogaMatch
  rule_id, name, category, variant, source, participants: [Body], houses: [int]
  explanation: str                # which predicates were satisfied
```

## Python API (contract)

```python
from quick_astro_engine import BirthData, Settings, rasi_chart        # Phase 2 (prototype exists)
from quick_astro_engine import panchangam                             # Phase 3
from quick_astro_engine import varga_chart                            # Phase 4
from quick_astro_engine import vimshottari                            # Phase 5
from quick_astro_engine import shadbala, ashtakavarga                 # Phase 6
from quick_astro_engine import find_yogas                             # Phase 7
```

All functions take `(birth, settings=None, backend=None)` and return immutable results. The backend argument allows injection of a test backend or a different kernel.

## JSON output (optional API layer)

* `GET /v1/chart?...` or the `qae chart` CLI returns `RasiChart` serialised as JSON.
* The schema is versioned (`"schema": "qae.chart/1"`) and published as JSON Schema generated by Pydantic.
* Breaking changes bump the schema major version; new fields are additive.
* The API layer is optional and offline: a local FastAPI (MIT) or stdlib HTTP server, never a hosted service.
