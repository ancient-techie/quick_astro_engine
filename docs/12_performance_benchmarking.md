# 12 · Performance and benchmarking strategy

Deliverable 12. The rule is: **correctness first, then measure, then optimise only the measured bottleneck.**

## Baseline measured on the prototype (December 2026)

Environment: 2 vCPU Linux sandbox, Python 3.13, Skyfield 1.55, NumPy 2.6, DE421 kernel. These numbers are a feasibility baseline, not a benchmark claim.

| Operation | Measured |
|---|---|
| Load kernel + timescale (lazy, memory-mapped) | ≈ 2 ms |
| One full D1 chart (9 grahas, lagna, houses, ayanamsa) | **≈ 8 ms** |
| One planet position, scalar call | ≈ 1.25 ms |
| One planet position, vectorised over 1,000 instants | ≈ 40 µs (≈ 31× faster) |
| Nutation + GAST for one instant | ≈ 0.1 ms |
| Sunrise/sunset search over 30 days | ≈ 10 ms |
| Peak Python allocation per chart | ≈ 140 KiB |
| Process RSS after loading | ≈ 49 MiB |

At about 8 ms a chart, one core produces about 120 D1 charts a second without any optimisation. The ephemeris is memory-mapped, so a 114 MB DE440 file costs page-cache, not heap.

## Measured on v0.9.0 (`scripts/benchmark.py`, same machine)

| Scenario | Median |
|---|---|
| D1 chart | 8.2 ms |
| All 16 vargas | 1.8 ms |
| Vimshottari, 3 levels (729 periods) | 12.9 ms |
| Shadbala (all components) | 9.1 ms |
| Ashtakavarga | 0.2 ms |
| Yoga/dosha rules (75) | 9.9 ms |
| **Full horoscope** (D1 + vargas + dasha + Shadbala + Bhava Bala + AV + yogas) | **39.7 ms** |
| Panchangam day (all elements, muhurtas, Tamil calendar) | 294 ms |
| 100 D1 charts | 825 ms |
| Max RSS | 53 MiB |

NFR-7 (full chart ≤ 150 ms) is met. The Panchangam is dominated by root-finding (about 40 boundary searches); vectorised bracketing is the first optimisation candidate if needed.

## Where time will go in later phases (original estimates)

| Component | Expected cost driver | Mitigation |
|---|---|---|
| Panchangam day | root-finding for 5 element end-times + sunrise | vectorised bracketing on a coarse grid, then Brent/secant refinement |
| D1–D60 vargas | pure arithmetic | negligible (< 0.1 ms) |
| Vimshottari to 5 levels | 9⁵ = 59,049 periods | generate lazily; materialise level 3+ only on request |
| Shadbala | several extra positions (mean longitudes, declinations, sunrise, ayana) | reuse positions already computed for D1 |
| Transit search | many instants | vectorised time arrays (31× measured) |
| Bulk charts (research datasets) | per-chart Python overhead | batch API that vectorises across charts |

## Benchmark suite (Phase 9; harness from Phase 2)

* Tool: `pytest-benchmark` (BSD-2-Clause, dev-only), plus a plain `python -m quick_astro_engine.bench` script that writes JSON for CI history.
* Fixed scenarios: single D1; D1 + all vargas; full panchangam day; Vimshottari to level 3 and to level 5; full Shadbala; 10,000-chart batch; one-year daily panchangam for one city.
* Metrics: wall time (median, p95), charts per second, peak RSS (`resource.getrusage`), Python allocations (`tracemalloc`), CPU utilisation in multi-process runs.
* Concurrency: positions are pure functions of time, so bulk work scales with `concurrent.futures.ProcessPoolExecutor` (one memory-mapped kernel shared through the OS page cache). Threads give little because Skyfield is NumPy-bound with Python overhead.
* Regression gate: CI fails if a tracked scenario slows by more than 20% against the stored baseline on the same runner class.

## Optimisation options, in order of preference

1. **Vectorise with NumPy** (already supported by Skyfield) for batches and searches.
2. **Cache** per (instant, settings): nutation/GAST and body positions are reused by D1, Shadbala and Panchangam within one request (`functools.lru_cache` keyed on JD).
3. **Avoid repeated light-time iterations** by computing all bodies for one instant in one call.
4. **Optional Rust (PyO3) or C extension** only for proven hot loops (for example a bulk Panchangam scanner). It would be a separate optional package, so the pure-Python engine always remains the reference implementation.

## Deployment on ordinary computers

Requirements: Python ≥ 3.11, about 60 MB for the package and dependencies, plus the chosen kernel (DE440s ≈ 32 MB; DE440 ≈ 114 MB). Any 64-bit laptop or Raspberry Pi 4 class machine is sufficient; no GPU, no network.
