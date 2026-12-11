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

How the three modules fit together:

```
black_scholes.py   validation, norm_cdf / norm_pdf, d1_d2, discounting, price()
      ▲   ▲
      │   └──────────── greeks.py       delta, gamma, vega, theta, rho
      │                     ▲
      └──────────── implied_vol.py      implied_volatility() uses price() and vega()
```

Tests: `python/tests/` (`unittest`, standard library only), plus the shared cases in `tests/shared/black_scholes_cases.json`. Run from the repository root:
`PYTHONPATH=quant-pricing-lab/python python3 -m unittest discover -s quant-pricing-lab/python/tests`

### Module `black_scholes`

**1. 30-second pitch**
> `black_scholes.py` prices a European call or put under Black-Scholes with a continuous dividend yield. It is one pure function, `price`, plus the shared building blocks that the Greeks and the implied-volatility solver reuse: input validation, the normal CDF built on `math.erf`, d1/d2 and the discount factors. It handles the degenerate cases explicitly (expiry 0, volatility 0) and is tested against textbook values, put-call parity and no-arbitrage bounds.

**2. Purpose and place in the project**
> It is the foundation of the library. `greeks.py` imports its helpers so that prices and sensitivities use exactly the same d1, d2 and CDF; `implied_vol.py` calls `price` inside its solver; Phase 3 Monte Carlo will be validated against it; the C# port will mirror it.

**3. Inputs, outputs and API**
> `price(spot, strike, rate, dividend_yield, volatility, expiry, option_type) -> float`.
> Rates, dividend yield and volatility are decimals (0.05 = 5 %), continuously compounded; expiry in years; `option_type` is the lower-case string `"call"` or `"put"` (constants `CALL`, `PUT`). Returns the price in the currency of the underlying. Positional order is the same everywhere in the package (Greeks, JSON cases).

**4. Code structure and call flow**
> One file, three blocks. (1) Validation: `check_real_number`, `validate_market_inputs`, `validate_volatility`. (2) Building blocks: `norm_cdf`, `norm_pdf`, `discounted_spot`, `discounted_strike`, `is_deterministic`, `d1_d2`. (3) Public API: `price`.
> Call flow: `price` → validation → discounted spot and strike → `is_deterministic`? → deterministic payoff, otherwise `d1_d2` → `norm_cdf` → combine.
> Only dependency: `math` (standard library), for `erf`, `exp`, `log`, `sqrt`.

**5. Algorithm**
> 1. Validate all inputs.
> 2. Compute S e^{−qT} and K e^{−rT}.
> 3. If σ√T == 0, return max(S e^{−qT} − K e^{−rT}, 0) for a call, max(K e^{−rT} − S e^{−qT}, 0) for a put.
> 4. Otherwise d1 = [ln(S/K) + (r − q + σ²/2)T] / (σ√T), d2 = d1 − σ√T.
> 5. Call: S e^{−qT} N(d1) − K e^{−rT} N(d2). Put: K e^{−rT} N(−d2) − S e^{−qT} N(−d1).

**6. Design choices and rejected alternatives**
> - **CDF via `math.erf`** (one line, standard library, double precision) instead of SciPy (heavy dependency) or a hand-written polynomial approximation (less accurate, harder to defend). `erfc` would be better in the far left tail; noted as an extension (ADR-003).
> - **Scalar pure functions** rather than a NumPy vectorised API or a class: easiest to read, test, and port to C#.
> - **Validation at the public boundary** with explicit messages; helpers assume valid inputs (ADR-006).
> - **String flag `"call"`/`"put"`** rather than a boolean or an enum: readable at the call site and maps directly to JSON; an `Enum` would be the natural next step.
> - **Explicit `if call / else put` branches** rather than the compact ω = ±1 notation: slightly longer, much easier to read.

