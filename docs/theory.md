# Theory

Mathematical and numerical background for each model in the lab (v1.0.0: complete for every phase). Sections 1 to 7 cover the models of Phases 2 to 4. Section 8 covers the numerical building blocks of the C# port (Phase 5). Section 9 summarises how every result is validated.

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

Code: [`python/quant_pricing/black_scholes.py`](../python/quant_pricing/black_scholes.py), public function `price(spot, strike, rate, dividend_yield, volatility, expiry, option_type)`.

Notation: S spot, K strike, r continuously compounded risk-free rate, q continuous dividend yield, σ volatility, T time to expiry in years, N the standard normal CDF, φ its density.

### Assumptions
- The underlying follows a geometric Brownian motion with constant volatility σ: dS = (r − q) S dt + σ S dW under the risk-neutral measure.
- Constant, known interest rate r and dividend yield q, paid continuously.
- Frictionless market: no transaction costs, no taxes, continuous trading, short selling allowed, assets infinitely divisible.
- No arbitrage.
- European exercise: the option can only be exercised at T.

### Formulas

    d1 = [ln(S/K) + (r − q + σ²/2) T] / (σ √T)
    d2 = d1 − σ √T

    call = S e^{−qT} N(d1) − K e^{−rT} N(d2)
    put  = K e^{−rT} N(−d2) − S e^{−qT} N(−d1)

Put-call parity, which holds for any model (no-arbitrage argument): C − P = S e^{−qT} − K e^{−rT}.

### Intuition
- S e^{−qT} is today's value of receiving the share at T (dividends are lost while waiting); K e^{−rT} is today's value of paying K at T.
- N(d2) is the risk-neutral probability that the call finishes in the money (S_T > K).
- N(d1) is the same probability under the measure that uses the share as numeraire; e^{−qT} N(d1) is also the call delta, the number of shares in the replicating portfolio.
- The call is therefore "receive the share if exercised, pay the strike if exercised", each leg weighted by the right probability and discounted.
- d1 and d2 measure how far in the money the option is, in units of the total standard deviation σ√T of ln(S_T).

### Computation
In the order of the code:
1. `validate_market_inputs` and `validate_volatility`: types, finiteness and domain of every input.
2. `discounted_spot` = S e^{−qT}, `discounted_strike` = K e^{−rT}.
3. `is_deterministic(σ, T)`: if σ√T == 0, return the deterministic price (see Edge cases).
4. `d1_d2`: compute d1 and d2.
5. Evaluate N(±d1), N(±d2) with `norm_cdf` and combine according to `option_type`.

### Numerical choices
- **Normal CDF via `math.erf`**: N(x) = ½ [1 + erf(x/√2)]. `math.erf` is in the standard library, accurate to double precision, and the formula is one line that can be derived on a whiteboard. In the far left tail (x below about −8) the sum 1 + erf(x/√2) suffers cancellation: the absolute error stays around 1e-16 (irrelevant for prices quoted in currency units) but the relative error of very small probabilities is poor, and N(x) returns exactly 0 below about −8.3. `0.5 * math.erfc(−x/√2)` would keep full relative precision in the left tail; it was not used here because the brief asked for `math.erf` and prices only need absolute accuracy. This is noted as an extension; the C# port, which has to compute erf itself, uses the erfc form (section 8).
- `ln(S/K)` is computed as `math.log(spot / strike)`; S and K are validated as strictly positive so the logarithm is always defined.
- No clamping of the result to ≥ 0: in deep out-of-the-money cases the formula can return a value of order −1e-17 from rounding. It is left visible rather than hidden.

### Edge cases
- **Deterministic case, σ√T = 0** (expiry 0, volatility 0, or underflow of the product): d1 and d2 would divide by zero. The terminal spot is then known (its forward), so the price is the discounted deterministic payoff:
  call = max(S e^{−qT} − K e^{−rT}, 0), put = max(K e^{−rT} − S e^{−qT}, 0).
  At T = 0 this is the intrinsic value max(S − K, 0) / max(K − S, 0). These are also the limits of the general formulas as σ√T → 0, so the price is continuous (tested with σ = 1e-6 and T = 1e-10).
- **Very small but positive σ√T**: d1 and d2 become very large in absolute value; N saturates at 0 or 1 and the general formula reproduces the deterministic price. No special case is needed.
- **Very high volatility**: N(d1) → 1 and N(d2) → 0, so the call tends to S e^{−qT} (its upper bound); tested with σ = 50.
- **Deep ITM/OTM**: handled by the saturation of N; see the tail remark above.
- **Zero or negative rates and dividend yields**: allowed, no special treatment.
- **Invalid inputs**: S ≤ 0, K ≤ 0, σ < 0, T < 0, NaN/∞ or an unknown `option_type` raise `ValueError`; a non-number raises `TypeError`.

### Alternatives considered
- **Normal CDF from SciPy** (`scipy.stats.norm.cdf`): accurate, but adds a heavy dependency for a one-line function; rejected (standard library only in this phase).
- **Hand-written rational approximation** (Abramowitz-Stegun 26.2.17, Hart, West): useful in languages without `erf`, but less accurate (about 1e-7 for A&S) and harder to defend than a library call; rejected. .NET has no built-in `erf`, so the C# port documents its own choice (ADR-016, section 8).
- **`erfc` instead of `erf`**: better relative accuracy in the left tail; kept as an extension (see Numerical choices).
- **Vectorised NumPy API**: faster on arrays, but adds a dependency and makes validation and edge cases harder to explain; scalar functions were chosen for clarity.

### Limitations
- Constant volatility: the model cannot reproduce the volatility smile/skew observed in markets.
- Constant rates and continuous dividend yield: discrete dividends and term structures are not modelled.
- European exercise only: no American options.
- Log-normal returns: no jumps, fat tails underestimated.
- Scalar Python: fine for a reference implementation, slow for large books.

### References
- F. Black, M. Scholes (1973), *The Pricing of Options and Corporate Liabilities*, Journal of Political Economy 81(3).
- R. C. Merton (1973), *Theory of Rational Option Pricing* (continuous dividend yield).
- J. C. Hull, *Options, Futures, and Other Derivatives*: Black-Scholes-Merton worked example (S = 42, K = 40, r = 10 %, σ = 20 %, T = 0.5: c = 4.76, p = 0.81) and index option example (S = 930, K = 900, r = 8 %, q = 3 %, σ = 20 %, T = 2 months: c = 51.83). Example numbers vary by edition.
- Reference case S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1: d1 = 0.35, d2 = 0.15; evaluated independently of the code with N(0.35) = 0.6368306512, N(0.15) = 0.5596176924, e^{−0.05} = 0.9512294245, giving call 10.45058357 and put 5.573526022 (commonly quoted as 10.4506 and 5.5735).

---

## 2. Greeks (Phase 2)

Code: [`python/quant_pricing/greeks.py`](../python/quant_pricing/greeks.py), public functions `delta`, `gamma`, `vega`, `theta`, `rho`, all with the same signature as `price`.

### Assumptions
Same as Black-Scholes: the Greeks are the partial derivatives of the closed-form price, all other inputs held fixed.

### Formulas
With S e^{−qT} = discounted spot and K e^{−rT} = discounted strike:

| Greek | Call | Put |
|-------|------|-----|
| Delta ∂V/∂S | e^{−qT} N(d1) | −e^{−qT} N(−d1) |
| Gamma ∂²V/∂S² | e^{−qT} φ(d1) / (S σ √T) | same |
| Vega ∂V/∂σ | S e^{−qT} φ(d1) √T | same |
| Theta ∂V/∂t = −∂V/∂T | A − r K e^{−rT} N(d2) + q S e^{−qT} N(d1) | A + r K e^{−rT} N(−d2) − q S e^{−qT} N(−d1) |
| Rho ∂V/∂r | K T e^{−rT} N(d2) | −K T e^{−rT} N(−d2) |

where A = −S e^{−qT} φ(d1) σ / (2√T) is the pure time-decay term.

### Conventions (no rescaling)
- **Vega per unit of volatility**: a change of σ from 0.20 to 1.20. Divide by 100 for the change per volatility point.
- **Theta per year of calendar time**, defined as ∂V/∂t = −∂V/∂T (the value change as time passes); usually negative for a long option. Divide by 365 (or 252 trading days) for a daily figure.
- **Rho per unit of rate**: divide by 100 for the change per 1 % rate move.
- Gamma and vega are identical for a call and a put (parity: C − P is linear in S and does not depend on σ).

These raw-derivative conventions were chosen because they are unambiguous, match the textbook formulas, and can be checked directly against finite differences. Display scaling belongs to the caller.

