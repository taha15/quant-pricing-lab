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
- **Normal CDF via `math.erf`**: N(x) = ½ [1 + erf(x/√2)]. `math.erf` is in the standard library, accurate to double precision, and the formula is one line that can be derived on a whiteboard. In the far left tail (x below about −8) the sum 1 + erf(x/√2) suffers cancellation: the absolute error stays around 1e-16 (irrelevant for prices quoted in currency units) but the relative error of very small probabilities is poor, and N(x) returns exactly 0 below about −8.3. `0.5 * math.erfc(−x/√2)` would keep full relative precision in the left tail; it was not used here because the brief asked for `math.erf` and prices only need absolute accuracy. This is noted as an extension.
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
- **Hand-written rational approximation** (Abramowitz-Stegun 26.2.17, Hart, West): useful in languages without `erf`, but less accurate (about 1e-7 for A&S) and harder to defend than a library call; rejected. .NET has no built-in `erf`, so the C# port (Phase 5) will need to document its own choice.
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
- Results are reproducible for a given Python version; `random` guarantees the same sequence for `random()` across versions but documents no such guarantee for `normalvariate`, and the C# port will use a different generator (statistical agreement only).

### References
- P. Glasserman (2003), *Monte Carlo Methods in Financial Engineering*, Springer: chapter 3 (exact simulation of GBM), section 4.2 (antithetic variates, including the monotonicity argument), section 4.1 (control variates), chapter 5 (quasi-Monte Carlo).
- J. C. Hull, *Options, Futures, and Other Derivatives*: Monte Carlo simulation chapter (standard error, number of trials).
- M. Matsumoto, T. Nishimura (1998), *Mersenne Twister*, ACM TOMACS 8(1); Python documentation of the `random` module.
- Reference prices: section 1 (10.45058357 / 5.573526022 and Hull's examples).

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
