# Architecture

> Status: Phase 2 modules (`black_scholes`, `greeks`, `implied_vol`), the Phase 3 module (`monte_carlo`) and the Phase 4 rates modules (`yield_curve`, `swaption`, `hull_white`) are implemented; the C# port is still planned. This document is updated to match what is actually built.

## Design goals

- **Same API in both languages.** A function in Python has a direct C# counterpart with the same inputs, outputs and semantics.
- **Pure, stateless pricing functions** wherever possible, so they are easy to test and to explain.
- **Market data and product definitions kept separate from models.** Products describe *what* is priced, models describe *how*.
- **One source of truth for test cases**: shared JSON files that both languages consume.
- **Every module explainable as a whole.** The layout below is kept simple enough that the owner can explain any module entirely, code included, in 2 minutes without rereading it: its purpose and place in the project, its public API and conventions, its files and call flow, its dependencies and why they exist, its algorithm when there is one, its error handling, its tests and its limits. The full walkthrough for each module lives in [interview-guide.md](interview-guide.md).

## Explaining a module from this document

For each module, this document should let the owner answer the structural part of the walkthrough:

- **Where it sits**: which modules it calls and which modules call it (see the tables and the data flow below).
- **What it exposes**: the public functions, their inputs and outputs, and the conventions they follow (units, signs, flags).
- **How it is built**: its files, the call flow from the public function to the helpers, and each external dependency with the reason it is used.
- **Why it is built that way**: the decision log entries that shaped it, with the alternatives rejected.

## Conventions shared by all modules

- Units: rates and volatilities as decimals (0.05, not 5), time in years, prices in the currency of the underlying.
- Inputs are validated at the public API boundary; internal helpers assume valid inputs. Policy (ADR-006): `TypeError` for a non-numeric input, `ValueError` with an explicit message for a value outside its domain, and a dedicated exception (`ImpliedVolatilityError`) for numerical failures.
- Pure functions: no global state, no hidden caching; randomness only through an explicit seed or generator argument.
- Dependencies are kept minimal and each one is justified (for example the normal CDF); a core algorithm is never delegated to a library the owner cannot describe.

## Python modules (`python/quant_pricing/`)

| Module | Phase | Status | Responsibility |
|--------|-------|--------|----------------|
| `black_scholes.py` | 2 | Implemented | `price`; shared helpers: validation, `norm_cdf`/`norm_pdf`, `d1_d2`, discounting, `is_deterministic` |
| `greeks.py` | 2 | Implemented | Analytical `delta`, `gamma`, `vega`, `theta`, `rho` (same signature as `price`) |
| `implied_vol.py` | 2 | Implemented | `implied_volatility`, `arbitrage_bounds`, `ImpliedVolatilityError` |
| `monte_carlo.py` | 3 | Implemented | `monte_carlo_price` (exact one-step GBM, optional antithetic variates, explicit seed) returning `MonteCarloResult` (price, standard error, 95 % interval); `convergence_study` returning `ConvergenceRow`s |
| `yield_curve.py` | 4 | Implemented | `YieldCurve`: discount factors, zero rates, simple and instantaneous forwards; log-linear interpolation on DF, flat-forward extrapolation (ADR-013) |
| `swaption.py` | 4 | Implemented | `fixed_leg_schedule`, `annuity`, `forward_swap_rate`, `black_formula` (Black-76 on a forward), `black_swaption_price` (payer/receiver) |
| `hull_white.py` | 4 | Implemented | `HullWhiteModel`, `zero_coupon_bond_price`, `zero_coupon_bond_option_price`, `jamshidian_swaption_price`, `monte_carlo_swaption_price` (ADR-014). Bermudan deferred (ADR-015) |

The rates modules were planned as a `rates/` sub-package and delivered as flat modules (ADR-012).

Dependency graph after Phase 4 (standard library only):