### Intuition
- **Delta**: shares to hold to hedge the option locally.
- **Gamma**: how fast delta changes, i.e. how often the hedge must be rebalanced; largest at the money near expiry.
- **Vega**: exposure to the volatility level; largest at the money for long expiries.
- **Theta**: the cost of holding optionality as time passes; a long-gamma position pays theta.
- **Rho**: exposure to the funding rate; a call benefits from higher rates (the strike is paid later in present-value terms).

### Computation
Each function: validate the inputs (same rules as `price`), handle the deterministic case, otherwise compute d1, d2 with the shared helper `d1_d2` and apply the formula. The helpers (`d1_d2`, `norm_cdf`, `norm_pdf`, `discounted_spot`, `discounted_strike`, `is_deterministic`) are imported from `black_scholes.py`, so the pricer and the Greeks cannot disagree on d1, d2 or the CDF.

### Numerical choices
- Analytical formulas, evaluated with the same `erf`-based CDF as the price.
- Tests compare with **central finite differences** of `price`: spot bump h = 1e-4 × S (delta and the second difference for gamma), volatility, rate and expiry bumps of 1e-4. Central differences have O(h²) truncation error; the rounding error is O(ε/h), or O(ε/h²) for gamma, with ε ≈ 2.2e-16. With these bumps both errors are far below the tolerance used (relative 1e-5, absolute 1e-6).

### Edge cases
- **Deterministic case (σ√T = 0)**: the price is max(±(S e^{−qT} − K e^{−rT}), 0), piecewise linear. Off the kink the Greeks are its exact derivatives, which are also the limits of the analytical formulas as σ√T → 0:
  - in the money: delta = ±e^{−qT}, gamma = 0, vega = 0, theta = q S e^{−qT} − r K e^{−rT} (call) or r K e^{−rT} − q S e^{−qT} (put), rho = ±K T e^{−rT};
  - out of the money: all Greeks are 0.
- **At the kink** (S e^{−qT} = K e^{−rT}, e.g. S = K at expiry): the price is not differentiable in S (gamma would be a Dirac mass), so every Greek raises `ValueError` rather than returning an arbitrary convention such as delta = 0.5.
- **Near expiry at the money**: gamma grows like 1/√T and theta like −1/√T; the formulas remain valid but large. Vega → 0 like √T.
- **Deep ITM/OTM**: φ(d1) → 0, so gamma and vega → 0; delta saturates at 0 or ±e^{−qT}.

### Alternatives considered
- **Finite differences in production code**: generic, but need bump sizes, cost several pricings per Greek and lose accuracy; used only as an independent check in the tests.
- **Automatic differentiation**: exact and generic, but needs a library or a dual-number type that would be harder to explain than five closed forms.
- **A single function returning all Greeks** (dict or dataclass): saves recomputing d1, d2; rejected for now in favour of one function per Greek with a uniform signature, which maps 1:1 to the shared JSON cases and to the C# port. It is a natural extension if performance matters.

### Limitations
- Black-Scholes Greeks under a flat volatility: no smile dynamics (sticky strike vs sticky delta), so delta is model-dependent in practice.
- No second-order cross Greeks (vanna, volga, charm).
- No day-count or business-day scaling for theta.

### References
- J. C. Hull, *Options, Futures, and Other Derivatives*, chapter on the Greek letters (formulas with a continuous dividend yield).
- E. G. Haug, *The Complete Guide to Option Pricing Formulas* (generalised Black-Scholes Greeks).

---

## 3. Implied volatility (Phase 2)

Code: [`python/quant_pricing/implied_vol.py`](../python/quant_pricing/implied_vol.py), public function `implied_volatility(market_price, spot, strike, rate, dividend_yield, expiry, option_type, initial_guess=0.2, volatility_tolerance=1e-10, max_iterations=100)`, plus `arbitrage_bounds(...)` and the exception `ImpliedVolatilityError`.

### Assumptions
The market price is a Black-Scholes price for some constant σ: implied volatility is the quoting convention that maps a price to a volatility.

### Formulas
Find σ ≥ 0 such that f(σ) = BS(σ) − market_price = 0.

- f is strictly increasing in σ for T > 0, because vega = S e^{−qT} φ(d1) √T > 0.
- f(0) = lower bound − market_price, and BS(σ) → upper bound as σ → ∞, with
  call: max(S e^{−qT} − K e^{−rT}, 0) < C < S e^{−qT},
  put: max(K e^{−rT} − S e^{−qT}, 0) < P < K e^{−rT}.
- Hence a unique root exists **if and only if** the price lies strictly inside these no-arbitrage bounds.

Newton-Raphson update: σ_{n+1} = σ_n − f(σ_n) / vega(σ_n).
Bisection step: σ_{n+1} = (low + high) / 2.

### Intuition
d1 contains σ both in the numerator and the denominator, and σ also appears inside N, so the equation cannot be solved algebraically: a numerical root finder is needed. Because the price is monotonic in σ, the problem is well posed and a bracket always shrinks onto the single root.

### Computation
In the order of the code:
1. Validate `market_price`, the market inputs and the solver settings. Reject `expiry == 0` (the price no longer depends on σ).
2. Compute the no-arbitrage bounds and reject a price at or outside them with `ValueError`.
3. **Bracket**: low = 0, high = 1.0; while BS(high) < market_price, set low = high and double high. Give up with `ImpliedVolatilityError` once high reaches 1000 (the doubling stops at 1024).
4. Start from `initial_guess` (default 0.2); if it is not strictly inside (low, high), start from the midpoint.
5. Loop at most `max_iterations` times:
   - compute f(σ); if it is exactly 0, return σ;
   - shrink the bracket: f > 0 → high = σ, f < 0 → low = σ;
   - Newton candidate σ − f / vega; if vega is 0 or the candidate is not strictly inside (low, high), use the midpoint instead;
   - if |candidate − σ| ≤ `volatility_tolerance`, return the candidate.
6. If the loop ends, raise `ImpliedVolatilityError` with the last estimate and bracket.

### Numerical choices
- **Stopping criterion on the volatility step**, not on the price error. A price tolerance is scale-dependent (1e-10 is tight for a 10-unit price and meaningless for a 1e-12 deep OTM price, where any σ would pass). The step size is a direct bound on the volatility error: for a Newton step the error after the step is much smaller than the step (quadratic convergence); for a bisection step the root lies in a bracket of width about twice the step.
- **`volatility_tolerance = 1e-10`** (absolute, in volatility units). Far below any quoting precision, but above the noise floor of the price function for normal cases (price rounding error / vega ≈ 1e-14).
- **`max_iterations = 100`**: Newton typically needs a handful of iterations; pure bisection from a bracket of width 1 needs about 34 halvings to reach 1e-10, so 100 leaves a wide margin even if the bracket has to be split many times.
- **Initial guess 0.2**: a typical equity volatility; the user can override it. Any guess is safe because of the bracket.
- **Vega from `greeks.vega`**: the analytical derivative, so Newton uses the exact slope.

### Edge cases
- **Price at or outside the bounds**: `ValueError` with the bound in the message. A price exactly at the lower bound corresponds to σ = 0 and is rejected as well (not a positive implied volatility).
- **Vega close to zero** (deep ITM/OTM, very low σ): the Newton step would be huge; it either leaves the bracket or vega is exactly 0, and the code falls back to bisection.
- **Very short expiry or price very close to the upper bound**: the implied volatility can exceed the search limit; `ImpliedVolatilityError` is raised.
- **Deep OTM prices close to 0**: the left-tail precision of the `erf` CDF limits how small a price can be inverted; such prices are not tested.
- **Expiry 0**: `ValueError`.

### Alternatives considered
- **Pure Newton-Raphson**: fast but can overshoot to negative volatilities or diverge when vega is small; rejected on its own.
- **Pure bisection**: always converges, but linearly (about 34 iterations for 1e-10); kept only as the fallback.
- **Brent's method**: robust and superlinear, but longer and harder to explain line by line than "Newton inside a bracket"; rejected for explainability.
- **Library solver** (`scipy.optimize.brentq`): adds a dependency and hides the core algorithm; rejected under the project rules.
- **Rational approximations / "Let's Be Rational" (Jäckel)**: machine-precision in two iterations, but far too intricate to defend in an interview; noted as the production-grade alternative.
- **Better initial guess** (Brenner-Subrahmanyam ATM approximation σ ≈ √(2π/T) · C/S, or the inflection point of the price in σ): would reduce iterations; not needed for correctness thanks to the bracket.

