# Interview Guide

Material I need to explain any part of this project out loud, organised **module by module**.
The goal is to explain the **whole module**: what it is for, its API, how the code is organised, the algorithm when there is one, the design choices, error handling, tests and limits. The algorithm is one section among others, not the centre of the explanation.
Each module is filled in during the phase that implements it. Spoken answers should be short (30 to 90 seconds), precise, and linked to the code.

Rule: a TODO stays a TODO until the code exists. No answer is written ahead of the implementation, and no numerical result is quoted unless it was measured or comes from a cited reference.

---

## Module template

Every module section below follows this structure. Sections that do not apply are marked *Not applicable* with a one-line reason, never silently dropped.

| # | Section | What it must contain |
|---|---------|----------------------|
| 1 | **30-second pitch** | What the module does and why it exists, in three or four spoken sentences. |
| 2 | **Purpose and place in the project** | The problem solved, who calls the module, which modules it depends on and which depend on it. |
| 3 | **Inputs, outputs and API** | Public functions and signatures, types, return values; conventions (units, signs, call/put flag, Greek scaling, day counts). |
| 4 | **Code structure and call flow** | Files and their responsibilities, the call flow from the public function to the helpers, external dependencies and why each one exists. |
| 5 | **Algorithm (when there is one)** | Numbered steps that match the order of the code. |
| 6 | **Design choices and rejected alternatives** | API shape, data structures, numerical method, library vs own code; the alternatives considered, why they were rejected, and the trade-offs (including accuracy vs performance). |
| 7 | **Error handling, validation and edge cases** | What is validated and where, what is raised or returned on bad input, where precision can be lost and how it is guarded, behaviour at the boundaries of the domain. |
| 8 | **Tests and what they prove** | What is tested, where the reference values come from, the property each test group establishes, and what the tests do not prove. |
| 9 | **Performance and complexity** | Big-O in terms of the relevant sizes (paths, steps, nodes, iterations) when relevant; measured figures only. |
| 10 | **Limitations and extensions** | What would break or be missing in production, and the natural next steps. |
| 11 | **Likely interview questions** | Questions on the code (API, structure, tests, design) as well as on the maths and the finance, with short answers (one to three sentences). |
| 12 | **Trick question** | One question designed to catch a shallow understanding of the module (code or maths), with the answer. |

---

## Phase 1: Project scoping

No pricing code in this phase. The "module" is the project design itself.

**1. 30-second pitch**
> TODO (Phase 1/6): why a phased pricing lab, in two languages, with shared test cases.

**2. Purpose and place in the project**
> TODO (Phase 1/6).

