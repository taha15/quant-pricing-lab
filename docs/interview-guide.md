# Interview Guide

Material I need to explain any part of this project out loud, organised **module by module**.
The goal is to explain the **whole module**: what it is for, its API, how the code is organised, the algorithm when there is one, the design choices, error handling, tests and limits. The algorithm is one section among others, not the centre of the explanation.
Each module is filled in during the phase that implements it. Spoken answers should be short (30 to 90 seconds), precise, and linked to the code.

Status (v1.0.0): complete for every phase, with no TODO left. Each module has a 30-second pitch and a 2-minute walkthrough, and each phase has a list of pitfalls. The one-session final exam built on this guide is [oral-validation.md](oral-validation.md).

Rule: no numerical result is quoted unless it was measured or comes from a cited reference.

---

## Module template

Every module section below follows this structure. Sections that do not apply are marked *Not applicable* with a one-line reason, never silently dropped.

| # | Section | What it must contain |
|---|---------|----------------------|
| 1 | **30-second pitch** | What the module does and why it exists, in three or four spoken sentences. |
| 1b | **2-minute walkthrough** | The whole module in eight beats, in the order of the oral test: purpose, API, structure, algorithm, choices, errors, tests, limits. |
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

No pricing code in this phase. The "module" is the project design itself: the layout, the rules and the validation strategy that every later phase follows.

**1. 30-second pitch**
> Quant Pricing Lab is a pricing library built in phases, first in Python and then ported to C# with the same API. Its central idea is that no number is trusted because the code produced it. Every expected value comes from an independent reference: a textbook, a closed form or an independent integration. It is stored once in shared JSON files that both languages test against. Each phase delivers its code, its tests and its explanation together.

**1b. 2-minute walkthrough**
> *Purpose.* I wanted a portfolio project that shows the work of an IT quant: implementing models correctly, validating them, and porting them to a production language. Python is the research side and C# the production side.
> *Layout.* `python/quant_pricing` is the reference implementation, `csharp/` the port, `tests/shared` the JSON cases that both read, `docs/` the theory, the architecture with its decision log, and the interview material. `examples/` and `scripts/` hold runnable demonstrations, the cross-validation and the benchmarks.
> *API principles.* Pure functions on plain numbers, in the same argument order everywhere (spot, strike, rate, dividend yield, volatility, expiry, type), decimals and years, no hidden state, explicit seeds. This is what makes a port to C# mechanical.
> *Validation.* Three layers: independent references, invariants such as put-call parity, and convergence checks such as Monte Carlo against the closed form. Then the two languages are compared against each other, which catches porting bugs but not model errors.
> *Process.* Six phases, one at a time, each with exit criteria and an oral criterion: I must explain every module in 2 minutes without notes. Structural choices go in a decision log with the rejected alternatives.
> *Limits.* It is a learning library, not a production system: no market data, no calibration, no smile, single-curve rates.

**2. Purpose and place in the project**
> Phase 1 fixes the rules that all other phases follow: the repository layout, the API conventions, the validation strategy (ADR-001, ADR-002) and the working rules in `CLAUDE.md` (explainability first, tests mandatory, numbers from references only, no secrets).

