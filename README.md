# Quant Pricing Lab

**Derivatives pricing in Python and C#, implemented from first principles, tested against independent references and cross-validated across both languages.**

Version **1.0.0** · Python 3.9+ (standard library only) · .NET 10 (no NuGet package) · MIT License

## Pitch

Quant Pricing Lab is a small, complete pricing library that covers the core building blocks of quantitative finance: Black-Scholes and its Greeks, implied volatility, Monte Carlo simulation with variance reduction, a yield curve, Black swaptions and the Hull-White one-factor model with Jamshidian's decomposition.

Every model is implemented twice, with the same API: first in Python as the reference implementation, then in C# as a port. Both implementations read the same shared JSON test cases. The expected values in those cases come from textbooks, closed forms or independent numerical integration, never from either implementation. A script compares the two languages case by case, and a benchmark measures what the port buys.

The code is meant to be read and explained rather than to be clever. Each numerical choice is justified in a decision log (22 entries), and each module has an interview walkthrough.

## What this project demonstrates (IT Quant profile)

| Skill | Where it shows |
|-------|----------------|
| Pricing theory | Black-Scholes-Merton with dividends, analytical Greeks, no-arbitrage bounds, risk-neutral Monte Carlo, annuity measure for swaptions, Hull-White fitted to the curve, Jamshidian's decomposition |
| Numerical methods | Safeguarded Newton-Raphson, bisection on a monotone function, exact GBM and Gaussian short-rate simulation, antithetic variates, standard errors, compensated summation, an error function written from its series and continued fraction |
| Software engineering | Pure, stateless functions; immutable model objects; validation at the API boundary with a documented exception policy; same API in two languages; zero third-party dependencies |
| Testing and validation | 130 Python tests and 102 C# tests; independent references with cited sources; invariants (parity, finite differences, round trips); statistical tests with a justified 4-standard-error rule; one set of shared JSON cases for both languages |
| Performance | A measured, reproducible Python vs C# benchmark with the protocol, the hardware and the raw runs |
| Communication | Theory notes, an architecture document with a decision log, an interview guide per module and an oral validation guide |

## Phases

| Phase | Scope | Status |
|-------|-------|--------|
| 1 | Project skeleton, scoping documents, working rules | ✅ Done |
| 2 | Python: Black-Scholes, analytical Greeks, implied volatility | ✅ Done |
| 3 | Python: European Monte Carlo, antithetic variates, standard error | ✅ Done |
| 4 | Rates: yield curve, Black swaption, Hull-White 1F (Jamshidian + Monte Carlo check); Bermudan deferred (ADR-015) | ✅ Done |
| 5 | C# port with the same API, shared-case runner, Python/C# cross-validation, benchmarks | ✅ Done (CI workflow written but not pushed, ADR-022) |
| 6 | Final documentation, interview guide, oral validation guide, v1.0.0 | ✅ Done |

Every phase also has an oral exit criterion: the owner explains each module out loud in 2 minutes, without notes. That validation is done by the owner with [docs/oral-validation.md](docs/oral-validation.md). Detailed scope and exit criteria: [docs/roadmap.md](docs/roadmap.md). History: [CHANGELOG.md](CHANGELOG.md).

## Architecture

```
                        tests/shared/*.json
          (inputs, expected value, tolerance, cited source)
                  │                              │
                  ▼                              ▼
   python/quant_pricing  (reference)     csharp/src/QuantPricing  (port)
   black_scholes ◄── greeks              BlackScholes ◄── Greeks
        ▲  ▲                                  ▲  ▲
        │  └── implied_vol                    │  └── ImpliedVol
        └───── monte_carlo ◄──┐               └───── MonteCarlo ◄──┐
   yield_curve ◄── swaption   │          YieldCurve ◄── Swaption   │
        ▲             ▲       │               ▲            ▲       │
        └──────── hull_white ─┘               └──────── HullWhite ─┘
                  │                              │
                  └──► scripts/cross_validate.py ◄┘   (Python vs C#, case by case)
```

- **Python** (`python/quant_pricing/`): seven flat modules, pure functions on floats, `YieldCurve` and `HullWhiteModel` as immutable objects, Monte Carlo results as frozen dataclasses. Dependencies: `math`, `random`, `bisect` and `dataclasses` only.
- **C#** (`csharp/`): one class library that mirrors the Python modules file by file. Names are in PascalCase, `OptionType` and `SwaptionType` are enums and exceptions are .NET ones. Four extra files supply what Python takes from its standard library: the error function, a Box-Muller generator, compensated summation and `expm1`. The solution also contains a console test runner and a benchmark program.
- **Shared cases** (`tests/shared/`): three JSON files (Black-Scholes and Greeks, Monte Carlo, rates). Both test suites read them.

