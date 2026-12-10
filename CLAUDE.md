# CLAUDE.md

Working rules for AI-assisted sessions on this repository.

## Context

This is a public portfolio project on quantitative derivatives pricing in Python and C#. The owner must be able to explain every line in a technical interview, so clarity takes priority over cleverness.

## Explainability first (overriding rule)

Every piece of code delivered in this repository must be explainable by the owner in a technical interview, without help and without rereading the code. This rule takes precedence over performance, brevity and elegance.

Every module ships together with its explanation, written in [docs/theory.md](docs/theory.md), [docs/interview-guide.md](docs/interview-guide.md) and, for structural choices, the decision log in [docs/architecture.md](docs/architecture.md). The explanation covers:

1. **Algorithm, step by step**: what the code does, in the order it does it.
2. **Complexity**: time and memory, as a function of the relevant sizes (number of paths, time steps, tree nodes, solver iterations).
3. **Numerical stability**: where precision can be lost (cancellation, overflow, division by small numbers, CDF tails) and how the code guards against it.
4. **Edge cases**: inputs at or near the boundary of the domain (expiry close to zero, zero or extreme volatility, deep ITM/OTM, degenerate curves) and the documented behaviour for each.
5. **Alternatives rejected, and why**: the other methods that were considered and the reason they were not chosen.
6. **Accuracy vs performance trade-offs**: tolerances, number of paths or steps, and what was given up for what.
7. **What the tests prove**: for each test or group of tests, the property it establishes (reference value, invariant, convergence, round-trip) and what it does *not* prove.

Consequences:

- **No clever or black-box code.** No obscure idioms, no unexplained magic constants, no dependency used for a core algorithm the owner cannot describe. Library calls are allowed for building blocks (e.g. the normal CDF), but the choice is documented.
- **If a choice cannot be justified simply, choose the simple option.** A slower but explainable method beats a faster one that cannot be defended in two minutes.
- **A module without its explanation is not delivered.** Code and documentation land in the same phase.

## Rules

1. **One phase at a time.** Work only on the current phase as defined in [docs/roadmap.md](docs/roadmap.md). Do not start the next phase until the owner validates the current one, including its oral exit criterion.
2. **Tests are mandatory.** Every pricing function ships with unit tests. No phase is done while tests are failing.
3. **Update the documentation at every phase.** When code changes, update `README.md` (phase status, How to run), `docs/theory.md`, `docs/architecture.md` and `docs/interview-guide.md` in the same phase.
4. **Never commit secrets.** No API keys, tokens, credentials, personal data or proprietary data. Use only public or synthetic market data.
5. **Explain your choices.** For each design or numerical decision (discretisation, random number generation, root-finding method, tolerances), write down the reason and the alternatives that were considered. Structural choices get an entry in the decision log of [docs/architecture.md](docs/architecture.md).
6. **Check numbers against references.** Never invent or guess numerical results. Every expected value in a test must come from a cited reference (textbook example, closed-form solution, independent library) or from an invariant that can be checked, such as put-call parity or Monte Carlo convergence to the analytical price.
7. **Readable over clever.** Prefer explicit names, short functions, type hints and docstrings with the formula used. Avoid premature optimisation and obscure idioms. Optimise only in the benchmark phase, and only with measurements.
8. **Same API in both languages.** The C# port mirrors the Python API (names adapted to each language's conventions) and uses the shared JSON test cases in `tests/shared/`.
9. **No commit or push without explicit approval** from the owner.

## Conventions

- Repository language: professional English (code, comments, docs).
- Python: type hints, docstrings, `pytest` for tests.
- C#: .NET, xUnit or NUnit for tests, PascalCase public API.
- Units: rates and volatilities as decimals (e.g. 0.05, not 5), time in years.