**7. Error handling, validation and edge cases**
> - `TypeError` for a non-number (including `bool`); `ValueError` for NaN/∞, spot ≤ 0, strike ≤ 0, volatility < 0, expiry < 0, or an unknown option type. Rates and dividend yields may be negative.
> - σ√T == 0 (expiry 0, vol 0, or underflow): deterministic discounted payoff, which is the limit of the formula, so the price is continuous; at T = 0 it is the intrinsic value.
> - Tiny positive σ√T: d1, d2 become huge, N saturates at 0 or 1, the formula reproduces the deterministic price without a special case.
> - Far left tail: `1 + erf` cancels, absolute error ~1e-16; prices never clamped, so a −1e-17 rounding artefact would stay visible.
> - Extreme rates times long expiries can overflow `exp`; not guarded (outside any realistic input).

**8. Tests and what they prove**
> `test_black_scholes.py`: (a) **reference values**: S = K = 100, r = 5 %, σ = 20 %, T = 1 against an independent hand evaluation (10.45058357 / 5.573526022) and Hull's textbook examples (4.76 / 0.81; index call 51.83) within their 2-decimal rounding; (b) **put-call parity** on a 7-point grid to 1e-9; (c) **no-arbitrage bounds** and strict **monotonicity in σ**; (d) **edge cases**: intrinsic value at T = 0, deterministic forward at σ = 0, continuity as σ → 0 and T → 0, σ = 50 tends to S e^{−qT}; (e) **invalid inputs** raise the documented exceptions. The shared JSON cases are run by `test_shared_cases.py`.
> They do **not** prove the model is right for markets, nor accuracy beyond the tested grid (very deep tails, extreme rates).

**9. Performance and complexity**
> O(1) per call: one `log`, two `exp`, one `sqrt`, two `erf`. No measurement has been made in this phase; benchmarks are planned for Phase 5.

**10. Limitations and extensions**
> Constant volatility (no smile), flat rates, continuous dividends only, European exercise only, scalar Python. Extensions: `erfc`-based CDF for the tail, vectorised NumPy version, discrete dividends, Black-76 on forwards, an `OptionType` enum.

**11. Likely interview questions**

- **What are the assumptions of Black-Scholes, and which ones break down in real markets?**
  > GBM with constant volatility, constant rate and dividend yield, continuous frictionless trading, no arbitrage, European exercise. In practice volatility is neither constant nor the same across strikes (smile), returns have jumps and fat tails, and hedging is discrete and costly.
- **What do d1 and d2 mean, and what is the intuition behind N(d1) and N(d2)?**
  > They are standardised distances of the forward from the strike, in units of σ√T. N(d2) is the risk-neutral probability of finishing in the money; N(d1) is the same probability under the share measure, and e^{−qT}N(d1) is the hedge ratio (delta).
- **What happens if I call your function with a negative volatility or a zero expiry?**
  > Negative volatility raises `ValueError` with the value in the message. Zero expiry is valid and returns the intrinsic value max(S − K, 0) or max(K − S, 0).
- **Why is the d1/d2 computation in a separate helper?**
  > It is used by the price and by all five Greeks; one helper guarantees they all use the same formula, and it is tested indirectly through every pricing and Greek test.
- **Why `math.erf` and not SciPy?**
  > N(x) = ½(1 + erf(x/√2)) is exact, `erf` is in the standard library at double precision, and SciPy would be a large dependency for one line. The trade-off is relative precision in the far left tail, where `erfc` would be better.
- **How do you know your price is right?**
  > Three independent checks: textbook reference values, a model-free invariant (put-call parity) and no-arbitrage bounds; the Greeks tests add a fourth, since finite differences of `price` must match the analytical Greeks.
- **Why are integers accepted but booleans rejected?**
  > `100` is a legitimate spot; `True` is technically an `int` in Python but is almost always a bug, so it is rejected explicitly with `TypeError`.

**12. Trick question**
> *"With σ = 0, is a call on S = K = 100 worthless?"* No: with r = 5 % and q = 0 the forward is above the strike, so the call is worth S − K e^{−rT} = 100 − 100 e^{−0.05} ≈ 4.877 (the deterministic forward payoff, discounted). It is worthless only if S e^{−qT} ≤ K e^{−rT}.

### Module `greeks`

