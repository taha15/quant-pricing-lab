# Architecture

> Status: planned design (Phase 1). Module names may change during implementation. This document will be updated to match what is actually built.

## Design goals

- **Same API in both languages.** A function in Python has a direct C# counterpart with the same inputs, outputs and semantics.
- **Pure, stateless pricing functions** wherever possible, so they are easy to test and to explain.
- **Market data and product definitions kept separate from models.** Products describe *what* is priced, models describe *how*.
- **One source of truth for test cases**: shared JSON files that both languages consume.

## Planned Python modules (`python/quant_pricing/`)

| Module | Phase | Responsibility |
|--------|-------|----------------|
| `black_scholes.py` | 2 | European call/put prices under Black-Scholes |
| `greeks.py` | 2 | Analytical Greeks (Delta, Gamma, Vega, Theta, Rho) |
| `implied_vol.py` | 2 | Implied volatility solver |
| `monte_carlo.py` | 3 | GBM path simulation, European MC pricer, antithetic variates, standard error |
| `rates/curve.py` | 4 | Yield curve: discount factors, zero and forward rates, interpolation |
| `rates/swaption_black.py` | 4 | European swaption under the Black model |
| `rates/hull_white.py` | 4 | Hull-White 1F: bond prices, European swaption, Bermudan (if in scope) |

## Planned C# projects (`csharp/`)

| Project | Responsibility |
|---------|----------------|
| `QuantPricing` | Class library mirroring the Python modules (`BlackScholes`, `Greeks`, `ImpliedVol`, `MonteCarlo`, `Rates.Curve`, `Rates.SwaptionBlack`, `Rates.HullWhite`) |
| `QuantPricing.Tests` | Unit tests plus the runner for the shared JSON test cases |
| `QuantPricing.Benchmarks` | Performance benchmarks (Phase 5) |

Naming follows each language's conventions: `black_scholes_price` in Python becomes `BlackScholes.Price` in C#.

## Data flow

```
 Market data (spot, rates, vol, curve)  ─┐
                                         ├─►  Pricing model  ─►  Result (price, Greeks, std error)
 Product definition (strike, expiry,...) ┘
```

1. **Inputs**: market data and product parameters, validated at the API boundary.
2. **Model**: a closed-form, Monte Carlo or lattice method.
3. **Output**: a price, plus diagnostics where relevant (Greeks, Monte Carlo standard error and confidence interval, solver iterations).

## Cross-validation strategy

```
           tests/shared/*.json
          (inputs + reference outputs + tolerance + source)
                 │                    │
                 ▼                    ▼
        Python (pytest)        C# (dotnet test)
                 │                    │
                 └──────► compare ◄───┘
                   within documented tolerance
```

- Each JSON test case contains the inputs, the expected output, the tolerance and the **source** of the expected value (see [tests/shared/README.md](../tests/shared/README.md)).
- Expected values come from independent references, never from either implementation alone.
- Both test suites load the same files. A case that fails in one language only points to a porting bug.
- Monte Carlo cases are checked statistically: the reference value must lie within a confidence interval built from the standard error. Python and C# random number generators differ, so exact agreement is not expected.
- Phase 5 produces a cross-validation report listing the observed Python vs C# differences per case.
