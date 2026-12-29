# 02 · Complete feature inventory

Deliverable 2. Status (29 Dec 2026, v0.9.0): ✅ implemented and tested · 🟡 designed · ⚪ needs a source or owner data to confirm. Layer: AST astronomy, SID sidereal, PAN Panchangam, CHT chart, VAR vargas, DAS dasha, STR strength, RUL rules, TRN transit, OUT output.

| Area | Feature | Layer | Phase | Status |
|---|---|---|---|---|
| Input | Birth data validation; IANA / offset / LMT; DST gap and overlap | CHT | 2 | ✅ |
| Input | Pre-1955 Indian local time override table (Bombay, Calcutta, Madras time) | CHT | 3 | ⚪ needs primary source |
| Input | Offline place lookup (GeoNames cities ≥ 15,000, CC BY 4.0) | OUT | 10 | ✅ |
| Astronomy | Sun, Moon, Mercury–Saturn apparent positions and speeds | AST | 2 | ✅ |
| Astronomy | Uranus, Neptune, Pluto (optional) | AST | 2 | ✅ |
| Astronomy | Mean / true Rahu–Ketu | AST | 2 | ✅ |
| Astronomy | Nutation, obliquity, sidereal time | AST | 2 | ✅ |
| Astronomy | Ascendant, MC | AST | 2 | ✅ |
| Astronomy | Polar-latitude ascendant rule + warning | AST | 2 | ✅ |
| Astronomy | Houses: whole-sign, equal, Sripati | AST | 2 | ✅ |
| Astronomy | Houses: Placidus (KP) | AST | 2 | ✅ |
| Astronomy | Sunrise/sunset (selectable definition) | AST | 2 | ✅ |
| Astronomy | Moon phases, sankranti times, lunar and solar eclipses (global; local solar visibility not implemented) | AST | 3 | ✅ |
| Astronomy | Planetary stations, declination | AST | 4 | ✅ |
| Sidereal | Epoch ayanamsas (7 models) | SID | 2 | ✅ |
| Sidereal | Star-based ayanamsas (True Chitra, Pushya-paksha) | SID | 3 | ✅ |
| Sidereal | Custom ayanamsa (user value at epoch) | SID | 3 | ✅ |
| Sidereal | Sign / nakshatra / pada / lord | SID | 2 | ✅ |
| Panchangam | Tithi, vara, nakshatra, yoga, karana with times | PAN | 3 | ✅ |
| Panchangam | Rahu Kalam, Yamagandam, Gulika Kalam (day; night for Gulika/Yama) | PAN | 3 | ✅ |
| Panchangam | Abhijit Muhurta | PAN | 3 | ✅ |
| Panchangam | Durmuhurtam | PAN | 3 | ✅ mechanism; ⚪ table variants |
| Panchangam | Varjyam, Amrita Kalam | PAN | 3 | ✅ mechanism; ⚪ Amrita table single-source |
| Panchangam | Hora, Choghadiya | PAN | 3 | ✅ (⚪ Choghadiya good/bad labels) |
| Panchangam | Tamil solar month and date (sankranti-based), Tamil samvatsara, ritu, ayana | PAN | 3 | ✅ (day-start rule ⚪) |
| Panchangam | Lunar month (amanta/purnimanta), adhika/kshaya | PAN | 3 | ✅ |
| Panchangam | Tamil daily items: Nalla Neram, Gowri Nalla Neram, Soolam and Parigaram, Chandrashtamam, Amirtha/Siddha/Marana yogam, nazhigai times | PAN | 3 | ✅ mechanism and Chandrashtamam; ⚪ Gowri/Nalla Neram/Soolam/Tamil-yogam tables ship empty until the owner's almanac pages arrive |
| Output | Tamil names for all Panchangam elements | OUT | 3 | ✅ |
| Chart | D1 placements and houses | CHT | 2 | ✅ |
| Chart | Dignity, moolatrikona, own sign, friendship (3 kinds) | CHT | 4 | ✅ |
| Chart | Combustion, retrograde, planetary war | CHT | 4 | ✅ |
| Chart | Aspects (graha drishti, sphuta virupas), conjunctions | CHT | 4 | ✅ |
| Chart | House lords, kendra/trikona/dusthana groups, functional nature, yogakaraka | CHT | 4 | ✅ |
| Chart | Upagrahas (Gulika, Mandi; others later) | CHT | 4 | ✅ |
| Vargas | D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45, D60 (BPHS) | VAR | 4 | ✅ |
| Vargas | Named variants (D2 cyclic/Kashinatha, D3 Jagannatha/Somanatha, D24 PVR, D60 variants …) | VAR | 4 | ✅ (⚪ some ) |
| Vargas | D60 deity names | VAR | 4 | ✅ mechanism; ⚪ edition differences |
| Dasha | Vimshottari 5 levels, year-length setting, lazy generation | DAS | 5 | ✅ |
| Dasha | Plug-in interface (Yogini, Ashtottari, Chara later) | DAS | 5 | ✅ |
| Strength | Shadbala (all sub-components) | STR | 6 | ✅ |
| Strength | Ishta / Kashta Phala | STR | 6 | ✅ |
| Strength | Bhava Bala | STR | 6 | ✅ |
| Strength | Ashtakavarga BAV, SAV, shodhana, Shodhya Pinda | STR | 6 | ✅ (⚪ variant cells ) |
| Rules | Rule engine (YAML predicates, variants, citations, explanations) | RUL | 7 | ✅ |
| Rules | Pancha Mahapurusha, Gaja Kesari, Chandra-Mangala, Budha-Aditya, Raja, Dhana, Vipareeta, Neecha Bhanga, Kemadruma, Sunapha/Anapha/Durudhara, Adhi, Lakshmi, Parivartana | RUL | 7 | ✅ |
| Rules | Kuja dosha, Kala Sarpa, Pitru dosha (tagged later tradition) | RUL | 7 | ✅ |
| Transit | Ingress and station search, Sade Sati, Ashtama/Kantaka Shani, gochara with vedha, Ashtakavarga transit | TRN | 8 | ✅ (⚪ gochara/vedha table) |
| Compatibility | Ashtakoota (36 points) and Tamil 10 Porutham | TRN | 8 | ✅ (⚪ all tables UNVERIFIED); Kuja dosha comparison between two charts ✅ (report only; balance rule optional) |
| Output | Typed results; JSON with schema version and provenance | OUT | 2–10 | ✅ |
| Output | CLI (`qae`), local HTTP API (`qae serve`) | OUT | 10 | ✅ |
| Quality | Validation suite, regression fixtures, benchmarks, SBOM, licence gate | — | 2–10 | ✅ (validation ✅ started) |
| Future | Jaimini, KP sub-lords, Tajika, Western | — | post-1.0 | design hooks only |