```
module            depends on (what it uses)
───────────────   ─────────────────────────────────────────────────────────────
black_scholes.py  math only
greeks.py         black_scholes      (validation, d1_d2, norm_cdf/pdf)
implied_vol.py    black_scholes      (price), greeks (vega)
monte_carlo.py    black_scholes      (validation, is_deterministic, price); random, dataclasses
yield_curve.py    black_scholes      (check_real_number); bisect
swaption.py       black_scholes      (check_real_number, norm_cdf, CALL/PUT)
                  yield_curve        (YieldCurve, check_time)
hull_white.py     black_scholes      (check_real_number, CALL/PUT)
                  yield_curve        (YieldCurve, check_time)
                  swaption           (black_formula, fixed_leg_schedule, accrual_fractions, validation)
                  monte_carlo        (MonteCarloResult, Z_95, mean_and_standard_error,
                                      validate_simulation_settings); random, dataclasses
```

`hull_white.py` reuses rather than re-implements: the Black formula of `swaption.py` for bond options, the schedule and validation of `swaption.py`, and the result type, statistics and settings validation of `monte_carlo.py`.

Tests live in `python/tests/` and use `unittest` (ADR-007). `test_shared_cases.py` runs the shared JSON cases of `tests/shared/black_scholes_cases.json`; `test_shared_monte_carlo_cases.py` runs `tests/shared/monte_carlo_cases.json` with a statistical tolerance (ADR-011); `test_shared_rates_cases.py` runs `tests/shared/rates_cases.json` (curves defined once at the top of the file, absolute tolerances).

## Planned C# projects (`csharp/`)

