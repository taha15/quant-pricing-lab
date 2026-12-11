# Python package: `quant_pricing`

Reference implementation of the lab (version 0.5.0). The C# port (Phase 5, [csharp/README.md](../csharp/README.md)) mirrors this API, and `scripts/cross_validate.py` compares the two on the shared cases.

## Package layout

```
python/
├── quant_pricing/
│   ├── __init__.py          # Public exports and version
│   ├── black_scholes.py     # Phase 2: price() and shared helpers (validation, normal CDF, d1/d2)
│   ├── greeks.py            # Phase 2: delta, gamma, vega, theta, rho
│   ├── implied_vol.py       # Phase 2: implied_volatility, arbitrage_bounds, ImpliedVolatilityError
│   ├── monte_carlo.py       # Phase 3: monte_carlo_price, convergence_study, result dataclasses
│   ├── yield_curve.py       # Phase 4: YieldCurve (log-linear on DF, flat-forward extrapolation)
│   ├── swaption.py          # Phase 4: schedule, annuity, forward swap rate, black_formula, black_swaption_price
│   └── hull_white.py        # Phase 4: HullWhiteModel, bonds, bond options, Jamshidian and Monte Carlo swaptions
└── tests/
    ├── test_black_scholes.py   # reference values, parity, bounds, edge cases, invalid inputs
    ├── test_greeks.py          # reference values, finite differences, deterministic case
    ├── test_implied_vol.py     # round-trips, poor initial guesses, bounds, errors
    ├── test_shared_cases.py    # runs ../../tests/shared/black_scholes_cases.json
    ├── test_monte_carlo.py     # convergence to BS (4 SE), 1/sqrt(N), antithetic, seeds, edge cases
    ├── test_shared_monte_carlo_cases.py  # runs ../../tests/shared/monte_carlo_cases.json
    ├── test_yield_curve.py     # pillars, interpolation, extrapolation, forwards, invalid inputs
    ├── test_swaption.py        # Hull's example, parity, limits, Black vs Black-Scholes, invalid inputs
    ├── test_hull_white.py      # curve fit, bond no-arbitrage, Jamshidian vs integration, MC within 4 SE
    └── test_shared_rates_cases.py  # runs ../../tests/shared/rates_cases.json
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

## Public API (Phase 3)

```python
monte_carlo_price(spot, strike, rate, dividend_yield, volatility, expiry, option_type,
                  *, num_paths, seed, antithetic=False)            # -> MonteCarloResult
convergence_study(spot, strike, rate, dividend_yield, volatility, expiry, option_type,
                  *, path_counts, seed, antithetic=False)          # -> list[ConvergenceRow]
```

- Market arguments: same order, units and validation as `price`.
- Settings are keyword-only. `num_paths` counts payoff evaluations (even, ≥ 4, with antithetic variates; ≥ 2 otherwise); `seed` is a mandatory `int`; `antithetic` a `bool`.
- `MonteCarloResult` (frozen dataclass): `price`, `standard_error`, `confidence_interval` (95 %, `(lower, upper)`), `num_paths`, `num_samples` (N, or N/2 pair averages with antithetics), `antithetic`.
- `ConvergenceRow`: `num_paths`, `price`, `standard_error`, `black_scholes_price`, `error`, `error_in_standard_errors`, `reference_in_interval`.
- Expiry 0 or volatility 0: exact deterministic price, standard error 0, no random draws.
- Simulation: exact GBM solution in one step (no Euler time stepping), private `random.Random(seed)`; see ADR-008 to ADR-011 in [docs/architecture.md](../docs/architecture.md).

## Public API (Phase 4)

```python
curve = YieldCurve(tenors, discount_factors)          # or YieldCurve.from_zero_rates(tenors, zero_rates)
curve.discount_factor(t), curve.zero_rate(t), curve.forward_rate(start, end), curve.instantaneous_forward_rate(t)

fixed_leg_schedule(expiry, swap_tenor, payments_per_year)
annuity(curve, expiry, swap_tenor, payments_per_year=1)
forward_swap_rate(curve, expiry, swap_tenor, payments_per_year=1)
black_formula(forward, strike, volatility, expiry, option_type)          # undiscounted Black-76
black_swaption_price(curve, expiry, swap_tenor, strike, volatility, swaption_type,
                     payments_per_year=1, notional=1.0)

model = HullWhiteModel(curve, mean_reversion, volatility)               # frozen dataclass
zero_coupon_bond_price(model, t, maturity, state=0.0)
zero_coupon_bond_option_price(model, expiry, bond_maturity, strike, option_type)
jamshidian_swaption_price(model, expiry, swap_tenor, strike, swaption_type,
                          payments_per_year=1, notional=1.0)
monte_carlo_swaption_price(model, expiry, swap_tenor, strike, swaption_type,
                           payments_per_year=1, notional=1.0, *, num_paths, seed)   # -> MonteCarloResult
```

- Times in years, no day count: accruals are differences of payment times; the swap starts at the option expiry; `swap_tenor * payments_per_year` must be a whole number.
- Curve: log-linear interpolation on discount factors, pillar (0, 1) added, flat-forward extrapolation; zero rates continuously compounded, `forward_rate` simply compounded.
- `swaption_type`: `"payer"` or `"receiver"` (constants `PAYER`, `RECEIVER`). Black volatility is lognormal (needs S > 0, K > 0); Hull-White `volatility` is absolute (0.01 = 100 bp per √year), `mean_reversion` > 0.
- Single curve for discounting and projection.
- Bermudan swaptions are not implemented (deferred, ADR-015).

## Design rules

- Type hints and docstrings on every public function, and each docstring states the formula used.
- Pure functions with explicit inputs, and no hidden global state.
- Explicit, mandatory random seed for anything stochastic; a private generator per call, the global `random` state is never used.
- Dependencies kept minimal: the standard library only (`math`, `random`, `dataclasses`, plus `json`, `pathlib`, `statistics` and `unittest` in the tests).

## Running the tests

Python 3.9 or later; nothing to install. Tests use the standard-library `unittest` module (`pytest` is not required; see ADR-007 in [docs/architecture.md](../docs/architecture.md)).

From the repository root (130 tests, about 6 seconds):

```bash
PYTHONPATH=python python3 -m unittest discover -s python/tests -v
```

From inside `quant-pricing-lab/python/`:

```bash
python3 -m unittest discover -s tests -v
```

(The current directory is on the import path, so `quant_pricing` is found without `PYTHONPATH`.)

## Running the examples

From the repository root:

```bash
python3 examples/black_scholes_example.py
python3 examples/monte_carlo_example.py
python3 examples/rates_example.py
```

The scripts add `python/` to the import path themselves, so they run from any working directory. `black_scholes_example.py` prints the price and the five Greeks of the reference call and put (S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1), checks put-call parity and recovers the volatility from the call price. `monte_carlo_example.py` prices the same call and put by Monte Carlo (plain and antithetic, 100 000 paths, seed 42) next to Black-Scholes with the standard error, the 95 % interval and the run time, then prints convergence tables from 1 000 to 256 000 paths. `rates_example.py` prints the example curve (DF, zero and forward rates, including extrapolation), the 5y×5y forward swap, Hull's textbook swaption (6.0909 %, 2.0710 vs 2.07), the Hull-White fit to the curve, and a table of 5y×5y payer and receiver swaptions at three strikes priced with Black (20 %), Hull-White Jamshidian and Hull-White Monte Carlo (100 000 paths, seed 2024) with standard errors and the run time.
