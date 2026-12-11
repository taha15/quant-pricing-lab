# Architecture

> Status (v1.0.0): complete. The Python package implements Phases 2 to 4 (`black_scholes`, `greeks`, `implied_vol`, `monte_carlo`, `yield_curve`, `swaption`, `hull_white`). Phase 5 ports all of them to C# (`csharp/`) and adds a shared-case test runner, a cross-validation script and benchmarks. Phase 6 changed documentation only (ADR-023). This document describes what is built; the decision log runs from ADR-001 to ADR-023.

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
- Inputs are validated at the public API boundary; internal helpers assume valid inputs. Policy (ADR-006): `TypeError` for a non-numeric input, `ValueError` with an explicit message for a value outside its domain, and a dedicated exception (`ImpliedVolatilityError`) for numerical failures. The C# port applies the same rules at the same places with .NET exception types (ADR-018).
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

Dependency graph (final; standard library only):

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

## C# projects (`csharp/`, Phase 5)

Solution `csharp/QuantPricing.slnx`, target framework `net10.0` (the .NET LTS release installed for this phase), no NuGet package anywhere.

| Project | Type | Responsibility |
|---------|------|----------------|
| `src/QuantPricing` | Class library | Port of every Python module, one file each, plus the building blocks Python gets from its standard library |
| `tests/QuantPricing.Tests` | Console program | 44 unit tests and the runner of the shared JSON cases (58 tests); exit code 0/1 (ADR-019). `--values` mode prints the C# value of every shared case for `scripts/cross_validate.py` |
| `benchmarks/QuantPricing.Benchmarks` | Console program | Stopwatch benchmarks mirrored by `scripts/benchmark_python.py` (ADR-021, [benchmarks.md](benchmarks.md)) |

Files of the library and their Python counterpart:

| C# file | Python counterpart | Content |
|---------|--------------------|---------|
| `BlackScholes.cs` | `black_scholes.py` | `Price`; internal `D1D2`, `DiscountedSpot`, `DiscountedStrike`, `IsDeterministic` |
| `Greeks.cs` | `greeks.py` | `Delta`, `Gamma`, `Vega`, `Theta`, `Rho` |
| `ImpliedVol.cs` | `implied_vol.py` | `ImpliedVolatility`, `ArbitrageBounds`, `ImpliedVolatilityException` |
| `MonteCarlo.cs` | `monte_carlo.py` | `MonteCarloPrice`, `ConvergenceStudy`, records `MonteCarloResult`, `ConvergenceRow` |
| `Rates/YieldCurve.cs` | `yield_curve.py` | `YieldCurve` (immutable class) |
| `Rates/Swaption.cs` | `swaption.py` | `FixedLegSchedule`, `Annuity`, `ForwardSwapRate`, `BlackFormula`, `BlackSwaptionPrice`; enum `SwaptionType` |
| `Rates/HullWhite.cs` | `hull_white.py` | `HullWhiteModel` (immutable class), `HullWhite.ZeroCouponBondPrice`, `ZeroCouponBondOptionPrice`, `JamshidianSwaptionPrice`, `MonteCarloSwaptionPrice` |
| `Validation.cs` | helpers of `black_scholes.py`, `yield_curve.py` | Input checks, .NET exception policy (ADR-018) |
| `OptionType.cs` | strings `"call"`/`"put"` | Enum `OptionType` (ADR-017) |
| `NormalDistribution.cs` | `math.erf` | `Erf`, `Erfc`, `Cdf`, `Pdf`, `Z95` (ADR-016) |
| `NormalGenerator.cs` | `random.Random.normalvariate` | Seeded Box-Muller generator (ADR-020) |
| `Numerics.cs` | `math.fsum`, `math.expm1` | `CompensatedSum` (Neumaier), `Expm1` (Taylor series below 0.5) |

Naming follows each language's conventions: `price` in Python becomes `BlackScholes.Price` in C#, `monte_carlo_price(..., num_paths=..., seed=...)` becomes `MonteCarlo.MonteCarloPrice(..., numPaths: ..., seed: ...)`. One namespace, `QuantPricing`; the `Rates/` folder only groups files (same reasoning as ADR-012). The full API mapping is in [csharp/README.md](../csharp/README.md).

