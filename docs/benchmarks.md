# Benchmarks: Python vs C#

Phase 5. Every figure below was **measured** on the machine described here, with the programs in this repository. Nothing is estimated. Design choices are in ADR-021 ([architecture.md](architecture.md)); the oral walkthrough is in [interview-guide.md](interview-guide.md) ("Module benchmarks").

## What is measured

The same four workloads, with the same inputs and sizes, in both languages:

| Workload | What one run does | Unit |
|----------|-------------------|------|
| Black-Scholes | 100 000 calls of `price` / `BlackScholes.Price` (S = 100, K cycling over 50..149, r = 5 %, q = 1 %, σ = 20 %, T = 1, call), prices summed | pricing |
| Monte Carlo, plain | one `monte_carlo_price` / `MonteCarlo.MonteCarloPrice` with 200 000 paths (ATM call S = K = 100, r = 5 %, σ = 20 %, T = 1, seed 42) | path |
| Monte Carlo, antithetic | the same with `antithetic = true` (200 000 paths = 100 000 normal draws) | path |
| Hull-White Jamshidian | 1 000 calls of `jamshidian_swaption_price` / `HullWhite.JamshidianSwaptionPrice` (5y into 5y semi-annual payer, K = 4 %, a = 5 %, σ = 1 %, the "upward" curve of `tests/shared/rates_cases.json`), prices summed | pricing |

The algorithms are the ones of the libraries (plain scalar loops in both languages: no NumPy, no SIMD, single thread), so the comparison is between two implementations of the same code.

## Protocol

1. Each workload runs **3 times untimed** (warm-up: .NET compiles methods in tiers, first quickly then optimised for hot code; Python fills its caches).
2. It then runs **7 times**, each timed with a monotonic high-resolution clock: `System.Diagnostics.Stopwatch` in C#, `time.perf_counter` in Python.
3. The program reports the **median** (robust to one disturbed run) and the **minimum** of the 7 times, the median per unit, and a **checksum** (sum of prices, or the price) so that both languages can be seen to do the same work.
4. Each program was run **three times**; all runs are listed below and the summary uses the median of the three medians.

Commands, from the repository root:

```bash
dotnet run --project csharp/benchmarks/QuantPricing.Benchmarks -c Release
python3 scripts/benchmark_python.py
```

Why not BenchmarkDotNet, `timeit` or `pytest-benchmark`: see ADR-021. In short, the question is an order of magnitude between two languages, and one hand-written protocol, identical on both sides and readable in a minute, answers it without a dependency.

## Machine and runtimes

- CPU: AMD EPYC 9D25 (virtual machine, 4 logical CPUs, shared host), 8 GB RAM.
- OS: Ubuntu 24.04.5 LTS, Linux kernel 7.0.0.
- C#: .NET SDK 10.0.405, runtime .NET 10.0.16, Release build, default settings (tiered JIT on).
- Python: CPython 3.12.3.
- Date of the measurements: 2026-12-11.

## Results

### Summary (median of the three runs' medians)

| Workload | C# (ms) | Python (ms) | C# per unit | Python per unit | Python / C# |
|----------|--------:|------------:|------------:|----------------:|------------:|
| Black-Scholes × 100 000 | 28.26 | 229.86 | 0.283 µs | 2.30 µs | 8.1× |
| Monte Carlo 200 000 paths, plain | 15.16 | 215.06 | 0.076 µs | 1.08 µs | 14.2× |
| Monte Carlo 200 000 paths, antithetic | 8.23 | 141.13 | 0.041 µs | 0.71 µs | 17.1× |
| Hull-White Jamshidian × 1 000 | 16.18 | 212.62 | 16.2 µs | 212.6 µs | 13.1× |

Checksums: Black-Scholes 1623237.83053 and Jamshidian 27.5897453506 in both languages (same work, same results). The Monte Carlo prices differ (C# 10.4360 plain, 10.4419 antithetic; Python 10.4370 and 10.4665) because the random generators differ (ADR-020); all are within 4 standard errors of the Black-Scholes price 10.4506.

### Raw runs: C#

Times in ms (median / min of 7).

| Workload | Run 1 | Run 2 | Run 3 |
|----------|-------|-------|-------|
| Black-Scholes × 100 000 | 28.24 / 28.17 | 28.45 / 28.17 | 28.26 / 28.13 |
| Monte Carlo plain | 16.36 / 14.50 | 14.63 / 14.36 | 15.16 / 14.36 |
| Monte Carlo antithetic | 8.19 / 7.88 | 8.23 / 8.00 | 8.32 / 7.99 |
| Jamshidian × 1 000 | 16.78 / 15.95 | 16.18 / 15.77 | 15.98 / 15.82 |

### Raw runs: Python

| Workload | Run 1 | Run 2 | Run 3 |
|----------|-------|-------|-------|
| Black-Scholes × 100 000 | 229.86 / 221.76 | 219.99 / 219.08 | 239.25 / 218.97 |
| Monte Carlo plain | 215.06 / 207.98 | 212.67 / 211.47 | 215.87 / 211.43 |
| Monte Carlo antithetic | 140.81 / 139.85 | 144.74 / 141.65 | 141.13 / 140.46 |
| Jamshidian × 1 000 | 212.77 / 209.70 | 212.20 / 210.44 | 212.62 / 209.81 |

### Why there are 3 warm-up runs

A first version of both programs used a single warm-up run. Two consecutive C# program runs then gave a Jamshidian median of 27.45 ms and 16.20 ms, and a Black-Scholes median of 28.51 ms and 44.56 ms (the latter with a minimum of 28.10 ms, i.e. one or more disturbed timed runs). With 3 warm-up runs the three program runs above agree within 12 % for every workload in C# and within 9 % in Python. The probable cause of the first discrepancy is .NET's tiered compilation (methods are first compiled without optimisation, and hot ones are recompiled later); it was not investigated further, the longer warm-up was enough to make the results reproducible.

## Reading the results

- **Order of magnitude**: for the same scalar algorithm, the C# port is 8 to 17 times faster than CPython on this machine. The general reason is that C# is compiled to machine code working on unboxed doubles, while CPython interprets bytecode and allocates an object for every intermediate float.
- **The ratio depends on the workload**: smallest for Black-Scholes (8×), largest for Monte Carlo (14 to 17×). This was not profiled; a plausible hypothesis is that Black-Scholes spends a larger share of its time in `exp`, `log` and erf, which cost about the same in both languages, while the Monte Carlo loop is dominated by interpreted arithmetic and random number generation.
- **Antithetic is cheaper per path than plain** in both languages (0.54 of the plain time in C#, 0.66 in Python): it draws one normal number for two paths, and drawing normals is a large part of the cost.
- **What this does not show**: Python's best case. A NumPy-vectorised Monte Carlo runs compiled loops and would change the Python column substantially; it was not measured here because the library deliberately uses the standard library only. Nor does it show multi-threaded or SIMD C#.

## Limitations

One machine (a shared virtual machine), one version of each runtime, wall-clock time only (no memory or allocation figures), no confidence intervals on timings, and three runs per language. The figures are a baseline for this repository, not a general statement about the two languages.
