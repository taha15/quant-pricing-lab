# CLAUDE.md

Working rules for AI-assisted sessions on this repository.

## Context

This is a public portfolio project on quantitative derivatives pricing in Python and C#. The owner must be able to explain every line in a technical interview, so clarity takes priority over cleverness.

## Rules

1. **One phase at a time.** Work only on the current phase as defined in [docs/roadmap.md](docs/roadmap.md). Do not start the next phase until the owner validates the current one.
2. **Tests are mandatory.** Every pricing function ships with unit tests. No phase is done while tests are failing.
3. **Update the documentation at every phase.** When code changes, update `README.md` (phase status, How to run), `docs/theory.md`, `docs/architecture.md` and `docs/interview-guide.md` in the same phase.
4. **Never commit secrets.** No API keys, tokens, credentials, personal data or proprietary data. Use only public or synthetic market data.
5. **Explain your choices.** For each design or numerical decision (discretisation, random number generation, root-finding method, tolerances), write down the reason and the alternatives that were considered.
6. **Check numbers against references.** Never invent or guess numerical results. Every expected value in a test must come from a cited reference (textbook example, closed-form solution, independent library) or from an invariant that can be checked, such as put-call parity or Monte Carlo convergence to the analytical price.
7. **Readable over clever.** Prefer explicit names, short functions, type hints and docstrings with the formula used. Avoid premature optimisation and obscure idioms. Optimise only in the benchmark phase, and only with measurements.
8. **Same API in both languages.** The C# port mirrors the Python API (names adapted to each language's conventions) and uses the shared JSON test cases in `tests/shared/`.
9. **No commit or push without explicit approval** from the owner.

## Conventions

- Repository language: professional English (code, comments, docs).
- Python: type hints, docstrings, `pytest` for tests.
- C#: .NET, xUnit or NUnit for tests, PascalCase public API.
- Units: rates and volatilities as decimals (e.g. 0.05, not 5), time in years.
