"""Black-Scholes example: prices, Greeks, put-call parity and implied volatility.

Run from the quant-pricing-lab folder:
    python3 examples/black_scholes_example.py

Inputs: S=100, K=100, r=5%, q=0, sigma=20%, T=1 year (the reference case of
the test suite; see docs/theory.md, sections 1 to 3).
"""

import math
import sys
from pathlib import Path

# Make the package importable without installing it:
# examples/ -> quant-pricing-lab/ -> python/
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from quant_pricing import (  # noqa: E402  (import after the sys.path change)
    CALL,
    PUT,
    delta,
    gamma,
    implied_volatility,
    price,
    rho,
    theta,
    vega,
)

SPOT = 100.0
STRIKE = 100.0
RATE = 0.05
DIVIDEND_YIELD = 0.0
VOLATILITY = 0.20
EXPIRY = 1.0


def main() -> None:
    inputs = (SPOT, STRIKE, RATE, DIVIDEND_YIELD, VOLATILITY, EXPIRY)
    print(f"Inputs: S={SPOT}, K={STRIKE}, r={RATE}, q={DIVIDEND_YIELD}, "
          f"sigma={VOLATILITY}, T={EXPIRY}")
    print()
    print(f"{'':8}{'call':>14}{'put':>14}")
    for name, function in (("price", price), ("delta", delta), ("gamma", gamma),
                           ("vega", vega), ("theta", theta), ("rho", rho)):
        call_value = function(*inputs, CALL)
        put_value = function(*inputs, PUT)
        print(f"{name:8}{call_value:14.6f}{put_value:14.6f}")
    print("(vega per unit of vol, theta per year, rho per unit of rate)")
    print()

    call_price = price(*inputs, CALL)
    put_price = price(*inputs, PUT)
    parity_rhs = SPOT * math.exp(-DIVIDEND_YIELD * EXPIRY) - STRIKE * math.exp(-RATE * EXPIRY)
    print(f"Put-call parity: C - P = {call_price - put_price:.12f}, "
          f"S e^(-qT) - K e^(-rT) = {parity_rhs:.12f}")

    recovered = implied_volatility(call_price, SPOT, STRIKE, RATE, DIVIDEND_YIELD, EXPIRY, CALL)
    print(f"Implied volatility recovered from the call price: {recovered:.10f}")


if __name__ == "__main__":
    main()
