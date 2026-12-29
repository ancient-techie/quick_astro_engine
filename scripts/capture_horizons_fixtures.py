#!/usr/bin/env python3
"""Capture JPL Horizons reference positions as a test fixture.

Run once on a machine with internet access (the development sandbox cannot
reach ssd.jpl.nasa.gov), then commit the output:

    python scripts/capture_horizons_fixtures.py            # writes tests/fixtures/horizons.json
    python scripts/capture_horizons_fixtures.py --count 50 # quicker

Uses only the Python standard library.  Horizons quantity 31 gives the
observer-centred ecliptic longitude and latitude of date, apparent (light-time
and aberration corrected), from the same JPL DE ephemerides but with
independent reduction code (IAU 1976/1980 precession-nutation).  The test
tolerance (docs/11_validation_strategy.md) allows for that model difference.

Horizons API documentation: https://ssd-api.jpl.nasa.gov/doc/horizons.html
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://ssd.jpl.nasa.gov/api/horizons.api"
BODIES = {
    "Sun": "10",
    "Moon": "301",
    "Mercury": "199",
    "Venus": "299",
    "Mars": "499",
    "Jupiter": "599",
    "Saturn": "699",
}
OUT = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "horizons.json"


def sample_jds(count: int, seed: int) -> list[float]:
    """Instants between 1850 and 2150 (inside DE440s and DE440)."""
    rng = random.Random(seed)
    lo, hi = 2396758.5, 2506331.5  # 1850-01-01, 2150-01-01
    return sorted(round(rng.uniform(lo, hi), 6) for _ in range(count))


def query(command: str, jds: list[float]) -> list[tuple[float, float, float]]:
    params = {
        "format": "json",
        "COMMAND": f"'{command}'",
        "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": "'OBSERVER'",
        "CENTER": "'500@399'",  # geocentre
        "TLIST": "'" + " ".join(f"{jd:.6f}" for jd in jds) + "'",
        "TLIST_TYPE": "'JD'",
        "TIME_TYPE": "'TT'",
        "QUANTITIES": "'31'",
        "ANG_FORMAT": "'DEG'",
        "CSV_FORMAT": "'YES'",
        "EXTRA_PREC": "'YES'",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=120) as resp:
        payload = json.load(resp)
    text = payload.get("result", "")
    if "$$SOE" not in text:
        raise RuntimeError(f"Unexpected Horizons response for {command}:\n{text[:2000]}")
    rows = text.split("$$SOE", 1)[1].split("$$EOE", 1)[0].strip().splitlines()
    out = []
    for jd, row in zip(jds, rows):
        fields = [f.strip() for f in row.split(",")]
        numbers = []
        for f in fields[1:]:
            try:
                numbers.append(float(f))
            except ValueError:
                continue
        if len(numbers) < 2:
            raise RuntimeError(f"Cannot parse row: {row!r}")
        lon, lat = numbers[-2], numbers[-1]
        out.append((jd, lon, lat))
    if len(out) != len(jds):
        raise RuntimeError(f"Expected {len(jds)} rows for {command}, got {len(out)}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    jds = sample_jds(args.count, args.seed)
    records = []
    for name, command in BODIES.items():
        for i in range(0, len(jds), 50):  # keep URLs short
            for jd, lon, lat in query(command, jds[i : i + 50]):
                records.append({"body": name, "jd_tt": jd, "lon": lon, "lat": lat})
            time.sleep(1.0)  # be polite to the service
        print(f"{name}: done", file=sys.stderr)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(
            {
                "source": "JPL Horizons API, quantity 31 (apparent ecliptic of date), geocentric",
                "captured": time.strftime("%Y-%m-%d"),
                "seed": args.seed,
                "records": records,
            },
            indent=1,
        )
    )
    print(f"wrote {len(records)} records to {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
