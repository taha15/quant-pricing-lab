# Roadmap

The project is delivered in six phases, one at a time. A phase is done only when all of its exit criteria are met and the owner has validated it.

**Status at v1.0.0**: all six phases are delivered (code, tests, documentation). Python: 130 tests pass; C#: 102 tests pass. Two items remain with the owner: the oral validation of every phase, run in one session with [oral-validation.md](oral-validation.md), and adding the CI workflow (ADR-022). Version history: [CHANGELOG.md](../CHANGELOG.md).

**Oral exit criterion (applies to every phase).** The owner can explain each module of the phase **as a whole, code included**, out loud in 2 minutes, without rereading the code: its purpose and place in the project, its inputs, outputs and conventions, its code structure and dependencies, its algorithm when there is one, the design choices and rejected alternatives, its error handling and edge cases, what its tests prove and do not prove, and its known limits. The algorithm is one part of this explanation, not the whole of it. **A phase is not done until this criterion is met**, even if all tests pass. The material for this explanation lives in [interview-guide.md](interview-guide.md) (module walkthrough), [theory.md](theory.md) (maths) and the decision log in [architecture.md](architecture.md).

---

## Phase 1: Project skeleton and scoping documentation ✅

**Scope**
- Repository structure, license, `.gitignore`, working rules (`CLAUDE.md`).
- Scoping documents: roadmap, theory skeleton, architecture, interview guide skeleton.
- Empty Python package with its version number.

**Exit criteria**
- All skeleton files exist and are consistent with each other.
- No pricing code and no numerical results.

**What I must be able to explain**
- Why the project is split into phases, and why there are two languages.
- The validation strategy: reference values, shared JSON test cases, cross-validation.

**Oral exit criterion**
- In 2 minutes, without rereading the documents: the purpose of the project, the repository layout, the phased approach, the two-language choice and the validation strategy, with the alternatives rejected (decision log entries ADR-001 and ADR-002).
- This criterion was added after the phase was validated; the owner confirms it is met before Phase 2 starts.

---

## Phase 2: Python, Black-Scholes, analytical Greeks, implied volatility ✅ (41 tests passing; owner oral validation pending)

> **Status**: code, tests and documentation delivered; the suite was run and passes (41 tests at the end of Phase 2; 130 in total at v1.0.0). Done **subject to** the owner validating the oral exit criterion.

**Scope**
- European call/put pricing under Black-Scholes, with a continuous dividend yield.
- Analytical Greeks: Delta, Gamma, Vega, Theta, Rho.
- Implied volatility solver (Newton-Raphson with a bracketing fallback; bisection was chosen, see ADR-004).
- Input validation and handling of edge cases (expiry close to zero, very low or very high volatility, deep ITM/OTM options).

**Exit criteria**
- Unit tests pass (`unittest`, standard library; `pytest` is not available, see ADR-007 in [architecture.md](architecture.md)).
- Prices are checked against cited reference values.
- Put-call parity is verified numerically.
- Analytical Greeks match finite-difference approximations within a documented tolerance.
- Implied volatility round-trip (price → vol → price) is verified on a grid of inputs.
- First shared JSON test cases are created in `tests/shared/`.
- `theory.md` (Black-Scholes, Greeks, implied volatility) and `interview-guide.md` are updated.

**What I must be able to explain**
- The Black-Scholes assumptions and where they fail in practice.
- The meaning of d1 and d2, and the intuition behind N(d1) and N(d2).
- What each Greek measures and how a trader uses it for hedging.
- Why implied volatility has no closed form, and how Newton-Raphson converges (and when it does not).
- How the code is organised: the public API, the shared helpers, the input validation policy, and what the tests prove.

**Oral exit criterion**
- For each of `black_scholes`, `greeks` and `implied_vol`: in 2 minutes, without rereading the code, the whole module, code included: its purpose and how the three modules depend on each other, the public API and conventions (units, call/put flag, Greek scaling), the code structure and dependencies, the algorithm, the choices made (normal CDF, solver, fallback, tolerances, API shape) and the alternatives rejected, input validation and edge cases, what the tests prove and do not prove, and the known limits.
- The phase is not done until this criterion is met.

---

## Phase 3: Python, European Monte Carlo ✅ (67 tests passing in total; owner oral validation pending)

