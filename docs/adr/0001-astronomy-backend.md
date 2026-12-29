# ADR 0001 · Astronomy backend: Skyfield + JPL DE440

**Status:** accepted (owner, 29 Dec 2026) · **Context:** the engine needs the most accurate, permissively licensed, offline ephemeris.

**Decision:** All ephemeris access goes through `AstronomyBackend`. The only production implementation is Skyfield (MIT) reading an unmodified JPL SPK kernel. The default is DE440 via the `naif-de440` extra; DE440s, DE441 and DE442 are selectable with `QAE_EPHEMERIS`.

**Consequences:** nodes, ascendant, houses and ayanamsa are implemented in this project (done in the prototype). A second backend can be added later for independent cross-checks.
