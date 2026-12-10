# Interview Guide

Material I need to explain any part of this project out loud, organised **module by module**.
The focus is on the **algorithms** and the **choices** behind them, not only on the finance.
Each module is filled in during the phase that implements it. Spoken answers should be short (30 to 90 seconds), precise, and linked to the code.

Rule: a TODO stays a TODO until the code exists. No answer is written ahead of the implementation, and no numerical result is quoted unless it was measured or comes from a cited reference.

---

## Module template

Every module section below follows this structure.

| # | Section | What it must contain |
|---|---------|----------------------|
| 1 | **30-second pitch** | What the module does and why it exists, in three or four spoken sentences. |
| 2 | **Problem solved** | The pricing or numerical problem, its inputs and outputs. |
| 3 | **Algorithm, step by step** | Numbered steps that match the order of the code. |
| 4 | **Time / memory complexity** | Big-O in terms of the relevant sizes (paths, steps, nodes, iterations). |
| 5 | **Key choices and rejected alternatives** | Each choice, the alternatives considered, and why they were rejected. |
| 6 | **Numerical pitfalls and edge cases** | Where precision is lost, how it is guarded against, and the behaviour at the boundaries. |
| 7 | **Tests and what they prove** | Each test group, the property it establishes, and what it does not prove. |
| 8 | **Likely interview questions** | Questions with short answers (one to three sentences). |
| 9 | **Trick question** | One question designed to catch a shallow understanding, with the answer. |

---

## Phase 1: Project scoping

No pricing code in this phase. The "module" is the project design itself.

**1. 30-second pitch**
> TODO (Phase 1/6): why a phased pricing lab, in two languages, with shared test cases.

**2. Problem solved**
> TODO (Phase 1/6).

**3. Algorithm, step by step**
> Not applicable (no code). Replaced by: the validation workflow, from reference value to shared JSON case to Python and C# tests.

**4. Time / memory complexity**
> Not applicable.

**5. Key choices and rejected alternatives**
> TODO (Phase 1/6): two languages vs one; shared JSON test cases vs separate test suites; phased delivery. See the decision log in [architecture.md](architecture.md).

**6. Numerical pitfalls and edge cases**
> Not applicable.

**7. Tests and what they prove**
> TODO (Phase 1/6): what the validation strategy can and cannot prove.

**8. Likely interview questions**

- **Why did you build the same pricing library in both Python and C#?**
  > TODO (Phase 1/6): answer to be written.
- **How do you make sure your prices are correct?**
  > TODO (Phase 1/6): answer to be written (reference values, invariants, shared JSON tests, cross-validation).

**9. Trick question**
> TODO (Phase 1/6).

---

## Phase 2: Black-Scholes, Greeks, implied volatility

### Module `black_scholes`

**1. 30-second pitch**
> TODO (Phase 2).

**2. Problem solved**
> TODO (Phase 2): European call/put price with continuous dividend yield.

**3. Algorithm, step by step**
> TODO (Phase 2): input validation, d1 and d2, normal CDF evaluations, discounting.

**4. Time / memory complexity**
> TODO (Phase 2).

**5. Key choices and rejected alternatives**
> TODO (Phase 2): normal CDF implementation, input validation strategy, scalar vs vectorised API.

**6. Numerical pitfalls and edge cases**
> TODO (Phase 2): expiry close to zero, very low or very high volatility, deep ITM/OTM.

**7. Tests and what they prove**
> TODO (Phase 2): cited reference values, put-call parity, boundary behaviour.

**8. Likely interview questions**

- **What are the assumptions of Black-Scholes, and which ones break down in real markets?**
  > TODO (Phase 2).
- **What do d1 and d2 mean, and what is the intuition behind N(d1) and N(d2)?**
  > TODO (Phase 2).

**9. Trick question**
> TODO (Phase 2).

### Module `greeks`

**1. 30-second pitch**
> TODO (Phase 2).

**2. Problem solved**
> TODO (Phase 2): Delta, Gamma, Vega, Theta, Rho.

**3. Algorithm, step by step**
> TODO (Phase 2).

**4. Time / memory complexity**
> TODO (Phase 2).

