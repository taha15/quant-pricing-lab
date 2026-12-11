"""Wall-clock benchmarks of the Python library, mirrored by the C# program
csharp/benchmarks/QuantPricing.Benchmarks (protocol in docs/benchmarks.md).

Usage (from the repository root):

    python3 scripts/benchmark_python.py

Each workload runs WARM_UP_RUNS times untimed, then REPEATS timed times with
time.perf_counter; the median and the minimum are printed as a Markdown table.
The workloads, sizes and inputs are the same as in the C# program, and each
prints a checksum (sum of prices or the price) so both sides can be compared.
Only the Python standard library is used.
"""

import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from quant_pricing import (  # noqa: E402  (import after the path set-up)
    CALL,
    PAYER,
    HullWhiteModel,
    YieldCurve,
    jamshidian_swaption_price,
    monte_carlo_price,
    price,
)

WARM_UP_RUNS = 3
REPEATS = 7
BLACK_SCHOLES_PRICINGS = 100_000
MONTE_CARLO_PATHS = 200_000
JAMSHIDIAN_PRICINGS = 1_000


def black_scholes_loop() -> float:
    """100 000 calls with strikes cycling over 50..149; the prices are summed."""
    total = 0.0
    for i in range(BLACK_SCHOLES_PRICINGS):
        total += price(100.0, 50.0 + i % 100, 0.05, 0.01, 0.2, 1.0, CALL)
    return total


def monte_carlo_plain() -> float:
    return monte_carlo_price(100, 100, 0.05, 0, 0.2, 1, CALL,
                             num_paths=MONTE_CARLO_PATHS, seed=42).price


def monte_carlo_antithetic() -> float:
    return monte_carlo_price(100, 100, 0.05, 0, 0.2, 1, CALL,
                             num_paths=MONTE_CARLO_PATHS, seed=42, antithetic=True).price


def jamshidian_loop() -> float:
    curve = YieldCurve.from_zero_rates(
        [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0],
        [0.030, 0.031, 0.033, 0.034, 0.036, 0.037, 0.038, 0.039, 0.0395, 0.040])
    model = HullWhiteModel(curve, 0.05, 0.01)
    total = 0.0
    for _ in range(JAMSHIDIAN_PRICINGS):
        total += jamshidian_swaption_price(model, 5.0, 5.0, 0.04, PAYER, 2)
    return total


def report(name: str, units: int, unit_name: str, workload) -> None:
    for _ in range(WARM_UP_RUNS):
        checksum = workload()  # warm-up, as in the C# program
    times_ms = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        checksum = workload()
        times_ms.append((time.perf_counter() - start) * 1000.0)
    median = statistics.median(times_ms)
    per_unit_us = median * 1000.0 / units
    print(f"| {name} | {median:.2f} | {min(times_ms):.2f} | {per_unit_us:.4g} µs/{unit_name} | {checksum:.12g} |")


def main() -> None:
    print(f"Runtime: {platform.python_implementation()} {platform.python_version()}, "
          f"{platform.platform()}")
    print(f"Repeats: {REPEATS} timed runs after {WARM_UP_RUNS} warm-up runs; times in milliseconds\n")
    print("| Workload | Median (ms) | Min (ms) | Per unit (median) | Checksum |")
    print("|---|---|---|---|---|")
    report(f"Black-Scholes price x {BLACK_SCHOLES_PRICINGS:,}", BLACK_SCHOLES_PRICINGS, "pricing",
           black_scholes_loop)
    report(f"Monte Carlo {MONTE_CARLO_PATHS:,} paths, plain", MONTE_CARLO_PATHS, "path",
           monte_carlo_plain)
    report(f"Monte Carlo {MONTE_CARLO_PATHS:,} paths, antithetic", MONTE_CARLO_PATHS, "path",
           monte_carlo_antithetic)
    report(f"Hull-White Jamshidian 5y x 5y x {JAMSHIDIAN_PRICINGS:,}", JAMSHIDIAN_PRICINGS, "pricing",
           jamshidian_loop)


if __name__ == "__main__":
    main()
