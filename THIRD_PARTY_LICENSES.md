# Third-party licences

Runtime dependencies of `quick-astro-engine` (to be generated automatically by `pip-licenses` and CycloneDX in CI from Phase 2; this hand-written list is the starting point).

| Component | Licence | Copyright / attribution | Upstream |
|---|---|---|---|
| Skyfield | MIT | Brandon Rhodes | https://github.com/skyfielders/python-skyfield |
| jplephem | MIT | Brandon Rhodes | https://github.com/brandon-rhodes/python-jplephem |
| sgp4 | MIT | Brandon Rhodes | https://github.com/brandon-rhodes/python-sgp4 |
| NumPy | BSD-3-Clause | NumPy Developers | https://numpy.org |
| certifi | MPL-2.0 | Kenneth Reitz et al. (unmodified) | https://github.com/certifi/python-certifi |
| tzdata | Apache-2.0; IANA data public domain | Python Software Foundation; IANA contributors | https://github.com/python/tzdata |

## Bundled data

| Data | Licence | Attribution |
|---|---|---|
| Cities ≥ 15,000 population and countries (`places/data/`) | CC BY 4.0 | GeoNames (https://www.geonames.org), extracted with geonamescache (MIT) |

## Data (optional extras, not part of this source tree)

| Data | Terms | Attribution |
|---|---|---|
| JPL DE440 (via `naif-de440`, MIT wrapper by B612 Asteroid Institute) | NAIF rules: redistribution permitted for unmodified kernels; no fees for commercial use (https://naif.jpl.nasa.gov/naif/rules.html) | NASA JPL / NAIF. Park, R.S., Folkner, W.M., Williams, J.G., Boggs, D.H. (2021), AJ 161:105 |
| JPL DE421 (via `skyfield-data`, MIT wrapper) | as above | Folkner, Williams & Boggs (2009), IPN PR 42-178 |