**5. Key choices and rejected alternatives**
> TODO (Phase 2): analytical Greeks vs finite differences; units and conventions (Vega per unit of vol or per 1 %, Theta per year or per day).

**6. Numerical pitfalls and edge cases**
> TODO (Phase 2): Gamma and Vega near expiry and at the money.

**7. Tests and what they prove**
> TODO (Phase 2): analytical vs finite-difference agreement within a documented tolerance.

**8. Likely interview questions**

- **What does each Greek measure, and how does a trader use it for hedging?**
  > TODO (Phase 2).

**9. Trick question**
> TODO (Phase 2).

### Module `implied_vol`

**1. 30-second pitch**
> TODO (Phase 2).

**2. Problem solved**
> TODO (Phase 2): invert the Black-Scholes price for volatility.

**3. Algorithm, step by step**
> TODO (Phase 2): arbitrage bounds check, initial guess, Newton-Raphson update, bracketing fallback, stopping criteria.

**4. Time / memory complexity**
> TODO (Phase 2): cost per iteration, number of iterations in practice (measured only).

**5. Key choices and rejected alternatives**
> TODO (Phase 2): Newton-Raphson with a bracketing fallback (Brent or bisection) vs pure bisection, pure Newton, or a rational approximation.

**6. Numerical pitfalls and edge cases**
> TODO (Phase 2): Vega close to zero, prices outside arbitrage bounds, deep ITM/OTM.

**7. Tests and what they prove**
> TODO (Phase 2): price → vol → price round-trip on a grid of inputs.

**8. Likely interview questions**

- **How do you compute implied volatility, and what can go wrong numerically?**
  > TODO (Phase 2).
- **Why does implied volatility have no closed form?**
  > TODO (Phase 2).

**9. Trick question**
> TODO (Phase 2).

---

## Phase 3: Monte Carlo

### Module `monte_carlo`

**1. 30-second pitch**
> TODO (Phase 3).

**2. Problem solved**
> TODO (Phase 3): European option price under GBM by simulation, with an error estimate.

**3. Algorithm, step by step**
> TODO (Phase 3): seeded generator, normal draws, terminal spot (exact GBM solution vs time stepping), payoff, discounted mean, standard error, confidence interval, antithetic pairing.

**4. Time / memory complexity**
> TODO (Phase 3): in terms of the number of paths and time steps; vectorised vs batched memory use.

**5. Key choices and rejected alternatives**
> TODO (Phase 3): random number generator, exact simulation vs Euler discretisation, antithetic variates vs control variates or quasi-random sequences.

**6. Numerical pitfalls and edge cases**
> TODO (Phase 3): standard error of antithetic estimators (pairs are not independent), very small number of paths, deep OTM payoffs.

**7. Tests and what they prove**
> TODO (Phase 3): analytical price inside the confidence interval, 1/√N decay of the standard error, measured variance reduction, determinism with a fixed seed.

**8. Likely interview questions**

- **How do you measure the accuracy of a Monte Carlo price?**
  > TODO (Phase 3).
- **What are antithetic variates, and why do they reduce variance?**
  > TODO (Phase 3).

**9. Trick question**
> TODO (Phase 3).

---

## Phase 4: Interest rates

### Module `rates/curve`

**1. 30-second pitch**
> TODO (Phase 4).

**2. Problem solved**
> TODO (Phase 4): discount factors, zero and forward rates from input instruments.

**3. Algorithm, step by step**
> TODO (Phase 4).

**4. Time / memory complexity**
> TODO (Phase 4).

**5. Key choices and rejected alternatives**
> TODO (Phase 4): interpolation scheme and the quantity interpolated (discount factors, zero rates, log discount factors).

**6. Numerical pitfalls and edge cases**
> TODO (Phase 4): extrapolation, negative rates, non-monotone discount factors.

**7. Tests and what they prove**
> TODO (Phase 4): the curve reprices its input instruments.

**8. Likely interview questions**
> TODO (Phase 4).

**9. Trick question**
> TODO (Phase 4).

### Module `rates/swaption_black`

**1. 30-second pitch**
> TODO (Phase 4).

**2. Problem solved**
> TODO (Phase 4).

**3. Algorithm, step by step**
> TODO (Phase 4): annuity, forward swap rate, Black payer/receiver formula.

