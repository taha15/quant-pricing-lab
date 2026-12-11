# Quant Pricing Lab

**Derivatives pricing in Python and C#. The models are implemented from first principles, tested against reference values and cross-validated across both languages.**

This lab covers the core building blocks of quantitative pricing: Black-Scholes and the Greeks, implied volatility, Monte Carlo simulation, and interest-rate models (Black swaptions, Hull-White).
Every model is implemented twice, once in Python and once in C#, with the same API. Both implementations run against the same shared test cases.
The code aims to be readable and easy to explain rather than clever, and each pricing choice is documented and justified.

## Roadmap

| Phase | Scope | Status |
|-------|-------|--------|
| 1 | Project skeleton and scoping documentation | ✅ Done |
| 2 | Python: Black-Scholes, analytical Greeks, implied volatility | ✅ Done (41 tests passing; owner oral validation pending) |
| 3 | Python: European Monte Carlo with antithetic variates and standard error | ✅ Done (67 tests passing in total; owner oral validation pending) |
| 4 | Rates: simple yield curve, European swaption (Black), Hull-White 1-factor, Bermudan swaption (if scope allows) | 🗓️ Planned |
| 5 | C# port: same API, same test cases, Python/C# cross-validation, benchmarks | 🗓️ Planned |
| 6 | Final documentation and interview guide | 🗓️ Planned |

See [docs/roadmap.md](docs/roadmap.md) for the detailed scope, the exit criteria and the learning goals of each phase.

## Repository structure

```
quant-pricing-lab/
├── README.md                 # This file
├── CLAUDE.md                 # Working rules for AI-assisted sessions
├── LICENSE                   # MIT License
├── .gitignore
├── docs/
│   ├── roadmap.md            # Phases, exit criteria, learning goals
│   ├── theory.md             # Models: assumptions, formulas, intuition, limits
│   ├── architecture.md       # Python and C# modules, data flow, cross-validation
│   └── interview-guide.md    # Interview questions and answers per phase
├── python/
│   ├── README.md             # Python package: layout, tests, examples
│   ├── quant_pricing/        # Python package
│   │   ├── __init__.py       # Public exports
│   │   ├── black_scholes.py  # Black-Scholes price and shared helpers
│   │   ├── greeks.py         # Analytical Greeks
│   │   ├── implied_vol.py    # Implied volatility solver
│   │   └── monte_carlo.py    # European Monte Carlo (antithetic, standard error)
│   └── tests/                # unittest suites
├── csharp/
│   └── README.md             # C# port plan
├── examples/
│   ├── README.md             # Examples per phase
│   ├── black_scholes_example.py
│   └── monte_carlo_example.py
└── tests/
    └── shared/
        ├── README.md         # Shared Python/C# test case format
        ├── black_scholes_cases.json
        └── monte_carlo_cases.json
```

## Principles

- **Tests are mandatory.** No pricing code is merged without unit tests.
- **Reference values.** Numerical results are checked against independent references, such as textbook examples, closed-form solutions or well-established libraries. The source of each reference is documented.
- **Python/C# cross-validation.** Both implementations consume the same JSON test cases and must agree within documented tolerances.
- **Documentation at every phase.** Theory, architecture and the interview guide are updated together with the code.
- **No secrets.** No credentials, tokens or private data are ever committed.

## How to run

### Python (Phases 2 and 3)

Requirements: Python 3.9 or later. No third-party package is needed: the library and its tests use the standard library only.

From the repository root (the folder that contains `python/`, `docs/`, `examples/`):

```bash
# Run the whole test suite (67 tests, about 3 seconds)
PYTHONPATH=python python3 -m unittest discover -s python/tests -v

# Black-Scholes example (prices, Greeks, put-call parity, implied volatility)
python3 examples/black_scholes_example.py

# Monte Carlo example (MC vs Black-Scholes, standard error, 95 % interval, convergence table)
python3 examples/monte_carlo_example.py
```

Minimal usage:

```python
from quant_pricing import price, implied_volatility, monte_carlo_price

call = price(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, "call")   # S, K, r, q, sigma, T, type
vol = implied_volatility(call, 100.0, 100.0, 0.05, 0.0, 1.0, "call")

mc = monte_carlo_price(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, "call",
                       num_paths=100_000, seed=42, antithetic=True)
print(mc.price, mc.standard_error, mc.confidence_interval)
```

Conventions: rates, dividend yields and volatilities as decimals, time in years; vega per unit of volatility, theta per year (∂V/∂t), rho per unit of rate. Monte Carlo settings are keyword-only and the seed is mandatory. See [python/README.md](python/README.md) and [docs/theory.md](docs/theory.md).

### C# (Phase 5)

> _To be completed in Phase 5._

## License

This project is released under the [MIT License](LICENSE).