### Limitations
- One option at a time, scalar Python.
- Left-tail precision of the CDF limits very deep OTM inversions.
- The result is only as good as the inputs: wrong rates, dividends or forward lead to a biased implied volatility.
- European options only.

### References
- J. C. Hull, *Options, Futures, and Other Derivatives*, section on implied volatility.
- W. H. Press et al., *Numerical Recipes*, chapter 9 (root finding: bisection, Newton-Raphson, safeguarded Newton `rtsafe`).
- P. Jäckel (2015), *Let's Be Rational*, Wilmott (production-grade alternative).
- No-arbitrage bounds: R. C. Merton (1973).

---

## 4. Monte Carlo (Phase 3)

Code: [`python/quant_pricing/monte_carlo.py`](../python/quant_pricing/monte_carlo.py), public functions `monte_carlo_price(spot, strike, rate, dividend_yield, volatility, expiry, option_type, *, num_paths, seed, antithetic=False)` and `convergence_study(..., *, path_counts, seed, antithetic=False)`.

Notation as in section 1; N is the number of simulated paths, n the number of independent samples (n = N, or N/2 with antithetic variates), Z a standard normal draw.

### Assumptions
- Same model as section 1: under the risk-neutral measure, dS = (r − q) S dt + σ S dW with constant r, q, σ.
- European payoff: it depends only on S_T, not on the path, so only the terminal spot needs to be simulated.
- The pseudo-random generator produces draws that behave like independent standard normals (Mersenne Twister, see Numerical choices).
- The payoff has a finite variance (true for calls and puts under GBM), so the central limit theorem applies.

### Formulas

**Risk-neutral pricing.** The price is a discounted expectation:

    V = e^{−rT} E[ payoff(S_T) ],   payoff = max(S_T − K, 0) (call) or max(K − S_T, 0) (put)

**Exact GBM solution.** Itô's lemma on ln S gives d ln S = (r − q − σ²/2) dt + σ dW, which integrates exactly:

    S_T = S exp( (r − q − σ²/2) T + σ √T Z ),   Z ~ N(0, 1)

The −σ²/2 term (the Itô correction) makes E[S_T] = S e^{(r−q)T}, the forward: without it the simulated forward would be too high by a factor e^{σ²T/2}.

**Estimator.** With independent samples X_1 … X_n of the payoff:

    price          = e^{−rT} · (1/n) Σ X_i
    s²             = (1/(n−1)) Σ (X_i − mean)²          (unbiased sample variance)
    standard error = e^{−rT} · s / √n
    95 % interval  = price ± 1.959964 · standard error   (1.959964 = N^{-1}(0.975))

**Antithetic variates.** Each draw Z is used twice, with Z and −Z (both are N(0, 1)), and the sample is the pair average Y = ½ [f(Z) + f(−Z)]. Then

    Var(Y) = ½ [ Var f(Z) + Cov(f(Z), f(−Z)) ]

Two independent plain samples cost the same two payoff evaluations and have an average of variance ½ Var f(Z). So antithetic variates reduce the variance **exactly when Cov(f(Z), f(−Z)) < 0**, which is guaranteed when f is monotone in Z (call and put payoffs are). They make things worse when f is symmetric in Z (for example a payoff close to an even function of Z, such as a straddle near the money), because the covariance is then positive.

### Intuition
- **Law of large numbers**: the average of many independent payoffs converges to their expectation, so the discounted average converges to the price.
- **Central limit theorem**: for large n the error of the average is approximately normal with standard deviation σ_payoff / √n. This is what the standard error estimates, and why the 95 % interval is ±1.96 standard errors.
- **1/√N**: to divide the error by 10 you need 100 times more paths. This slow rate is the price of a method whose error does not depend on the dimension of the problem, which is why Monte Carlo wins for path-dependent and multi-asset products, not for a single European option that has a closed form.
- **Antithetic**: if Z gives a high payoff, −Z gives a low one; averaging the two cancels part of the noise. It also forces the sample of Z to be perfectly symmetric, so the mean of the draws is exactly 0.
- **Here the closed form exists**: the Monte Carlo pricer is a learning tool and a validation of the method against Black-Scholes, before it is used on products without a closed form.

### Computation
In the order of the code:
1. `validate_market_inputs`, `validate_volatility` (shared with `price`) and `validate_simulation_settings` (num_paths, seed, antithetic).
2. n = N/2 with antithetic variates, otherwise n = N.
3. If σ√T == 0 (`is_deterministic`): return the exact deterministic price from `black_scholes.price`, standard error 0, interval reduced to one point; no random number is drawn.
4. Create a private generator `random.Random(seed)`.
5. `simulate_samples`: compute drift = (r − q − σ²/2)T and diffusion = σ√T once, then for each of the n samples draw Z with `normalvariate(0, 1)`, compute S_T = S exp(drift + diffusion · Z) and the payoff; with antithetic variates also compute the payoff at −Z and keep the pair average.
6. `mean_and_standard_error`: mean, then sample variance in a second pass, standard error s/√n.
7. Discount the mean and the standard error by e^{−rT}; interval = price ± Z_95 · standard error.

`convergence_study` calls step 1 to 7 for each N with the same seed and compares each result with `price`.

### Numerical choices
- **Random number generator**: `random.Random(seed)`, a private instance of the standard-library Mersenne Twister (period 2^19937 − 1, the default generator of Python). A private instance makes the result depend only on the arguments: the global `random` state is neither read nor changed (tested). The seed is a required, keyword-only `int`: forgetting it is an error rather than a silently non-reproducible price.
- **Normal draws**: `Random.normalvariate(0, 1)`, which is stateless between calls (Kinderman-Monahan ratio-of-uniforms method). `Random.gauss` was not used: it generates draws in pairs (Box-Muller) and caches the second one, which is harder to reason about for reproducibility and not thread-safe. Writing Box-Muller by hand was not needed since the standard library provides an exact normal sampler.
- **Exact simulation, no time stepping**: for a European payoff, one step with the exact solution gives exact samples of S_T, so the only error is the statistical error. An Euler scheme S_{t+Δt} = S_t (1 + (r − q)Δt + σ√Δt Z) would add a discretisation bias (it is not log-normal, and can even go negative), cost one draw per step, and introduce a second parameter (the number of steps) to choose and justify. Rejected; it becomes necessary only for models without an exact solution (local or stochastic volatility).
- **Standard error with antithetic variates**: computed on the n = N/2 pair averages, which are independent, never on the N payoffs. Treating the N payoffs as independent would understate the variance of a negatively-correlated pair and report a wrong error.
- **Fair comparison**: `num_paths` counts payoff evaluations in both modes, so plain and antithetic runs with the same N have the same cost in payoffs (the antithetic run makes half as many normal draws, which is why it is also faster: measured 0.07 s vs 0.10 s for 100 000 paths on the reference call, AMD EPYC, Python 3.12).
- **Two-pass variance with `math.fsum`**: the one-pass formula E[X²] − E[X]² cancels catastrophically when the mean is large compared with the spread (deep ITM options); the two-pass version does not. `fsum` sums without accumulated rounding. The `statistics.variance` function was not used because it computes with exact fractions and is very slow on 10^5 floats.
- **Scalar loop, all samples kept in a list**: memory O(n), about 3 MB per 100 000 samples, simple and fast enough for this phase. A NumPy version would be vectorised (much faster) but adds a dependency; a streaming (Welford) variance would use O(1) memory but is one more algorithm to explain.
- **Z_95 = 1.959963984540054** is a named constant, checked in the tests against `statistics.NormalDist().inv_cdf(0.975)`.

### Edge cases
- **Expiry 0 or volatility 0 (σ√T = 0)**: S_T is deterministic, every path would give the same payoff, the sample variance would be 0. The code returns the exact price of `black_scholes.price` (intrinsic value at T = 0, discounted forward payoff at σ = 0) with standard error 0 and a one-point interval, without drawing random numbers. Simulation settings are still validated so that bad settings never pass silently.
- **Very small σ√T > 0**: goes through the simulation; the spread of S_T is tiny and the estimate is close to the deterministic price (tested with σ = 1e-6).
- **Few paths**: N ≥ 2 (N ≥ 4 and even with antithetic variates) so that the sample variance (division by n − 1) exists. With small n the standard error itself is noisy and the normal approximation of the interval is poor: the interval is only meaningful for large n.
- **Deep OTM (rare events)**: if no path ends in the money, the estimate and its standard error are both 0, while the true price is positive. The standard error cannot see events that were never sampled. Tested with K = 250, S = 100, σ = 20 %, T = 1 (ITM probability about 5e-6, Black-Scholes price about 4.8e-5) and 1 000 paths. The cure is importance sampling.
- **Deep ITM**: the payoff is almost linear in S_T; no numerical issue (two-pass variance).
- **Odd N with antithetic variates**: rejected with `ValueError` rather than silently dropping one path.