Dependency graph inside the library (same shape as Python):

```
class              depends on
─────────────────  ─────────────────────────────────────────────────────
NormalDistribution System.Math only
Numerics           System.Math only
Validation         OptionType
BlackScholes       Validation, NormalDistribution
Greeks             BlackScholes (helpers), Validation, NormalDistribution
ImpliedVol         BlackScholes (Price, helpers), Greeks (Vega), Validation
NormalGenerator    System.Random
MonteCarlo         BlackScholes, Validation, NormalGenerator, Numerics, NormalDistribution (Z95)
YieldCurve         Validation
Swaption           YieldCurve, Validation, NormalDistribution, Numerics
HullWhite(Model)   YieldCurve, Swaption (BlackFormula, schedule, accruals), MonteCarlo
                   (MonteCarloResult, statistics, settings), NormalGenerator, Numerics
```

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
       Python (unittest)    C# (console runner, ADR-019)
                 │                    │
                 └──────► compare ◄───┘
                   within documented tolerance
```

- Each JSON test case contains the inputs, the expected output, the tolerance and the **source** of the expected value (see [tests/shared/README.md](../tests/shared/README.md)).
- Expected values come from independent references, never from either implementation alone.
- Both test suites load the same files. A case that fails in one language only points to a porting bug.
- Monte Carlo cases are checked statistically: the reference value must lie within a confidence interval built from the standard error. Python and C# random number generators differ, so exact agreement is not expected.
- `scripts/cross_validate.py` runs the C# program in `--values` mode and the Python library on every shared case and prints the Python vs C# differences per case. Measured in Phase 5: the closed-form outputs (39 Black-Scholes/Greek outputs, 13 rates cases) are bit-identical except four, the largest difference being 7.1e-15 (Hull's call); the Monte Carlo prices of the two languages differ by −0.17 to +1.57 combined standard errors, and each is within 4 of its own standard errors of the reference. The full table is in [csharp/README.md](../csharp/README.md).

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

### ADR-016: Own error function in C# (power series and continued fraction)

- **Status**: Accepted
- **Phase**: 5
- **Context**: the Python normal CDF uses `math.erf` (ADR-003). .NET's `System.Math` has no error function, and the shared cases need about 1e-12 accuracy (Hull-White swaptions are checked to 1e-11 absolute, Greeks to 1e-6 relative).
- **Decision**: `NormalDistribution.Erf`/`Erfc` computed from two textbook expansions with no fitted coefficient: the positive-term power series erf(x) = 2/√π · e^{−x²} · Σ 2ⁿx^{2n+1}/(1·3·…·(2n+1)) for |x| < 2, and Laplace's continued fraction for erfc at x ≥ 2, evaluated bottom-up over 60 levels. N(x) = 0.5·erfc(−x/√2). The method was prototyped in Python against `math.erf`/`math.erfc` before porting; the switch point was moved from 3 to 2 after measuring the relative error of 1 − erf near 3 (about 1e-12) against that of the continued fraction at 2 (1.1e-15).
- **Alternatives**: MathNet.Numerics (NuGet dependency for one function, code the owner cannot describe); W. J. Cody's or Hart's rational approximations (double precision, but tables of coefficients that cannot be explained); Abramowitz-Stegun 7.1.26 (error 1.5e-7, too coarse for the tolerances); numerical integration of e^{−t²} (slow, a quadrature to justify).
- **Consequences**: accuracy measured against CPython: |erf error| ≤ 1.2e-15, N(x) within 5e-13 relative at the test points; slower than a rational approximation (up to ~30 series terms or 60 divisions), irrelevant at the measured 0.28 µs per Black-Scholes price. The C# CDF is more accurate than Python's in the far left tail (no 1 + erf cancellation).

### ADR-017: Enums for the option and swaption types in C#

- **Status**: Accepted
- **Phase**: 5
- **Context**: Python passes `"call"`/`"put"` and `"payer"`/`"receiver"` as strings validated at run time.
- **Decision**: C# uses `enum OptionType { Call, Put }` and `enum SwaptionType { Payer, Receiver }`; the pricers still reject undefined enum values (reachable through a cast). The JSON runner maps the strings of the shared files to the enums.
- **Alternatives**: strings, as in Python (identical API text, but a typo compiles and fails only at run time); booleans such as `isCall` (unreadable at call sites, does not extend).
- **Consequences**: idiomatic, compile-time checked API; one documented difference from Python's signatures.

### ADR-018: .NET exception policy for the C# port

- **Status**: Accepted
- **Phase**: 5
- **Context**: Python's policy (ADR-006) is `TypeError` for a non-number, `ValueError` for a value outside its domain, dedicated exceptions for numerical failures. C# is statically typed and has its own exception conventions.
- **Decision**: `ArgumentOutOfRangeException` (parameter name, value and explicit message) where Python raises `ValueError` for one value outside its domain, NaN and infinities included; `ArgumentException` for inconsistent inputs (lists of different lengths, tenors not increasing, undefined enum, Greeks at the kink, swap tenor not a whole number of periods); `ArgumentNullException` for null references; `ImpliedVolatilityException` for the solver (Python's `ImpliedVolatilityError`); `ArithmeticException` when Jamshidian's critical state cannot be bracketed (Python's `ArithmeticError`). No equivalent of `TypeError`: the compiler rejects wrong types. All checks are in the same places and with the same rules as in Python, mostly through `Validation.cs`.
- **Alternatives**: a custom exception hierarchy (more types to learn, no gain over the BCL types every .NET developer knows); returning NaN (rejected in ADR-006 for the same reasons).
- **Consequences**: callers can catch `ArgumentException` for every input error (the other two are subclasses); messages match the Python ones.

### ADR-019: Console test runner instead of xUnit or NUnit

- **Status**: Accepted
- **Phase**: 5
- **Context**: `CLAUDE.md` names xUnit or NUnit for C#. In the Phase 5 environment the NuGet restore of an xUnit project worked, but `dotnet test` failed: the vstest console "failed to connect to testhost process after 90 seconds" and aborted the run, so no xUnit test could be executed. The tests also had to read the shared JSON files and fail with a non-zero exit code.
- **Decision**: `tests/QuantPricing.Tests` is a console program. `TestRunner` (a list of named test bodies; a test fails if its body throws) and `Check` (Close, RelativeClose, True, Equal, Throws) fit in under 100 lines. It prints PASS/FAIL per test and a summary, and exits with 0 or 1. It runs with `dotnet run --project csharp/tests/QuantPricing.Tests -c Release`. Same reasoning as ADR-007 (`unittest` instead of `pytest`).
- **Alternatives**: xUnit or NUnit with `dotnet test` (not runnable here; would add three NuGet packages); xUnit v3, which can run a test project as an executable (another framework and its conventions to explain for no gain at this size).
- **Consequences**: no dependency, readable output, works the same locally and in CI. No test filtering, parallel execution or IDE integration; moving to xUnit later only changes the wrapper (each `runner.Add` becomes a `[Fact]`), not the test logic. `CLAUDE.md` still names xUnit/NUnit and is left for the owner to update.

### ADR-020: Box-Muller normal generator on a seeded System.Random

- **Status**: Accepted
- **Phase**: 5
- **Context**: Python draws normals with `random.Random(seed).normalvariate` (ADR-010). .NET's `System.Random` has no normal sampler, and its uniform generator differs from Python's Mersenne Twister, so the streams cannot match anyway.
- **Decision**: `NormalGenerator(seed)` wraps a private `new Random(seed)` and applies the Box-Muller transform: R = √(−2 ln U1), angle 2πU2, normals R cos and R sin, the second cached for the next call. U1 = 1 − `NextDouble()` lies in (0, 1], so the logarithm is finite. Monte Carlo checks across languages are statistical (ADR-011).
- **Alternatives**: porting Python's Kinderman-Monahan method (more code, still different draws); Marsaglia's polar method (a rejection loop, same result); Ziggurat (fast, but precomputed tables); inverse-CDF sampling (needs an accurate inverse normal, which .NET does not have either); `Random.Shared` (not seedable).
- **Consequences**: exact normal draws, reproducible for a given seed (the seeded `Random` algorithm is fixed by .NET for compatibility), half as many uniform draws as normals. Seeds are `int`; `Random` uses |seed|, so seeds 5 and −5 give the same stream (checked), unlike Python. The unit tests check the mean and the standard deviation of 200 000 draws within 4 standard errors.

### ADR-021: Hand-written Stopwatch benchmarks instead of BenchmarkDotNet

- **Status**: Accepted
- **Phase**: 5
- **Context**: the roadmap suggests BenchmarkDotNet for C# and `timeit` or `pytest-benchmark` for Python. The goal is to compare the same algorithms in two languages and explain the result in two minutes.
- **Decision**: one small program per language with the same workloads, sizes, inputs, 3 warm-up runs, 7 timed runs, median and minimum, and a checksum; results with hardware and runtime in [benchmarks.md](benchmarks.md).
- **Alternatives**: BenchmarkDotNet (statistically richer, allocation reports, but a large NuGet dependency, a separate process model and a protocol different from the Python side); `pytest-benchmark` (a dependency; the tests use `unittest`); `timeit` (fine, but the hand-written loop keeps the two programs line-by-line comparable).
- **Consequences**: identical, transparent protocol in both languages, no dependency; less statistical rigour (no confidence interval on timings, no outlier analysis), mitigated by reporting medians and three program runs. The warm-up count was raised from 1 to 3 after measuring unstable C# medians with one warm-up.

### ADR-022: Continuous integration workflow written but not pushed

- **Status**: Accepted (to be revisited by the owner)
- **Phase**: 5
- **Context**: the roadmap's Phase 5 exit criteria include green CI. GitHub refuses pushes that create or change files under `.github/workflows/` unless the token has the `workflow` scope; the token available in the Phase 5 session has only `repo`, `read:org` and `gist`. The .NET SDK could be installed locally, so CI was not needed to build and test.
- **Decision**: build and test locally (both test suites green, outputs recorded in the pull request), and document a ready-to-use workflow in [csharp/README.md](../csharp/README.md) for the owner to add with a token that has the `workflow` scope.
- **Alternatives**: pushing the workflow anyway (the push would be rejected and block the branch); asking for a broader token (outside the session's control).
- **Consequences**: the "CI is green" exit criterion stays open until the owner adds the workflow; everything else in Phase 5 is verified locally.

### ADR-023: Phase 6 is documentation-only; version 1.0.0

- **Status**: Accepted
- **Phase**: 6
- **Context**: Phases 2 to 5 deliver the code, the tests and the cross-validation. Phase 6 is the final documentation and the oral validation material. The working rules allow pricing changes only to fix inconsistencies. A final review found inconsistencies in the documentation (run commands pointing to an old folder name, "planned" wording for delivered work, one misquoted figure) but none in the pricing code or the tests.
- **Decision**: change no pricing code in Phase 6. Fix the documentation inconsistencies, complete the interview guide, add a single oral validation guide (`docs/oral-validation.md`) and a changelog, and set the version to 1.0.0 in both languages (`__version__` and `<Version>`). Re-run every test, example and script, and take the README's figures from those runs.
- **Alternatives**: start the deferred Bermudan swaption (ADR-015) to "finish" the rates scope (rejected: a new module with its own convergence study, and it would arrive without time for the owner to learn it, against the explainability rule); refactor for style before 1.0.0 (rejected: risk without a measured benefit, and every line is already documented as it is); spread the oral validation material over the interview guide only (rejected: the owner needs one document to run the final exam in one sitting, with figures and pass criteria in one place).
- **Consequences**: v1.0.0 is the same code as v0.5.0, so every figure measured in Phases 2 to 5 still holds and was re-checked. The two items still open (oral validation, CI workflow) belong to the owner and are listed in the roadmap. `CLAUDE.md` still names `pytest` and xUnit/NUnit; the reasons for `unittest` and the console runner are in ADR-007 and ADR-019, and the owner decides whether to update that file.
