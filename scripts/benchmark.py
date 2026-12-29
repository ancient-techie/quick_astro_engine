#!/usr/bin/env python3
"""Benchmark suite (docs/12_performance_benchmarking.md).

    python scripts/benchmark.py                 # prints a table
    python scripts/benchmark.py --json out.json # machine-readable, for CI history

Scenarios that depend on optional modules are skipped if the module is
missing.  Each scenario reports the median and p95 wall time over N runs.
"""

from __future__ import annotations

import argparse
import json
import platform
import resource
import statistics
import time
import tracemalloc
from collections.abc import Callable
from datetime import datetime, timedelta

from quick_astro_engine.astronomy.skyfield_backend import get_backend
from quick_astro_engine.chart.birth import BirthData
from quick_astro_engine.chart.rasi import rasi_chart

BIRTH = BirthData(datetime(1985, 3, 10, 14, 20), 13.0827, 80.2707, timezone="Asia/Kolkata")


def _births(n: int) -> list[BirthData]:
    base = datetime(1950, 1, 1, 6, 0)
    return [
        BirthData(
            base + timedelta(days=97 * i, minutes=13 * i), 13.0827, 80.2707, utc_offset_hours=5.5
        )
        for i in range(n)
    ]


def scenarios() -> dict[str, Callable[[], object]]:
    be = get_backend()
    chart = rasi_chart(BIRTH, backend=be)
    out: dict[str, Callable[[], object]] = {"d1_chart": lambda: rasi_chart(BIRTH, backend=be)}
    try:
        from quick_astro_engine.vargas import DIVISIONS, varga_chart

        out["all_vargas"] = lambda: [varga_chart(chart, d) for d in DIVISIONS]
    except ImportError:
        pass
    try:
        from quick_astro_engine.dasha import vimshottari

        def dasha3():
            tl = vimshottari(chart)
            return [a.sub_periods() for m in tl.mahadashas for a in m.sub_periods()]

        out["vimshottari_3_levels"] = dasha3
    except ImportError:
        pass
    try:
        from quick_astro_engine.panchang import panchangam

        out["panchang_day"] = lambda: panchangam(
            BIRTH.local_time.date(), 13.0827, 80.2707, timezone="Asia/Kolkata", backend=be
        )
    except ImportError:
        pass
    try:
        from quick_astro_engine.strength import ashtakavarga, shadbala

        out["shadbala"] = lambda: shadbala(BIRTH, chart=chart, backend=be)
        out["ashtakavarga"] = lambda: ashtakavarga(chart)
    except (ImportError, AttributeError):
        pass
    try:
        from quick_astro_engine.rules import find_yogas

        out["yogas"] = lambda: find_yogas(chart)
    except (ImportError, AttributeError):
        pass
    try:
        from quick_astro_engine.report import horoscope

        out["full_horoscope"] = lambda: horoscope(BIRTH, backend=be)
    except ImportError:
        pass
    births = _births(100)
    out["batch_100_d1"] = lambda: [rasi_chart(b, backend=be) for b in births]
    return out


def measure(fn: Callable[[], object], runs: int) -> dict[str, float]:
    fn()  # warm caches
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    times.sort()
    return {
        "median_ms": statistics.median(times) * 1e3,
        "p95_ms": times[max(0, int(0.95 * len(times)) - 1)] * 1e3,
        "peak_alloc_kib": peak / 1024,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--json", help="write results to this file")
    args = ap.parse_args()
    results = {}
    for name, fn in scenarios().items():
        try:
            results[name] = measure(fn, 3 if name.startswith("batch") else args.runs)
        except Exception as exc:  # noqa: BLE001 - a scenario must not stop the suite
            results[name] = {"error": repr(exc)}
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    meta = {"python": platform.python_version(), "machine": platform.machine(), "max_rss_mib": rss}
    for name, r in results.items():
        if "error" in r:
            print(f"{name:24s} ERROR {r['error']}")
        else:
            print(
                f"{name:24s} median {r['median_ms']:9.2f} ms   p95 {r['p95_ms']:9.2f} ms   "
                f"peak {r['peak_alloc_kib']:9.0f} KiB"
            )
    print(f"max RSS {rss:.0f} MiB  ({meta['python']}, {meta['machine']})")
    if args.json:
        with open(args.json, "w") as fh:
            json.dump({"meta": meta, "results": results}, fh, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