**4. Time / memory complexity**
> TODO (Phase 4).

**5. Key choices and rejected alternatives**
> TODO (Phase 4): lognormal Black vs normal (Bachelier) model.

**6. Numerical pitfalls and edge cases**
> TODO (Phase 4): low or negative forward rates under a lognormal model.

**7. Tests and what they prove**
> TODO (Phase 4): cited reference price, payer-receiver parity.

**8. Likely interview questions**

- **Why is a European swaption priced with Black's formula, and what is the role of the annuity?**
  > TODO (Phase 4).

**9. Trick question**
> TODO (Phase 4).

### Module `rates/hull_white`

**1. 30-second pitch**
> TODO (Phase 4).

**2. Problem solved**
> TODO (Phase 4).

**3. Algorithm, step by step**
> TODO (Phase 4): fit to the initial curve, zero-coupon bond price, European swaption (e.g. Jamshidian's decomposition), Bermudan lattice if in scope.

**4. Time / memory complexity**
> TODO (Phase 4): root-finding cost for Jamshidian; tree size and backward induction cost if a lattice is built.

**5. Key choices and rejected alternatives**
> TODO (Phase 4): Jamshidian vs numerical integration vs Monte Carlo; trinomial tree vs PDE vs regression for Bermudans; scope cut if any.

**6. Numerical pitfalls and edge cases**
> TODO (Phase 4): mean reversion close to zero, tree branching changes, root-finding for the critical rate.

**7. Tests and what they prove**
> TODO (Phase 4): zero-coupon prices match the input curve at t = 0; analytical vs Monte Carlo or tree consistency.

**8. Likely interview questions**

- **What do mean reversion and volatility represent in Hull-White, and why does the model fit the initial yield curve?**
  > TODO (Phase 4).
- **What is the difference between European and Bermudan exercise, and why do Bermudans need a lattice or a regression method?**
  > TODO (Phase 4).

**9. Trick question**
> TODO (Phase 4).

---

## Phase 5: C# port and cross-validation

### Module C# port and shared test runner

**1. 30-second pitch**
> TODO (Phase 5).

**2. Problem solved**
> TODO (Phase 5).

**3. Algorithm, step by step**
> TODO (Phase 5): loading shared JSON cases, running both implementations, comparing within tolerance.

**4. Time / memory complexity**
> TODO (Phase 5).

**5. Key choices and rejected alternatives**
> TODO (Phase 5): normal CDF implementation in .NET, random number generator, tolerance policy.

**6. Numerical pitfalls and edge cases**
> TODO (Phase 5): floating-point differences, CDF tails, non-matching random streams for Monte Carlo.

**7. Tests and what they prove**
> TODO (Phase 5): what agreement between two implementations proves, and what it does not (a shared conceptual error).

**8. Likely interview questions**

- **Your Python and C# prices differ slightly. Why, and how do you decide whether that is acceptable?**
  > TODO (Phase 5).

**9. Trick question**
> TODO (Phase 5).

### Module benchmarks

**1. 30-second pitch**
> TODO (Phase 5).

**2. Problem solved**
> TODO (Phase 5).

**3. Algorithm, step by step**
> TODO (Phase 5): benchmark protocol (warm-up, repetitions, hardware and settings recorded).

**4. Time / memory complexity**
> Not applicable (measurement module).

**5. Key choices and rejected alternatives**
> TODO (Phase 5): BenchmarkDotNet, `timeit` or `pytest-benchmark`, and why.

**6. Numerical pitfalls and edge cases**
> TODO (Phase 5): measurement noise, JIT warm-up, comparing vectorised vs loop code fairly.

**7. Tests and what they prove**
> TODO (Phase 5).

**8. Likely interview questions**

- **What did the benchmarks show, and what explains the performance difference?**
  > TODO (Phase 5): answer based on measured results only.

**9. Trick question**
> TODO (Phase 5).

---

## Phase 6: Overall project

**Likely interview questions**

- **Walk me through the project in two minutes.**
  > TODO (Phase 6).
- **What would you add next, and why?**
  > TODO (Phase 6).
- **Which design decision would you change with hindsight?**
  > TODO (Phase 6): answer from the decision log in [architecture.md](architecture.md).

**Trick question**
> TODO (Phase 6).
