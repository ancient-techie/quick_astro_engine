# ADR 0006 · Panchangam reference: Tamil Thirukanitha

**Status:** accepted (owner, 29 Dec 2026).

**Context:** Almanacs differ in method (Drik/Thirukanitha vs Vakya), sunrise definition, month system and lookup tables. The engine needs one reference to test against.

**Decision:**
* The Panchangam engine targets a **Tamil Thirukanitha** almanac (modern-astronomy based).
* The civil month is the **Tamil solar month** (Chithirai–Panguni, from the Sun's sidereal sign entry), and the samvatsara follows the Tamil year from Chithirai 1.
* The amanta lunar month is also reported.
* Output includes Tamil names, plus the Tamil daily items listed in docs/02_feature_inventory.md.

**Out of scope:** Vakya Panchangam. It uses traditional verse formulas, not modern astronomy, so its tithi and nakshatra times can differ by an hour or more.

**Open:**
* The specific publisher and the place it is calculated for (usually Chennai).
* Its sunrise definition, month day-start rule and ayanamsa variant.
* Its Nalla Neram / Gowri, Soolam and Tamil yogam tables.

All of these come from sample pages supplied by the owner.