**3. Inputs, outputs and API**
> API principles, applied from Phase 2 onwards: pure, stateless functions; the same positional order of market inputs in every pricer; rates, dividend yields and volatilities as decimals, time in years; flags as `"call"`/`"put"` and `"payer"`/`"receiver"` (enums in C#); randomness only through an explicit seed; results as plain floats, or as immutable records when there is an error estimate to report. The same API exists in Python and in C#, with names adapted to each language. See [architecture.md](architecture.md).

**4. Code structure and call flow**
> `python/` (package and `unittest` suites), `csharp/` (library, console test runner, benchmarks), `tests/shared/` (one JSON file per model family: inputs, expected outputs, tolerance, cited source), `scripts/` (cross-validation, Python benchmark), `examples/`, `docs/` (roadmap, theory, architecture with the decision log, benchmarks, interview guide, oral validation). Each folder has one responsibility; the only link between the two languages is the shared JSON files and the cross-validation script.

**5. Algorithm**
> Not applicable (no pricing code). In its place, the validation workflow: (1) take a reference value from a cited source, or derive it in closed form outside the code; (2) write it once in `tests/shared/*.json` with its tolerance and source; (3) the Python suite checks it; (4) the C# suite checks the same file; (5) `scripts/cross_validate.py` compares Python and C# case by case.

**6. Design choices and rejected alternatives**
> - **Two languages, same API** (ADR-001) rather than one language (shows only one stack) or two independent designs (no cross-validation possible).
> - **Shared JSON cases with cited sources** (ADR-002) rather than separate hard-coded tests per language (they drift apart) or comparing Python with C# only (an error present in both would go unnoticed).
> - **Phased delivery** with exit criteria rather than one big build: each phase is small enough to test, document and explain before the next one starts.
> - **Standard library only**: nothing to install, and no core algorithm hidden in a dependency.

**7. Error handling, validation and edge cases**
> The policy set here and applied everywhere: validate at the public API boundary, fail loudly with explicit messages, never return NaN silently (ADR-006; C# equivalent ADR-018). Edge cases (expiry 0, volatility 0, deep ITM/OTM, degenerate curves) are documented per model in [theory.md](theory.md).

**8. Tests and what they prove**
> The strategy can prove that each implementation matches independent references within stated tolerances, that model-free invariants hold, that the Monte Carlo estimators converge to the closed forms, and that the two languages agree. It cannot prove that a model fits real markets, accuracy outside the tested domain, or that the references themselves are free of error (which is why there are several kinds of reference for the same quantity).

**9. Performance and complexity**
> Not applicable (no code). Performance is measured once, in Phase 5, with a documented protocol.

**10. Limitations and extensions**
> The process relies on the owner's oral validation, which no test can automate. No CI is active yet (ADR-022). A production project would add CI, coverage, packaging and real market data.

**11. Likely interview questions**

- **Why did you build the same pricing library in both Python and C#?**
  > Python is where quants prototype, C# is common in production pricing systems. Doing both shows I can move a model from one to the other. The port is also an independent check of the Python code: two implementations that read the same reference cases and agree to 1e-14 rule out transcription errors.
- **How do you make sure your prices are correct?**
  > I compare them with values I did not produce: textbook examples, closed forms evaluated by hand, and an independent numerical integration for Hull-White. I check invariants such as parity and no-arbitrage bounds, and convergence, for example Monte Carlo within 4 standard errors of Black-Scholes. Then I compare Python and C#. Agreement between the languages alone would prove nothing about correctness.
- **How is the repository organised, and why that way?**
  > One folder per language, one shared folder of JSON cases that both read, scripts for the cross-language checks, and docs. The languages never import each other. They only meet through the JSON files and the comparison script, so each one can be tested on its own.

**12. Trick question**
> *"If both implementations pass the same JSON cases, why also compare them with each other?"* The JSON tolerances are set by the references. Hull's 2.07, for example, only allows a tolerance of 0.005. Two ports could both pass at that tolerance and still differ by 1e-3, which would reveal a porting bug. The direct comparison checks agreement at rounding level (≤ 1e-12), which is much tighter than the references allow.

### Pitfalls (Phase 1)
- Saying "the C# results match Python, so they are right". Agreement shows the port is faithful, not that the model is correct.
- Not knowing where a reference value comes from. Every shared case has a `source` field: know the three kinds (textbook, closed form, independent integration).
- Presenting the project as production-ready. It is a validated learning library; know its limits (no market data, no calibration, single curve).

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
`PYTHONPATH=python python3 -m unittest discover -s python/tests`

### Module `black_scholes`

**1. 30-second pitch**
> `black_scholes.py` prices a European call or put under Black-Scholes with a continuous dividend yield. It is one pure function, `price`, plus the shared building blocks that the Greeks and the implied-volatility solver reuse: input validation, the normal CDF built on `math.erf`, d1/d2 and the discount factors. It handles the degenerate cases explicitly (expiry 0, volatility 0) and is tested against textbook values, put-call parity and no-arbitrage bounds.

**1b. 2-minute walkthrough**
> *Purpose.* The foundation of the library: the European call/put price under Black-Scholes-Merton with a continuous dividend yield. The Greeks, the implied-volatility solver and the Monte Carlo tests all build on it.
> *API.* `price(spot, strike, rate, dividend_yield, volatility, expiry, option_type) -> float`: decimals, years, `"call"`/`"put"`. That argument order is reused everywhere in the package.
> *Structure.* One file in three blocks: validation helpers, building blocks (`norm_cdf` via `math.erf`, `norm_pdf`, `d1_d2`, discounted spot and strike, `is_deterministic`), then `price`. The other modules import the helpers, so every function uses the same d1, d2 and CDF.
> *Algorithm.* Validate, discount the spot and the strike. If σ√T = 0, return the discounted deterministic payoff. Otherwise compute d1 and d2 and combine with N.
> *Choices.* The CDF uses `math.erf`: one line, no SciPy. The functions are scalar and pure rather than vectorised. The type flag is an explicit string. The degenerate case has its own branch instead of relying on a division by zero.
> *Errors.* `TypeError` for a non-number (including `bool`). `ValueError` for NaN/∞, S or K ≤ 0, σ or T < 0, or an unknown type. Negative rates are allowed. Expiry 0 gives the intrinsic value.
> *Tests.* An independent hand evaluation (10.45058357 / 5.573526022), Hull's examples, put-call parity on a grid, the bounds, monotonicity in σ, the limits σ → 0 and T → 0, and invalid inputs. Shared JSON cases are checked in both languages.
> *Limits.* Constant volatility, so no smile. Continuous dividends only, European exercise only. The left tail loses relative precision with `erf`.

**2. Purpose and place in the project**
> It is the foundation of the library. `greeks.py` imports its helpers so that prices and sensitivities use exactly the same d1, d2 and CDF; `implied_vol.py` calls `price` inside its solver; the Phase 3 Monte Carlo is validated against it; the C# port (`BlackScholes.cs`) mirrors it.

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
> O(1) per call: one `log`, two `exp`, one `sqrt`, two `erf`. Measured in Phase 5 ([benchmarks.md](benchmarks.md)): about 2.3 µs per price in CPython and 0.28 µs in C#.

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

**1b. 2-minute walkthrough**
> *Purpose.* The five first-order sensitivities used for hedging, and the exact vega that the implied-volatility solver needs.
> *API.* `delta/gamma/vega/theta/rho` with exactly the signature of `price`. They return raw derivatives: vega per unit of volatility, theta = ∂V/∂t per year, rho per unit of rate. Display scaling (÷100, ÷365) is the caller's job.
> *Structure.* One public function per Greek, plus `_validate` and `_deterministic_in_the_money`. Each function reuses `d1_d2`, `norm_cdf` and `norm_pdf` from `black_scholes`.
> *Algorithm.* Validate. In the deterministic case, return the derivative of the linear payoff, or raise at the kink. Otherwise apply the closed form.
> *Choices.* Closed forms rather than finite differences (finite differences are only used in the tests) or automatic differentiation. One function per Greek, so the API maps 1:1 to the JSON cases and to C#. At the kink the function raises rather than returning a convention such as delta = 0.5.
> *Errors.* Same validation as `price`. `ValueError` at the kink, where the derivative does not exist. Gamma and theta grow large near expiry at the money but stay finite.
> *Tests.* Hand-evaluated references, central finite differences of `price` on a grid of calls and puts (relative tolerance 1e-5), call/put relations (Δ_call − Δ_put = e^{−qT}, equal gamma and vega), and the deterministic case. Finite differences would not catch an error that is in `price` itself; the reference values cover that case.
> *Limits.* No second-order cross Greeks (vanna, volga). d1 and d2 are recomputed for each Greek. No smile-consistent delta.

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

**1b. 2-minute walkthrough**
> *Purpose.* Turns a market price into the market's quoting unit, the implied volatility, by inverting `price`.
> *API.* `implied_volatility(market_price, spot, strike, rate, dividend_yield, expiry, option_type, initial_guess=0.2, volatility_tolerance=1e-10, max_iterations=100) -> float`. Also `arbitrage_bounds(...)` and the exception `ImpliedVolatilityError`.
> *Structure.* Validation, the expiry check, the bounds, `_find_bracket`, then the main loop, which calls `price` and `vega`. Named constants hold the defaults.
> *Algorithm.* Reject prices at or outside the no-arbitrage bounds. Bracket the root as [0, high], doubling high from 1 up to 1000. Run Newton steps with the analytical vega inside the bracket; whenever a step leaves the bracket, or vega is 0, take a bisection step instead. Stop when a step moves σ by at most 1e-10.
> *Choices.* A safeguarded Newton (like *Numerical Recipes*' `rtsafe`): quadratic convergence near the root and guaranteed progress elsewhere. Rejected: pure Newton, pure bisection, Brent, SciPy, Jäckel. The stopping rule is on the volatility step, not the price error, because a price tolerance depends on the price's scale.
> *Errors.* `ValueError` for expiry 0 and out-of-bounds prices (the message names the bound). `ImpliedVolatilityError` for non-convergence or a volatility above the search limit. It never returns a silently wrong number.
> *Tests.* Round trips σ → price → σ on 11 cases to 1e-8, starts from poor initial guesses (1e-4, 3, 50), the textbook prices giving back 20 %, the bounds, and forced failure paths.
> *Limits.* One option at a time. Very deep OTM prices are limited by the CDF tail. Only the volatility is returned, with no diagnostics.

**2. Purpose and place in the project**
> Converts option prices to the market's quoting unit, volatility. Uses `price` from `black_scholes.py` and `vega` from `greeks.py`; no other pricing module depends on it (natural future users: smile construction, calibration). Ported as `ImpliedVol.cs`.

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

### Pitfalls (Phase 2)
- Confusing N(d2) (the risk-neutral probability of exercise) with delta (e^{−qT}N(d1)).
- Quoting vega "per 1 %" or theta "per day": the library returns raw derivatives (vega per unit of volatility, theta per year). Know how to rescale.
- Saying that gamma or vega differ between a call and a put: they are equal, by parity.
- Claiming Newton always converges: it can diverge when vega is small, which is why it runs inside a bracket with a bisection fallback.
- Forgetting the no-arbitrage bounds check: outside the bounds there is no implied volatility at all.
- Saying the `erf` CDF is "exact everywhere": it loses relative precision below about −8 (the C# port uses `erfc`).

---

## Phase 3: Monte Carlo

How the module fits in:

```
black_scholes.py   validation, is_deterministic, price()
      ▲
      └──────────── monte_carlo.py   monte_carlo_price(), convergence_study()
                                     uses the validation helpers, the deterministic
                                     shortcut, and price() as the reference
```

Tests: `python/tests/test_monte_carlo.py` and `python/tests/test_shared_monte_carlo_cases.py` (shared cases in `tests/shared/monte_carlo_cases.json`). Example: `examples/monte_carlo_example.py`. Run from the repository root:
`PYTHONPATH=python python3 -m unittest discover -s python/tests`

### Module `monte_carlo`

**1. 30-second pitch**
> `monte_carlo.py` prices a European call or put by simulation under the same model as Black-Scholes. It samples the terminal spot directly from the exact solution of the GBM, one normal draw per path, averages the discounted payoffs, and returns not just a price but a `MonteCarloResult` with the standard error, a 95 % confidence interval and the path counts. Antithetic variates are an option, the seed is mandatory so every run is reproducible, and the tests check that the price is within 4 standard errors of the closed form and that the error falls like 1/√N.

**1b. 2-minute walkthrough**
> *Purpose.* Introduces simulation on a problem with a known answer, so the method itself is validated against Black-Scholes. Its result type and statistics are reused by the Hull-White Monte Carlo.
> *API.* `monte_carlo_price(market inputs, *, num_paths, seed, antithetic=False) -> MonteCarloResult`, with price, standard error, 95 % interval and path counts. The settings are keyword-only and the seed is mandatory. `convergence_study` returns one row per path count.
> *Structure.* Constants and frozen dataclasses, validation of the settings, then the building blocks (`payoff`, `simulate_samples`, `mean_and_standard_error`), then the public functions.
> *Algorithm.* Validate. In the deterministic case, return the closed form with SE 0. Create a private `random.Random(seed)`. For each sample, draw Z and set S_T = S·exp((r − q − σ²/2)T + σ√T Z); with antithetics, average the payoffs at Z and −Z. Compute the mean and the two-pass variance with `fsum`, discount, and build the interval as ±1.96 SE.
> *Choices.* Exact one-step simulation rather than Euler (no bias). A dataclass result, because a price without its error cannot be interpreted. A mandatory seed with a private generator. `num_paths` counts payoff evaluations, so plain and antithetic runs at the same N have the same cost.
> *Errors.* Same market validation as `price`. `TypeError` and `ValueError` on the settings (N ≥ 2; N even and ≥ 4 with antithetics). The antithetic SE is computed on the pair averages. Deep OTM can give price = SE = 0, which is documented.
> *Tests.* |MC − BS| ≤ 4 SE on 7 cases × 2 modes; SE ∝ 1/√N; variance ratio about 0.50; reproducibility; the global random state untouched; edge cases. They do not prove the generator's quality or accuracy for rare events.
> *Limits.* Path-independent payoffs only, slow scalar Python. Extensions: control variates, QMC, importance sampling.

**2. Purpose and place in the project**
> It introduces the simulation method on a problem whose answer is known, so the method itself can be validated: Black-Scholes is the reference. It depends on `black_scholes.py` only (validation helpers, `is_deterministic`, and `price` for the deterministic case and as the convergence reference). Its result type, statistics and settings validation are reused by the Hull-White Monte Carlo of Phase 4 (`hull_white.monte_carlo_swaption_price`); the engine is the starting point for path-dependent products, and it is ported to C# as `MonteCarlo.cs`.

**3. Inputs, outputs and API**
> `monte_carlo_price(spot, strike, rate, dividend_yield, volatility, expiry, option_type, *, num_paths, seed, antithetic=False) -> MonteCarloResult`.
> The first seven arguments are exactly those of `price` (same units: decimals, years, `"call"`/`"put"`). The settings are **keyword-only**, so a call site always reads `num_paths=100_000, seed=42`. `num_paths` counts simulated terminal spots, i.e. payoff evaluations, in both modes; with antithetic variates it must be even.
> `MonteCarloResult` is a frozen dataclass: `price`, `standard_error`, `confidence_interval` (a `(lower, upper)` tuple), `num_paths`, `num_samples` (N or N/2: the number of independent samples behind the standard error) and `antithetic`.
> `convergence_study(..., *, path_counts, seed, antithetic=False) -> list[ConvergenceRow]`: one run per path count; each `ConvergenceRow` holds the MC price, its SE, the Black-Scholes price, the signed error, the error in units of SE and whether the reference is in the 95 % interval.
> There is no `num_steps` argument: a European payoff needs one exact step (see section 6).

**4. Code structure and call flow**
> One file, four blocks. (1) Constants and result types: `Z_95`, `MIN_PATHS`, `MIN_PATHS_ANTITHETIC`, `MonteCarloResult`, `ConvergenceRow`. (2) Validation: `check_integer`, `validate_simulation_settings` (market inputs reuse the helpers of `black_scholes.py`). (3) Building blocks: `payoff`, `mean_and_standard_error`, `simulate_samples`. (4) Public API: `monte_carlo_price`, `convergence_study`.
> Call flow: `monte_carlo_price` → `validate_market_inputs` / `validate_volatility` / `validate_simulation_settings` → `is_deterministic`? → `black_scholes.price` (SE 0), otherwise `random.Random(seed)` → `simulate_samples` (→ `payoff`) → `mean_and_standard_error` → discount → interval. `convergence_study` → `black_scholes.price` once, then `monte_carlo_price` per path count.
> Dependencies, all standard library: `math` (exp, sqrt, fsum), `random` (Mersenne Twister generator and normal sampler: a building block, not the pricing algorithm), `dataclasses` (result types).

**5. Algorithm**
> 1. Validate market inputs and settings.
> 2. n = N/2 with antithetic variates, else n = N.
> 3. If σ√T = 0: return the exact deterministic price, SE 0, one-point interval (no draws).
> 4. Generator = `random.Random(seed)`; drift = (r − q − σ²/2)T, diffusion = σ√T.
> 5. For each of n samples: Z = `normalvariate(0, 1)`; S_T = S·exp(drift + diffusion·Z); sample = payoff(S_T), or with antithetics ½[payoff(S_T(Z)) + payoff(S_T(−Z))].
> 6. Mean, unbiased sample variance (second pass), SE = s/√n.
> 7. Price = e^{−rT}·mean, SE = e^{−rT}·SE, interval = price ± 1.959964·SE.

**6. Design choices and rejected alternatives**
> - **Exact one-step simulation, not Euler.** The GBM has a closed-form solution, so sampling S_T directly is exact: the only error is statistical. Euler would add a discretisation bias, a time-step parameter to justify, and N×steps draws; it is only needed when no exact solution exists. (ADR-008)
> - **Result dataclass rather than a float or a tuple.** A Monte Carlo price without its error is not interpretable; a frozen dataclass names each field, is immutable, compares by value (used by the reproducibility test) and maps to a C# record. A tuple would rely on positional order; a dict has no fixed schema. (ADR-009)
> - **Mandatory integer seed and a private `random.Random`.** Same inputs, same output; no hidden dependency on the global `random` state. Rejected: optional seed (silently non-reproducible runs), `random.seed()` on the global module (side effects on other code), passing a generator object (more flexible, but a second way to do the same thing). (ADR-010)
> - **`normalvariate` rather than `gauss`** (which caches the second Box-Muller draw) or a hand-written Box-Muller.
> - **Antithetic variates as an option, not control variates or quasi-Monte Carlo**: two lines of code, no parameter to estimate, and the standard error stays valid as long as it is computed on pair averages. Control variates and QMC are documented extensions (theory section 4).
> - **`num_paths` counts payoff evaluations in both modes**, so "plain vs antithetic at the same N" is a fair, same-cost comparison.
> - **Scalar loop and a list of samples** rather than NumPy: no dependency, every step readable; speed is measured in Phase 5 ([benchmarks.md](benchmarks.md)).
> - **Deterministic shortcut through `black_scholes.price`** rather than simulating constant paths: exact, consistent with `price` to the last bit, and no random draws wasted.

**7. Error handling, validation and edge cases**
> - Market inputs: exactly the rules of `price` (`TypeError` for non-numbers including `bool`; `ValueError` for NaN/∞, S ≤ 0, K ≤ 0, σ < 0, T < 0, unknown option type), through the same shared helpers.
> - Settings: `num_paths` and `seed` must be `int` (not `bool`, not `float`) → `TypeError`; `antithetic` must be a `bool` → `TypeError`; `num_paths < 2`, or with antithetics `< 4` or odd → `ValueError`. Settings are validated even in the deterministic case.
> - Expiry 0 or volatility 0: exact price, SE 0, interval [price, price].
> - Antithetic standard error: computed on the N/2 pair averages, which are independent; using the N correlated payoffs would give a wrong (too small) error.
> - Variance computed in two passes with `math.fsum`, avoiding the cancellation of E[X²] − E[X]² for deep ITM options.
> - Deep OTM: if no path finishes in the money, price and SE are both 0 while the true price is positive; documented and tested as a limit, not hidden.

**8. Tests and what they prove**
> `test_monte_carlo.py` (24 test methods, grids run as sub-tests):
> (a) **Convergence to Black-Scholes** on a 7-case grid (ATM call/put, Hull's examples incl. dividend yield, OTM call and put), plain and antithetic, 100 000 paths, seed 42: |MC − BS| ≤ 4 SE. Why 4 and not 1.96: at 1.96 a correct code misses one run in twenty, so 14 checks would make the test depend on the seed; at 4 a miss has probability about 6e-5 and signals a bug. Plus a check that the SE is below 1 % of the price, so the test cannot pass only because the error bar is huge.
> (b) **Standard error**: interval = price ± Z_95·SE; Z_95 equals `NormalDist().inv_cdf(0.975)`; SE·√N within 10 % of its value at N = 256 000 for N from 4 000 (the 1/√N law); mean and SE of the sample 1, 2, 3, 4 against a hand computation.
> (c) **Antithetic variance reduction**: variance ratio < 0.75 on the ATM call (measured about 0.50), and antithetic SE below plain SE on the whole grid (guaranteed for monotone payoffs).
> (d) **Reproducibility**: same seed → identical `MonteCarloResult`; different seed → different price; the global `random` state is untouched; `convergence_study` rows equal single runs.
> (e) **Edge cases**: expiry 0 (intrinsic, SE 0), volatility 0 (discounted forward payoff), continuity at σ = 1e-6, minimum path counts, deep OTM with no ITM path.
> (f) **Invalid inputs**: market inputs, settings types and values, keyword-only settings, invalid `path_counts`.
> `test_shared_monte_carlo_cases.py` (2 test methods): file format, and 5 shared JSON cases with analytical references and a `standard_errors` tolerance.
> They do **not** prove: that the generator is statistically perfect (we rely on Mersenne Twister), that the 4-SE rule holds for every seed (only for the fixed ones; a property, not a proof), accuracy for rare events, or anything about path-dependent products.

**9. Performance and complexity**
> Time O(N) payoff evaluations (one `exp` and one draw each; antithetics: N/2 draws and N exps), memory O(n) for the list of samples. Measured on the reference call with 100 000 paths: about 0.10 s plain and 0.07 s antithetic (AMD EPYC, Python 3.12; antithetics are faster because they make half as many normal draws). Accuracy costs quadratically: dividing the SE by 10 needs 100× the paths. Whole test suite: about 3 s.

**10. Limitations and extensions**
> European, path-independent payoffs only; constant parameters; slow scalar Python; the CLT-based interval is unreliable for small N or rare events; reproducibility is per Python version and not across languages. Extensions: control variates (discounted S_T or a similar option), quasi-Monte Carlo (Sobol) with randomisation, importance sampling for deep OTM, time stepping for path-dependent payoffs (Asian, barrier), NumPy vectorisation and batching (O(batch) memory with streaming variance), Greeks by pathwise derivatives or likelihood ratio.

**11. Likely interview questions**

- **How do you measure the accuracy of a Monte Carlo price?**
  > With the standard error: sample standard deviation of the independent samples divided by √n, discounted. By the CLT the estimate is approximately normal around the true price, so price ± 1.96 SE is a 95 % confidence interval. On the reference call, 100 000 paths give SE ≈ 0.046 on a price of 10.45.
- **What are antithetic variates, and why do they reduce variance?**
  > Use each draw Z twice, as Z and −Z, and average the two payoffs. The pair average has variance ½[Var f + Cov(f(Z), f(−Z))]; for a monotone payoff like a call the covariance is negative, so it beats two independent draws. Measured here: variance ratio about 0.50 on the ATM call.
- **When do antithetic variates not help?**
  > When the payoff is symmetric in Z (an even function, e.g. close to a straddle at the money): the covariance is positive and the variance increases. They also help little when most paths pay zero (deep OTM: measured ratio about 0.8 on the OTM put of Hull's example).
- **How do you compute the standard error with antithetic variates?**
  > On the N/2 pair averages, which are independent. The two paths of a pair are not independent, so treating the N payoffs as N samples would give a wrong error.
- **Why don't you use Euler time steps?**
  > The GBM has an exact solution, so one exact step gives exact samples of S_T for a European payoff. Euler would only add bias and cost; I would need it for path-dependent payoffs or models without a closed-form solution.
- **What is the −σ²/2 in the exponent?**
  > The Itô correction: E[exp(σ√T Z)] = e^{σ²T/2}, so subtracting σ²T/2 makes E[S_T] = S e^{(r−q)T}, the forward. Forgetting it biases every price up, and the 4-SE test would catch it.
- **How do you make your Monte Carlo tests deterministic, and is that enough?**
  > The seed is a mandatory argument and each run has its own `random.Random(seed)`, so results are bit-for-bit reproducible. That alone is not enough: a test that passes for one hand-picked seed proves little, so the tolerance is statistical (4 SE, miss probability about 6e-5), and the same seeds are used across the whole grid rather than tuned per case.
- **Why is the seed required and keyword-only?**
  > A Monte Carlo price that changes on every call is hard to debug and impossible to test; making the seed mandatory turns non-reproducibility into an error. Keyword-only so that `100_000, 42` can never be swapped by position.
- **Why return a dataclass and not just the price?**
  > The price alone is not interpretable without its error. The dataclass names the fields, is immutable, compares by value, and maps directly to a C# record.
- **When would you use Monte Carlo instead of a closed form or a PDE?**
  > When there is no closed form and the dimension is high: path-dependent products, many underlyings, stochastic volatility. The MC error rate 1/√N does not depend on the dimension, whereas PDE grids explode with it. For a single European option the closed form wins.
- **How many paths do you need for an error of 0.01 on the reference call?**
  > SE·√N ≈ 14.7 measured (plain), so N ≈ (14.7 / 0.01)² ≈ 2.2 million paths for SE = 0.01; about half with antithetics (SE·√N ≈ 10.4 → about 1.1 million).

**12. Trick question**
> *"Your 95 % interval did not contain the Black-Scholes price at 1 000 and 4 000 paths. Is the code wrong?"* No: a 95 % interval misses the true value in about one run out of twenty by construction, and in the convergence table the rows share their first draws, so one unlucky start shows on several rows. Measured: the error is about 2 SE at N = 1 000 and 4 000, then 0.12 SE at 256 000. A bug would show as an error that stays many SE away as N grows (e.g. a missing Itô term gives a fixed bias).

### Pitfalls (Phase 3)
- Computing the antithetic standard error on the N correlated payoffs instead of the N/2 pair averages (this understates the error).
- Forgetting the Itô correction −σ²/2 (every price is biased upwards).
- Reading a 95 % interval miss as a bug: it happens once in twenty runs by construction.
- Claiming antithetics always help: not for payoffs that are symmetric in Z.
- Saying Euler is "needed": the GBM has an exact solution, and the payoff is path-independent.
- Comparing Python and C# Monte Carlo prices directly: the generators differ, so only statistical agreement is meaningful.

---

## Phase 4: Interest rates

How the modules fit in:

```
yield_curve.py   YieldCurve: DF(t), zero, forward rates
      ▲
      ├──────── swaption.py     schedule, annuity, forward swap rate,
      │                         black_formula, black_swaption_price
      │              ▲
      └──────── hull_white.py   HullWhiteModel, bonds, bond options,
                                Jamshidian swaption, exact Monte Carlo
                                (also reuses monte_carlo.py: result type, statistics)
```

The planned names `rates/curve`, `rates/swaption_black`, `rates/hull_white` became the flat modules `yield_curve`, `swaption`, `hull_white` (ADR-012). Tests: `python/tests/test_yield_curve.py`, `test_swaption.py`, `test_hull_white.py`, `test_shared_rates_cases.py` (shared cases in `tests/shared/rates_cases.json`). Example: `examples/rates_example.py`. Run from the repository root:
`PYTHONPATH=python python3 -m unittest discover -s python/tests` (130 tests, of which 63 are new in Phase 4).

### Module `yield_curve` (planned as `rates/curve`)

**1. 30-second pitch**
> `yield_curve.py` turns a handful of pillar discount factors, or zero rates, into a function of time: discount factor, zero rate, forward rate at any date. It is an immutable `YieldCurve` object, validated once at construction, that interpolates linearly in the log of the discount factor, which means the instantaneous forward rate is constant between pillars, and extrapolates with a flat forward. Every rates function in the lab takes it as input.

**1b. 2-minute walkthrough**
> *Purpose.* Gives discount factors at any date to the swaption pricer and to Hull-White. It is the only market input of the rates modules.
> *API.* `YieldCurve(tenors, discount_factors)` or `YieldCurve.from_zero_rates(...)` (continuous compounding). Methods: `discount_factor`, `zero_rate`, `forward_rate` (simple compounding) and `instantaneous_forward_rate`, all with t in years.
> *Structure.* Validation helpers and an immutable class. It stores the times and ln DF as tuples with the pillar (0, 1) prepended. Private helpers `_segment` (`bisect_right`), `_segment_forward` and `_log_discount_factor` serve every public method.
> *Algorithm.* Find the segment, compute its constant forward f_i, and set ln DF(t) = ln DF_i − f_i (t − t_i). The same line extrapolates after the last pillar with a flat forward.
> *Choices.* Log-linear on DF: positive DFs, local, readable forwards. Rejected: linear on zero rates (sawtooth forwards), linear on DF, splines, monotone convex. A class rather than functions on lists, so the pillars are validated once. No bootstrapping.
> *Errors.* `TypeError` and `ValueError` at construction: lengths, increasing tenors, DF > 0, finite values. Queries require t ≥ 0. `zero_rate(0)` returns its limit. Negative rates are allowed.
> *Tests.* Pillars returned exactly; interpolation equal to DF_i^{1−w} DF_{i+1}^w; constant forwards per segment; flat-forward extrapolation; a single pillar gives a flat curve; invalid inputs; shared cases checked against closed forms.
> *Limits.* Single curve, no day counts, forwards discontinuous at pillars, no bucketed risk.

**2. Purpose and place in the project**
> Swaptions need discount factors at every payment date, and Hull-White needs today's curve P(0, T) to fit. Both call `curve.discount_factor(t)`. It depends only on `black_scholes.check_real_number` (shared validation) and the standard library. It does not build the curve from market instruments (no bootstrapping): the pillars are inputs, and "the curve reprices its inputs" means the pillar values come back exactly.

**3. Inputs, outputs and API**
> `YieldCurve(tenors, discount_factors)` or `YieldCurve.from_zero_rates(tenors, zero_rates)` with DF = exp(−z T). Tenors in years, > 0, strictly increasing; DF > 0 (negative rates allowed).
> Methods: `discount_factor(t)`, `zero_rate(t)` (continuously compounded), `forward_rate(start, end)` (simply compounded, (DF(s)/DF(e) − 1)/(e − s)), `instantaneous_forward_rate(t)`. All take t ≥ 0 in years; no day count, no calendar.
> Attributes `tenors`, `discount_factors` are tuples (read-only in practice).

**4. Code structure and call flow**
> One file: `_as_float_list` and `check_time` (validation), the class with the two constructors, three private helpers and four public methods.
> Call flow: `discount_factor(t)` → `check_time` → `_log_discount_factor(t)` → `_segment(t)` (binary search with `bisect_right`, capped at the last segment) → `_segment_forward(i)` → ln DF_i − f_i (t − t_i) → `exp`. `zero_rate`, `instantaneous_forward_rate` and `forward_rate` use the same helpers.
> Dependencies: `math`, `bisect` (binary search); `check_real_number` from `black_scholes`.

**5. Algorithm**
> 1. Construction: validate, prepend the pillar (0, DF = 1), store times and ln DF as tuples.
> 2. Query at t: find the segment i with t_i ≤ t < t_{i+1} (last segment if t is beyond the last pillar).
> 3. f_i = (ln DF_i − ln DF_{i+1}) / (t_{i+1} − t_i).
> 4. ln DF(t) = ln DF_i − f_i (t − t_i); DF = exp of that. The same line extrapolates after the last pillar.

**6. Design choices and rejected alternatives**
> - **Log-linear on DF** (ADR-013): reprices the pillars, DF always positive, piecewise-constant forwards that you can read in a table, local (a pillar only moves its two segments). Rejected: linear on zero rates (sawtooth forwards), linear on DF (negative forwards), cubic splines (non-local, overshoot, harder to explain), monotone convex (better but a long algorithm).
> - **Immutable object rather than functions on two lists**: validation once, no inconsistent lists passed around, a clear type to check in the other modules (`validate_curve`).
> - **Flat-forward extrapolation**: the same formula as interpolation, so no special case; with one pillar the curve is flat.
> - **Store ln DF, not DF**: the interpolated quantity is computed once.
> - **No bootstrapping**: out of the phase's scope (pricing swaptions on a given curve).

**7. Error handling, validation and edge cases**
> - Construction: `TypeError` if `tenors`/`discount_factors` are not lists or tuples, or contain non-numbers (including `bool`); `ValueError` for empty or different lengths, tenor ≤ 0, tenors not strictly increasing, DF ≤ 0, NaN/∞.
> - Queries: `ValueError` for t < 0; `forward_rate` also needs end > start.
> - t = 0: DF = 1; `zero_rate(0)` returns the limit (first segment's forward) instead of 0/0.
> - Negative rates: accepted (DF > 1); negative forwards on a segment are accepted too.
> - At a pillar the instantaneous forward jumps; the right-hand value is returned (documented).

**8. Tests and what they prove**
> `test_yield_curve.py` (16 tests): (a) **repricing**: DF and zero rates exact at the pillars, DF(0) = 1, both constructors agree; (b) **interpolation**: DF between pillars equals the hand-computed DF_i^{1−w} DF_{i+1}^w, forwards constant on a segment, first segment starts from today; (c) **monotonicity**: DF decreasing on a fine grid with positive rates; negative rates allowed; (d) **extrapolation**: flat forward after the last pillar, single pillar = flat curve; (e) **forward rates**: definition and consistency with zero rates; (f) **invalid inputs**.
> Shared cases (5 in `rates_cases.json`): closed forms such as exp(−0.0485) for DF(1.5).
> They do **not** prove that log-linear is a good choice for risk (smoothness), nor anything about bootstrapping or day counts, which do not exist here.

**9. Performance and complexity**
> Construction O(n); each query O(log n) (binary search) plus one `exp`. Negligible next to the pricers: the whole test file runs in a few milliseconds.

**10. Limitations and extensions**
> Single curve; no day count or calendar; forwards discontinuous at pillars; no bootstrapping and no bucketed risk. Extensions: bootstrapping from deposits and swaps, OIS discounting with a separate projection curve, monotone-convex interpolation, curve sensitivities (bump-and-reprice per pillar).

**11. Likely interview questions**

- **What is the difference between a zero rate, a forward rate and a discount factor?**
  > DF(t) is the price today of 1 paid at t. The zero rate is the constant rate that gives this price, DF = e^{−z t}. A forward rate is the rate you can lock in today for a future period, implied by the ratio DF(s)/DF(e).
- **Why interpolate the log of the discount factor?**
  > Because linear ln DF means a constant instantaneous forward on each segment: simple, positive DFs, and the forwards can be read directly. It is local and reprices the pillars.
- **What happens beyond the last pillar?**
  > The last segment's forward is kept constant, so DF keeps decaying exponentially. It is an assumption, not market information.
- **Why is the curve a class and not a function?**
  > The pillars are validated once and stored immutably; every pricer receives one object, and its type can be checked. A function on two lists would revalidate at each call and allow mismatched lists.
- **Can your curve have negative rates?**
  > Yes: DF > 1 is accepted; only DF ≤ 0 is rejected because the log must exist.
- **How do you find the segment, and why not a loop?**
  > `bisect_right` on the sorted pillar times: O(log n), standard library, and it handles the "pillar belongs to the segment on its right" convention.

**12. Trick question**
> *"Your curve is exact at the pillars. Does that mean it reprices the swaps it was built from?"* Not necessarily: here the pillars **are** the inputs (discount factors), so repricing is trivially exact. A curve bootstrapped from swaps reprices them only if the interpolation used during the bootstrap is the one used afterwards, because a swap depends on DFs between pillars. Changing the interpolation after bootstrapping would silently misprice the input swaps.

### Module `swaption` (planned as `rates/swaption_black`)

**1. 30-second pitch**
> `swaption.py` prices a European payer or receiver swaption with Black's formula on the forward swap rate. It builds the fixed-leg schedule, computes the annuity (the sum of discounted accrual fractions), the forward swap rate (floating leg value over annuity), and applies Black-76: a payer is a call on the swap rate, a receiver a put, both multiplied by the annuity. It is checked against Hull's textbook example and payer-receiver parity.

**1b. 2-minute walkthrough**
> *Purpose.* The market-standard pricer for European swaptions. It also provides the swap building blocks (schedule, accruals, annuity, Black-76) that Hull-White reuses.
> *API.* `black_swaption_price(curve, expiry, swap_tenor, strike, volatility, swaption_type, payments_per_year=1, notional=1.0)`. The volatility is lognormal and the type is `"payer"` or `"receiver"`. The building blocks are public: `fixed_leg_schedule`, `annuity`, `forward_swap_rate`, `black_formula`.
> *Structure.* Constants, then validation, then the swap building blocks, then Black. The flow is: validate, compute the annuity (schedule, accruals, discount factors, `fsum`), compute the forward swap rate, apply `black_formula` (a call for a payer, a put for a receiver), and multiply by the annuity and the notional.
> *Algorithm.* A = Σ τ_i DF(T_i). S = (DF(T_0) − DF(T_n)) / A. The payer is A[S N(d1) − K N(d2)].
> *Choices.* Black under the annuity measure, which is the market convention: S is a martingale when A is the numeraire. `black_formula` on a forward is separate from Black-Scholes. Equal periods only. Rejected for now: Bachelier, shifted lognormal, SABR.
> *Errors.* S ≤ 0 or K ≤ 0 raise `ValueError` (the lognormal model is undefined there; tested with a negative-rate curve). A fractional number of periods is rejected (tolerance 1e-9). σ = 0 gives the intrinsic value.
> *Tests.* Hull's example (6.0909 %, 2.0710 vs 2.07); the forward swap rate on a flat curve against its closed form; payer − receiver = A(S − K); the limits; Black-76 equal to Black-Scholes on a forward; invalid inputs.
> *Limits.* One flat volatility (no smile or cube), lognormal only, single curve, no day count.

**2. Purpose and place in the project**
> The market-standard pricer for European swaptions and the first rates product of the lab. It depends on `yield_curve` (discount factors) and `black_scholes` (`norm_cdf`, validation). `hull_white.py` reuses its schedule, accruals, validation and `black_formula` (for zero-coupon bond options), and compares its zero-volatility limit to `black_swaption_price` with σ = 0.

**3. Inputs, outputs and API**
> `black_swaption_price(curve, expiry, swap_tenor, strike, volatility, swaption_type, payments_per_year=1, notional=1.0) -> float`.
> `expiry` = option expiry = swap start (years); `swap_tenor` in years; `strike` the fixed rate (decimal); `volatility` the lognormal Black volatility; `swaption_type` `"payer"` (right to pay fixed) or `"receiver"` (constants `PAYER`, `RECEIVER`); `payments_per_year` the fixed-leg frequency; price per `notional`.
> Building blocks, also public: `fixed_leg_schedule(expiry, swap_tenor, payments_per_year)`, `annuity(curve, ...)`, `forward_swap_rate(curve, ...)`, `black_formula(forward, strike, volatility, expiry, option_type)` (undiscounted).

**4. Code structure and call flow**
> One file, four blocks: constants (`PAYER`, `RECEIVER`, `WHOLE_NUMBER_TOLERANCE`); validation (`validate_curve`, `validate_swap_terms`, `validate_swaption_type`); swap building blocks (`fixed_leg_schedule`, `accrual_fractions`, `annuity`, `forward_swap_rate`); Black (`black_formula`, `black_swaption_price`).
> Call flow: `black_swaption_price` → `validate_swaption_type`, notional check → `annuity` (→ `validate_curve` → `fixed_leg_schedule` → `validate_swap_terms` → `accrual_fractions` → `curve.discount_factor`) → `forward_swap_rate` → `black_formula` (call for payer, put for receiver) → × annuity × notional.
> Dependencies: `math`; `norm_cdf`, `CALL`, `PUT`, `check_real_number` from `black_scholes`; `YieldCurve`, `check_time` from `yield_curve`.

**5. Algorithm**
> 1. Schedule T_i = T_0 + i/m, i = 1..n, last date = T_0 + tenor exactly; τ_i = T_i − T_{i−1}.
> 2. A = Σ τ_i DF(T_i) (exact sum with `fsum`).
> 3. S = (DF(T_0) − DF(T_n)) / A.
> 4. d1 = (ln(S/K) + σ²T_0/2)/(σ√T_0), d2 = d1 − σ√T_0; payer = A[S Φ(d1) − K Φ(d2)], receiver = A[K Φ(−d2) − S Φ(−d1)]; intrinsic value if σ√T_0 = 0.
> 5. × notional.

**6. Design choices and rejected alternatives**
> - **Black on the swap rate under the annuity measure**: the market convention and the roadmap's requirement. Rejected for now: Bachelier (normal model, the EUR market quote today, handles negative rates; a one-function extension), shifted lognormal, SABR (smile).
> - **A separate `black_formula(F, K, σ, T)`** rather than calling `black_scholes.price` with a fake spot: the swaption is an option on a forward, and the same function prices Hull-White bond options. Its agreement with Black-Scholes when F = S e^{(r−q)T} is tested.
> - **Building blocks public**: annuity and swap rate are useful on their own (and printed in the example), and Hull-White reuses them.
> - **Positional arguments in market order, flags as strings** (`"payer"`/`"receiver"`), consistent with `"call"`/`"put"` in Phase 2.
> - **Equal periods only** (whole number of periods): no stub logic to explain or test.

**7. Error handling, validation and edge cases**
> - `TypeError`: curve not a `YieldCurve`; non-numeric inputs; `payments_per_year` not an `int` (or a `bool`).
> - `ValueError`: expiry < 0, swap_tenor ≤ 0, payments_per_year < 1, tenor × frequency not a whole number (tolerance 1e-9 for binary rounding such as 0.3 × 10), unknown swaption type, notional ≤ 0, strike ≤ 0, volatility < 0, and a forward swap rate ≤ 0 (lognormal model undefined; tested with a negative-rate curve).
> - σ = 0 or expiry 0: intrinsic value A·max(±(S − K), 0), continuous with σ = 1e-8.
> - Very large σ: payer → A·S, receiver → A·K (tested).

**8. Tests and what they prove**
> `test_swaption.py` (16 tests): (a) **schedule and annuity**: dates, accruals, annuity as a sum of discounted accruals; (b) **forward swap rate**: on a flat continuous 6 % curve it equals m(e^{0.06/m} − 1), the rate with the fixed leg's compounding (closed form), and the forward swap at S has zero value; (c) **cited reference**: Hull's example (flat 6 %, 5y into 3y semi-annual, K = 6.2 %, σ = 20 %, notional 100): S = 6.0909 % and value 2.07, the code gives 2.0710; (d) **parity** payer − receiver = A(S − K) on a grid, ATM payer = receiver; (e) **limits**: zero volatility/expiry, small σ continuity, large σ, linearity in notional, monotonicity in σ and K; (f) **Black formula vs Black-Scholes**; (g) **invalid inputs**, including a negative forward swap rate.
> Shared cases: forward swap rate on the flat curve (closed form) and Hull's example (tolerance 0.005, the rounding of 2.07).
> They do **not** prove that 20 % is the right volatility, anything about the smile, or correctness of conventions not implemented (day counts, spot lag, cash settlement).

**9. Performance and complexity**
> O(n) in the number of fixed payments (n discount factors, each O(log pillars)). Measured: about 34 µs for a 5y×5y semi-annual swaption (AMD EPYC, Python 3.12).

**10. Limitations and extensions**
> Lognormal only (fails for S ≤ 0), one flat volatility (no smile/cube), single curve, no day count or calendar, equal periods, physical settlement. Extensions: Bachelier and shifted-lognormal formulas, implied volatility for swaptions (reuse the Phase 2 solver idea), SABR smile, multi-curve, Greeks (delta to the swap rate, vega).

**11. Likely interview questions**

- **Why is a European swaption priced with Black's formula, and what is the role of the annuity?**
  > At expiry a payer swaption pays A(T_0)·max(S(T_0) − K, 0). Using the annuity as numeraire, the forward swap rate (a traded quantity over the annuity) is a martingale, so the price is A(0)·E^A[max(S − K, 0)]. If S is lognormal under that measure, the expectation is Black's call formula. The annuity converts swap-rate points into money and replaces the discount factor.
- **Is a payer swaption a call or a put?**
  > A call on the swap rate (you gain when rates rise), equivalently a put on a coupon bond with strike par. Hull-White uses the second view.
- **What is payer-receiver parity?**
  > Payer − receiver = A(S − K), the value of the forward payer swap: long a payer and short a receiver with the same strike is the swap itself. ATM, they are equal.
- **Why did you write `black_formula` instead of reusing `price` from Black-Scholes?**
  > The underlying is a forward, not a spot with a dividend yield; Black-76 on F is the natural object, it is three lines, and it also serves the Hull-White bond option. A test checks it equals Black-Scholes when F is the forward of a spot.
- **What breaks with negative rates?**
  > The lognormal model needs S > 0 and K > 0: ln(S/K) does not exist otherwise. The code raises `ValueError`. The fixes are Bachelier (normal) or a shifted lognormal.
- **Why is the swap rate floating leg / annuity?**
  > In a single-curve world a floating leg paying the forward rate on each period is worth DF(T_0) − DF(T_n) (borrow 1 at T_0, repay at T_n). S is the fixed rate that makes the fixed leg, S·A, equal to it.

**12. Trick question**
> *"Your Black swaption price uses DF(T_0) nowhere outside the swap rate. Where is the discounting?"* Inside the annuity: A(0) = Σ τ_i DF(T_i) is today's price of the numeraire. Multiplying the undiscounted Black value by A is the discounting; multiplying additionally by DF(T_0) would discount twice.

### Module `hull_white` (planned as `rates/hull_white`)

**1. 30-second pitch**
> `hull_white.py` implements the Hull-White one-factor short-rate model fitted exactly to today's curve. With a mean reversion a and a normal volatility σ, it gives zero-coupon bond prices at any future date and state, closed-form options on zero-coupon bonds, and European swaptions by Jamshidian's decomposition: find the one state where the strike coupon bond is worth par, and the swaption becomes a sum of bond options. A Monte Carlo pricer that samples the state and the discount factor exactly at expiry validates the closed form. Bermudans are deliberately deferred.

**1b. 2-minute walkthrough**
> *Purpose.* The first term-structure model of the lab. It prices bonds, bond options and European swaptions consistently from the curve and two parameters, and it is the basis for a future Bermudan pricer.
> *API.* `HullWhiteModel(curve, mean_reversion, volatility)` is a frozen dataclass; σ is absolute (0.01 = 100 bp). The functions are `zero_coupon_bond_price(model, t, T, state)`, `zero_coupon_bond_option_price`, `jamshidian_swaption_price` (same swap conventions as Black) and `monte_carlo_swaption_price(..., *, num_paths, seed)`.
> *Structure.* The model and its deterministic functions B, Var x, V and C. Then the bond formulas, then Jamshidian (cash flows, precomputed (c_i A_i, B_i), `critical_state`), then the exact sampler and the Monte Carlo pricer.
> *Algorithm.* Write r = x + φ with x an Ornstein-Uhlenbeck process, so P(t,T|x) uses only P(0, ·) and fits the curve exactly. For Jamshidian: find x* where the strike coupon bond is worth 1 (doubling bracket, then bisection to 1e-14), set X_i = P(T_0, T_i | x*), and sum the zero-coupon bond options, each a Black formula with σ_P = B·√Var x.
> *Choices.* The x-state rather than θ(t) (no forward-curve derivative). Jamshidian as the pricer. Integration and Monte Carlo as independent checks. Bisection rather than Newton, because the function is monotone. Exact joint sampling of (x, ∫x). a and σ are inputs, not calibrated. Bermudans deferred (ADR-015).
> *Errors.* a ≤ 0, σ < 0 and K ≤ 0 are rejected (Jamshidian needs positive coupons). An overflow returns +∞ inside the root search. `expm1` handles small aτ; the remaining cancellation in V is documented.
> *Tests.* Fit to the curve to 1e-15; bond no-arbitrage at t > 0 to 1e-12; Jamshidian against an independent integration written in the test (1e-11); NumPy/SciPy re-derivation (3e-15); Monte Carlo within 4 SE; parity.
> *Limits.* One factor (perfectly correlated rates), Gaussian rates, constant parameters, no calibration, European exercise only.

**2. Purpose and place in the project**
> It is the first term-structure model of the lab: unlike Black, it prices all swaptions (and later Bermudans) consistently from two parameters and the curve. It depends on `yield_curve` (P(0, T)), `swaption` (schedule, accruals, `black_formula`, validation), `monte_carlo` (result type, mean/standard error, settings validation) and `black_scholes` (validation, CALL/PUT). No other Python module depends on it; it is ported as `Rates/HullWhite.cs`, and a future Bermudan tree would build on it.

**3. Inputs, outputs and API**
> `HullWhiteModel(curve, mean_reversion, volatility)`: frozen dataclass, a > 0 per year, σ ≥ 0 absolute (0.01 = 100 bp per √year).
> `zero_coupon_bond_price(model, t, maturity, state=0.0)`: P(t, T | x(t) = state); at t = 0 it is the curve's DF.
> `zero_coupon_bond_option_price(model, expiry, bond_maturity, strike, option_type)`: today's price of a call/put (`"call"`/`"put"`) on the zero-coupon bond.
> `jamshidian_swaption_price(model, expiry, swap_tenor, strike, swaption_type, payments_per_year=1, notional=1.0) -> float`: same swap conventions as `black_swaption_price`.
> `monte_carlo_swaption_price(..., *, num_paths, seed) -> MonteCarloResult`: same product, keyword-only settings, as in Phase 3.

**4. Code structure and call flow**
> One file, four blocks. (1) Constants for the root search and `HullWhiteModel` with its deterministic building blocks: `bond_sensitivity` B(t,T), `state_variance` Var x(t), `integrated_variance` V(t,T), `state_integral_covariance` C(t). (2) Bonds: `bond_price_coefficients` (A, B such that P = A e^{−Bx}), `zero_coupon_bond_price`, `zero_coupon_bond_option_price`. (3) Jamshidian: `validate_swaption_inputs`, `coupon_bond_cashflows`, `coupon_bond_terms`, `coupon_bond_value`, `critical_state`, `jamshidian_swaption_price`. (4) Monte Carlo: `StateDiscountSampler` (frozen dataclass with `for_date` and `sample`), `monte_carlo_swaption_price`.
> Call flow (Jamshidian): `jamshidian_swaption_price` → `validate_swaption_inputs` → `coupon_bond_cashflows` (→ `fixed_leg_schedule`, `accrual_fractions`) → `coupon_bond_terms` (→ `bond_price_coefficients` per cash flow) → `critical_state` (→ `coupon_bond_value` repeatedly) → for each cash flow `zero_coupon_bond_price` at x* and `zero_coupon_bond_option_price` (→ `black_formula`) → `fsum` × notional.
> Call flow (Monte Carlo): validation → zero-variance shortcut → `coupon_bond_terms` → `StateDiscountSampler.for_date` → `random.Random(seed)` → per path `sample` and `coupon_bond_value` → `mean_and_standard_error` → `MonteCarloResult`.
> Dependencies: `math` (exp, expm1, sqrt, fsum), `random` (generator, as in Phase 3), `dataclasses`.

**5. Algorithm**
> Jamshidian:
> 1. Coupon bond: c_i = K τ_i at T_i, plus 1 at T_n.
> 2. Precompute (c_i A_i, B_i) so that the coupon bond at expiry is Σ c_i A_i e^{−B_i x}.
> 3. Bracket x*: start [−1, 1], double until bond > 1 on the left and < 1 on the right (≤ 10 doublings).
> 4. Bisect until the bracket is narrower than 1e-14 (about 48 steps).
> 5. Strikes X_i = P(T_0, T_i | x*).
> 6. Payer = Σ c_i ZBPut(T_0, T_i, X_i); receiver = Σ c_i ZBCall; × notional. Each bond option is P(0,T_0)·Black(P(0,T_i)/P(0,T_0), X_i, σ_P) with σ_P = B(T_0,T_i)·√Var x(T_0).
> Monte Carlo: per path, x = √Var x · Z1, ∫x = C/√Var x · Z1 + √(V − C²/Var x) · Z2, discount = P(0,T_0) e^{−V/2} e^{−∫x}, sample = discount · max(±(1 − coupon bond(x)), 0); mean, SE, 95 % interval.

**6. Design choices and rejected alternatives**
> - **State x = r − φ, formulas only in P(0, ·)** (ADR-014): the fit to the curve is exact by construction and no θ(t) or f(0,t) is needed (those are discontinuous with a log-linear curve). Rejected: the textbook r-formulation with θ(t).
> - **Jamshidian for European swaptions**: exact, fast (0.2 ms), and explainable in one sentence ("in one factor, all bonds move together"). Rejected as the pricer: numerical integration over x (kept as the independent test reference), Monte Carlo (kept as validation), a tree (deferred with Bermudans).
> - **Bisection for x\***, not Newton: the coupon bond is monotone in x, so bisection on a doubling bracket cannot fail and needs no derivative; 48 steps is cheap.
> - **Precomputed (A_i, B_i)**: the expensive part (curve lookups, variances) is done once per cash flow, not at each root-search step or path.
> - **Reuse rather than re-implement**: `black_formula` for bond options, `MonteCarloResult` and `mean_and_standard_error` for the Monte Carlo, the swap schedule from `swaption.py`. One formula, one place.
> - **Exact sampling of (x, ∫x) at expiry**: no time grid and no bias for a European payoff (as ADR-008). The discount factor is simulated, not taken from the curve, so the check covers the stochastic discounting too.
> - **a, σ as inputs, not calibrated**: θ is calibrated to the curve analytically; calibrating a and σ to swaption prices is a separate optimisation, left as an extension.
> - **Frozen dataclass model** with validation in `__post_init__`: an invalid model cannot exist, and it is immutable like `YieldCurve`.
> - **Bermudan deferred** (ADR-015), see section 10 and theory section 7.

**7. Error handling, validation and edge cases**
> - Model: `TypeError` if the curve is not a `YieldCurve` or a parameter is not a number; `ValueError` for a ≤ 0 (a = 0 is Ho-Lee, needs other formulas), σ < 0, NaN/∞.
> - Bonds: `ValueError` for t < 0, maturity < t; options also strike ≤ 0, bond maturity < expiry, unknown type.
> - Swaptions: `ValueError` for K ≤ 0 (Jamshidian needs positive coupons for monotonicity), notional ≤ 0, unknown type, invalid swap terms; Monte Carlo settings as in Phase 3.
> - Numerical: `expm1` for B and the variances (accurate for small aτ); V(t,T) still loses about 2·log10(1/(aτ)) digits by cancellation (documented; Ho-Lee limits tested at a = 1e-4). Overflow of `exp` at very negative x returns +∞ in `coupon_bond_value`, which keeps the bracket search correct. Stress-tested (K = 10 and 1e-8, a from 1e-6 to 3, σ up to 20 %): no exception, parity within 4e-14. If no bracket is found within ±1024, `ArithmeticError` (only for absurd inputs).
> - σ = 0 or expiry 0: the swaption is its intrinsic value on the forward swap rate; the Monte Carlo returns the closed form with SE 0.

**8. Tests and what they prove**
> `test_hull_white.py` (29 tests):
> (a) **Fit to the curve**: P(0, T) = DF(T) to 1e-15 at pillars, between, and beyond, for several (a, σ); P(T, T) = 1; σ = 0 gives forward discount factors.
> (b) **No-arbitrage of the bond formula at t > 0**: P(0,t)·E^t[P(t,T|x)] = P(0,T) to 1e-12, by Simpson integration under the t-forward measure: not a tautology, it checks the convexity term.
> (c) **Building blocks**: B against its definition, Ho-Lee limits for small a, V and C against Simpson quadrature of their integral definitions.
> (d) **Bond options**: put-call parity, zero volatility, expiry 0, bond maturing at expiry.
> (e) **Jamshidian**: agreement within 1e-11 with an **independent pricer written in the test** (Simpson integration of the swap payoff over the Gaussian state, with its own kink search; it uses neither x* nor the bond options) on 5 swaptions × payer/receiver; parity payer − receiver = A(S − K) within 1e-13; Σ c_i X_i = 1; σ → 0 equals Black at zero volatility; expiry 0; monotone in σ; linear in notional.
> (f) **Monte Carlo**: within 4 SE of Jamshidian on the same grid at 50 000 paths, with SE < 3 % of the price; the simulated discount factor averages to P(0,T); reproducibility by seed; deterministic case; settings validation.
> (g) **Invalid inputs.**
> `test_shared_rates_cases.py` (2 tests, 13 shared cases): curve values (closed forms), Hull's swaption, HW fit, HW σ = 0 (closed form), and four HW swaptions whose values come from the independent integration. Those four were also re-derived outside the library with NumPy/SciPy in the textbook r-formulation (Brigo-Mercurio): differences ≤ 3e-15.
> They do **not** prove that the model fits a real swaption market (no calibration), anything about Bermudans, or accuracy for a → 0 below 1e-4.

**9. Performance and complexity**
> Jamshidian: O(n · 48) exponentials for the root search plus n bond options, n = number of fixed payments; measured about 0.2 ms for a 5y×5y semi-annual swaption. Monte Carlo: O(N · n); measured 0.34 s for 100 000 paths on the same swaption (AMD EPYC, Python 3.12); memory O(N) for the samples. `test_hull_white.py` runs in about 2.4 s, most of it Monte Carlo.

**10. Limitations and extensions**
> One factor (perfectly correlated rates, poor fit to a full swaption matrix); Gaussian rates (negative rates possible, only a normal-model skew); constant a and σ; not calibrated; European exercise only.
> **Bermudan swaptions (deferred)**: they need the continuation value at each exercise date as a function of the state, so either backward induction on a lattice (Hull-White trinomial tree with curve fitting by forward induction, or a PDE in x) or regression on Monte Carlo paths (Longstaff-Schwartz). Each is a module of its own with its own convergence study; rushing it would break the explainability rule (ADR-015). The European Jamshidian price is the natural test for a future tree.
> Other extensions: calibration of σ (or piecewise-constant σ(t)) to co-terminal swaptions, two-factor G2++, Greeks.

**11. Likely interview questions**

- **What do mean reversion and volatility represent in Hull-White, and why does the model fit the initial yield curve?**
  > σ is the absolute volatility of the short rate (1 % = 100 bp per √year); a is how fast deviations are pulled back, which damps the volatility of long rates (B(t,T) < T − t). θ(t) is a free function of time, one degree of freedom per maturity, chosen so that E[exp(−∫r)] = P(0,T) for every T. In my code this is built into the bond formula: at t = 0 it returns P(0,T) exactly, for any a and σ.
- **What is the difference between European and Bermudan exercise, and why do Bermudans need a lattice or a regression method?**
  > European: one exercise date, the value is a single expectation, and Jamshidian gives it in closed form. Bermudan: several dates; at each one the holder exercises if the exercise value beats the continuation value, which is a conditional expectation depending on the state. You need those conditional expectations at every state, which a lattice gives by backward induction and Longstaff-Schwartz approximates by regression.
- **Explain Jamshidian's trick in one minute.**
  > A payer swaption is a put on a coupon bond with strike 1. In a one-factor model every zero-coupon bond price is a decreasing function of the same state x, so there is a single x* where the coupon bond equals 1. Setting each zero-coupon strike to its price at x*, the coupon bond is below 1 exactly when every zero is below its strike, so the put on the sum is the sum of puts. Each put has a closed form.
- **Why does Jamshidian fail in two factors?**
  > Bond prices are no longer monotone functions of a single variable, so "coupon bond < 1" is not the same event as "each zero < its strike". One uses approximations or numerical integration instead.
- **Why do you work with x and not r?**
  > The x process is a mean-zero Ornstein-Uhlenbeck with no θ; all the curve dependence goes into P(0, ·). It avoids differentiating the forward curve, which is discontinuous with log-linear interpolation.
- **How did you test the closed form if there is no textbook value for your curve?**
  > Three independent ways: a numerical integration of the payoff over the Gaussian state written in the test (agreement 1e-11), an exact Monte Carlo (within 4 SE), and an external re-derivation in NumPy/SciPy with the textbook formulas (3e-15). Plus invariants: parity, σ → 0 equals intrinsic value, exact fit to the curve.
- **Why bisection and not Newton for x\*?**
  > The function is strictly monotone and I can bracket the root, so bisection always converges, with no derivative and no safeguard; 48 steps cost microseconds. Newton would be faster in steps but not measurably in time here.
- **Why is the simulated discount factor not just P(0, T_0)?**
  > Because the payoff and the discount factor are correlated: paths with high rates have a high payer payoff and a low discount factor. Using P(0,T_0) would be pricing under the wrong measure; the exact joint sampling of (x, ∫x) keeps the correlation.
- **Why are Black and Hull-White prices different in your example?**
  > Different models: Black has a lognormal swap rate, Hull-White a roughly normal one. At the money they agree within 0.3 % with these parameters, but HW gives a skew: more expensive low-strike payers and cheaper high-strike payers than Black at a flat 20 %.

**12. Trick question**
> *"Your Hull-White model prices today's zero-coupon bonds perfectly. Haven't you calibrated it, then?"* Only θ(t) is fitted, and it is fitted to the curve, which has nothing to do with volatility. a and σ are free inputs: the model reprices every bond for any a and σ, so bond prices carry no information about them. Calibration of a and σ needs option prices (swaptions or caps), which this phase does not do.

### Pitfalls (Phase 4)
- Discounting the Black swaption twice (A × DF(T_0)): the annuity already contains the discounting.
- Calling the Black volatility (20 %, lognormal) and the Hull-White σ (1 %, absolute) the same kind of number.
- Saying Hull-White is "calibrated" because it fits the curve: only θ(t) is fitted; a and σ are free inputs.
- Saying a payer swaption is a put on the swap rate: it is a call on the rate, or equivalently a put on a coupon bond.
- Applying Jamshidian to a two-factor model: the decomposition needs monotonicity in a single state variable.
- Presenting the Bermudan as missing by accident: it was deferred on purpose (ADR-015). Know what it would need.

---

## Phase 5: C# port and cross-validation

How the C# solution fits in:

```
csharp/QuantPricing.slnx
├── src/QuantPricing/                 class library, mirror of python/quant_pricing/
├── tests/QuantPricing.Tests/         console test runner: unit tests + tests/shared/*.json
└── benchmarks/QuantPricing.Benchmarks/  Stopwatch benchmarks, mirror of scripts/benchmark_python.py
scripts/cross_validate.py             runs Python and C# on the shared cases, prints the comparison
```

Run from the repository root (.NET 10 SDK, see [csharp/README.md](../csharp/README.md)):
`dotnet run --project csharp/tests/QuantPricing.Tests -c Release` (102 tests), `python3 scripts/cross_validate.py`, `dotnet run --project csharp/benchmarks/QuantPricing.Benchmarks -c Release`, `python3 scripts/benchmark_python.py`.

### Module C# port and shared test runner

**1. 30-second pitch**
> The C# library `QuantPricing` is a line-by-line port of the Python package: Black-Scholes, Greeks, implied volatility, Monte Carlo with antithetic variates, the yield curve, Black swaptions and Hull-White with Jamshidian and its Monte Carlo check. Same functions, same conventions, same validation rules, PascalCase names. It has no NuGet dependency: the two things .NET lacks, the error function and a normal random generator, are written in the library with textbook methods. A console test runner checks 102 tests, including every case of the shared JSON files that the Python tests also read, and a script compares the two languages case by case: closed forms agree to 7e-15 at worst.

**1b. 2-minute walkthrough**
> *Purpose.* Proves the central claim of the project: the same models in a production language, validated against the same independent references, with no NuGet dependency.
> *API.* The Python API in PascalCase (`BlackScholes.Price`, `Greeks.Delta`, `MonteCarlo.MonteCarloPrice`, `YieldCurve`, `Swaption.BlackSwaptionPrice`, `HullWhite.JamshidianSwaptionPrice`) with the same conventions. Enums replace the type strings, .NET exceptions replace Python's, and records replace dataclasses.
> *Structure.* One C# file per Python module, plus `Validation`, `NormalDistribution` (erf/erfc), `NormalGenerator` (Box-Muller), `Numerics` (compensated sum, expm1) and `OptionType`. The test project is a console runner: `TestFramework`, `SharedCases`, `EquityTests`, `RatesTests`.
> *Algorithm (runner).* Find `tests/shared` by walking up from the binary, parse the JSON, and turn each (case, output) pair into a named test with its tolerance. Print PASS/FAIL and exit with 0 or 1. With `--values`, print the C# values for `cross_validate.py`.
> *Choices.* Its own erf: a positive-term series below 2 and Laplace's continued fraction above, so N(x) = ½erfc(−x/√2) is accurate in the tail. Box-Muller on a seeded `Random`. A console runner, because `dotnet test` could not start its test host in the build environment. A line-by-line port, with nothing clever.
> *Errors.* The same checks in the same places. `ArgumentOutOfRangeException` and `ArgumentException` replace `ValueError`; there is no `TypeError` because the compiler checks types. `Math.Exp` overflow to +∞ is handled explicitly.
> *Tests.* 102: 44 unit tests and 58 shared checks. Cross-validation: 48 of 52 closed-form outputs bit-identical, worst difference 7.1e-15; Monte Carlo agreement is statistical. Agreement shows the port is faithful, not that the model is right.
> *Limits.* No CI yet, no test filtering, and seeds are not portable across languages.

**2. Purpose and place in the project**
> It answers the project's central claim: the same models in two languages, validated against the same independent references. It also shows the port is mechanical when the Python API was designed for it (positional market inputs, explicit settings, plain result records). Nothing in Python depends on it; `scripts/cross_validate.py` calls both sides. Inside the library the dependency graph is the same as in Python: `Greeks`, `ImpliedVol`, `MonteCarlo` build on `BlackScholes`; `Swaption` on `YieldCurve`; `HullWhite` on `YieldCurve`, `Swaption` (`BlackFormula`, schedule) and `MonteCarlo` (result type, statistics); everything uses `Validation`, `NormalDistribution` and `Numerics`.

**3. Inputs, outputs and API**
> Mapping (full table in [csharp/README.md](../csharp/README.md)): `price(...)` → `BlackScholes.Price(...)`; `delta`… → `Greeks.Delta`…; `implied_volatility` → `ImpliedVol.ImpliedVolatility` (same optional solver settings), `arbitrage_bounds` → `ImpliedVol.ArbitrageBounds` returning a named tuple `(Lower, Upper)`; `monte_carlo_price(..., *, num_paths, seed, antithetic=False)` → `MonteCarlo.MonteCarloPrice(..., numPaths, seed, antithetic = false)` returning a `MonteCarloResult` record; `YieldCurve.from_zero_rates` → `YieldCurve.FromZeroRates`, methods `DiscountFactor`, `ZeroRate`, `ForwardRate`, `InstantaneousForwardRate`; `swaption.annuity` etc. → `Swaption.Annuity`, `ForwardSwapRate`, `BlackFormula`, `BlackSwaptionPrice`; `hull_white.*` → `HullWhiteModel` class and `HullWhite.ZeroCouponBondPrice`, `ZeroCouponBondOptionPrice`, `JamshidianSwaptionPrice`, `MonteCarloSwaptionPrice`.
> Conventions are unchanged: decimals, years, vega per unit of volatility, theta per year, rho per unit of rate, continuous zero rates, absolute Hull-White volatility.
> Differences, all forced by the language: `"call"`/`"put"` and `"payer"`/`"receiver"` become the enums `OptionType` and `SwaptionType` (ADR-017); exceptions follow .NET (ADR-018): `ArgumentOutOfRangeException` where Python raises `ValueError` for a value outside its domain, `ArgumentException` for inconsistent inputs, `ArgumentNullException`, `ImpliedVolatilityException`, `ArithmeticException`; there is no `TypeError` because the compiler checks types; seeds are `int`; in `MonteCarloSwaptionPrice` the required `numPaths, seed` come before the optional `paymentsPerYear, notional` (C# optional parameters must be last; call sites name them).

**4. Code structure and call flow**
> `src/QuantPricing/`: one file per Python module (`BlackScholes.cs`, `Greeks.cs`, `ImpliedVol.cs`, `MonteCarlo.cs`, `Rates/YieldCurve.cs`, `Rates/Swaption.cs`, `Rates/HullWhite.cs`) plus four files for what Python gets from its standard library or its strings: `Validation.cs` (the `check_real_number` / `validate_*` helpers), `NormalDistribution.cs` (erf, erfc, N, φ, Z95), `Numerics.cs` (compensated sum for `math.fsum`, `Expm1` for `math.expm1`), `NormalGenerator.cs` (Box-Muller on `System.Random`), `OptionType.cs`. Static classes hold the pure functions; `YieldCurve` and `HullWhiteModel` are immutable classes validated in their constructor; results are `record`s. One namespace, `QuantPricing` (the `Rates/` folder only groups files, as Python's flat modules, ADR-012).
> Call flows are the Python ones, e.g. `BlackScholes.Price` → `Validation.ValidateMarketInputs`, `ValidateVolatility` → `DiscountedSpot`/`DiscountedStrike` → `IsDeterministic` → `D1D2` → `NormalDistribution.Cdf`.
> `tests/QuantPricing.Tests/`: `Program.cs` (entry point, two modes), `TestFramework.cs` (`TestRunner` and `Check` assertions, under 100 lines), `SharedCases.cs` (JSON → checks), `EquityTests.cs` and `RatesTests.cs` (unit tests). Dependencies: only the .NET base library, including `System.Text.Json` for the JSON files.

**5. Algorithm**
> Shared-case runner:
> 1. Find `tests/shared/` by walking up from the test binary's folder.
> 2. Parse each file with `JsonDocument`; for every case and every expected output build a `SharedCheck`: file, id, output, a closure that calls the C# function with the case's inputs (snake_case JSON names mapped to the C# parameters, `"call"` → `OptionType.Call`), the expected value and the tolerance.
> 3. Each check is one test: run the closure, get (value, standard error), compute the allowed error (absolute; relative × |expected|; or k × standard error for Monte Carlo) and fail if |value − expected| exceeds it.
> 4. The runner prints PASS/FAIL per test and a summary, and returns exit code 0 or 1.
> Cross-validation (`scripts/cross_validate.py`): run the C# program with `--values` (it prints every check's C# value and standard error instead of testing), evaluate the same cases in Python, and print per case the reference, both values, |Py − C#| and the tolerance; Monte Carlo rows show both prices, both SEs and (Py − C#)/√(SE_py² + SE_cs²).

**6. Design choices and rejected alternatives**
> - **Own erf/erfc** (ADR-016): .NET has no `Math.Erf`. A positive-term power series for |x| < 2 and Laplace's continued fraction for x ≥ 2 (60 levels): no magic coefficient, and measured accuracy close to CPython's. N(x) is written 0.5·erfc(−x/√2), which keeps the relative accuracy in the left tail (Python's 0.5·(1 + erf) does not, an improvement noted in theory section 1). Rejected: MathNet.Numerics (a NuGet dependency for one function, and a black box), Cody's or Hart's rational approximations (accurate but tables of unexplainable coefficients), the Abramowitz-Stegun 7.1.26 formula (1.5e-7 error, far too coarse for 1e-11 test tolerances).
> - **Box-Muller on `System.Random(seed)`** (ADR-020): the simplest exact normal sampler; each uniform pair gives two normals, the second is cached. Rejected: copying Python's Kinderman-Monahan algorithm (still different draws, since the uniform generators differ), Marsaglia polar (a rejection loop, nothing gained), Ziggurat (fast but tables), inverse CDF (needs an accurate inverse normal).
> - **Compensated (Neumaier) summation** for `math.fsum`, and a Taylor series for `expm1` below 0.5.
> - **Enums for option and swaption types** (ADR-017): a typo becomes a compile error; the JSON runner maps the strings.
> - **Console test runner instead of xUnit** (ADR-019): `dotnet test` (vstest) could not connect to its test host process in the build environment; the runner has no dependency, is under 100 lines, prints readable output and fails with a non-zero exit code, so it works the same in CI. Same reasoning as ADR-007 (`unittest` over `pytest`). Rejected: xUnit/NUnit (restore worked, but the runner could not be executed here), xUnit v3 in-process runner (another framework to explain for no gain).
> - **Ported line by line, no C# cleverness**: same helper names, same order of operations, no LINQ in hot loops except where it mirrors a Python generator expression; so a reviewer can read both side by side.

**7. Error handling, validation and edge cases**
> - Validation is at the same places as in Python and with the same rules (spot, strike > 0; expiry ≥ 0; volatility ≥ 0; NaN and ±∞ rejected; kink of the Greeks; swap terms; curve pillars; Hull-White a > 0). Enum values outside the defined ones (possible through a cast) are rejected.
> - Floating point: same IEEE doubles, but different `exp`/`log` implementations and summation orders, so last-bit differences are expected; measured worst case on the shared cases 7.1e-15 (Hull's call), most cases bit-identical.
> - CDF tails: the relative error of erfc was measured ≤ 1.1e-15 on [2, 3] and ≤ 3e-14 on [3, 20] (it grows with x² through exp(−x²)), so N(x) keeps about 13 significant digits down to x ≈ −28; it underflows to 0 near x ≈ −38. For |x| < 2 the relative error of erfc is ≤ 1.7e-13 (cancellation in 1 − erf), the absolute error about 1e-16.
> - Overflow: `Math.Exp` returns +∞ instead of raising, so `CouponBondValue` checks each term and returns +∞ before the compensated sum (which would turn ∞ into NaN).
> - Monte Carlo streams differ between languages: never compare prices, only each side against the reference within its own 4 SE.
> - Seeds: `System.Random` uses |seed|, so seeds 5 and −5 give the same stream (Python treats them as different); documented, harmless.
> - Malformed JSON: a missing field throws `KeyNotFoundException` inside the test, which is reported as a FAIL with the case id; a file-format test also checks model names, unique ids and non-empty sources.

**8. Tests and what they prove**
> 102 tests: 58 from the shared files (39 Black-Scholes/Greek outputs, 5 Monte Carlo cases, 13 rates cases, plus one file-format test) and 44 unit tests per module: CPython reference values for erf/erfc/N and continuity at the switch point x = 2; put-call parity, bounds, monotonicity, deterministic limits; Greeks against central finite differences and call/put relations; implied-volatility round trips on a strike × volatility grid, poor initial guesses and the failure paths; Monte Carlo within 4 SE, reproducibility, SE ∝ 1/√N, antithetic SE reduction, moments of the Box-Muller draws; curve pillars, log-linear and flat-forward closed forms, immutability; swaption schedule, parity, ATM payer = receiver, Black-76 = Black-Scholes with r = q = 0; Hull-White fit to the curve, bond option parity, Jamshidian parity and x*, Jamshidian within 4 SE of the exact Monte Carlo on four swaptions; invalid inputs for every module. The harness itself was checked by corrupting one expected value: the test failed and the exit code was 1.
> What agreement between Python and C# proves: the port is faithful (no transcription error) and the floating-point differences are at rounding level. What it does **not** prove: correctness of the model, since a conceptual error copied into both languages would agree perfectly. That is why every shared case is checked against an **independent** reference (textbook, closed form, independent integration), not against the other language.

**9. Performance and complexity**
> Same algorithms, same complexity as Python. Measured (docs/benchmarks.md): C# is 8× faster on Black-Scholes pricing, 13× on Jamshidian swaptions and 14 to 17× on Monte Carlo. The 102 C# tests took 1.8 s and 4.4 s wall-clock in two measured runs, `dotnet run` start-up included.

**10. Limitations and extensions**
> No CI yet: the workflow is written out in csharp/README.md but could not be pushed (the token used lacks the `workflow` scope, ADR-022). The test runner has no test filtering, parallelism or timing per test. Seeds are not portable (by design). The erf implementation favours clarity over speed (a series of up to ~30 terms); a production library would use a rational approximation. Extensions: run the cross-validation script in CI, add a C# examples project, publish the library as a NuGet package, vectorise the Monte Carlo loop with `System.Numerics.Vector<T>` if performance mattered.

**11. Likely interview questions**

- **Your Python and C# prices differ slightly. Why, and how do you decide whether that is acceptable?**
  > Both use IEEE doubles, but not the same `exp`, `log` and erf code nor the same summation order, so the last bits can differ: measured at most 7e-15 on the shared cases. I accept it because each language independently passes the case's tolerance against an external reference, and the script also requires |Py − C#| ≤ 1e-12. For Monte Carlo the generators differ, so the prices differ by a few standard errors; I check each against the analytical price within 4 of its own SEs.
- **How did you get the normal CDF in C# without a library?**
  > erf by its power series with positive terms below 2, erfc by Laplace's continued fraction above, and N(x) = 0.5·erfc(−x/√2). I prototyped it in Python against `math.erf` before porting: errors around 1e-15.
- **Why not xUnit?**
  > I tried: NuGet restore worked, but `dotnet test` could not start its test host in my environment. A runner of under 100 lines with an exit code does the job, has no dependency, and I can explain all of it. Moving to xUnit later only changes the wrapper, not the tests' logic.
- **How does the C# runner read the same cases as Python?**
  > It walks up from its binary to find `tests/shared`, parses the JSON with `System.Text.Json`, and maps each case's function name and snake_case inputs to the C# method; each expected output becomes one named test.
- **Why enums instead of strings?**
  > Idiomatic C#: invalid values are compile errors. I still validate enums because a cast can create an undefined value.
- **Why is the same seed not giving the same Monte Carlo price in both languages?**
  > Different uniform generators (Mersenne Twister vs .NET's subtractive generator) and different normal algorithms. Making them match would mean reimplementing Python's generator in C#, for no gain in validation.

**12. Trick question**
> *"Python and C# agree to 1e-15 on every case. So your pricer is correct?"* No. Agreement proves the port is faithful, not that the model is right: if I had a wrong sign in theta in Python, I would have copied it into C# and they would still agree. Correctness comes from the independent references in the JSON files (textbook values, closed forms, independent integration), checked separately in each language.

### Module benchmarks

**1. 30-second pitch**
> Two small programs, one per language, time the same four workloads: 100 000 Black-Scholes prices, a 200 000-path Monte Carlo (plain and antithetic) and 1 000 Hull-White Jamshidian swaptions. Each workload runs 3 times untimed, then 7 timed times; median and minimum are reported, with a checksum to prove both sides did the same work. On this machine C# is 8 to 17 times faster; all figures are measured and recorded in docs/benchmarks.md with the hardware and runtime.

**1b. 2-minute walkthrough**
> *Purpose.* Answers "what does the port buy?" with measurements rather than claims.
> *API.* Two programs with no arguments, `QuantPricing.Benchmarks` and `scripts/benchmark_python.py`. Each prints its runtime and machine, then a table of median, minimum, time per unit and a checksum.
> *Structure.* Constants, one method per workload (100 000 Black-Scholes prices, a 200 000-path Monte Carlo plain and antithetic, 1 000 Jamshidian swaptions), and a `Report` helper.
> *Algorithm.* Fixed inputs; 3 untimed warm-up runs; 7 timed runs on a monotonic clock; report the median and the minimum. Each program is run three times and the summary takes the median of the medians.
> *Choices.* Stopwatch and `perf_counter` rather than BenchmarkDotNet, so the protocol is identical on both sides and has no dependency. 3 warm-ups, because with 1 the C# results were unstable (tiered JIT). Median and minimum rather than the mean, because the machine is a shared VM.
> *Errors and noise.* Checksums prove both sides did the same work: they are identical for Black-Scholes and Jamshidian, and differ for Monte Carlo because the random streams differ. Runs agree within 12 % (C#) and 9 % (Python).
> *Results.* C# is 8× faster on Black-Scholes, 13× on Jamshidian, 14× on plain Monte Carlo and 17× with antithetics. The general reason is JIT-compiled code on unboxed doubles against interpreted bytecode with a float object per operation. The differences between workloads were not profiled.
> *Limits.* One machine, single-threaded scalar code, no NumPy column, no memory figures. It is not a general statement about the two languages.

**2. Purpose and place in the project**
> It answers the roadmap question "what does the C# port buy?" with measurements, and it gives a performance baseline before any optimisation. It calls only the public API of each library; nothing depends on it.

**3. Inputs, outputs and API**
> No arguments. Output: a header with the runtime, OS and CPU count, then a Markdown table: workload, median (ms), min (ms), time per unit (µs per pricing or per path) and checksum.

**4. Code structure and call flow**
> `csharp/benchmarks/QuantPricing.Benchmarks/Program.cs`: constants (sizes, repeats), one method per workload, and `Report(name, units, unitName, workload)` that warms up, times with `Stopwatch`, sorts the times and prints a row. `scripts/benchmark_python.py`: the same structure with `time.perf_counter`. Dependencies: the libraries themselves and the standard libraries only.

**5. Algorithm**
> Protocol, identical in both languages:
> 1. Fixed inputs; Black-Scholes strikes cycle over 50..149 so no call can be hoisted; results are summed into a checksum that is printed, so no call can be eliminated as dead code.
> 2. Run the workload 3 times untimed (JIT tiers in .NET, caches in both).
> 3. Run it 7 times, timing each run with a monotonic high-resolution clock.
> 4. Report the median (robust to one disturbed run) and the minimum (closest to the undisturbed cost), plus the median per unit.
> 5. Run each program three times and keep all runs; compare medians.

**6. Design choices and rejected alternatives**
> - **Stopwatch / perf_counter, not BenchmarkDotNet or pytest-benchmark** (ADR-021): the question is an order of magnitude between two languages, not nanosecond differences; BenchmarkDotNet is a heavy NuGet dependency with its own process model, and the same hand-written protocol on both sides is easier to explain and to make identical. `timeit` was not used so that both sides share the exact same loop structure.
> - **3 warm-up runs, not 1**: with a single warm-up, the C# Jamshidian median was 27.5 ms in one program run and 16.2 ms in the next. The likely cause is .NET's tiered JIT, which first compiles methods quickly (tier 0) and recompiles hot ones with full optimisation (tier 1) after enough calls. With 3 warm-up runs, three program runs gave 16.0 to 16.8 ms.
> - **Median and minimum**, not mean: the machine is a shared virtual machine; one descheduled run would move the mean but not the median.

**7. Error handling, validation and edge cases**
> Measurement noise: three runs per language are recorded; C# medians varied by up to 12 % (Monte Carlo plain 14.6 to 16.4 ms), Python medians by up to 9 %. JIT warm-up: handled by the untimed runs. Fair comparison: same algorithm (no vectorised NumPy against a C# loop), same inputs, same sizes, checksums compared (identical for Black-Scholes and Jamshidian; Monte Carlo checksums differ because the random streams differ, which is expected). Debug builds: the C# program prints whether it is a Release build.

**8. Tests and what they prove**
> Not applicable as unit tests: the benchmark checks itself through the checksums (both languages computed the same numbers) and the repeated runs (the figures are reproducible to about 10 %). It proves the relative speed of these implementations on this machine, not of the languages in general.

**9. Performance and complexity**
> Not applicable (this module measures performance; its results are reported in section 11, measured only).

**10. Limitations and extensions**
> One machine (4-CPU virtual machine, shared), one runtime of each language, single-threaded code, no confidence intervals on the timings, no memory measurement. Extensions: BenchmarkDotNet for allocation and statistical reports, a NumPy-vectorised Monte Carlo as a third column, parallel paths, `Vector<T>` in C#.

**11. Likely interview questions**

- **What did the benchmarks show, and what explains the performance difference?**
  > Measured on a 4-CPU AMD EPYC virtual machine (median of three runs): Black-Scholes 0.28 µs per pricing in C# against 2.3 µs in CPython (8×), Monte Carlo 0.076 µs per path against 1.08 µs (14×), antithetic 17×, Jamshidian 16 µs against 213 µs (13×). The general reason: C# is JIT-compiled to machine code working on unboxed doubles, while CPython interprets bytecode and allocates a float object for each intermediate result. Why the ratio differs between workloads was not profiled; a plausible hypothesis is that the Black-Scholes loop spends a larger share of its time in work that costs about the same in both languages (the `exp`/`log` calls), whereas the Monte Carlo loop is dominated by interpreted arithmetic and random number generation.
- **Why is antithetic faster than plain at the same number of paths?**
  > It draws half as many normal numbers (one Z for two paths), and normal generation is a large part of the cost.
- **Would NumPy close the gap?**
  > For Monte Carlo, probably most of it, since vectorised NumPy runs compiled loops; I did not measure it, so I would not quote a figure. The lab deliberately keeps plain Python for explainability.

**12. Trick question**
> *"C# is 15 times faster, so a bank should write everything in C#?"* The benchmark measures my plain-Python loops, not Python's best case: NumPy or a compiled extension would change the Monte Carlo figure, and the pricing library is rarely the bottleneck compared with data and calibration. The useful conclusion is narrower: for the same algorithm written as scalar loops, JIT-compiled C# is about an order of magnitude faster here.

### Pitfalls (Phase 5)
- "Python and C# agree, so the prices are right." Agreement only proves the port is faithful.
- Quoting the speed-up as a fact about the languages: it compares two scalar implementations on one VM, with no NumPy.
- Not knowing why there is no xUnit: `dotnet test` could not start its test host in the build environment (ADR-019).
- Not knowing how erf is computed in C#: a positive-term series below 2 and a continued fraction above, no coefficient table.
- Forgetting the open item: the CI workflow is written but not pushed (ADR-022).

---

## Phase 6: Overall project

Phase 6 changed no pricing code (ADR-023). This section is the project-level material. The full oral exam, with its order, timings and pass criteria, is in [oral-validation.md](oral-validation.md).

**30-second pitch (whole project)**
> Quant Pricing Lab is a derivatives pricing library written twice, in Python and in C#, with the same API. It covers Black-Scholes and its Greeks, implied volatility, Monte Carlo with variance reduction, a yield curve, Black swaptions and the Hull-White model with Jamshidian's formula. Every expected value in the tests comes from an independent reference stored in shared JSON files, and both languages are checked against those files and then against each other. 130 Python tests and 102 C# tests pass, the closed forms agree across languages to 7e-15, and C# is 8 to 17 times faster.

**Likely interview questions**

- **Walk me through the project in two minutes.**
  > See the global 2-minute pitch in [oral-validation.md](oral-validation.md#2-global-pitch-2-minutes). In short: the motivation (a Python research side and a C# production side), the models in three blocks (equity closed forms, Monte Carlo, rates), the validation strategy (references, invariants, convergence, cross-language), two results with numbers (Hull's swaption 2.0710 vs 2.07; Jamshidian vs Monte Carlo within 4 SE), the measured speed-up, and the honest limits.
- **Walk me through the code of one module, from the public function to the tests.**
  > Use the 2-minute walkthrough of that module in this guide: purpose, API, structure and call flow, algorithm, choices and rejected alternatives, errors, tests and what they prove, limits. For example, `implied_volatility` validates, checks the no-arbitrage bounds, builds a bracket by doubling, runs Newton steps with the analytical vega, falls back to bisection when a step leaves the bracket, and stops on a 1e-10 volatility step. Round trips on 11 cases and starts from poor initial guesses test it.
- **What would break if this code went into production tomorrow?**
  > Market conventions: no day counts, calendars or settlement lags, and a single curve where real desks use OIS discounting with separate projection curves. The lognormal Black swaption fails with negative rates. There is no smile and no calibration of Hull-White. Performance: scalar Python is too slow for a risk run, and nothing is vectorised or parallel. Operations: no CI, no logging, no packaging, no market-data interface. The numerical core (closed forms, solver, Jamshidian) would survive; the plumbing around it would not.
- **What would you add next, and why?**
  > First a Bermudan swaption on a Hull-White trinomial tree: it is the natural next product, the European Jamshidian price gives a built-in test, and it adds a lattice method to the lab. Then calibration of σ to co-terminal swaptions, which makes the model usable. Then Bachelier for negative rates and the CI workflow. Longer term: stochastic volatility (Heston), local volatility, a multi-curve framework and xVA.
- **Which design decision would you change with hindsight?**
  > Two candidates from the decision log. ADR-003: the `erf`-based CDF in Python. `erfc` costs the same and keeps the left tail accurate, which the C# port showed (ADR-016). It is a one-line change that I would make in a code phase, with a test on N(−10). ADR-005: one function per Greek. It is clean for testing, but a hedging workflow wants all Greeks at once; I would add an `all_greeks` function that shares d1 and d2, and keep the single functions.
- **How long did it take, and what was hardest?**
  > Answer with your own experience. A factual anchor: the hardest numerical piece to validate was Hull-White, because there is no textbook value for an arbitrary curve. It needed three independent checks (integration, exact Monte Carlo, an external re-derivation).

**Trick question**
> *"You have 232 passing tests. Is the library correct?"* Tests prove agreement with the references and invariants on the tested domain, nothing more. They do not prove the models fit markets, that the extreme tails are accurate, or that the Monte Carlo checks pass for every seed. And the 102 C# tests repeat the same kinds of check in another language: they prove the port, not more about the model. The right answer is "correct against these references, within these tolerances, on this domain", followed by the list of limits.

### Pitfalls (Phase 6)
- Reciting formulas without the code: the oral test is the whole module (API, structure, errors, tests, limits).
- Quoting a figure you cannot source. Every figure in [oral-validation.md](oral-validation.md#4-figures-to-know-by-heart) has its origin next to it.
- Overselling: say "European only, single curve, not calibrated" before the interviewer does.