**1. 30-second pitch**
> `greeks.py` gives the five first-order Black-Scholes sensitivities, delta, gamma, vega, theta and rho, in closed form. Each is a pure function with exactly the same signature as `price`, reusing the pricer's helpers so that sensitivities and prices are always consistent. Conventions are raw derivatives (vega per unit of vol, theta per year, rho per unit of rate), and the analytical formulas are checked against finite differences of the price.

**2. Purpose and place in the project**
> Hedging quantities for the user, and the exact derivative ∂V/∂σ needed by the Newton solver in `implied_vol.py`. Depends only on `black_scholes.py`.

**3. Inputs, outputs and API**
> `delta/gamma/vega/theta/rho(spot, strike, rate, dividend_yield, volatility, expiry, option_type) -> float`.
> Units: delta per unit of spot; gamma per unit of spot squared; vega per unit of volatility (÷100 for per vol point); theta = ∂V/∂t per year, usually negative for a long option (÷365 for per day); rho per unit of rate (÷100 for per 1 %). `option_type` is accepted by gamma and vega even though they are the same for calls and puts, to keep one uniform signature.

**4. Code structure and call flow**
> One public function per Greek, plus two private helpers: `_validate` (same validation as `price`) and `_deterministic_in_the_money` (decides ITM/OTM when σ√T = 0 and raises at the kink).
> Call flow: Greek → `_validate` → `is_deterministic`? → deterministic derivative, otherwise `d1_d2` → `norm_cdf` / `norm_pdf` → formula. Imports from `black_scholes.py` only; standard-library `math`.

