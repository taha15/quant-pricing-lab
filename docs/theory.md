# Theory

Mathematical and numerical background for each model in the lab. Each section is completed in the phase that implements the model.

This document is one part of the explanation of a module, not the whole of it. It covers the model, the maths and the numerical method. The rest of what is needed to explain a module in an interview (purpose and place in the project, public API and conventions, code structure and call flow, dependencies, error handling, tests, limitations) lives in the module walkthrough in [interview-guide.md](interview-guide.md), and structural choices live in the decision log of [architecture.md](architecture.md). Each section below links the maths to the code but does not try to replace the walkthrough.

Each section follows the same structure:

- **Assumptions**: the model hypotheses.
- **Formulas**: the closed forms or equations used.
- **Intuition**: what the result means, in plain words.
- **Computation**: how the formulas are evaluated, step by step, in the order of the code.
- **Numerical choices**: implementation decisions that affect accuracy or stability (CDF implementation, tolerances, discretisation, random numbers), with the reason for each.
- **Edge cases**: inputs at or near the boundary of the domain and the documented behaviour, from the model's point of view (the code-level validation policy is in the interview guide).
- **Alternatives considered**: other methods that were evaluated, and why they were not chosen.
- **Limitations**: where the model or the method stops being valid, in theory and in practice.
- **References**: cited sources for formulas and test values.

Conventions: rates and volatilities are decimals, time is in years, and prices are in the currency of the underlying.

---

## 1. Black-Scholes (Phase 2)

### Assumptions
_TODO (Phase 2)._

### Formulas
_TODO (Phase 2)._

### Intuition
_TODO (Phase 2)._

### Computation
_TODO (Phase 2): input validation, computation of d1 and d2, normal CDF evaluations, discounting, call/put branch._

### Numerical choices
_TODO (Phase 2): normal CDF implementation and its accuracy in the tails._

### Edge cases
_TODO (Phase 2): expiry close to zero, volatility close to zero or very high, deep ITM/OTM, zero rates or dividends._

### Alternatives considered
_TODO (Phase 2)._

### Limitations
_TODO (Phase 2)._

### References
_TODO (Phase 2)._

---

## 2. Greeks (Phase 2)

### Assumptions
_TODO (Phase 2)._

### Formulas
_TODO (Phase 2): Delta, Gamma, Vega, Theta, Rho._

### Intuition
_TODO (Phase 2)._

### Computation
_TODO (Phase 2): reuse of d1, d2 and the normal PDF/CDF values shared with the pricer._

### Numerical choices
_TODO (Phase 2): unit conventions (Vega, Theta), finite-difference bump sizes used in the tests._

### Edge cases
_TODO (Phase 2): behaviour of Gamma and Vega near expiry and at the money; Greeks of deep ITM/OTM options._

### Alternatives considered
_TODO (Phase 2): analytical formulas vs finite differences vs automatic differentiation._

### Limitations
_TODO (Phase 2)._

### References
_TODO (Phase 2)._

---

## 3. Implied volatility (Phase 2)

### Assumptions
_TODO (Phase 2)._

### Formulas
_TODO (Phase 2): root-finding problem, Newton-Raphson update, fallback method._

### Intuition
_TODO (Phase 2)._

### Computation
_TODO (Phase 2): arbitrage bounds check, initial guess, Newton-Raphson iterations, switch to the bracketing fallback, stopping criteria._

### Numerical choices
_TODO (Phase 2): tolerance on price vs on volatility, maximum iterations, initial guess, search bracket._

### Edge cases
_TODO (Phase 2): price outside arbitrage bounds, Vega close to zero, very short expiry, deep ITM/OTM._

### Alternatives considered
_TODO (Phase 2): pure bisection, pure Newton-Raphson, Brent, rational approximations._

### Limitations
_TODO (Phase 2)._

### References
_TODO (Phase 2)._

---

## 4. Monte Carlo (Phase 3)

### Assumptions
_TODO (Phase 3)._

### Formulas
_TODO (Phase 3): GBM simulation, estimator, standard error, antithetic variates._

### Intuition
_TODO (Phase 3)._

### Computation
_TODO (Phase 3): seeded generator, normal draws, terminal spot, payoff, discounted mean, standard error and confidence interval, antithetic pairing._

### Numerical choices
_TODO (Phase 3): random number generator and seeding, exact GBM solution vs time stepping, standard error computed on antithetic pair averages, vectorisation and batching._

### Edge cases
_TODO (Phase 3): very small number of paths, deep OTM payoffs (few non-zero paths), expiry close to zero._

### Alternatives considered
_TODO (Phase 3): control variates, quasi-random sequences, importance sampling._

### Limitations
_TODO (Phase 3)._

### References
_TODO (Phase 3)._

---

## 5. Swaptions: Black model (Phase 4)

### Assumptions
_TODO (Phase 4)._

### Formulas
_TODO (Phase 4): forward swap rate, annuity, Black payer/receiver formulas._

### Intuition
_TODO (Phase 4)._

### Computation
_TODO (Phase 4): schedule, discount factors from the curve, annuity, forward swap rate, Black formula._

### Numerical choices
_TODO (Phase 4): day count and schedule conventions, curve interpolation used._

### Edge cases
_TODO (Phase 4): low or negative forward rates under a lognormal model, very short expiry._

### Alternatives considered
_TODO (Phase 4): normal (Bachelier) model, shifted lognormal._

### Limitations
_TODO (Phase 4)._

### References
_TODO (Phase 4)._

---

## 6. Hull-White one-factor (Phase 4)

### Assumptions
_TODO (Phase 4)._

### Formulas
_TODO (Phase 4): short-rate dynamics, fit to the initial curve, zero-coupon bond price, swaption pricing, Bermudan (if in scope)._

### Intuition
_TODO (Phase 4)._

### Computation
_TODO (Phase 4): fit to the initial curve, bond price function, Jamshidian decomposition (critical rate search, sum of bond options), lattice construction and backward induction if Bermudans are in scope._

### Numerical choices
_TODO (Phase 4): root-finding method for the critical rate, tree time step and branching, calibration approach._

### Edge cases
_TODO (Phase 4): mean reversion close to zero, very small volatility, exercise dates close to each other._

### Alternatives considered
_TODO (Phase 4): Monte Carlo vs tree vs PDE; regression methods for Bermudans; reasons for any scope cut._

### Limitations
_TODO (Phase 4)._

### References
_TODO (Phase 4)._
