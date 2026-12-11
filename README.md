# Quant Pricing Lab

**Derivatives pricing in Python and C#. The models are implemented from first principles, tested against reference values and cross-validated across both languages.**

This lab covers the core building blocks of quantitative pricing: Black-Scholes and the Greeks, implied volatility, Monte Carlo simulation, and interest-rate models (Black swaptions, Hull-White).
Every model is implemented twice, once in Python and once in C#, with the same API. Both implementations run against the same shared test cases.
The code aims to be readable and easy to explain rather than clever, and each pricing choice is documented and justified.

## Roadmap

| Phase | Scope | Status |
|-------|-------|--------|
| 1 | Project skeleton and scoping documentation | ✅ Done |
| 2 | Python: Black-Scholes, analytical Greeks, implied volatility | 🗓️ Planned |
| 3 | Python: European Monte Carlo with antithetic variates and standard error | 🗓️ Planned |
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
│   ├── README.md             # Python package plan
│   └── quant_pricing/        # Python package
│       └── __init__.py
├── csharp/
│   └── README.md             # C# port plan
├── examples/
│   └── README.md             # Planned examples per phase
└── tests/
    └── shared/
        └── README.md         # Shared Python/C# test cases (JSON)
```

## Principles

- **Tests are mandatory.** No pricing code is merged without unit tests.
- **Reference values.** Numerical results are checked against independent references, such as textbook examples, closed-form solutions or well-established libraries. The source of each reference is documented.
- **Python/C# cross-validation.** Both implementations consume the same JSON test cases and must agree within documented tolerances.
- **Documentation at every phase.** Theory, architecture and the interview guide are updated together with the code.
- **No secrets.** No credentials, tokens or private data are ever committed.

## How to run

> _To be completed in Phase 2 (Python) and Phase 5 (C#)._

## License

This project is released under the [MIT License](LICENSE).
