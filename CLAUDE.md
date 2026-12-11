# CLAUDE.md

Working rules for AI-assisted sessions on this repository.

## Context

This is a public portfolio project on quantitative derivatives pricing in Python and C#. The owner must be able to explain every line in a technical interview, so clarity takes priority over cleverness.

## Explainability first (overriding rule)

Every piece of code delivered in this repository must be explainable by the owner in a technical interview, without help and without rereading the code. This rule takes precedence over performance, brevity and elegance.

"Explainable" means the whole module, not only its algorithm. In an interview the owner must be able to explain what the module is for, how the code is organised, how it behaves on bad input, how it is tested and where it would break, as well as the maths. The algorithm is one part of the explanation, not its centre.

Every module ships together with its explanation, written in [docs/interview-guide.md](docs/interview-guide.md) (the full module walkthrough), [docs/theory.md](docs/theory.md) (the model and the maths) and, for structural choices, the decision log in [docs/architecture.md](docs/architecture.md). The explanation covers, in a balanced way:

1. **Purpose and place in the project**: the problem the module solves, who calls it, and how it fits with the other modules.
2. **Inputs, outputs and public API**: function signatures, types, return values, and conventions (units, sign conventions, call/put flags, Greek scaling, day counts).
3. **Code structure**: files and their responsibilities, the call flow from the public function down to the helpers, the dependencies used and why each one exists.
4. **Algorithm, when there is one**: what the code computes, step by step, in the order it does it.
5. **Design choices and rejected alternatives**: what was chosen (API shape, data structures, numerical method, library vs own code), what else was considered, and the trade-offs, including accuracy vs performance.
6. **Error handling, input validation and edge cases**: what is validated and where, what is raised or returned on invalid input, numerical stability (cancellation, overflow, small divisors, CDF tails), and the documented behaviour at the boundaries of the domain (expiry close to zero, zero or extreme volatility, deep ITM/OTM, degenerate curves).
7. **Tests**: what is tested, where the reference values come from, the property each test group establishes (reference value, invariant, convergence, round-trip) and what the tests do *not* prove.
8. **Performance and complexity, when relevant**: time and memory in terms of the relevant sizes (paths, steps, nodes, iterations), without over-optimising. Performance claims are measured, never guessed.
9. **Known limitations and extensions**: what would break or be missing in a production setting, and the natural next steps.
10. **Likely interview questions on the code itself**: questions about the implementation, the API, the tests and the design, not only about the finance or the maths.

Consequences:

- **No clever or black-box code.** No obscure idioms, no unexplained magic constants, no dependency used for a core algorithm the owner cannot describe. Library calls are allowed for building blocks (e.g. the normal CDF), but the choice is documented.
- **If a choice cannot be justified simply, choose the simple option.** A slower but explainable method beats a faster one that cannot be defended in two minutes.
- **The oral test is the whole module.** The owner can walk through the module end to end (purpose, API, code structure, algorithm, choices, error handling, tests, limits) in 2 minutes without rereading the code.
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
