# Roadmap

The project is delivered in six phases, one at a time. A phase is done only when all of its exit criteria are met and the owner has validated it.

**Oral exit criterion (applies to every phase).** The owner can explain each module of the phase (its algorithm and the choices behind it, including the rejected alternatives) out loud in 2 minutes, without rereading the code. **A phase is not done until this criterion is met**, even if all tests pass. The material for this explanation lives in [interview-guide.md](interview-guide.md), [theory.md](theory.md) and the decision log in [architecture.md](architecture.md).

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
- In 2 minutes, without rereading the documents: the phased approach, the two-language choice and the validation strategy, with the alternatives rejected (decision log entries ADR-001 and ADR-002).
- This criterion was added after the phase was validated; the owner confirms it is met before Phase 2 starts.

---

## Phase 2: Python, Black-Scholes, analytical Greeks, implied volatility

**Scope**
- European call/put pricing under Black-Scholes, with a continuous dividend yield.
- Analytical Greeks: Delta, Gamma, Vega, Theta, Rho.
- Implied volatility solver (Newton-Raphson with a bracketing fallback such as Brent or bisection).
- Input validation and handling of edge cases (expiry close to zero, very low or very high volatility, deep ITM/OTM options).

**Exit criteria**
- Unit tests pass (`pytest`).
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

**Oral exit criterion**
- For each of `black_scholes`, `greeks` and `implied_vol`: in 2 minutes, without rereading the code, the algorithm step by step, its complexity, the numerical pitfalls and edge cases, the choices made (normal CDF, solver, fallback, tolerances) and the alternatives rejected.
- The phase is not done until this criterion is met.

---

## Phase 3: Python, European Monte Carlo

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

**Oral exit criterion**
- For `monte_carlo`: in 2 minutes, without rereading the code, the simulation algorithm, its complexity in paths and steps, the choices made (random number generator, seeding, exact simulation vs discretisation, antithetic variates) and the alternatives rejected.
- The phase is not done until this criterion is met.

---

## Phase 4: Interest rates

**Scope**
- Simple yield curve: discount factors, zero rates, interpolation (documented choice).
- European swaption under the Black (lognormal) model, with the annuity as numeraire.
- Hull-White one-factor model: calibration approach, zero-coupon bond pricing, European swaption (e.g. with Jamshidian's decomposition).
- Bermudan swaption (trinomial tree or lattice), **only if the scope remains manageable**.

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
- For each of `rates/curve`, `rates/swaption_black` and `rates/hull_white`: in 2 minutes, without rereading the code, the algorithm, the choices made (interpolation, model, swaption method, lattice if built) and the alternatives rejected, including the reasons for any scope cut.
- The phase is not done until this criterion is met.

---

## Phase 5: C# port, cross-validation, benchmarks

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
- In 2 minutes, without rereading the code: how the C# port and the shared test runner work, the porting choices (normal CDF, random numbers, tolerances), the benchmark protocol, and what the measured results show.
- The phase is not done until this criterion is met.

---

## Phase 6: Final documentation and interview guide

**Scope**
- Complete `theory.md`, `architecture.md` and `interview-guide.md`.
- Final README with How to run, examples and results.
- Review of the code for readability.

**Exit criteria**
- Every TODO in the documentation is resolved or explicitly deferred.
- Examples run from a clean clone following the README.
- The interview guide covers every phase with complete answers.

**What I must be able to explain**
- The whole project end to end in 2 minutes, then in depth on any module.
- The trade-offs made and what I would do next (stochastic volatility, local volatility, multi-curve framework, xVA).

**Oral exit criterion**
- The whole project in 2 minutes without notes, then any single module, picked at random, in 2 minutes: algorithm and choices, without rereading the code.
- The phase, and the project, is not done until this criterion is met.
