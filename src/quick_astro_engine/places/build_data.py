"""Generate the bundled place table from GeoNames ``cities15000`` (build-time only).

Source: the ``cities15000.json`` and ``countries.json`` files shipped in the
``geonamescache`` wheel (version 3.0.2, MIT-licensed wrapper code; the data
are GeoNames, CC BY 4.0, https://www.geonames.org/about.html).
``geonamescache`` is NOT a runtime dependency: install it in any scratch
environment, or download its wheel and point ``--source`` at its ``data``
directory, then run::

    python -m quick_astro_engine.places.build_data            # uses geonamescache
    python -m quick_astro_engine.places.build_data --source /path/to/geonamescache/data

Output (UTF-8, gzip, deterministic: sorted by geonameid, mtime 0):

* ``data/cities15000.csv.gz``: ``geonameid, name, asciiname, country,
  admin1, latitude, longitude, timezone, population, alternates``.
  ``asciiname`` is the NFKD-folded name; ``alternates`` keeps only the
  GeoNames alternate names that are ASCII, start with a capital letter, are
  longer than two characters and are not all capitals (drops airport codes
  and non-Latin scripts), joined by ``|``.  ``admin1`` is the GeoNames
  admin-1 *code*; geonamescache has no admin-1 names.
* ``data/countries.csv.gz``: ``iso, name``.

Lines starting with ``#`` are provenance comments.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
from pathlib import Path

from .lookup import CITIES_FILE, COUNTRIES_FILE, ascii_fold

DATA_DIR = Path(__file__).resolve().parent / "data"
CITY_COLUMNS = (
    "geonameid",
    "name",
    "asciiname",
    "country",
    "admin1",
    "latitude",
    "longitude",
    "timezone",
    "population",
    "alternates",
)


def _keep_alternate(alt: str, name: str) -> bool:
    return (
        alt.isascii()
        and len(alt) > 2
        and alt[:1].isupper()
        and not alt.isupper()
        and alt != name
        and "|" not in alt
    )


def _write_gz(path: Path, header_comments: list[str], rows: list[list[object]]) -> None:
    buf = io.StringIO()
    for line in header_comments:
        buf.write(f"# {line}\n")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerows(rows)
    with path.open("wb") as fh, gzip.GzipFile(fileobj=fh, mode="wb", mtime=0) as gz:
        gz.write(buf.getvalue().encode("utf-8"))


def _source_dir(source: str | None) -> tuple[Path, str]:
    if source:
        path = Path(source)
        # A wheel unpacked as-is has geonamescache-X.Y.Z.dist-info next to the package.
        infos = sorted(path.resolve().parent.parent.glob("geonamescache-*.dist-info"))
        label = infos[-1].name.removesuffix(".dist-info") if infos else "geonamescache"
        return path, label.replace("-", " ", 1)
    try:
        import importlib.metadata as md

        import geonamescache  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover - build-time only
        raise SystemExit("install geonamescache or pass --source DIR") from exc
    version = md.version("geonamescache")
    return Path(geonamescache.__file__).parent / "data", f"geonamescache {version}"


def build(source: str | None = None, out_dir: Path = DATA_DIR) -> tuple[Path, Path]:
    """Write the two data files; returns their paths."""
    src, label = _source_dir(source)
    cities = json.loads((src / "cities15000.json").read_text(encoding="utf-8"))
    countries = json.loads((src / "countries.json").read_text(encoding="utf-8"))
    provenance = [
        "Data: GeoNames (https://www.geonames.org/), CC BY 4.0;",
        f"extracted from cities15000.json of {label} by quick_astro_engine.places.build_data.",
    ]
    rows: list[list[object]] = []
    for c in sorted(cities.values(), key=lambda c: int(c["geonameid"])):
        alts = sorted({a for a in c.get("alternatenames", []) if _keep_alternate(a, c["name"])})
        rows.append(
            [
                c["geonameid"],
                c["name"],
                ascii_fold(c["name"]),
                c["countrycode"],
                c.get("admin1code", ""),
                f"{float(c['latitude']):.5f}",
                f"{float(c['longitude']):.5f}",
                c.get("timezone", ""),
                int(c.get("population") or 0),
                "|".join(alts),
            ]
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    cities_path = out_dir / CITIES_FILE
    _write_gz(cities_path, [*provenance, ",".join(CITY_COLUMNS)], rows)
    crow = sorted([c["iso"], c["name"]] for c in countries.values())
    countries_path = out_dir / COUNTRIES_FILE
    _write_gz(countries_path, [*provenance, "iso,name"], crow)  # type: ignore[arg-type]
    return cities_path, countries_path


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - build-time only
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", help="directory with cities15000.json and countries.json")
    parser.add_argument("--out", default=str(DATA_DIR), help="output directory")
    args = parser.parse_args(argv)
    for p in build(args.source, Path(args.out)):
        print(f"wrote {p} ({p.stat().st_size} bytes)")


if __name__ == "__main__":  # pragma: no cover
    main()