| Project | Responsibility |
|---------|----------------|
| `QuantPricing` | Class library mirroring the Python modules (`BlackScholes`, `Greeks`, `ImpliedVol`, `MonteCarlo`, `YieldCurve`, `Swaption`, `HullWhite`; possibly grouped under a `Rates` namespace in C#) |
| `QuantPricing.Tests` | Unit tests plus the runner for the shared JSON test cases |
| `QuantPricing.Benchmarks` | Performance benchmarks (Phase 5) |

Naming follows each language's conventions: `black_scholes_price` in Python becomes `BlackScholes.Price` in C#.

## Data flow

```
 Market data (spot, rates, vol, curve)  ─┐
                                         ├─►  Pricing model  ─►  Result (price, Greeks, std error)
 Product definition (strike, expiry,...) ┘
```

1. **Inputs**: market data and product parameters, validated at the API boundary.
2. **Model**: a closed-form, Monte Carlo or lattice method.
3. **Output**: a price, plus diagnostics where relevant (Greeks, Monte Carlo standard error and confidence interval, solver iterations).

## Cross-validation strategy

```
           tests/shared/*.json
          (inputs + reference outputs + tolerance + source)
                 │                    │
                 ▼                    ▼
       Python (unittest)       C# (dotnet test)
                 │                    │
                 └──────► compare ◄───┘
                   within documented tolerance
```

- Each JSON test case contains the inputs, the expected output, the tolerance and the **source** of the expected value (see [tests/shared/README.md](../tests/shared/README.md)).
- Expected values come from independent references, never from either implementation alone.
- Both test suites load the same files. A case that fails in one language only points to a porting bug.
- Monte Carlo cases are checked statistically: the reference value must lie within a confidence interval built from the standard error. Python and C# random number generators differ, so exact agreement is not expected.
- Phase 5 produces a cross-validation report listing the observed Python vs C# differences per case.

## Decision log

**Rule: one structural choice = one decision log entry.** A choice is structural when it shapes the API, the module layout, the numerical method of a module, the validation strategy or the scope of a phase. Entries are written in the same phase as the code they describe, so that every choice can be explained and defended in an interview. Choices about code structure, API shape, error handling, dependencies and testing count as much as choices of numerical method.

Entries are never deleted. When a decision is reversed, the old entry is marked *Superseded by ADR-NNN* and a new entry explains why.

### Template

```markdown
### ADR-NNN: <short title>

- **Status**: Proposed | Accepted | Superseded by ADR-NNN
- **Phase**: <phase number>
- **Context**: the problem, the constraints, and what forces a decision.
- **Decision**: what was chosen, in one or two sentences.
- **Alternatives**: the other options considered, and why each one was rejected.
- **Consequences**: what becomes easier, what becomes harder, and what is given up
  (accuracy, performance, scope, explainability, testability, maintainability).
```

### Entries

### ADR-001: Same pricing library in Python and C#

- **Status**: Accepted
- **Phase**: 1
- **Context**: the project is a portfolio for quantitative IT roles, where both Python (research, prototyping) and C# (production pricing systems) are common.
- **Decision**: implement the same API in both languages, Python first, then a C# port that mirrors it.
- **Alternatives**: a single language (simpler, but shows only one stack); two independent designs (no cross-validation possible).
- **Consequences**: the port doubles as an independent check of the Python code; the API must stay portable, which favours pure, stateless functions over language-specific idioms.

### ADR-002: Shared JSON test cases as single source of truth

- **Status**: Accepted
- **Phase**: 1
- **Context**: two implementations must be validated against the same expectations, and expected values must not come from either implementation.
- **Decision**: store inputs, expected outputs, tolerance and source of each case in `tests/shared/*.json`, consumed by both test suites.
- **Alternatives**: separate hard-coded tests in each language (risk of drift between suites); comparing Python against C# only (a shared error would go unnoticed).
- **Consequences**: every reference value needs a cited source; Monte Carlo cases need a statistical check instead of an exact comparison.

### ADR-003: Normal CDF via `math.erf`

- **Status**: Accepted
- **Phase**: 2
- **Context**: every price and Greek needs the standard normal CDF N(x). The project rules allow a library call for a building block if the choice is documented, and Phase 2 uses the standard library only.
- **Decision**: N(x) = 0.5 · (1 + `math.erf`(x / √2)), in `black_scholes.norm_cdf`; the density φ(x) is written out explicitly.
- **Alternatives**: `scipy.stats.norm.cdf` (accurate but a heavy dependency for one line); a hand-written rational approximation such as Abramowitz-Stegun 26.2.17 (about 7.5e-8 absolute error, magic coefficients hard to defend); `0.5 · math.erfc(−x / √2)` (same cost, better relative precision in the far left tail).
- **Consequences**: no dependency, double-precision absolute accuracy, a one-line formula that can be derived in an interview. Relative precision is lost for x below about −8 (N returns 0 below about −8.3), which limits the inversion of extremely small OTM prices; switching to `erfc` is a one-line extension. The C# port must pick its own `erf` (none in the .NET base library) and document it.

### ADR-004: Implied volatility by Newton-Raphson with a bisection fallback

- **Status**: Accepted
- **Phase**: 2
- **Context**: implied volatility has no closed form. The price is strictly increasing in σ for T > 0, so a unique root exists exactly when the price lies strictly inside the no-arbitrage bounds. Pure Newton is fast but fails when vega is small (deep ITM/OTM, short expiry).
- **Decision**: check the no-arbitrage bounds first (`ValueError` outside), build a bracket [0, high] by doubling high from 1.0 (limit 1000), then iterate Newton steps with the analytical vega, replacing any step that leaves the bracket (or any step with vega = 0) by a bisection step. Stop when one step moves σ by at most `volatility_tolerance` (default 1e-10); raise `ImpliedVolatilityError` after `max_iterations` (default 100).
- **Alternatives**: pure Newton (can diverge or go negative); pure bisection (robust but linear, about 34 iterations for 1e-10); Brent's method (robust, superlinear, but longer to explain); SciPy `brentq` (dependency hiding the core algorithm); Jäckel's "Let's Be Rational" (production standard, too intricate for this project); a price-based stopping rule (scale-dependent, meaningless for tiny prices).
- **Consequences**: quadratic convergence in normal cases, guaranteed progress in hard cases, never a negative volatility; the code is about forty lines and can be explained step by step. Each iteration costs one price and one vega evaluation. The function returns only the volatility (no iteration diagnostics).

### ADR-005: Greek conventions: raw derivatives, one function per Greek

- **Status**: Accepted
- **Phase**: 2
- **Context**: desks quote vega per volatility point, theta per day and rho per 1 %, but conventions differ (calendar vs trading days, sign of theta). The Greeks must also be checked against finite differences and ported to C#.
- **Decision**: return raw partial derivatives: delta ∂V/∂S, gamma ∂²V/∂S², vega ∂V/∂σ per unit of volatility, theta ∂V/∂t = −∂V/∂T per year, rho ∂V/∂r per unit of rate. One public function per Greek, each with exactly the same signature as `price` (gamma and vega accept `option_type` even though it does not change their value). In the deterministic case (σ√T = 0) return the derivatives of the deterministic price off the kink and raise `ValueError` at the kink.
- **Alternatives**: market display units (more convenient for traders, but ambiguous and harder to test); a single function returning all Greeks in a dict or dataclass (shares d1/d2, but a second API shape to explain and port); a convention such as delta = 0.5 at the kink (silently returns a number for an undefined derivative).
- **Consequences**: unambiguous values directly comparable to finite differences and to textbook formulas; trivial mapping to the JSON cases and to C#. Callers must rescale for display. Computing all five Greeks recomputes d1/d2 five times (negligible at this scale).

### ADR-006: Input validation and error policy

- **Status**: Accepted
- **Phase**: 2
- **Context**: the functions are pure and called with raw numbers; bad inputs (negative volatility, NaN, wrong option type) must fail loudly instead of producing a number.
- **Decision**: validate at each public function, in shared helpers of `black_scholes.py`. `TypeError` for a non-number (including `bool`); `ValueError` with the offending value for NaN/∞, spot ≤ 0, strike ≤ 0, volatility < 0, expiry < 0, unknown option type, invalid solver settings, expiry 0 or out-of-bounds prices in the implied-volatility solver; `ImpliedVolatilityError` (a `RuntimeError`) for numerical failure. Rates and dividend yields may be negative. Expiry 0 and volatility 0 are valid for pricing and handled explicitly.
- **Alternatives**: returning NaN (silent failure propagates through a book); assertions (can be disabled with `-O`); validating only in internal helpers (validation scattered, duplicated messages).
- **Consequences**: clear errors at the boundary; validation is repeated when one public function calls another (the solver calls `price` and `vega` at each iteration), a small cost accepted for simplicity.

### ADR-007: `unittest` instead of `pytest` for Phase 2

- **Status**: Accepted
- **Phase**: 2
- **Context**: `CLAUDE.md` names `pytest`, but it is not installed in the environment used for Phase 2, and the phase is restricted to the standard library.
- **Decision**: write the tests with the standard-library `unittest` module (`subTest` for grids). They are discovered by `python3 -m unittest discover`; `pytest` can also run `unittest` test cases unchanged if it is installed later.
- **Alternatives**: `pytest` (nicer parametrisation and assertion messages, but an extra dependency not available here).
- **Consequences**: zero dependencies to run the tests; slightly more verbose assertions. The roadmap's Phase 2 exit criterion now says `unittest`; `CLAUDE.md` still names `pytest` and is left for the owner to update.

### ADR-008: Exact one-step GBM simulation for European Monte Carlo

- **Status**: Accepted
- **Phase**: 3
- **Context**: a European payoff depends only on S_T, and under GBM S_T has the closed-form solution S exp((r − q − σ²/2)T + σ√T Z).
- **Decision**: sample S_T directly with one standard normal draw per path; no time grid and no `num_steps` argument.
- **Alternatives**: Euler (or Milstein) time stepping of dS = (r − q)S dt + σS dW: introduces a discretisation bias, can produce negative spots (Euler), multiplies the cost by the number of steps, and adds a parameter that must be chosen and justified. Log-Euler on ln S: exact for GBM but equivalent to the one-step solution with extra steps.
- **Consequences**: the only error is the statistical one, which the standard error measures; the code is a single loop. Path-dependent payoffs and models without an exact solution (local or stochastic volatility) will need a time grid, added when such a product is in scope.

### ADR-009: Monte Carlo returns a frozen dataclass

- **Status**: Accepted
- **Phase**: 3
- **Context**: a Monte Carlo estimate is meaningless without its error; the API of Phase 2 returns plain floats.
- **Decision**: `monte_carlo_price` returns `MonteCarloResult(price, standard_error, confidence_interval, num_paths, num_samples, antithetic)`; `convergence_study` returns a list of `ConvergenceRow`. Both are `@dataclass(frozen=True)`.
- **Alternatives**: a float (drops the error); a tuple (positional, easy to misread); a dict (no fixed schema, typos go unnoticed); a mutable class (results could be altered after the fact).
- **Consequences**: self-describing results, value equality (used by the reproducibility test), direct mapping to a C# `record`. Callers write `result.price` instead of `result`; the Black-Scholes API keeps returning floats because it has no error to report.

### ADR-010: Mandatory integer seed and a private generator

- **Status**: Accepted
- **Phase**: 3
- **Context**: tests and debugging require reproducible prices; the architecture rule says randomness only through an explicit seed or generator argument.
- **Decision**: `seed` is a required, keyword-only `int`; each call creates its own `random.Random(seed)` (Mersenne Twister) and draws normals with `normalvariate(0, 1)`. All simulation settings (`num_paths`, `seed`, `antithetic`) are keyword-only.
- **Alternatives**: optional seed defaulting to system entropy (silently non-reproducible); seeding the global `random` module (side effects on and from other code); accepting a generator object (more flexible for chaining runs, but a second way to pass randomness); `Random.gauss` (caches the second Box-Muller draw, not thread-safe); NumPy's `default_rng` (better generator, but a dependency).
- **Consequences**: identical inputs and seed give an identical result for a given Python version, and the global random state is untouched (tested). Sequences are not portable to C#: cross-language checks must be statistical (ADR-011). Python guarantees the stream of `random()` across versions but not of `normalvariate`.

### ADR-011: Statistical tolerance for Monte Carlo tests and shared cases

- **Status**: Accepted
- **Phase**: 3
- **Context**: a Monte Carlo price is random; comparing it to the analytical price with a fixed absolute tolerance either fails by chance or is so loose it proves nothing. Seeds do not give the same draws in Python and C#.
- **Decision**: the check is |MC − reference| ≤ k · SE with k = 4, using the standard error reported by the same run; the reference is always analytical. Shared cases use the tolerance type `standard_errors` in `tests/shared/monte_carlo_cases.json`, plus `absolute` for deterministic cases (SE = 0). Tests also bound the SE itself, so a huge error bar cannot make them pass.
- **Alternatives**: "reference inside the 95 % interval" (k = 1.96: one miss in twenty runs for a correct code, so a grid of checks would depend on the seed); a fixed absolute tolerance (scale-dependent, not tied to N); comparing to a stored Python MC output (circular, and not portable to C#).
- **Consequences**: a correct implementation fails a single check with probability about 6.3e-5; a bias of a few SE is detected. The rule needs enough paths for the CLT to apply (100 000 in the tests), and it cannot detect a bias smaller than about 4 SE.

### ADR-012: Rates code as three flat modules, not a `rates/` sub-package

- **Status**: Accepted
- **Phase**: 4
- **Context**: the plan named `rates/curve.py`, `rates/swaption_black.py`, `rates/hull_white.py`. The package is small (seven modules) and every other module is flat.
- **Decision**: `yield_curve.py`, `swaption.py`, `hull_white.py` at the top level of `quant_pricing`, all exported from `__init__.py`. `swaption.py` rather than `swaption_black.py` because it also holds the swap building blocks (schedule, annuity, forward swap rate) that Hull-White uses.
- **Alternatives**: a `rates/` sub-package (one more `__init__.py` and import level for three files; worth it only if the rates code grows, e.g. multi-curve, bootstrapping, SABR).
- **Consequences**: imports stay `from quant_pricing import ...` everywhere; moving to a sub-package later is a mechanical change with re-exports. The C# port may still group them in a `Rates` namespace.

### ADR-013: Yield curve: immutable object, log-linear interpolation on discount factors

- **Status**: Accepted
- **Phase**: 4
- **Context**: swaptions and Hull-White need DF(t) at arbitrary dates from a handful of pillars; the curve is used by many functions and must not change underneath them.
- **Decision**: a `YieldCurve` class built from (tenors, DFs) or (tenors, continuously compounded zero rates), pillars stored as tuples, with query methods. Interpolation: linear in ln DF (piecewise-constant instantaneous forwards), a pillar (0, 1) added, flat-forward extrapolation after the last pillar.
- **Alternatives**: free functions taking two lists (every call re-validates the pillars, and callers can pass inconsistent lists); linear on zero rates (sawtooth forwards); linear on DF (negative forwards possible); cubic spline or monotone convex (smooth forwards but non-local or a much longer algorithm). Detailed in theory section 5.
- **Consequences**: validation happens once at construction; queries are O(log n) by binary search; DF > 0 always; forwards are readable but discontinuous at pillars. No bootstrapping: the curve is an input.

### ADR-014: Hull-White in the state x = r − φ, Jamshidian closed form, exact Monte Carlo as the check

- **Status**: Accepted
- **Phase**: 4
- **Context**: the model must reprice the initial curve exactly; the roadmap asks for European swaptions consistent with Monte Carlo or tree prices.
- **Decision**: write r = x + φ with x an Ornstein-Uhlenbeck process; all formulas use P(0, ·) only, never θ(t) or f(0, t). European swaptions are priced by Jamshidian's decomposition (critical state by bracketing + bisection, then a sum of zero-coupon bond options using the shared `black_formula`). A Monte Carlo pricer that samples (x(T_0), ∫x) exactly at expiry validates the closed form within 4 SE (ADR-011). `HullWhiteModel` is a frozen dataclass validated in `__post_init__`; a and σ are inputs, not calibrated.
- **Alternatives**: the r-formulation with θ(t) (needs f(0,t) and its derivative, discontinuous with log-linear curves); numerical integration over x as the pricer (kept as the independent test reference); a trinomial tree (deferred with Bermudans, ADR-015); Newton for x* (faster, but needs a derivative and a safeguard; bisection on a monotone function cannot fail); Euler time stepping for the Monte Carlo (biased and unnecessary for a European payoff).
- **Consequences**: the fit P(0, T) = DF(T) holds to rounding for any (a, σ); a swaption costs about 0.2 ms; the Monte Carlo check is independent of the root search and of the bond option formula. The precision of V(t, T) degrades for very small a τ (documented); a = 0 (Ho-Lee) is rejected.

### ADR-015: Bermudan swaptions deferred

- **Status**: Accepted
- **Phase**: 4
- **Context**: the roadmap includes a Bermudan swaption "only if the scope remains manageable".
- **Decision**: not implemented in Phase 4; documented as the first extension of `hull_white.py` (theory section 7, "Bermudan swaptions: deferred").
- **Alternatives**: a Hull-White trinomial tree (branching geometry and j_max switch, forward induction with Arrow-Debreu prices to fit the curve, exercise dates on the grid, convergence study); a PDE in x (Crank-Nicolson, boundary conditions); Longstaff-Schwartz regression on the exact Monte Carlo paths (choice of basis functions, in-sample bias, a lower bound only). Each is a module of its own size, with its own tests and convergence behaviour to explain.
- **Consequences**: Phase 4 covers European exercise only. The delivered pieces (x-state, bond formula, exact sampler, Jamshidian as a European reference for a future tree) are the foundation for the extension. The owner can explain why Bermudans need a lattice or regression (continuation value depends on the state) without having to defend a rushed implementation.