### Measured convergence
Measured with `examples/monte_carlo_example.py` (reference call S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1; Black-Scholes 10.4506; seed 2024; each row reuses the draws of the previous one and adds new ones):

| N | Plain price | Plain SE | Plain error / SE | Antithetic price | Antithetic SE | Antithetic error / SE |
|---|------------|----------|------------------|------------------|---------------|-----------------------|
| 1 000 | 11.4255 | 0.4817 | +2.02 | 10.7467 | 0.3275 | +0.90 |
| 4 000 | 10.9359 | 0.2371 | +2.05 | 10.6071 | 0.1633 | +0.96 |
| 16 000 | 10.6493 | 0.1178 | +1.69 | 10.5126 | 0.0830 | +0.75 |
| 64 000 | 10.5117 | 0.0585 | +1.05 | 10.4832 | 0.0415 | +0.79 |
| 256 000 | 10.4540 | 0.0291 | +0.12 | 10.4543 | 0.0205 | +0.18 |

- SE · √N stays between 14.7 and 15.2 (plain) and 10.3 and 10.5 (antithetic): the standard error falls like 1/√N.
- The antithetic SE is about 0.70 times the plain SE, a **variance ratio of about 0.50** for the same number of payoff evaluations.
- At N = 1 000 and 4 000 the plain estimate is about 2 SE away, just outside the 95 % interval: this is expected to happen for one run in twenty, and the rows are not independent (they share their first draws), so one unlucky start shows on several rows. It vanishes as N grows.
- On the test grid (100 000 paths, seed 42) the variance ratio ranges from about 0.25 (ITM call of Hull's example) to about 0.80 (OTM put of the same example): the gain is largest when the payoff is close to linear in Z and smallest when most paths pay 0.

### Alternatives considered
- **Euler time stepping**: rejected (see Numerical choices): bias and extra cost for no benefit on a European payoff.
- **Control variates**: use a correlated quantity with a known mean, for example the discounted S_T (mean S e^{−qT}) or the Black-Scholes price of a similar option, and correct the estimate by β times its observed error. Often a larger reduction than antithetics for vanilla options, but needs the estimation of β and is pointless here where the closed form is already known. Natural extension for path-dependent products (e.g. an arithmetic Asian option with the geometric Asian as control).
- **Quasi-Monte Carlo** (Sobol, Halton sequences): deterministic low-discrepancy points, error close to O(1/N) instead of O(1/√N) for smooth integrands. But the standard error formula no longer applies (the points are not independent); one needs randomised QMC to get an error estimate, and a Sobol generator with direction numbers is not in the standard library. Extension.
- **Importance sampling**: shift the distribution of Z towards the region where the payoff is non-zero and reweight by the likelihood ratio; the fix for deep OTM options. Extension.
- **NumPy vectorisation**: faster by one to two orders of magnitude, but a dependency; deferred to the benchmark phase.
- **Seeding through the global `random` module** (`random.seed`): rejected, it makes results depend on any other code that uses `random`.

### Limitations
- Statistical error only decreases like 1/√N; for a vanilla European option the closed form is always better.
- Plain Python loop: about 1 µs per payoff evaluation (100 000 paths in about 0.1 s measured above); too slow for production risk.
- One-step simulation only works for path-independent payoffs under a model with an exact solution; barriers, Asians or local volatility need time stepping.
- The reported confidence interval relies on the central limit theorem: unreliable for small N and for rare-event payoffs.
- Results are reproducible for a given Python version; `random` guarantees the same sequence for `random()` across versions but documents no such guarantee for `normalvariate`, and the C# port uses a different generator (statistical agreement only, section 8).

### References
- P. Glasserman (2003), *Monte Carlo Methods in Financial Engineering*, Springer: chapter 3 (exact simulation of GBM), section 4.2 (antithetic variates, including the monotonicity argument), section 4.1 (control variates), chapter 5 (quasi-Monte Carlo).
- J. C. Hull, *Options, Futures, and Other Derivatives*: Monte Carlo simulation chapter (standard error, number of trials).
- M. Matsumoto, T. Nishimura (1998), *Mersenne Twister*, ACM TOMACS 8(1); Python documentation of the `random` module.
- Reference prices: section 1 (10.45058357 / 5.573526022 and Hull's examples).

---

## 5. Yield curve (Phase 4)

Code: [`python/quant_pricing/yield_curve.py`](../python/quant_pricing/yield_curve.py), class `YieldCurve(tenors, discount_factors)`, constructor `YieldCurve.from_zero_rates(tenors, zero_rates)`, methods `discount_factor(t)`, `zero_rate(t)`, `forward_rate(start, end)`, `instantaneous_forward_rate(t)`.

Notation: DF(t) = P(0, t) is the discount factor, the value today of 1 paid at t; z(t) the continuously compounded zero rate; f(0, t) the instantaneous forward rate; t_0 = 0 < t_1 < … < t_n the pillars.

### Assumptions
- One curve both discounts and projects (single-curve world, no OIS/IBOR basis).
- The curve is given directly by pillar discount factors (or zero rates); there is no bootstrapping from deposits, FRAs or swaps.
- Time is already a year fraction: no calendar, no day count, no settlement lag.
- Discount factors are strictly positive. They need not be decreasing: negative rates are allowed.

### Formulas

    DF(t) = exp(−z(t) t)                         z(t) = −ln DF(t) / t
    f(0, t) = −d ln DF(t) / dt                   DF(t) = exp(−∫₀ᵗ f(0, s) ds)
    F(s, e) = (DF(s) / DF(e) − 1) / (e − s)      simply compounded forward over [s, e]

**Log-linear interpolation on discount factors.** For t_i ≤ t ≤ t_{i+1}, with w = (t − t_i) / (t_{i+1} − t_i):

    ln DF(t) = (1 − w) ln DF(t_i) + w ln DF(t_{i+1})       i.e.  DF(t) = DF(t_i)^{1−w} DF(t_{i+1})^w

Differentiating, the instantaneous forward is **constant on each segment**:

    f_i = (ln DF(t_i) − ln DF(t_{i+1})) / (t_{i+1} − t_i) = (z_{i+1} t_{i+1} − z_i t_i) / (t_{i+1} − t_i)

**Extrapolation.** Before the first pillar, the pillar (0, DF = 1) is always added, so the first segment has forward z_1 and z(t) = z_1 is flat. After the last pillar, the last segment's forward f_{n−1} is kept ("flat forward"): ln DF(t) = ln DF(t_n) − f_{n−1} (t − t_n).

### Intuition
- A discount factor is a price; a zero rate is the same information as a yield; the instantaneous forward is the rate the market "locks in" for an infinitesimal period at t.
- Log-linear on DF is the same as saying "the overnight rate is constant between two pillars". It is the simplest interpolation that is consistent with no-arbitrage (DF stays positive) and gives forwards one can read off a table.
- Its weakness is visible in the same table: forwards jump at each pillar (on the example curve, 3.20 % on (0.5, 1], 3.50 % on (1, 2], …). Fine for pricing, not for risk reports that look at smooth forward curves.

### Computation
1. Constructor: validate types, lengths, `tenors` > 0 strictly increasing, DF > 0, no NaN/∞; store `(0, t_1, …, t_n)` and `(0, ln DF_1, …, ln DF_n)` as tuples.
2. `_segment(t)`: index i of the segment containing t, by binary search (`bisect_right`), capped at the last segment for extrapolation.
3. `_segment_forward(i)`: f_i from the two stored log DFs.
4. `_log_discount_factor(t)` = ln DF(t_i) − f_i (t − t_i). This single line does interpolation **and** extrapolation (after the last pillar i is the last segment).
5. Public methods: `discount_factor` = exp of step 4; `zero_rate` = −step 4 / t (at t = 0, the limit f_0); `forward_rate` from two discount factors; `instantaneous_forward_rate` = f_i.

### Numerical choices
- **Interpolate ln DF, store ln DF**: the interpolated quantity is stored once, so each query is one binary search, a subtraction, a product and one `exp`.
- **Binary search** (`bisect`) rather than a linear scan: O(log n) per query, standard library, and a one-liner to explain.
- **Pillar at a segment boundary**: a pillar belongs to the segment on its right (`bisect_right`), so `instantaneous_forward_rate` at a pillar returns the right-hand forward; DF and zero rate are continuous there, so the choice does not affect them.
- **`zero_rate(0)`** returns the limit f_0 instead of raising on 0/0, so that a caller can tabulate z(t) from t = 0.

### Edge cases
- **t = 0**: DF = 1 exactly; zero rate = first segment's forward.
- **Single pillar**: one segment from 0, so the curve is flat in zero rate everywhere (tested).
- **Negative rates**: allowed (DF > 1 is accepted); only DF ≤ 0 is rejected because ln DF must exist.
- **Non-decreasing DFs** (negative forwards on a segment): accepted, the forward on that segment is negative; DF is decreasing on every segment with a positive forward (tested on a fine grid).
- **Far extrapolation**: flat forward, so DF decays exponentially; nothing breaks, but the result is a model assumption, not market information.

### Alternatives considered
- **Linear on zero rates**: very common and smooth-looking in z, but the implied forward f = z + t z′ has a sawtooth shape and can become negative or jump wildly for steep curves; not as easy to state in one sentence.
- **Linear on DF**: can produce negative forwards between pillars even on an increasing zero curve and breaks positivity when extrapolated. Rejected.
- **Cubic splines** (on zero rates or log DF): smooth forwards, but non-local (moving one pillar changes the whole curve), can overshoot, and the algorithm (tridiagonal system, boundary conditions) is harder to defend in two minutes.
- **Monotone convex (Hagan-West)**: the market standard for smooth, positive forwards, but a substantial algorithm; a natural extension.
- **Bootstrapping from instruments**: needed in production; out of scope because the phase is about pricing swaptions on a given curve. The curve "reprices its inputs" in the sense that the pillars are returned exactly.

### Limitations
- Single curve: no OIS discounting with separate IBOR/RFR projection curves.
- No calendar, day count or business-day conventions.
- Piecewise-constant forwards: discontinuous at pillars, so sensitivities to forwards at a pillar are not smooth.
- No bootstrapping, no curve risk (bucketed DV01).

### References
- P. Hagan, G. West (2006), *Interpolation methods for curve construction*, Applied Mathematical Finance 13(2): comparison of linear, log-linear (raw), spline and monotone-convex methods.
- J. C. Hull, *Options, Futures, and Other Derivatives*, chapter "Interest rates" (zero rates, forward rates, continuous compounding).
- Reference values in the tests and in `tests/shared/rates_cases.json` are closed forms such as exp(−(0.5 · 0.031 · 1 + 0.5 · 0.033 · 2)) for DF(1.5), evaluated independently of the interpolation code.

---

## 6. Swaptions: Black model (Phase 4)

Code: [`python/quant_pricing/swaption.py`](../python/quant_pricing/swaption.py), public functions `fixed_leg_schedule`, `annuity`, `forward_swap_rate`, `black_formula`, `black_swaption_price(curve, expiry, swap_tenor, strike, volatility, swaption_type, payments_per_year=1, notional=1.0)`.

Notation: T_0 = option expiry = swap start; T_1 < … < T_n the fixed payment dates; τ_i = T_i − T_{i−1}; K the strike (fixed rate); σ the Black volatility of the swap rate.

### Assumptions
- Single curve (section 5): the floating leg is worth DF(T_0) − DF(T_n).
- Under the **annuity measure** (numeraire A(t) = Σ τ_i P(t, T_i)) the forward swap rate is lognormal with constant volatility σ.
- The swap starts at the option expiry, all fixed periods have the same length (swap_tenor × payments_per_year is a whole number).
- Forward swap rate and strike are strictly positive (lognormal model).

### Formulas

    A = Σ_{i=1..n} τ_i DF(T_i)                                      annuity (PV01 of the fixed leg per unit rate)
    S = (DF(T_0) − DF(T_n)) / A                                      forward swap rate
    payer    = N · A · [ S Φ(d1) − K Φ(d2) ]
    receiver = N · A · [ K Φ(−d2) − S Φ(−d1) ]
    d1 = (ln(S/K) + σ² T_0 / 2) / (σ √T_0),   d2 = d1 − σ √T_0

**Parity**: payer − receiver = N · A · (S − K), the value of the forward-starting payer swap.

**Why Black under the annuity measure.** At expiry the payer swaption pays A(T_0) · max(S(T_0) − K, 0) (exercise into a swap whose value is A(T_0)(S(T_0) − K)). S(t) = (P(t,T_0) − P(t,T_n)) / A(t) is a traded asset divided by the annuity, so it is a martingale when A is the numeraire. Then

    V(0) = A(0) · E^A[ max(S(T_0) − K, 0) ]

and with S lognormal this expectation is Black's call formula on the forward S, with no extra discounting (the discounting is inside A(0)).

### Intuition
- A payer swaption is a **call on the swap rate**, a receiver a **put**. The annuity converts "rate points" into money: 1 % of swap rate is worth A × 1 % of notional.
- At the money (K = S) payer = receiver, by parity.
- σ here is a **relative** volatility (20 % means the rate moves by about 20 % of its level per √year): at a 4 % rate, that is about 80 bp per √year.

### Computation
In the order of the code:
1. `validate_swaption_type`, notional > 0.
2. `annuity` → `validate_curve`, `fixed_leg_schedule` (→ `validate_swap_terms`), `accrual_fractions`, then A = `fsum`(τ_i · DF(T_i)).
3. `forward_swap_rate`: S = (DF(T_0) − DF(T_n)) / A.
4. Payer → call, receiver → put; `black_formula(S, K, σ, T_0, type)`, which validates F, K > 0, σ ≥ 0, T ≥ 0 and returns the intrinsic value when σ√T = 0.
5. Multiply by A and the notional.

### Numerical choices
- **Schedule as expiry + i/m**, the last date set to expiry + tenor exactly: no accumulated rounding from repeated additions.
- **Whole-number check with tolerance 1e-9** on swap_tenor × payments_per_year (0.3 × 10 = 3.0000000000000004 in binary floating point).
- **`math.fsum`** for the annuity: exact summation, so the annuity does not depend on the order of the terms.
- **`black_formula` is separate from `black_scholes.price`**: the swaption is a Black-76 option on a forward, not an option on a spot with a dividend yield; writing it on F directly avoids inventing a fake spot and rate. Its agreement with `price` when F = S e^{(r−q)T} is tested. It is reused by the Hull-White bond option (section 7).
- **Normal CDF**: `norm_cdf` from `black_scholes.py` (ADR-003).

### Edge cases
- **σ = 0 or T_0 = 0**: intrinsic value A · max(±(S − K), 0), by the explicit branch in `black_formula` (tested, and continuous with σ = 1e-8).
- **Very large σ**: payer → A · S (the call tends to the forward), receiver → A · K (tested).
- **S ≤ 0 or K ≤ 0**: `ValueError`, because the lognormal model has no meaning there (tested with a curve with negative rates). This is the main practical limit of the model since 2015 (EUR and CHF negative rates).
- **Fractional number of periods** (e.g. 2.5 years annual): `ValueError` rather than a silent stub period.

### Alternatives considered
- **Normal (Bachelier) model**: S normal with absolute volatility σ_N; works with negative rates and is now the market quotation convention in EUR. Rejected for this phase because the roadmap asks for Black and the cited reference (Hull) is lognormal; it is a one-function extension (`bachelier_formula`), and the Hull-White model of section 7 is itself a normal-rates model.
- **Shifted lognormal**: S + shift lognormal; handles moderately negative rates with Black's formula, at the cost of a shift parameter that must be agreed with the market.
- **SABR**: gives a smile in K; out of scope (no smile data in this lab).

### Limitations
- One flat volatility per swaption: no smile, no cube.
- Single curve, no spot lag, no day count, equal fixed periods, physical settlement assumed (cash-settled swaptions use a different annuity).
- Lognormal: undefined for S ≤ 0 or K ≤ 0.

### References
- F. Black (1976), *The pricing of commodity contracts*, Journal of Financial Economics 3.
- F. Jamshidian (1997), *LIBOR and swap market models and measures*, Finance and Stochastics 1 (annuity / swap measure).
- J. C. Hull, *Options, Futures, and Other Derivatives*, chapter "Interest rate derivatives: the standard market models", European swaption example: flat 6 % continuously compounded curve, 5-year option on a 3-year swap, semi-annual payments, K = 6.2 %, σ = 20 %, notional 100: forward swap rate 6.0909 %, value 2.07. The code gives 6.0909 % and 2.0710 (shared case `black_swaption_hull_example`, tolerance 0.005 for the rounding).
- D. Brigo, F. Mercurio (2006), *Interest Rate Models: Theory and Practice*, 2nd ed., Springer (Black's formula for swaptions and the swap measure).

---

## 7. Hull-White one-factor (Phase 4)

Code: [`python/quant_pricing/hull_white.py`](../python/quant_pricing/hull_white.py), class `HullWhiteModel(curve, mean_reversion, volatility)`, functions `zero_coupon_bond_price`, `zero_coupon_bond_option_price`, `jamshidian_swaption_price`, `monte_carlo_swaption_price`.

Notation: a = mean reversion, σ = absolute volatility of the short rate; P(0, T) = DF(T) from the curve; τ = T − t.

### Assumptions
- Under the risk-neutral measure the short rate follows dr = (θ(t) − a r) dt + σ dW, one Brownian motion, constant a > 0 and σ ≥ 0.
- θ(t) is chosen so that the model reprices the initial curve P(0, T) for every T.
- a and σ are **given**, not calibrated (see Alternatives).
- Swaption conventions as in section 6 (single curve, swap starting at expiry, equal periods).

### Formulas

**State variable.** Write r(t) = x(t) + φ(t) with φ deterministic. Then

    dx = −a x dt + σ dW,   x(0) = 0        (Ornstein-Uhlenbeck, Gaussian, mean 0 under Q)

and all of θ is absorbed in φ. The code never computes θ or φ: every formula below needs the curve only through P(0, ·).

**Building blocks.**

    B(t, T)  = (1 − e^{−aτ}) / a                                 sensitivity of ln P(t, T) to x(t)
    Var x(t) = σ² (1 − e^{−2at}) / (2a)
    V(t, T)  = σ²/a² [ τ − 2 B(t,T) + (1 − e^{−2aτ}) / (2a) ]     variance of ∫_t^T x(s) ds given x(t)
    C(t)     = σ²/a [ B(0,t) − (1 − e^{−2at}) / (2a) ]             Cov(x(t), ∫_0^t x(s) ds)

**Zero-coupon bond.** Since ∫x is Gaussian, E_t[exp(−∫_t^T x)] = exp(−B(t,T) x(t) + V(t,T)/2). Requiring P(0, T) = E[exp(−∫_0^T r)] for every T fixes exp(−∫ φ) and gives

    P(t, T | x) = P(0, T) / P(0, t) · exp( ½ [V(t,T) − V(0,T) + V(0,t)] − B(t,T) x )

At t = 0, x = 0 this is P(0, T) **exactly**: the fit to the curve is built into the formula, whatever a and σ. This is the textbook A(t,T) e^{−B r} form (Brigo-Mercurio, section 3.3) rewritten in x instead of r; the equivalence was checked numerically (below).

**Zero-coupon bond option.** Under the T-forward measure, the forward bond price P(T, S) / P(T, T) = P(T, S) is lognormal with total volatility

    σ_P = B(T, S) · √Var x(T)
    call = P(0, T) · Black(F = P(0,S)/P(0,T), K, σ_P) = P(0,S) Φ(h) − K P(0,T) Φ(h − σ_P)
    h    = ln(P(0,S) / (K P(0,T))) / σ_P + σ_P / 2
    call − put = P(0, S) − K P(0, T)

**Jamshidian's decomposition.** A payer swaption = a put, strike 1, on the coupon bond paying c_i = K τ_i at T_i and 1 more at T_n (fixed leg plus notional; the floating leg plus notional is worth 1 at T_0). In a one-factor model every P(T_0, T_i | x) is strictly decreasing in x, so the coupon bond Σ c_i P(T_0, T_i | x) is too, from +∞ to 0. Hence a unique x* with

    Σ c_i P(T_0, T_i | x*) = 1,      X_i := P(T_0, T_i | x*)   (so Σ c_i X_i = 1)

and, path by path, max(1 − Σ c_i P_i, 0) = Σ c_i max(X_i − P_i, 0): either x ≥ x* and every P_i ≤ X_i, or x < x* and every term is 0. Therefore

    payer    = N · Σ c_i · ZBPut(T_0, T_i, X_i)
    receiver = N · Σ c_i · ZBCall(T_0, T_i, X_i)

**Exact Monte Carlo.** (x(T_0), I = ∫_0^{T_0} x) is a Gaussian pair with variances Var x(T_0), V(0, T_0) and covariance C(T_0). With Z1, Z2 independent N(0,1):

    x = √Var x · Z1,     I = C/√Var x · Z1 + √(V − C²/Var x) · Z2
    discount = P(0, T_0) e^{−V(0,T_0)/2} · e^{−I}               (so that E[discount] = P(0, T_0))
    sample   = discount · max(±(1 − Σ c_i P(T_0, T_i | x)), 0)

### Intuition
- **a (mean reversion)**: how fast rates are pulled back; it makes long rates less volatile than short ones (B(t,T) ≤ T − t), and it sets the correlation between rates of different maturities only through B. Larger a → lower swaption prices for long underlyings.
- **σ (volatility)**: an **absolute** volatility, in rate units: 0.01 = 100 bp per √year. Rates are Gaussian, so they can go negative (here an advantage in a negative-rate world, a weakness in theory).
- **Fit to the curve**: θ(t) has one degree of freedom per date, exactly what is needed to match P(0, T) for every T. That is why the model is "arbitrage-free w.r.t. today's curve" and why a and σ are left free for the volatility market.
- **Jamshidian**: in one factor, everything moves together, so "the swap is in the money" is the same event as "each zero-coupon bond is below its strike"; the option on a sum becomes a sum of options.

### Computation
`jamshidian_swaption_price`, in the order of the code:
1. `validate_swaption_inputs` (model type, swaption type, K > 0, notional > 0); the swap terms are validated inside `fixed_leg_schedule`.
2. `coupon_bond_cashflows`: payment times T_i and c_i = K τ_i, plus 1 on the last.
3. `coupon_bond_terms`: for each cash flow, (c_i · A_i, B_i) with `bond_price_coefficients`, so that the coupon bond at x is Σ c_i A_i e^{−B_i x}. Computed once, reused at every root-search step.
4. `critical_state`: bracket [−1, 1], doubled (at most 10 times) until the excess value (bond − 1) is positive on the left and negative on the right, then bisection to a width of 1e-14.
5. For each i: X_i = `zero_coupon_bond_price`(T_0, T_i, x*), then `zero_coupon_bond_option_price` (put for a payer, call for a receiver), weighted by c_i, summed with `fsum`, times the notional.

`monte_carlo_swaption_price`: same validation plus `validate_simulation_settings` (shared with Phase 3); if Var x(T_0) = 0, return the closed form with SE 0; else build the terms once, `StateDiscountSampler.for_date` (four coefficients), then one (x, discount) pair per path, payoff as above, `mean_and_standard_error`, 95 % interval.

### Numerical choices
- **Bisection for x\***, not Newton: the function is monotone and the bracket is found by doubling, so bisection cannot fail and needs no derivative; about 48 halvings from width 2 to 1e-14, each costing n exponentials. Newton would converge in a few steps but needs the derivative and a safeguard; not worth it at 0.2 ms per swaption.
- **Tolerance 1e-14 on x\***: far below a basis point (1e-4); the residual Σ c_i X_i − 1 is checked at 1e-13 in the tests.
- **Overflow guard**: at very negative x the exponentials can overflow; `coupon_bond_value` catches `OverflowError` and returns +∞, which is still "above 1" for the bracket search. Stress-tested with K = 10 and K = 1e-8, a from 1e-6 to 3, σ up to 20 %: no exception, parity holds within 4e-14.
- **`math.expm1`** in B, Var x and V: accurate for small a τ. The bracket of V(t,T) still cancels for small a τ (terms of size τ cancelling to about a²τ³/3): about 2·log10(1/(aτ)) digits are lost (6 digits at aτ = 1e-3). Acceptable for a ≥ 1e-4 with maturities ≥ 1 month; the Ho-Lee limits are tested at a = 1e-4.
- **Exact simulation** of (x, ∫x) at T_0 only: a European swaption needs nothing else, so there is no time grid and no discretisation bias (same reasoning as ADR-008).
- **Deterministic case** (Var x(T_0) = 0): closed form returned, SE 0, as in Phase 3.

### Edge cases
- **σ = 0**: bonds are deterministic, the swaption is its intrinsic value on the forward swap rate, equal to Black at zero volatility (tested at σ = 0 and 1e-9; shared case `hw_swaption_zero_volatility`).
- **Expiry 0**: Var x = 0, intrinsic value A · max(S − K, 0) (tested).
- **a → 0** (Ho-Lee): rejected at a = 0 (`ValueError`: B = τ needs other formulas); a = 1e-4 works and matches the Ho-Lee limits to 1e-3 relative (tested).
- **K ≤ 0**: rejected, because Jamshidian needs positive coupons for the coupon bond to be monotone in x.
- **Negative rates**: allowed in the curve and produced by the model; nothing in the formulas requires positive rates.

### Measured validation
- Fit: P(0, T) from the model equals DF(T) to 1e-15 at pillars, between pillars and in extrapolation, for several (a, σ).
- Bonds at t > 0: P(0,t) · E^t[P(t,T | x)] / P(0,T) = 1 to 1e-12, by Simpson integration over the Gaussian state under the t-forward measure (no-arbitrage consistency).
- Jamshidian vs an independent pricer in the tests (Simpson integration of the payoff over x, in `test_hull_white.py`, using neither x* nor the bond options): agreement within 1e-11 on a 10-case grid (5 swaptions × payer/receiver).
- Shared-case values were re-derived outside the library with NumPy/SciPy in the textbook short-rate form (Brigo-Mercurio's A(t,T)e^{−B r}, r(T_0) Gaussian under the T_0-forward measure, adaptive `scipy.integrate.quad`): 5y×5y payer 0.0275897453506, receiver 0.0261568757330, 1y×5y receiver 0.0093602516375, 2y×10y payer 0.0091308573486; differences ≤ 3e-15.
- Monte Carlo vs Jamshidian, 50 000 paths, seed 42, same 10-case grid: within 4 SE (ADR-011) with SE below 3 % of the price. In `examples/rates_example.py` (100 000 paths, seed 2024, 5y×5y, 3 strikes × 2 types): |error| / SE between 0.15 and 1.80.

Example (upward curve of the example, a = 5 %, σ = 1 %, 5y into 5y semi-annual, A = 3.749398, S = 4.0382 %):

| Strike | Type | Black (σ = 20 %) | HW Jamshidian | HW Monte Carlo (SE) |
|--------|------|------------------|---------------|---------------------|
| 3.2306 % | payer | 0.042129 | 0.044615 | 0.044668 (0.000138) |
| 4.0382 % | payer | 0.026790 | 0.026871 | 0.026892 (0.000112) |
| 5.0478 % | payer | 0.014809 | 0.012160 | 0.012171 (0.000076) |
| 5.0478 % | receiver | 0.052661 | 0.050012 | 0.049763 (0.000182) |

Black and Hull-White are different models: with σ_HW = 1 % normal and σ_Black = 20 % lognormal at the money the two prices differ by 0.3 % (0.026790 vs 0.026871: 20 % lognormal at a 4 % rate is about 80 bp normal, a similar at-the-money volatility), but away from the money HW gives a **skew** (higher prices for low strikes, lower for high strikes than Black), the signature of a normal model.

### Alternatives considered
- **Numerical integration over x** (what the tests do): one-dimensional and accurate, but needs a quadrature rule and a kink location; kept as the independent test reference rather than the pricer.
- **Monte Carlo as the pricer**: slow (0.34 s for 100 000 paths vs 0.2 ms for Jamshidian) and noisy; kept as a validation of the closed form, as the roadmap asks.
- **Trinomial tree (Hull-White 1994)**: prices European and Bermudan swaptions; see "Bermudan swaptions" below.
- **PDE (Crank-Nicolson in x)**: same scope as the tree, more machinery (grid, boundary conditions, stability).
- **Writing the model in r with θ(t)**: needs f(0, t) and its derivative, which are discontinuous for log-linear curves; the x-formulation needs only P(0, ·). Rejected.
- **Calibration of a and σ** to swaption prices (e.g. σ by root search on a co-terminal strip, a fixed): a natural next step but a separate optimisation problem; the roadmap's "calibration approach" is documented here: θ is calibrated exactly to the curve by construction, a and σ are inputs.

### Bermudan swaptions: deferred (scope cut)
A Bermudan swaption can be exercised on several dates; at each one the holder compares the exercise value with the continuation value E[discounted future value | x], which depends on the state. A closed form does not exist: one needs a **lattice** (trinomial tree, PDE grid) that computes continuation values by backward induction, or a **regression** method (Longstaff-Schwartz) that estimates them from Monte Carlo paths.

Decision (ADR-015): **not implemented in Phase 4**. A Hull-White trinomial tree requires its own module: the branching geometry (Δx = σ√(3Δt), switch to up/down branching at j_max ≈ 0.184/(aΔt)), forward induction with Arrow-Debreu prices to fit the curve at each time step, exercise dates aligned on the time grid, and its own convergence study (oscillation in the number of steps). Its validation would be the European price from Jamshidian (a tree with a single exercise date must reproduce it) and the bound Bermudan ≥ the most valuable of its European components. Done properly it roughly doubles the size of the phase, and each piece must be explainable in an interview; done hastily it would break the explainability rule. The European machinery delivered here (x-state, bond formula, exact Monte Carlo) is exactly what the tree or a Longstaff-Schwartz extension would build on.

### Limitations
- One factor: all rates are perfectly correlated, so the model cannot price products that depend on curve decorrelation (spread options) and gives a poor fit to a whole swaption matrix with constant (a, σ).
- Gaussian rates: negative rates have positive probability; no smile beyond the normal-model skew.
- Constant a and σ (no piecewise-constant σ(t) for calibration to a co-terminal strip).
- Single curve; European exercise only (Bermudan deferred).
- Precision loss in V(t, T) for very small a τ (documented above).

### References
- J. Hull, A. White (1990), *Pricing interest-rate-derivative securities*, Review of Financial Studies 3(4).
- F. Jamshidian (1989), *An exact bond option formula*, Journal of Finance 44(1).
- D. Brigo, F. Mercurio (2006), *Interest Rate Models: Theory and Practice*, 2nd ed., Springer: section 3.3 (Hull-White: exact fit to the curve, bond price, bond options, Jamshidian's decomposition for swaptions, dynamics under the T-forward measure).
- J. Hull, A. White (1994), *Numerical procedures for implementing term structure models I: single-factor models*, Journal of Derivatives 2(1) (trinomial tree, for the deferred Bermudan).
- F. Longstaff, E. Schwartz (2001), *Valuing American options by simulation: a simple least-squares approach*, Review of Financial Studies 14(1).
- P. Glasserman (2003), *Monte Carlo Methods in Financial Engineering*, section 3.3 (exact simulation of Gaussian short-rate models with the discount factor).

---

## 8. C# port: numerical building blocks (Phase 5)

The C# port (`csharp/src/QuantPricing`) uses the same models and formulas as sections 1 to 7; nothing in the finance changes. What changes is the numerical plumbing that Python takes from its standard library and .NET does not provide. This section covers those pieces and the differences they cause. Code walkthrough: interview guide, Phase 5; decisions: ADR-016 to ADR-022.

### Assumptions
- IEEE 754 double precision in both languages, so the same formula evaluated in the same order gives the same result up to the last bits of library functions (`exp`, `log`, `sqrt` are correctly rounded or nearly so in both runtimes, but not guaranteed identical).
- The shared JSON references (sections 1 to 7) are independent of both implementations, so each language is validated on its own.

### Formulas
- **Error function, power series** (Abramowitz-Stegun 7.1.6), used for |x| < 2:

  erf(x) = (2/√π) e^{−x²} Σ_{n≥0} 2ⁿ x^{2n+1} / (1·3·5···(2n+1)),

  computed as t₀ = x, tₙ = tₙ₋₁ · 2x² / (2n+1), until a term is below 1e-17 times the sum. Every term has the sign of x, so there is no cancellation (the usual Taylor series of erf alternates in sign and loses digits for |x| above 1).
- **Complementary error function, Laplace continued fraction** (Abramowitz-Stegun 7.1.14), used for x ≥ 2:

  erfc(x) = (e^{−x²}/√π) · 1 / (x + (1/2) / (x + (2/2) / (x + (3/2) / (x + ···)))),

  evaluated from the bottom up with 60 levels: tail = 0, then tail = (k/2)/(x + tail) for k = 60, …, 1.
- erfc(−x) = 2 − erfc(x), erf(x) = 1 − erfc(x) for |x| ≥ 2, and **N(x) = ½ erfc(−x/√2)**.
- **expm1** for |x| < 0.5: x + x²/2! + x³/3! + …, until a term is below 1e-17 times the sum; otherwise e^x − 1.
- **Compensated (Neumaier) summation** for `math.fsum`: t = s + v; c += (s − t) + v if |s| ≥ |v|, else (v − t) + s; s = t; result s + c.
- **Box-Muller** for normal draws: U₁ ∈ (0, 1], U₂ ∈ [0, 1), R = √(−2 ln U₁), Z₁ = R cos 2πU₂, Z₂ = R sin 2πU₂ are independent N(0, 1).

### Intuition
- The series is good where erf is far from ±1; the continued fraction is good in the tail, where erfc is small and must be computed directly to keep its relative accuracy. The switch at 2 is where both are accurate.
- Writing N(x) with erfc means a probability of 1e-10 is computed as a small number directly, not as 1 minus something close to 1.
- Box-Muller turns two uniforms into a point in the plane whose radius and angle have exactly the distribution of a 2-D standard normal.

### Computation
`NormalDistribution.Cdf(x)` → `Erfc(−x/√2)` → series branch (1 − series) if |x/√2| < 2, else continued fraction (or 2 − continued fraction for negative arguments). Every pricer that used `norm_cdf` in Python uses `NormalDistribution.Cdf` in C#. The Monte Carlo pricers create one `NormalGenerator(seed)` per call, as Python creates one `random.Random(seed)`.

### Numerical choices
- **Switch point 2, depth 60.** Measured on a Python prototype of exactly this code against CPython's `math.erf`/`math.erfc` (1 000 points per unit of x): the continued fraction with 60 levels has relative error ≤ 1.1e-15 on [2, 3] (depth 80 gives the same; starting at 1.5 the error rises to 1.9e-13); 1 − erf from the series has relative error ≤ 1.7e-13 on [0, 2], whereas at the first switch point tried, 3, it reached about 1e-12. On [3, 20] the relative error of erfc is ≤ 3e-14, growing with x² because e^{−x²} amplifies the rounding of x². |erf error| ≤ 1.2e-15 on [0, 3]; |N(x) error| ≤ 4.5e-16 on [−8, 8].
- **N(x) via erfc**, not ½(1 + erf): same function, better left tail. It is the improvement suggested in section 1 for Python. As a consequence, N(−6) is 9.865876450377018e-10 in C#, 6e-16 relative from the erfc-based reference, while Python's `statistics.NormalDist().cdf(−6)` (which uses 1 + erf) gives 9.865876449133282e-10, wrong in the 10th digit. Prices are unaffected (they only need absolute accuracy).
- **Tolerances of the unit tests** follow these measurements: erf to 2e-15 absolute, erfc to 1e-14 relative in the continued-fraction region and 5e-13 in the series region.
- **Random numbers.** `new Random(seed)` with an explicit seed uses .NET's fixed legacy algorithm (a subtractive generator), so runs are reproducible. Box-Muller is exact (no approximation), so the Monte Carlo estimator is unbiased exactly as in Python; only the stream differs.
- **Summation.** Neumaier's compensated sum has an error bound of about 2 ulps of the result independent of the number of terms, close to `math.fsum` (exactly rounded). Differences appear only in the last bits (see the cross-validation table in `csharp/README.md`).

### Edge cases
- erfc(+∞) = 0, erfc(−∞) = 2, erf(NaN) = NaN (the pricers reject NaN inputs earlier anyway).
- e^{−x²} underflows for x above about 27, so N(x) = 0 below about −38.5 (Python's ½(1 + erf) returns 0 from about −8.3).
- `Math.Exp` overflows to +∞ without an exception (Python raises `OverflowError`); `HullWhite.CouponBondValue` checks for +∞ explicitly so the root search for Jamshidian's x* still sees "bond value above 1" (the compensated sum would turn ∞ into NaN).
- `Random` maps a seed s and −s to the same stream (checked); Python's seeds are distinct.

### Alternatives considered
- Rational (Chebyshev or minimax) approximations of erf/erfc (W. J. Cody 1969; Hart 1968; used by most numerical libraries): faster and full precision, rejected because they are tables of coefficients that cannot be derived or explained.
- Abramowitz-Stegun 7.1.26: a short formula with an absolute error of 1.5e-7, too coarse for the 1e-11 tolerances of the Hull-White cases.
- MathNet.Numerics: a library dependency for one function.
- Normal sampling: Marsaglia's polar method (rejection loop), Ziggurat (tables), inverse CDF (needs an accurate inverse normal), Python's Kinderman-Monahan (more code, streams still different).

### Limitations
- Seeds are not portable between the two languages, so Monte Carlo cross-validation is statistical only (ADR-011): agreement of each language with the analytical price within 4 of its own standard errors.
- The series and the continued fraction cost up to about 30 terms or 60 divisions per call; a production library would use a rational approximation.
- Agreement between Python and C# proves the port is faithful, not that the model is right: a conceptual error copied into both languages would agree. Correctness rests on the independent references of the shared cases.

### References
- M. Abramowitz, I. Stegun (1964), *Handbook of Mathematical Functions*, formulas 7.1.6 (series for erf) and 7.1.14 (continued fraction for erfc), 7.1.26 (the rejected short approximation).
- W. J. Cody (1969), *Rational Chebyshev approximations for the error function*, Mathematics of Computation 23(107) (the rejected rational approximation).
- G. E. P. Box, M. E. Muller (1958), *A note on the generation of random normal deviates*, Annals of Mathematical Statistics 29(2).
- A. Neumaier (1974), *Rundungsfehleranalyse einiger Verfahren zur Summation endlicher Summen*, ZAMM 54 (compensated summation).

---

## 9. Validation across the project (Phase 6 summary)

This section adds no new model. It gathers, in one place, how each result in sections 1 to 8 is checked, so that the validation strategy can be explained as a whole.

### Three kinds of evidence
1. **Independent reference values**: textbook examples (Hull's Black-Scholes, index option and swaption examples), closed forms evaluated outside the code (the reference ATM call, curve discount factors, the forward swap rate on a flat curve, Hull-White at σ = 0), and an independent numerical integration (Hull-White swaptions; also re-derived with NumPy/SciPy, outside the library).
2. **Invariants** that do not need a reference: put-call parity, payer-receiver parity, no-arbitrage bounds, monotonicity in σ and K, the exact fit of Hull-White to the curve, P(0,t)·E^t[P(t,T)] = P(0,T), Σ c_i X_i = 1 in Jamshidian.
3. **Convergence and statistics**: analytical Greeks against central finite differences; implied volatility round trips; Monte Carlo within 4 standard errors of the closed form (ADR-011), with SE ∝ 1/√N; the Hull-White closed form against an exact Monte Carlo.

### Per model

| Model | Reference values | Invariants | Convergence / statistics |
|-------|------------------|------------|--------------------------|
| Black-Scholes (1) | 10.45058357 / 5.573526022; Hull 4.76 / 0.81 / 51.83 | Put-call parity, bounds, monotonic in σ, deterministic limits | — |
| Greeks (2) | Hand-evaluated values at the reference point | Call/put relations, equal gamma and vega | Central finite differences of `price` |
| Implied volatility (3) | Textbook prices give back 20 % | Bounds checked before solving | Round trips on 11 cases and from poor initial guesses |
| Monte Carlo (4) | Analytical prices only (never a stored MC output) | Same seed gives the same result; global `random` state untouched | Within 4 SE; SE·√N constant; variance ratio ≈ 0.50 |
| Yield curve (5) | Closed forms for DF, zero and forward rates | Pillars returned exactly; DF > 0; forwards constant per segment | — |
| Black swaption (6) | Hull: 6.0909 %, 2.07 | Payer − receiver = A(S − K); Black-76 = Black-Scholes when F is a forward | Continuity as σ → 0 |
| Hull-White (7) | Independent integration (1e-11), NumPy/SciPy (3e-15) | Fit to the curve to 1e-15; bond no-arbitrage; parity | Exact Monte Carlo within 4 SE |
| C# building blocks (8) | CPython `math.erf`/`math.erfc` | Continuity at the switch point x = 2 | Moments of Box-Muller draws within 4 SE |

### Across languages
Both languages check the same 57 expected outputs of `tests/shared/*.json` against these independent references. `scripts/cross_validate.py` then compares them with each other. At v1.0.0, 48 of the 52 closed-form outputs are bit-identical and the worst difference is 7.1e-15. The Monte Carlo prices differ by −0.17 to +1.57 combined standard errors, because the random streams differ.

### What the validation does not prove
- That the models fit real markets: there is no smile, no calibration of a and σ, and no market data.
- Accuracy outside the tested domain: extreme tails, a < 1e-4 in Hull-White, deep OTM implied volatilities.
- That the Monte Carlo tests hold for every seed. They are run with fixed seeds, and the 4-SE rule makes a false failure unlikely (about 6e-5 per check), not impossible.
- That agreement between Python and C# means correctness. It only shows the port is faithful; correctness rests on the independent references.
