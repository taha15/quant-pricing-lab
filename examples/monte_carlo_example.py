"""Monte Carlo example: MC vs Black-Scholes, standard error, 95 % interval, convergence.

Run from the quant-pricing-lab folder:
    python3 examples/monte_carlo_example.py

Inputs: S=100, K=100, r=5%, q=0, sigma=20%, T=1 year (the reference case of
the test suite; see docs/theory.md, section 4). Every number printed is
computed when the script runs; the seed makes the output reproducible.
"""

import sys
import time
from pathlib import Path

# Make the package importable without installing it:
# examples/ -> quant-pricing-lab/ -> python/
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from quant_pricing import (  # noqa: E402  (import after the sys.path change)
    CALL,
    PUT,
    convergence_study,
    monte_carlo_price,
    price,
)

SPOT = 100.0
STRIKE = 100.0
RATE = 0.05
DIVIDEND_YIELD = 0.0
VOLATILITY = 0.20
EXPIRY = 1.0

NUM_PATHS = 100_000
SEED = 42
PATH_COUNTS = [1_000, 4_000, 16_000, 64_000, 256_000]


def print_pricing_table() -> None:
    inputs = (SPOT, STRIKE, RATE, DIVIDEND_YIELD, VOLATILITY, EXPIRY)
    print(f"Monte Carlo vs Black-Scholes, {NUM_PATHS} paths, seed {SEED}")
    print(f"{'option':8}{'method':12}{'MC price':>11}{'BS price':>11}{'error':>10}"
          f"{'std err':>10}{'95% CI':>22}{'time (s)':>10}")
    for option_type in (CALL, PUT):
        reference = price(*inputs, option_type)
        for antithetic in (False, True):
            start = time.perf_counter()
            result = monte_carlo_price(*inputs, option_type, num_paths=NUM_PATHS,
                                       seed=SEED, antithetic=antithetic)
            elapsed = time.perf_counter() - start
            lower, upper = result.confidence_interval
            method = "antithetic" if antithetic else "plain"
            interval = f"[{lower:.4f}, {upper:.4f}]"
            print(f"{option_type:8}{method:12}{result.price:11.4f}{reference:11.4f}"
                  f"{result.price - reference:+10.4f}{result.standard_error:10.4f}"
                  f"{interval:>22}{elapsed:10.3f}")
    print("(time measured on this machine; same number of payoff evaluations per row)")


def print_convergence_table(antithetic: bool) -> None:
    inputs = (SPOT, STRIKE, RATE, DIVIDEND_YIELD, VOLATILITY, EXPIRY)
    label = "antithetic" if antithetic else "plain"
    print(f"Convergence of the call price ({label}, seed 2024)")
    print(f"{'paths':>8}{'MC price':>11}{'error':>10}{'std err':>10}"
          f"{'err/SE':>8}{'SE*sqrt(N)':>12}{'BS in CI':>10}")
    rows = convergence_study(*inputs, CALL, path_counts=PATH_COUNTS, seed=2024,
                             antithetic=antithetic)
    for row in rows:
        print(f"{row.num_paths:8d}{row.price:11.4f}{row.error:+10.4f}"
              f"{row.standard_error:10.4f}{row.error_in_standard_errors:+8.2f}"
              f"{row.standard_error * row.num_paths ** 0.5:12.3f}"
              f"{'yes' if row.reference_in_interval else 'no':>10}")
    print("(SE*sqrt(N) stays roughly constant: the standard error falls like 1/sqrt(N))")


def main() -> None:
    print(f"Inputs: S={SPOT}, K={STRIKE}, r={RATE}, q={DIVIDEND_YIELD}, "
          f"sigma={VOLATILITY}, T={EXPIRY}")
    print()
    print_pricing_table()
    print()
    print_convergence_table(antithetic=False)
    print()
    print_convergence_table(antithetic=True)


if __name__ == "__main__":
    main()