> **Status**: code, tests and documentation delivered; the full suite (`PYTHONPATH=python python3 -m unittest discover -s python/tests` from the repository root) was run and passes: 67 tests, of which 26 are new in Phase 3. Exit criteria, as measured (details in [theory.md](theory.md#4-monte-carlo-phase-3)): the Black-Scholes price lies within 4 standard errors of the Monte Carlo price on a 7-case grid, plain and antithetic, at 100 000 paths (ADR-011 explains why 4 SE rather than the 95 % interval); antithetic variates give a variance ratio of about 0.50 on the reference call (0.25 to 0.80 across the grid); SE·√N stays between 14.7 and 15.2 from 1 000 to 256 000 paths; tests are seeded and deterministic. Done **subject to** the owner validating the oral exit criterion.

**Scope**
- Monte Carlo pricer for European options under geometric Brownian motion.
- Antithetic variates for variance reduction.
- Standard error and confidence interval for every estimate.
- Reproducibility through an explicit random seed.

**Exit criteria**
- The Monte Carlo price converges to the Black-Scholes price: the analytical price lies within the confidence interval.
- The variance reduction from antithetic variates is measured and documented.
- The standard error decreases as 1/√N (checked empirically).
- Tests are deterministic (seeded) and pass.
- Documentation is updated.

**What I must be able to explain**
- Why Monte Carlo works (law of large numbers, central limit theorem).
- How to compute and interpret the standard error.
- Why antithetic variates reduce variance, and when they do not help.
- When Monte Carlo is preferred over closed-form solutions or PDE methods.
- How the code is organised: the API, seeding and reproducibility, how the price and its error estimate are returned, and what the statistical tests prove.

**Oral exit criterion**
- For `monte_carlo`: in 2 minutes, without rereading the code, the whole module, code included: its purpose and link to `black_scholes`, the API (paths, steps, seed, returned price and error estimate), the code structure, the simulation algorithm, the choices made (random number generator, seeding, exact simulation vs discretisation, antithetic variates) and the alternatives rejected, input validation and edge cases, what the statistical tests prove and do not prove, complexity in paths and steps, and the known limits.
- The phase is not done until this criterion is met.

---

## Phase 4: Interest rates ✅ (130 tests passing in total; owner oral validation pending)

> **Status**: code, tests and documentation delivered; the full suite (`PYTHONPATH=python python3 -m unittest discover -s python/tests` from the repository root) was run and passes: 130 tests, of which 63 are new in Phase 4. Modules: `yield_curve.py`, `swaption.py`, `hull_white.py` (flat modules rather than a `rates/` sub-package, ADR-012). Exit criteria, as measured (details in [theory.md](theory.md#7-hull-white-one-factor-phase-4)): the curve returns its pillars exactly; Hull's European swaption example is reproduced (forward swap rate 6.0909 %, value 2.0710 vs 2.07 quoted); Hull-White P(0, T) equals the curve's DF to 1e-15; Jamshidian European swaptions agree with an independent numerical integration within 1e-11 and with an exact Monte Carlo within 4 standard errors (50 000 paths, 10 cases); the shared-case values were also re-derived outside the library with NumPy/SciPy (differences ≤ 3e-15). **Bermudan swaption: deferred** (scope cut, ADR-015 and theory section 7). Done **subject to** the owner validating the oral exit criterion.

**Scope**
- Simple yield curve: discount factors, zero rates, interpolation (documented choice).
- European swaption under the Black (lognormal) model, with the annuity as numeraire.
- Hull-White one-factor model: calibration approach, zero-coupon bond pricing, European swaption (e.g. with Jamshidian's decomposition).
- Bermudan swaption (trinomial tree or lattice), **only if the scope remains manageable**. → Deferred (ADR-015): documented as the first extension of `hull_white.py`.

**Exit criteria**
- The curve reprices its input instruments.
- The Black swaption price is checked against a cited reference.
- Hull-White zero-coupon bond prices match the input curve at t = 0.
- Hull-White European swaption prices are consistent with Monte Carlo or tree prices within tolerance.
- Documentation is updated, including the reasons for any scope cut (e.g. Bermudan deferred).

**What I must be able to explain**
- Discount factors, forward rates, swap rates and the annuity.
- Why swaptions are priced with Black's formula under the annuity measure.
- Mean reversion and volatility in Hull-White, and why the model fits the initial curve.
- The difference between European and Bermudan exercise and why Bermudans need a lattice or a regression method.

**Oral exit criterion**
- For each of `yield_curve`, `swaption` and `hull_white` (planned as `rates/curve`, `rates/swaption_black`, `rates/hull_white`): in 2 minutes, without rereading the code, the whole module, code included: its purpose and how it uses the curve, the API and conventions (compounding, day counts, payer/receiver), the code structure, the algorithm, the choices made (interpolation, model, swaption method, lattice if built) and the alternatives rejected, including the reasons for any scope cut, input validation and edge cases, what the tests prove and do not prove, and the known limits.
- The phase is not done until this criterion is met.

---

## Phase 5: C# port, cross-validation, benchmarks ✅ (102 C# tests and 130 Python tests passing; CI workflow documented but not pushed; owner oral validation pending)

**Status**: every Python model is ported to C# (.NET 10, no NuGet dependency) with the same API and conventions (ADR-016 to ADR-020). A console test runner (ADR-019) checks 44 unit tests and all 57 shared JSON cases/outputs at their tolerances. `scripts/cross_validate.py` shows closed forms agreeing to 7.1e-15 at worst and Monte Carlo agreeing statistically. Benchmarks are measured on the build machine (docs/benchmarks.md): C# is 8× to 17× faster. **Open**: "CI is green": the GitHub Actions workflow is written in `csharp/README.md` but could not be pushed (token without `workflow` scope, ADR-022). Done **subject to** the owner adding the workflow and validating the oral exit criterion.

**Scope**
- C# implementation of everything from Phases 2 to 4, with the same API (adapted to .NET naming conventions).
- The C# test suite consumes the same JSON test cases as Python.
- Python vs C# cross-validation report.
- Benchmarks (e.g. BenchmarkDotNet for C#, `timeit` or `pytest-benchmark` for Python).
- Continuous integration with GitHub Actions (Python tests and `dotnet test`).

**Exit criteria**
- All shared test cases pass in both languages within documented tolerances.
- Any differences between Python and C# results are explained.
- Benchmark results are measured (not estimated) and documented with the hardware and settings used.
- CI is green.

**What I must be able to explain**
- How the API was designed to be portable across languages.
- Sources of numerical differences (floating point, normal CDF implementation, random number generators).
- Performance differences and their causes (interpreted vs JIT-compiled code, vectorisation).

**Oral exit criterion**
- In 2 minutes, without rereading the code: how the C# port is structured (projects, namespaces, API mapping from Python), how the shared test runner works, the porting choices (normal CDF, random numbers, tolerances, error handling), what cross-validation proves and does not prove, the benchmark protocol, and what the measured results show.
- The phase is not done until this criterion is met.

---

## Phase 6: Final documentation and interview guide ✅ (v1.0.0; owner oral validation pending)

**Status**: documentation-only phase, no pricing code changed (ADR-023). README rewritten with verified results and their sources; `theory.md`, `architecture.md` and `interview-guide.md` completed (Phase 1 section, 2-minute walkthrough per module, pitfalls per phase, project-level answers); new [oral-validation.md](oral-validation.md) for the final oral exam; `CHANGELOG.md`; version 1.0.0 in both languages. Consistency check: both test suites, the three examples and the cross-validation script were re-run and pass; internal Markdown links checked; no orphan TODO; no secret. Exit criteria as measured: every documentation TODO is resolved or explicitly deferred (Bermudan, ADR-015; CI, ADR-022); the examples run from the repository root as the README says; the interview guide covers every phase. Done **subject to** the owner passing [oral-validation.md](oral-validation.md).

**Scope**
- Complete `theory.md`, `architecture.md` and `interview-guide.md`; write the oral validation guide (`oral-validation.md`) and the changelog.
- Final README with How to run, examples and results.
- Review of the code for readability and of the whole repository for consistency (versions, links, run commands); version 1.0.0.

**Exit criteria**
- Every TODO in the documentation is resolved or explicitly deferred.
- Examples run from a clean clone following the README.
- The interview guide covers every phase with complete answers.

**What I must be able to explain**
- The whole project end to end in 2 minutes, then in depth on any module.
- The trade-offs made and what I would do next (stochastic volatility, local volatility, multi-curve framework, xVA).

**Oral exit criterion**
- The whole project in 2 minutes without notes, then any single module, picked at random, explained entirely, code included, in 2 minutes without rereading the code: purpose, API, structure, algorithm, choices, error handling, tests and limits.
- The phase, and the project, is not done until this criterion is met.