Full description, dependency graphs and the decision log (ADR-001 to ADR-022): [docs/architecture.md](docs/architecture.md).

## Repository structure

```
.
├── README.md                 # This file
├── CHANGELOG.md              # Changes per phase
├── CLAUDE.md                 # Working rules for AI-assisted sessions
├── LICENSE                   # MIT License
├── docs/
│   ├── roadmap.md            # Phases, exit criteria, learning goals
│   ├── theory.md             # Models: assumptions, formulas, numerical choices, limits
│   ├── architecture.md       # Modules, data flow, cross-validation, decision log
│   ├── benchmarks.md         # Measured Python vs C# timings and protocol
│   ├── interview-guide.md    # Module-by-module walkthrough, pitches, questions, pitfalls
│   └── oral-validation.md    # One-session oral validation of the whole project
├── python/
│   ├── README.md             # Python package: API, tests, examples
│   ├── quant_pricing/        # black_scholes, greeks, implied_vol, monte_carlo,
│   │                         # yield_curve, swaption, hull_white
│   └── tests/                # unittest suites (130 tests)
├── csharp/
│   ├── README.md             # C# port: build, tests, API mapping, cross-validation, CI workflow
│   ├── QuantPricing.slnx     # Solution (.NET 10)
│   ├── src/QuantPricing/     # Class library
│   ├── tests/QuantPricing.Tests/           # Console test runner (102 tests)
│   └── benchmarks/QuantPricing.Benchmarks/ # Stopwatch benchmarks
├── scripts/
│   ├── cross_validate.py     # Python vs C# on every shared case
│   └── benchmark_python.py   # Python side of the benchmarks
├── examples/                 # Runnable Python examples (one per pricing area)
└── tests/shared/             # Shared JSON test cases and their format
```

## How to run

All commands are run from the repository root.

### Python

Requirements: Python 3.9 or later. Nothing to install.

```bash
# Test suite: 130 tests, about 6 seconds
PYTHONPATH=python python3 -m unittest discover -s python/tests -v

# Examples
python3 examples/black_scholes_example.py   # prices, Greeks, put-call parity, implied volatility
python3 examples/monte_carlo_example.py     # MC vs Black-Scholes, standard error, convergence tables
python3 examples/rates_example.py           # curve, Hull's swaption, Black vs Hull-White (Jamshidian and MC)
```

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

### C#

Requirements: the .NET 10 SDK; no NuGet package. To install it without root rights, see [csharp/README.md](csharp/README.md).

```bash
# Build the solution (warnings are errors)
dotnet build csharp/QuantPricing.slnx -c Release

# Test suite: 102 tests (44 unit tests + 58 shared JSON checks); exit code 0 if all pass
dotnet run --project csharp/tests/QuantPricing.Tests -c Release

# Python vs C# on every shared case (Markdown table; exit code 0 if they agree)
python3 scripts/cross_validate.py

# Benchmarks (protocol and results: docs/benchmarks.md)
dotnet run --project csharp/benchmarks/QuantPricing.Benchmarks -c Release
python3 scripts/benchmark_python.py
```

```csharp
using QuantPricing;

double call = BlackScholes.Price(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, OptionType.Call);
MonteCarloResult mc = MonteCarlo.MonteCarloPrice(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, OptionType.Call,
    numPaths: 100_000, seed: 42, antithetic: true);
```

### Conventions

Rates, dividend yields and volatilities are decimals (0.05, not 5). Time is in years and zero rates are continuously compounded. Greeks are raw derivatives: vega per unit of volatility, theta = ∂V/∂t per year, rho per unit of rate. The Black swaption volatility is lognormal; the Hull-White volatility is absolute (0.01 = 100 bp per √year). Monte Carlo seeds are mandatory.

## Verified results

Every figure below was produced by re-running the tests, examples and scripts of this repository for v1.0.0 (Python 3.12.3, .NET SDK 10.0.405, Linux, AMD EPYC virtual machine). Each figure also comes with an independent reference.

