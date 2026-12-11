# Python package: `quant_pricing`

Reference implementation of the lab. The C# port (Phase 5) mirrors this API.

## Package layout

```
python/
├── quant_pricing/
│   ├── __init__.py          # Public exports and version
│   ├── black_scholes.py     # Phase 2: price() and shared helpers (validation, normal CDF, d1/d2)
│   ├── greeks.py            # Phase 2: delta, gamma, vega, theta, rho
│   ├── implied_vol.py       # Phase 2: implied_volatility, arbitrage_bounds, ImpliedVolatilityError
│   ├── monte_carlo.py       # Phase 3 (planned): European MC with antithetic variates
│   └── rates/               # Phase 4 (planned)
│       ├── curve.py
│       ├── swaption_black.py
│       └── hull_white.py
└── tests/
    ├── test_black_scholes.py   # reference values, parity, bounds, edge cases, invalid inputs
    ├── test_greeks.py          # reference values, finite differences, deterministic case
    ├── test_implied_vol.py     # round-trips, poor initial guesses, bounds, errors
    └── test_shared_cases.py    # runs ../../tests/shared/black_scholes_cases.json
```

## Public API (Phase 2)

All functions are pure and take plain floats. Argument order is the same everywhere:

```python
price(spot, strike, rate, dividend_yield, volatility, expiry, option_type)
delta(...), gamma(...), vega(...), theta(...), rho(...)        # same arguments as price
implied_volatility(market_price, spot, strike, rate, dividend_yield, expiry, option_type,
                   initial_guess=0.2, volatility_tolerance=1e-10, max_iterations=100)
arbitrage_bounds(spot, strike, rate, dividend_yield, expiry, option_type)  # -> (lower, upper)
```

- `option_type`: `"call"` or `"put"` (constants `CALL`, `PUT`).
- Units: decimals for rates, dividend yields and volatilities; years for expiry.
- Greeks are raw derivatives: vega per unit of volatility, theta = ∂V/∂t per year, rho per unit of rate.
- Errors: `TypeError` for non-numbers, `ValueError` for invalid values or out-of-bounds prices, `ImpliedVolatilityError` when the solver fails.

## Design rules

- Type hints and docstrings on every public function, and each docstring states the formula used.
- Pure functions with explicit inputs, and no hidden global state.
- Explicit random seed for anything stochastic (Phase 3).
- Dependencies kept minimal: Phase 2 uses the standard library only (`math`, plus `json`, `pathlib` and `unittest` in the tests).

## Running the tests

Python 3.9 or later; nothing to install. Tests use the standard-library `unittest` module (`pytest` is not required; see ADR-007 in [docs/architecture.md](../docs/architecture.md)).

From the folder that contains `quant-pricing-lab/`:

```bash
PYTHONPATH=quant-pricing-lab/python python3 -m unittest discover -s quant-pricing-lab/python/tests -v
```

From inside `quant-pricing-lab/python/`:

```bash
python3 -m unittest discover -s tests -v
```

(The current directory is on the import path, so `quant_pricing` is found without `PYTHONPATH`.)

## Running the example

```bash
python3 quant-pricing-lab/examples/black_scholes_example.py
```

The script adds `python/` to the import path itself, so it runs from any working directory. It prints the price and the five Greeks of the reference call and put (S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1), checks put-call parity and recovers the volatility from the call price.
