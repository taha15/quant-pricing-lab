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
| 4 | Rates: yield curve (log-linear), European swaption (Black), Hull-White 1-factor (Jamshidian + Monte Carlo check); Bermudan deferred | ✅ Done (130 tests passing in total; owner oral validation pending) |
| 5 | C# port: same API, same test cases, Python/C# cross-validation, benchmarks | ✅ Done (102 C# tests + 130 Python tests passing; CI workflow documented, not pushed; owner oral validation pending) |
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
│   ├── architecture.md       # Python and C# modules, data flow, cross-validation, decision log
│   ├── benchmarks.md         # Measured Python vs C# timings and protocol
│   └── interview-guide.md    # Interview questions and answers per phase
├── python/
│   ├── README.md             # Python package: layout, tests, examples
│   ├── quant_pricing/        # Python package
│   │   ├── __init__.py       # Public exports
│   │   ├── black_scholes.py  # Black-Scholes price and shared helpers
│   │   ├── greeks.py         # Analytical Greeks
│   │   ├── implied_vol.py    # Implied volatility solver
│   │   ├── monte_carlo.py    # European Monte Carlo (antithetic, standard error)
│   │   ├── yield_curve.py    # Yield curve: DF, zero and forward rates, log-linear interpolation
│   │   ├── swaption.py       # Annuity, forward swap rate, Black payer/receiver swaption
│   │   └── hull_white.py     # Hull-White 1F: bonds, bond options, Jamshidian swaption, MC check
│   └── tests/                # unittest suites
├── csharp/
│   ├── README.md             # C# port: build, tests, API mapping, cross-validation results
│   ├── QuantPricing.slnx     # Solution (.NET 10)
│   ├── src/QuantPricing/     # Class library: same models and API as the Python package
│   ├── tests/QuantPricing.Tests/          # Console test runner: unit tests + shared JSON cases
│   └── benchmarks/QuantPricing.Benchmarks/ # Stopwatch benchmarks
├── scripts/
│   ├── cross_validate.py     # Python vs C# on every shared case
│   └── benchmark_python.py   # Python side of the benchmarks
├── examples/
│   ├── README.md             # Examples per phase
│   ├── black_scholes_example.py
│   ├── monte_carlo_example.py
│   └── rates_example.py
└── tests/
    └── shared/
        ├── README.md         # Shared Python/C# test case format
        ├── black_scholes_cases.json
        ├── monte_carlo_cases.json
        └── rates_cases.json
```

## Principles

- **Tests are mandatory.** No pricing code is merged without unit tests.
- **Reference values.** Numerical results are checked against independent references, such as textbook examples, closed-form solutions or well-established libraries. The source of each reference is documented.
- **Python/C# cross-validation.** Both implementations consume the same JSON test cases and must agree within documented tolerances.
- **Documentation at every phase.** Theory, architecture and the interview guide are updated together with the code.
- **No secrets.** No credentials, tokens or private data are ever committed.

## How to run

### Python (Phases 2 to 4)

Requirements: Python 3.9 or later. No third-party package is needed: the library and its tests use the standard library only.

From the repository root (the folder that contains `python/`, `docs/`, `examples/`):

```bash
# Run the whole test suite (130 tests, about 6 seconds)
PYTHONPATH=python python3 -m unittest discover -s python/tests -v

# Black-Scholes example (prices, Greeks, put-call parity, implied volatility)
python3 examples/black_scholes_example.py

# Monte Carlo example (MC vs Black-Scholes, standard error, 95 % interval, convergence table)
python3 examples/monte_carlo_example.py

# Rates example (curve, Hull's swaption, Black vs Hull-White Jamshidian vs Monte Carlo)
python3 examples/rates_example.py
```

Minimal usage:

```python
from quant_pricing import price, implied_volatility, monte_carlo_price

call = price(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, "call")   # S, K, r, q, sigma, T, type
vol = implied_volatility(call, 100.0, 100.0, 0.05, 0.0, 1.0, "call")

mc = monte_carlo_price(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, "call",
                       num_paths=100_000, seed=42, antithetic=True)
print(mc.price, mc.standard_error, mc.confidence_interval)

from quant_pricing import (YieldCurve, HullWhiteModel, black_swaption_price,
                           jamshidian_swaption_price, PAYER)

curve = YieldCurve.from_zero_rates([1.0, 5.0, 10.0], [0.03, 0.035, 0.04])  # continuous zero rates
black = black_swaption_price(curve, 5.0, 5.0, 0.04, 0.20, PAYER, payments_per_year=2)
model = HullWhiteModel(curve, mean_reversion=0.05, volatility=0.01)
hw = jamshidian_swaption_price(model, 5.0, 5.0, 0.04, PAYER, payments_per_year=2)
```

Conventions: rates, dividend yields and volatilities as decimals, time in years; vega per unit of volatility, theta per year (∂V/∂t), rho per unit of rate. Monte Carlo settings are keyword-only and the seed is mandatory. Rates: zero rates continuously compounded, swaption type `"payer"`/`"receiver"`, Black volatility lognormal, Hull-White volatility absolute (0.01 = 100 bp). See [python/README.md](python/README.md) and [docs/theory.md](docs/theory.md).

### C# (Phase 5)

Requirements: the .NET 10 SDK (LTS); no NuGet package is needed. Installation without root rights and other details: [csharp/README.md](csharp/README.md).

From the repository root:

```bash
# Run the C# test suite (102 tests: unit tests + every case of tests/shared/*.json); exit code 0 if all pass
dotnet run --project csharp/tests/QuantPricing.Tests -c Release

# Compare Python and C# on every shared case (prints a Markdown table)
python3 scripts/cross_validate.py

# Benchmarks (results and protocol in docs/benchmarks.md)
dotnet run --project csharp/benchmarks/QuantPricing.Benchmarks -c Release
python3 scripts/benchmark_python.py
```

```csharp
using QuantPricing;

double call = BlackScholes.Price(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, OptionType.Call);
MonteCarloResult mc = MonteCarlo.MonteCarloPrice(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, OptionType.Call,
    numPaths: 100_000, seed: 42, antithetic: true);
```

Measured results: on the shared cases, closed-form values agree between the two languages to 7.1e-15 at worst (48 of 52 bit-identical); Monte Carlo prices agree statistically. On a 4-CPU virtual machine the C# port is 8× (Black-Scholes) to 17× (antithetic Monte Carlo) faster than the Python package for the same scalar algorithms ([docs/benchmarks.md](docs/benchmarks.md)).

## License

This project is released under the [MIT License](LICENSE).