| Result | Measured value | Reference / source of the check |
|--------|----------------|----------------------------------|
| Test suites | Python 130/130 pass (5.8 s and 9.4 s in two runs, depending on machine load); C# 102/102 pass | `unittest`; `QuantPricing.Tests` console runner |
| Black-Scholes, S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1 | call 10.450584, put 5.573526 | Hand evaluation with N(0.35), N(0.15): 10.45058357 / 5.573526022 (`examples/black_scholes_example.py`) |
| Greeks of the same call | Δ 0.636831, Γ 0.018762, vega 37.524035, θ −6.414028 per year, ρ 53.232482 | Closed forms; central finite differences in `test_greeks.py` |
| Put-call parity | C − P = 4.877057549929 = S e^{−qT} − K e^{−rT} | Model-free invariant |
| Implied volatility | 0.2000000000 recovered from the call price | Round trip, tolerance 1e-10 |
| Hull's textbook examples | 4.7594 / 0.8086 (Hull: 4.76 / 0.81); index call 51.8330 (Hull: 51.83) | J. C. Hull, *Options, Futures, and Other Derivatives* |
| Monte Carlo, 100 000 paths, seed 42 | call plain 10.4669 (SE 0.0464); antithetic 10.4867 (SE 0.0329) | Black-Scholes 10.4506; both within 1.1 SE |
| Antithetic variance reduction | SE·√N ≈ 14.7 to 15.2 (plain) vs 10.3 to 10.5 (antithetic): variance ratio ≈ 0.50 | `monte_carlo_example.py`, seed 2024, N = 1 000 to 256 000 |
| Standard error rate | SE·√N constant within 4 % from 1 000 to 256 000 paths (SE ∝ 1/√N) | Same table |
| Hull's swaption (flat 6 %, 5y into 3y, K = 6.2 %, σ = 20 %, notional 100) | forward swap rate 6.0909 %, value 2.0710 | Hull: 6.0909 %, 2.07 |
| Hull-White fit to the curve | P(0, T) − DF(T) = 0.0 at the printed dates; ≤ 1e-15 in the tests | Built into the x-state bond formula |
| Hull-White 5y×5y swaptions (a = 5 %, σ = 1 %) | ATM payer: Jamshidian 0.026871, Monte Carlo 0.026892 (SE 0.000112); Black at 20 % 0.026790 | MC within 1.8 SE on all 6 cases; Jamshidian vs independent integration ≤ 1e-11; NumPy/SciPy re-derivation ≤ 3e-15 |
| Python vs C# (closed forms) | 48 of 52 outputs bit-identical; max difference 7.1e-15 | `scripts/cross_validate.py` |
| Python vs C# (Monte Carlo) | differences between −0.17 and +1.57 combined SE | Each language within 4 of its own SE of the analytical price |
| Speed | C# 8× faster (Black-Scholes), 13× (Jamshidian), 14× to 17× (Monte Carlo) | [docs/benchmarks.md](docs/benchmarks.md): 3 runs per language, median of medians |

The benchmark figures are the Phase 5 measurements recorded in [docs/benchmarks.md](docs/benchmarks.md), taken on the same machine and runtimes. They were not re-timed for v1.0.0 because the code has not changed since. Timings are specific to that machine.

## Known limitations (by design)

- **Models**: constant volatility (no smile), continuous dividend yield, European exercise only, single-curve rates with no day counts or calendars. The Black swaption needs positive rates. Hull-White has one factor, and its a and σ are inputs, not calibrated.
- **Bermudan swaptions**: deferred (ADR-015). They need a lattice or a regression method. That would be a module of its own, with its own convergence study.
- **Numerics**: scalar code, no vectorisation, single thread. Python's normal CDF loses relative precision in the far left tail (`erf`-based); the C# CDF does not (`erfc`-based).
- **Monte Carlo**: European payoffs only. Seeds are not portable between languages, so the cross-language check is statistical.
- **Tooling**: the tests use `unittest` and a console runner rather than `pytest` and xUnit (ADR-007, ADR-019). The CI workflow is written in [csharp/README.md](csharp/README.md) but not pushed (ADR-022).

## Possible extensions

- Bermudan swaptions on a Hull-White trinomial tree, validated against Jamshidian for a single exercise date.
- Calibration of Hull-White σ (or a piecewise-constant σ(t)) to a strip of co-terminal swaptions.
- Bachelier and shifted-lognormal swaption formulas for negative rates; SABR smile.
- Bootstrapping the curve from deposits and swaps; OIS discounting with a separate projection curve; monotone-convex interpolation.
- Control variates, quasi-Monte Carlo (Sobol) and importance sampling; path-dependent payoffs with time stepping.
- Stochastic or local volatility (Heston, Dupire), and xVA as a longer-term direction.
- Continuous integration (workflow ready), NumPy and `Vector<T>` versions as benchmark columns.

## Documentation

- [docs/theory.md](docs/theory.md): the maths and the numerical choices of every model.
- [docs/architecture.md](docs/architecture.md): structure, data flow, cross-validation strategy, decision log.
- [docs/interview-guide.md](docs/interview-guide.md): module-by-module walkthrough, 30-second and 2-minute pitches, likely questions, pitfalls.
- [docs/oral-validation.md](docs/oral-validation.md): the one-session oral validation of the whole project.
- [docs/benchmarks.md](docs/benchmarks.md): benchmark protocol and raw results.

## License

This project is released under the [MIT License](LICENSE).