**5. Algorithm**
> 1. Validate inputs.
> 2. If σ√T == 0: check the kink (raise), decide ITM/OTM, return the derivative of the linear payoff (0 if OTM).
> 3. Otherwise compute d1, d2 and apply the closed form (table in [theory.md](theory.md#2-greeks-phase-2)).

**6. Design choices and rejected alternatives**
> - **Analytical** rather than finite differences (bump size, cost, accuracy) or automatic differentiation (extra machinery to explain). Finite differences are used in the tests as an independent check.
> - **One function per Greek, same signature as `price`**, rather than one function returning a dict/dataclass. Simpler API, 1:1 mapping to JSON keys and to C#; costs a few recomputations of d1/d2 (negligible here).
> - **Raw-derivative units** rather than market display units (per vol point, per day): unambiguous and directly comparable to finite differences; scaling is the caller's job (ADR-005).
> - **Raise at the kink** rather than return a convention like delta = 0.5: the derivative does not exist there, and a silent convention could mislead a hedging system.

**7. Error handling, validation and edge cases**
> Same validation and exceptions as `price`. Deterministic case: exact derivatives of the deterministic price off the kink (gamma = vega = 0; delta, theta, rho from the linear branch), `ValueError` at the kink (e.g. S = K at expiry). Near expiry ATM, gamma ~ 1/√T and theta ~ −1/√T become large but finite. Deep ITM/OTM: φ(d1) → 0 so gamma and vega → 0.

**8. Tests and what they prove**
> `test_greeks.py`: (a) **reference values** at S = K = 100, r = 5 %, σ = 20 %, T = 1 from an independent hand evaluation (relative 1e-6); (b) **central finite differences** of `price` for all five Greeks, calls and puts, on a 5-point grid (ATM, ITM, OTM with dividends, negative rate, high vol), relative 1e-5 / absolute 1e-6; (c) **call/put relations**: delta_call − delta_put = e^{−qT}, equal gamma and vega; signs; (d) **deterministic case**: exact values, finite differences, continuity with σ = 1e-6, and `ValueError` at the kink; (e) invalid inputs.
> The finite-difference test proves the formulas are the derivatives of *our* `price` with the documented sign and scaling; it would not catch an error shared by both (that is the role of the reference values).

**9. Performance and complexity**
> O(1) per Greek. Computing all five recomputes d1/d2 five times; not measured, irrelevant at this scale.

**10. Limitations and extensions**
> No second-order cross Greeks (vanna, volga, charm), no smile-consistent delta, no daily/business-day theta. Extension: an `all_greeks` function returning a dataclass to share d1/d2.

**11. Likely interview questions**

- **What does each Greek measure, and how does a trader use it for hedging?**
  > Delta: shares to hold to be locally hedged. Gamma: how fast delta moves, so how often to rebalance. Vega: exposure to implied volatility, hedged with other options. Theta: daily time decay, the price paid for long gamma. Rho: exposure to rates, usually small for short-dated equity options.
- **In which unit does your function return Vega and Theta, and why?**
  > Vega per unit of volatility (σ from 0.20 to 1.20) and theta per year of calendar time, as ∂V/∂t. These are the raw derivatives: unambiguous and directly testable against finite differences. Divide by 100 and by 365 for the usual desk units.
- **Why is theta usually negative, and when can it be positive?**
  > The time-value term −S e^{−qT}φ(d1)σ/(2√T) is always negative. A deep ITM European put (or a call with a high dividend yield) can have positive theta because the carry term r K e^{−rT} N(−d2) dominates.
- **How do you test analytical Greeks without another library?**
  > Central finite differences of the price function: O(h²) truncation, bumps chosen so that rounding error stays negligible, plus independent reference values.
- **Why does gamma take an `option_type` argument if it is the same for calls and puts?**
  > Uniform signature: every function can be called with the same inputs, which keeps the shared JSON runner and the C# port trivial.

**12. Trick question**
> *"What is the delta of an at-the-money call at expiry?"* It is undefined: the payoff has a kink at S = K, so the derivative does not exist. The function raises `ValueError` rather than returning 0.5. Just before expiry the delta is close to 0.5 but gamma explodes like 1/√T.

### Module `implied_vol`

**1. 30-second pitch**
> `implied_vol.py` inverts the Black-Scholes price: given a market price, it finds the volatility that reproduces it. It first checks that the price is inside the no-arbitrage bounds, then builds a bracket around the root and runs Newton-Raphson with the analytical vega, falling back to bisection whenever a Newton step would leave the bracket. It either returns a volatility accurate to 1e-10 or raises an explicit error.

**2. Purpose and place in the project**
> Converts option prices to the market's quoting unit, volatility. Uses `price` from `black_scholes.py` and `vega` from `greeks.py`; nothing depends on it yet (later: smile construction, calibration).

**3. Inputs, outputs and API**
> `implied_volatility(market_price, spot, strike, rate, dividend_yield, expiry, option_type, initial_guess=0.2, volatility_tolerance=1e-10, max_iterations=100) -> float`: same market inputs as `price`, without the volatility, plus solver settings. Returns σ as a decimal.
> `arbitrage_bounds(spot, strike, rate, dividend_yield, expiry, option_type) -> (lower, upper)`.
> `ImpliedVolatilityError(RuntimeError)` for solver failures. Only the volatility is returned (no diagnostics object), to keep the API minimal.

**4. Code structure and call flow**
> `implied_volatility` → `check_real_number` / `validate_market_inputs` / `_validate_solver_settings` → expiry check → `arbitrage_bounds` → `_find_bracket` (calls `price`) → loop calling `price` and `vega`. Module constants document the defaults: `DEFAULT_INITIAL_GUESS`, `DEFAULT_VOLATILITY_TOLERANCE`, `DEFAULT_MAX_ITERATIONS`, `INITIAL_UPPER_VOLATILITY`, `MAX_UPPER_VOLATILITY`.

**5. Algorithm**
> 1. Validate; reject expiry 0.
> 2. Reject prices at or outside (lower, upper).
> 3. Bracket: low = 0, high = 1, double high until price(high) ≥ target (give up above 1000).
> 4. σ = initial guess, or the bracket midpoint if the guess is outside.
> 5. Repeat: error = price(σ) − target; shrink the bracket with its sign; Newton candidate σ − error/vega; if vega is 0 or the candidate leaves the bracket, take the midpoint; stop when the step is ≤ tolerance.
> 6. After `max_iterations`, raise `ImpliedVolatilityError`.

**6. Design choices and rejected alternatives**
> - **Newton + bisection inside a bracket** (a "safeguarded Newton", like *Numerical Recipes*' `rtsafe`): quadratic convergence near the root, guaranteed progress elsewhere, never a negative volatility. Rejected: pure Newton (can diverge when vega is tiny), pure bisection (slow), Brent (robust but harder to explain), SciPy `brentq` (dependency hiding the core algorithm), Jäckel's "Let's Be Rational" (production-grade but too intricate to defend). See ADR-004.
> - **Stop on the volatility step, not on the price error**: a price tolerance depends on the price scale and is meaningless for tiny OTM prices.
> - **Raise on out-of-bounds prices** rather than return NaN or 0: the caller must know that the quote is arbitrageable or stale.
> - **Return a float only**: simplest API; an iteration count could be added for diagnostics.

**7. Error handling, validation and edge cases**
> `TypeError` for wrong types; `ValueError` for invalid inputs, expiry 0, and prices ≤ lower bound or ≥ upper bound (message gives the bound); `ImpliedVolatilityError` for no convergence within `max_iterations` or a volatility above the search limit. Vega ≈ 0 (deep ITM/OTM, very low σ) triggers bisection steps. Very deep OTM prices below the CDF's left-tail precision cannot be inverted reliably.

**8. Tests and what they prove**
> `test_implied_vol.py`: (a) **round-trip** σ → price → σ on 11 cases (ATM, ITM, OTM calls and puts, dividend yield, negative rate, σ from 5 % to 150 %, one-week expiry) to 1e-8 in volatility and price; (b) the same from **poor initial guesses** (1e-4, 3, 50), which exercises the bisection fallback; (c) the **textbook prices** 10.4506 / 5.5735 return 20 % within the 4-decimal rounding (≤ 2e-6); (d) **bounds**: exact values and `ValueError` below, at, and above them; (e) **errors**: expiry 0, invalid inputs and settings, forced non-convergence with `max_iterations=1`, a volatility above the search limit.
> Round-trips prove the solver inverts *our* pricer; correctness of the pricer itself comes from the Black-Scholes tests. Not proven: behaviour on very deep OTM prices, performance.

**9. Performance and complexity**
> Each iteration costs one price and one vega evaluation, O(1). The bracket search costs at most 11 price evaluations. The iteration count has not been measured in this phase (only bounded by `max_iterations`).

**10. Limitations and extensions**
> Scalar, one option at a time; left-tail precision limits deep OTM; no smile or surface construction. Extensions: better initial guess (Brenner-Subrahmanyam or the inflection point), `erfc` CDF, returning diagnostics, Jäckel's algorithm for production, vectorised inversion of a whole chain.

**11. Likely interview questions**

- **How do you compute implied volatility, and what can go wrong numerically?**
  > Newton-Raphson on price(σ) − market price with the analytical vega, inside a bracket with a bisection fallback. Without safeguards, Newton can jump to a negative or huge σ when vega is small (deep ITM/OTM, short expiry), and prices outside the arbitrage bounds have no solution at all.
- **Why does implied volatility have no closed form?**
  > σ appears inside the normal CDF, through d1 and d2, both in a numerator and a denominator; the equation cannot be inverted algebraically. Monotonicity in σ guarantees a unique solution, so a numerical root finder is enough.
- **What does your function do when the solver does not converge?**
  > It raises `ImpliedVolatilityError` with the last estimate and the bracket, never returns a silently wrong number. In practice the bracket makes this rare; the test forces it with `max_iterations=1`.
- **Why check the arbitrage bounds before solving?**
  > Because the price function maps σ ∈ (0, ∞) onto exactly (lower, upper); outside that interval no σ exists and the solver would loop or return nonsense. Checking first gives a clear error message.
- **Why is the tolerance on volatility and not on price?**
  > A price tolerance is scale-dependent: for a deep OTM option worth 1e-12, any σ would pass a 1e-10 price tolerance. The step size directly bounds the volatility error.
- **Why is the default initial guess safe even if it is bad?**
  > If it is outside the bracket the midpoint is used, and any Newton step that leaves the bracket is replaced by bisection, so convergence never depends on the guess.

**12. Trick question**
> *"A call trades below S e^{−qT} − K e^{−rT}. What implied volatility do you return?"* None: the price is below the no-arbitrage lower bound (buy the call, short the forward, lock in a profit), so no volatility can produce it. The function raises `ValueError` naming the bound.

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
