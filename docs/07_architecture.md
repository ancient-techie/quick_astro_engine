# 07 · System architecture and module dependencies

Deliverables 7 (system architecture diagram) and 8 (module dependency diagram).

## Design rules

1. **Layers only depend downward.** Astronomy knows nothing about astrology; charts know nothing about interpretation.
2. **Facts, maths and traditions are kept apart.** Every function is tagged in its docstring as (A) astronomical fact, (M) mathematical definition or (T) traditional convention. Every (T) choice is a named setting.
3. **Pure functions over state.** Every layer above the backend is pure: same inputs and settings give the same output, which makes it cacheable and testable in isolation.
4. **One backend interface.** All ephemeris access goes through `AstronomyBackend` (`astronomy/backend.py`). Skyfield + JPL DE is the only production backend; a second, independent backend can be added for cross-checking.
5. **Results carry provenance.** Every result records the settings, ephemeris file and engine version that produced it.

## System architecture (deliverable 7)

```mermaid
flowchart TB
    subgraph IN["1 · Input & validation"]
        BD["BirthData<br/>local time + IANA zone / offset / LMT<br/>lat, lon, elevation"]
        ST["Settings<br/>ayanamsa · nodes · houses · vargas · dasha year"]
    end

    subgraph AST["2 · Astronomical engine (A + M only)"]
        BE["AstronomyBackend protocol"]
        SKY["SkyfieldBackend<br/>JPL DE440s / DE440 / DE441"]
        NODES["Lunar nodes<br/>mean · true"]
        HOUSES["Asc / MC / cusps"]
        RISE["Rise / set · moon phases"]
    end

    subgraph SID["3 · Sidereal conversion"]
        AYA["Ayanamsa models"]
        NAK["Sign · nakshatra · pada"]
    end

    subgraph ASTRO["Astrological calculation (T, configurable)"]
        PAN["4 · Panchangam<br/>tithi · vara · nakshatra · yoga · karana<br/>kalams · muhurtas"]
        D1["5 · Horoscope (D1)<br/>grahas · lagna · bhavas"]
        VAR["6 · Divisional charts D2–D60"]
        DAS["7 · Dasha engine<br/>Vimshottari (+ pluggable)"]
        STR["8 · Strength<br/>Shadbala · Bhavabala · Ashtakavarga"]
        TRN["10 · Transits & compatibility"]
    end

    subgraph RULES["9 · Rules engine (interpretation)"]
        YOG["Yogas · doshas<br/>declarative rule files with citations"]
    end

    OUT["11 · Structured output<br/>typed result objects → JSON (versioned schema)"]
    API["12 · Optional API / CLI / UI"]

    BD --> SKY
    ST --> AYA & D1 & VAR & DAS & STR & YOG
    BE --- SKY
    SKY --> NODES & HOUSES & RISE
    SKY --> AYA --> NAK
    NODES --> D1
    HOUSES --> D1
    NAK --> D1 & PAN
    RISE --> PAN
    D1 --> VAR --> STR
    D1 --> DAS
    D1 --> STR
    D1 --> TRN
    D1 & VAR & STR --> YOG
    PAN & D1 & VAR & DAS & STR & YOG & TRN --> OUT --> API
```

## Module dependency diagram (deliverable 8)

Arrows mean "imports". Anything not shown may not import anything above it.

```mermaid
flowchart LR
    constants
    settings --> constants
    settings --> sidereal
    astronomy.backend --> constants
    astronomy.lunar_nodes
    astronomy.houses
    astronomy.skyfield_backend --> astronomy.backend
    astronomy.skyfield_backend --> astronomy.lunar_nodes
    astronomy.skyfield_backend -. "skyfield, jplephem, numpy" .-> EXT[(3rd-party)]
    sidereal --> constants
    chart.birth -. zoneinfo/tzdata .-> EXT
    chart.rasi --> astronomy.skyfield_backend & astronomy.houses & sidereal & settings & chart.birth
    panchang --> astronomy.backend & sidereal
    vargas --> chart.rasi
    dasha --> chart.rasi
    strength --> chart.rasi & vargas
    rules --> chart.rasi & vargas & strength
    output --> panchang & chart.rasi & vargas & dasha & strength & rules
    api --> output
```

Enforced in CI with an import-linter style test (planned, Phase 2): for example, `astronomy.*` may not import `chart`, `dasha`, `strength` or `rules`.

## Package layout

```
src/quick_astro_engine/
  constants.py            (M/T) bodies, signs, nakshatras, dasha order
  settings.py             every traditional choice as an enum
  astronomy/              (A/M) no astrology here
    backend.py            AstronomyBackend protocol + result types
    skyfield_backend.py   Skyfield + JPL implementation
    lunar_nodes.py        mean / true node
    houses.py             ascendant, MC, Porphyry/Sripati, equal, whole-sign
  sidereal/
    ayanamsa.py           epoch-defined models + star-based (True Chitra, planned)
    nakshatra.py          sign / nakshatra / pada
  chart/
    birth.py              birth data validation, civil time → UTC
    rasi.py               D1
  panchang/   vargas/   dasha/   strength/   rules/   transit/   output/   (later phases)
  rules/data/*.json       yoga and dosha definitions (JSON, with citations; shipped as package data)
tests/                    unit, integration, regression, validation
docs/                     these documents
```

## Backend interface

```python
class AstronomyBackend(Protocol):
    name: str
    def jd_tt(self, moment_utc: datetime) -> float: ...
    def body(self, moment_utc: datetime, body: Body) -> EclipticPosition: ...
    def earth_orientation(self, moment_utc: datetime) -> EarthOrientation: ...
    def sun_events(self, start_utc, end_utc, latitude, longitude,
                   elevation_m=0.0, horizon_degrees=None) -> list[tuple[datetime, bool]]: ...
```

`EclipticPosition` is the apparent geocentric longitude, latitude and distance (with rates per day) in the true ecliptic and equinox of date. `EarthOrientation` holds Δψ, Δε, mean and true obliquity and GAST, so that ascendant, ayanamsa and planets all use one consistent equinox.

## Extension points

| Extension | Mechanism |
|---|---|
| New ayanamsa | Add an `AyanamsaModel` (epoch + value + source) or a star-based model |
| New house system | Function in `astronomy/houses.py` + enum value |
| New varga convention | Register a mapping function under a `(division, convention)` key |
| New dasha system | Implement `DashaSystem` (sequence, years, starting rule, year length) |
| New yoga / dosha | Add a JSON rule in `rules/data/`; no code change unless a new predicate is needed |
| Jaimini / KP / Western | New packages on top of `chart.rasi`; KP needs Placidus and sub-lords |
| Second ephemeris backend | Implement `AstronomyBackend`; run the same validation suite |