**3. Inputs, outputs and API**
> TODO (Phase 1/6): the API principles (pure, stateless functions, same API in Python and C#, units and conventions). See [architecture.md](architecture.md).

**4. Code structure and call flow**
> TODO (Phase 1/6): repository layout (`python/`, `csharp/`, `tests/shared/`, `docs/`) and the role of each folder.

**5. Algorithm**
> Not applicable (no code). Replaced by: the validation workflow, from reference value to shared JSON case to Python and C# tests.

**6. Design choices and rejected alternatives**
> TODO (Phase 1/6): two languages vs one; shared JSON test cases vs separate test suites; phased delivery. See the decision log in [architecture.md](architecture.md).

**7. Error handling, validation and edge cases**
> TODO (Phase 1/6): the planned policy (validation at the API boundary).

**8. Tests and what they prove**
> TODO (Phase 1/6): what the validation strategy can and cannot prove.

**9. Performance and complexity**
> Not applicable (no code).

**10. Limitations and extensions**
> TODO (Phase 1/6).

**11. Likely interview questions**

- **Why did you build the same pricing library in both Python and C#?**
  > TODO (Phase 1/6): answer to be written.
- **How do you make sure your prices are correct?**
  > TODO (Phase 1/6): answer to be written (reference values, invariants, shared JSON tests, cross-validation).
- **How is the repository organised, and why that way?**
  > TODO (Phase 1/6).

**12. Trick question**
> TODO (Phase 1/6).

---

## Phase 2: Black-Scholes, Greeks, implied volatility

### Module `black_scholes`

**1. 30-second pitch**
> TODO (Phase 2).

**2. Purpose and place in the project**
> TODO (Phase 2): European call/put price with continuous dividend yield; reused by `greeks`, `implied_vol` and as the reference for `monte_carlo`.

**3. Inputs, outputs and API**
> TODO (Phase 2): signature, types, call/put flag, units (decimal rates and vols, time in years).

**4. Code structure and call flow**
> TODO (Phase 2): public function, shared d1/d2 helper, normal CDF dependency and why it is used.

**5. Algorithm**
> TODO (Phase 2): input validation, d1 and d2, normal CDF evaluations, discounting.

**6. Design choices and rejected alternatives**
> TODO (Phase 2): normal CDF implementation, input validation strategy, scalar vs vectorised API.

**7. Error handling, validation and edge cases**
> TODO (Phase 2): what is rejected and how; expiry close to zero, very low or very high volatility, deep ITM/OTM.

**8. Tests and what they prove**
> TODO (Phase 2): cited reference values, put-call parity, boundary behaviour, invalid inputs.

**9. Performance and complexity**
> TODO (Phase 2).

**10. Limitations and extensions**
> TODO (Phase 2).

**11. Likely interview questions**

- **What are the assumptions of Black-Scholes, and which ones break down in real markets?**
  > TODO (Phase 2).
- **What do d1 and d2 mean, and what is the intuition behind N(d1) and N(d2)?**
  > TODO (Phase 2).
- **What happens if I call your function with a negative volatility or a zero expiry?**
  > TODO (Phase 2).
- **Why is the d1/d2 computation in a separate helper?**
  > TODO (Phase 2).

**12. Trick question**
> TODO (Phase 2).

### Module `greeks`

**1. 30-second pitch**
> TODO (Phase 2).

**2. Purpose and place in the project**
> TODO (Phase 2): Delta, Gamma, Vega, Theta, Rho; Vega is reused by `implied_vol`.

**3. Inputs, outputs and API**
> TODO (Phase 2): one function per Greek or a single result object; units and conventions (Vega per unit of vol or per 1 %, Theta per year or per day, sign of Theta).

**4. Code structure and call flow**
> TODO (Phase 2): what is shared with `black_scholes` and why.

**5. Algorithm**
> TODO (Phase 2).

**6. Design choices and rejected alternatives**
> TODO (Phase 2): analytical Greeks vs finite differences vs automatic differentiation; API shape.

**7. Error handling, validation and edge cases**
> TODO (Phase 2): Gamma and Vega near expiry and at the money.

**8. Tests and what they prove**
> TODO (Phase 2): analytical vs finite-difference agreement within a documented tolerance.

**9. Performance and complexity**
> TODO (Phase 2).

**10. Limitations and extensions**
> TODO (Phase 2).

**11. Likely interview questions**

- **What does each Greek measure, and how does a trader use it for hedging?**
  > TODO (Phase 2).
- **In which unit does your function return Vega and Theta, and why?**
  > TODO (Phase 2).

**12. Trick question**
> TODO (Phase 2).

### Module `implied_vol`

**1. 30-second pitch**
> TODO (Phase 2).

**2. Purpose and place in the project**
> TODO (Phase 2): invert the Black-Scholes price for volatility.

**3. Inputs, outputs and API**
> TODO (Phase 2): signature, tolerance and iteration parameters, what is returned (vol only, or vol plus diagnostics).

**4. Code structure and call flow**
> TODO (Phase 2): dependency on `black_scholes` and `greeks` (Vega), solver helpers.

**5. Algorithm**
> TODO (Phase 2): arbitrage bounds check, initial guess, Newton-Raphson update, bracketing fallback, stopping criteria.

**6. Design choices and rejected alternatives**
> TODO (Phase 2): Newton-Raphson with a bracketing fallback (Brent or bisection) vs pure bisection, pure Newton, or a rational approximation; own solver vs library solver.

**7. Error handling, validation and edge cases**
> TODO (Phase 2): prices outside arbitrage bounds (raise or return?), non-convergence, Vega close to zero, deep ITM/OTM.

**8. Tests and what they prove**
> TODO (Phase 2): price → vol → price round-trip on a grid of inputs; invalid prices.

**9. Performance and complexity**
> TODO (Phase 2): cost per iteration, number of iterations in practice (measured only).

**10. Limitations and extensions**
> TODO (Phase 2).

**11. Likely interview questions**

- **How do you compute implied volatility, and what can go wrong numerically?**
  > TODO (Phase 2).
- **Why does implied volatility have no closed form?**
  > TODO (Phase 2).
- **What does your function do when the solver does not converge?**
  > TODO (Phase 2).

**12. Trick question**
> TODO (Phase 2).

---

## Phase 3: Monte Carlo

### Module `monte_carlo`

**1. 30-second pitch**
> TODO (Phase 3).

**2. Purpose and place in the project**
> TODO (Phase 3): European option price under GBM by simulation, with an error estimate; checked against `black_scholes`.

**3. Inputs, outputs and API**
> TODO (Phase 3): number of paths, steps, seed, antithetic flag; result (price, standard error, confidence interval).

**4. Code structure and call flow**
> TODO (Phase 3): path generation, payoff, estimator; random number generator dependency and why.

**5. Algorithm**
> TODO (Phase 3): seeded generator, normal draws, terminal spot (exact GBM solution vs time stepping), payoff, discounted mean, standard error, confidence interval, antithetic pairing.

**6. Design choices and rejected alternatives**
> TODO (Phase 3): random number generator, exact simulation vs Euler discretisation, antithetic variates vs control variates or quasi-random sequences, result object vs tuple.

**7. Error handling, validation and edge cases**
> TODO (Phase 3): standard error of antithetic estimators (pairs are not independent), very small number of paths, odd path count with antithetics, deep OTM payoffs.

**8. Tests and what they prove**
> TODO (Phase 3): analytical price inside the confidence interval, 1/√N decay of the standard error, measured variance reduction, determinism with a fixed seed.

**9. Performance and complexity**
> TODO (Phase 3): in terms of the number of paths and time steps; vectorised vs batched memory use.

**10. Limitations and extensions**
> TODO (Phase 3).

**11. Likely interview questions**

- **How do you measure the accuracy of a Monte Carlo price?**
  > TODO (Phase 3).
- **What are antithetic variates, and why do they reduce variance?**
  > TODO (Phase 3).
- **How do you make your Monte Carlo tests deterministic, and is that enough?**
  > TODO (Phase 3).

**12. Trick question**
> TODO (Phase 3).

---

## Phase 4: Interest rates

### Module `rates/curve`

**1. 30-second pitch**
> TODO (Phase 4).

**2. Purpose and place in the project**
> TODO (Phase 4): discount factors, zero and forward rates from input instruments; used by `swaption_black` and `hull_white`.

**3. Inputs, outputs and API**
> TODO (Phase 4): curve construction inputs, query methods, compounding and day-count conventions.

**4. Code structure and call flow**
> TODO (Phase 4): curve object vs functions, interpolation helper.

**5. Algorithm**
> TODO (Phase 4).

**6. Design choices and rejected alternatives**
> TODO (Phase 4): interpolation scheme and the quantity interpolated (discount factors, zero rates, log discount factors); immutable object vs functions.

**7. Error handling, validation and edge cases**
> TODO (Phase 4): extrapolation, negative rates, non-monotone discount factors, unsorted inputs.

**8. Tests and what they prove**
> TODO (Phase 4): the curve reprices its input instruments.

**9. Performance and complexity**
> TODO (Phase 4).

**10. Limitations and extensions**
> TODO (Phase 4).

**11. Likely interview questions**
> TODO (Phase 4).

**12. Trick question**
> TODO (Phase 4).

### Module `rates/swaption_black`

**1. 30-second pitch**
> TODO (Phase 4).

**2. Purpose and place in the project**
> TODO (Phase 4).

**3. Inputs, outputs and API**
> TODO (Phase 4): payer/receiver flag, schedule inputs, curve dependency.

**4. Code structure and call flow**
> TODO (Phase 4).

**5. Algorithm**
> TODO (Phase 4): annuity, forward swap rate, Black payer/receiver formula.

**6. Design choices and rejected alternatives**
> TODO (Phase 4): lognormal Black vs normal (Bachelier) model.

**7. Error handling, validation and edge cases**
> TODO (Phase 4): low or negative forward rates under a lognormal model.

**8. Tests and what they prove**
> TODO (Phase 4): cited reference price, payer-receiver parity.

**9. Performance and complexity**
> TODO (Phase 4).

**10. Limitations and extensions**
> TODO (Phase 4).

**11. Likely interview questions**

- **Why is a European swaption priced with Black's formula, and what is the role of the annuity?**
  > TODO (Phase 4).

**12. Trick question**
> TODO (Phase 4).

### Module `rates/hull_white`

**1. 30-second pitch**
> TODO (Phase 4).

**2. Purpose and place in the project**
> TODO (Phase 4).

**3. Inputs, outputs and API**
> TODO (Phase 4): model parameters (mean reversion, volatility), curve input, products priced.

**4. Code structure and call flow**
> TODO (Phase 4).

**5. Algorithm**
> TODO (Phase 4): fit to the initial curve, zero-coupon bond price, European swaption (e.g. Jamshidian's decomposition), Bermudan lattice if in scope.

**6. Design choices and rejected alternatives**
> TODO (Phase 4): Jamshidian vs numerical integration vs Monte Carlo; trinomial tree vs PDE vs regression for Bermudans; scope cut if any.

**7. Error handling, validation and edge cases**
> TODO (Phase 4): mean reversion close to zero, tree branching changes, root-finding for the critical rate.

**8. Tests and what they prove**
> TODO (Phase 4): zero-coupon prices match the input curve at t = 0; analytical vs Monte Carlo or tree consistency.

**9. Performance and complexity**
> TODO (Phase 4): root-finding cost for Jamshidian; tree size and backward induction cost if a lattice is built.

**10. Limitations and extensions**
> TODO (Phase 4).

**11. Likely interview questions**

- **What do mean reversion and volatility represent in Hull-White, and why does the model fit the initial yield curve?**
  > TODO (Phase 4).
- **What is the difference between European and Bermudan exercise, and why do Bermudans need a lattice or a regression method?**
  > TODO (Phase 4).

**12. Trick question**
> TODO (Phase 4).

---

## Phase 5: C# port and cross-validation

### Module C# port and shared test runner

**1. 30-second pitch**
> TODO (Phase 5).

**2. Purpose and place in the project**
> TODO (Phase 5).

**3. Inputs, outputs and API**
> TODO (Phase 5): how the Python API maps to C# (naming, types, exceptions).

**4. Code structure and call flow**
> TODO (Phase 5): projects, namespaces, JSON loader, dependencies and why.

**5. Algorithm**
> TODO (Phase 5): loading shared JSON cases, running both implementations, comparing within tolerance.

**6. Design choices and rejected alternatives**
> TODO (Phase 5): normal CDF implementation in .NET, random number generator, tolerance policy.

**7. Error handling, validation and edge cases**
> TODO (Phase 5): floating-point differences, CDF tails, non-matching random streams for Monte Carlo, malformed JSON cases.

**8. Tests and what they prove**
> TODO (Phase 5): what agreement between two implementations proves, and what it does not (a shared conceptual error).

**9. Performance and complexity**
> TODO (Phase 5).

**10. Limitations and extensions**
> TODO (Phase 5).

**11. Likely interview questions**

- **Your Python and C# prices differ slightly. Why, and how do you decide whether that is acceptable?**
  > TODO (Phase 5).

**12. Trick question**
> TODO (Phase 5).

### Module benchmarks

**1. 30-second pitch**
> TODO (Phase 5).

**2. Purpose and place in the project**
> TODO (Phase 5).

**3. Inputs, outputs and API**
> TODO (Phase 5): what is benchmarked and how results are reported.

**4. Code structure and call flow**
> TODO (Phase 5).

**5. Algorithm**
> TODO (Phase 5): benchmark protocol (warm-up, repetitions, hardware and settings recorded).

**6. Design choices and rejected alternatives**
> TODO (Phase 5): BenchmarkDotNet, `timeit` or `pytest-benchmark`, and why.

**7. Error handling, validation and edge cases**
> TODO (Phase 5): measurement noise, JIT warm-up, comparing vectorised vs loop code fairly.

**8. Tests and what they prove**
> TODO (Phase 5).

**9. Performance and complexity**
> Not applicable (this module measures performance; its results are reported in section 11, measured only).

**10. Limitations and extensions**
> TODO (Phase 5).

**11. Likely interview questions**

- **What did the benchmarks show, and what explains the performance difference?**
  > TODO (Phase 5): answer based on measured results only.

**12. Trick question**
> TODO (Phase 5).

---

## Phase 6: Overall project

**Likely interview questions**

- **Walk me through the project in two minutes.**
  > TODO (Phase 6).
- **Walk me through the code of one module, from the public function to the tests.**
  > TODO (Phase 6).
- **What would break if this code went into production tomorrow?**
  > TODO (Phase 6).
- **What would you add next, and why?**
  > TODO (Phase 6).
- **Which design decision would you change with hindsight?**
  > TODO (Phase 6): answer from the decision log in [architecture.md](architecture.md).

**Trick question**
> TODO (Phase 6).
