# C# port: `QuantPricing`

Phase 5. A C# (.NET 10) port of every model of the Python package `python/quant_pricing`, with the **same API** (names in PascalCase), the **same conventions**, the **same validation rules**, and the **same shared test cases** (`tests/shared/*.json`). No NuGet package is used: only the .NET base class library.

Design decisions: ADR-016 to ADR-022 in [docs/architecture.md](../docs/architecture.md). Oral walkthrough: "Phase 5" in [docs/interview-guide.md](../docs/interview-guide.md). Numerical notes: section 8 of [docs/theory.md](../docs/theory.md). Benchmarks: [docs/benchmarks.md](../docs/benchmarks.md).

## Requirements

The .NET SDK 10 (current LTS). Check with `dotnet --list-sdks`. If it is missing, the official script installs it in a user folder without root rights:

```bash
curl -sSL -o dotnet-install.sh https://dot.net/v1/dotnet-install.sh
chmod +x dotnet-install.sh
./dotnet-install.sh --channel LTS --install-dir "$HOME/dotnet"
export DOTNET_ROOT="$HOME/dotnet" PATH="$HOME/dotnet:$PATH"
```

Note: the script downloads the archive (about 240 MB) into `$TMPDIR` (default `/tmp`). On a machine with a small `/tmp`, set `TMPDIR` to a folder on a larger disk for the duration of the install, otherwise the extraction fails half-way.

## Build, test, benchmark

From the repository root:

```bash
# Build everything (library, tests, benchmarks); warnings are errors
dotnet build csharp/QuantPricing.slnx -c Release

# Run the 102 tests (44 unit tests + 58 shared JSON checks); exit code 0 if all pass, 1 otherwise
dotnet run --project csharp/tests/QuantPricing.Tests -c Release

# Python vs C# on the shared cases (Markdown table, exit code 0 if they agree)
python3 scripts/cross_validate.py

# Benchmarks (always in Release), and the Python counterpart
dotnet run --project csharp/benchmarks/QuantPricing.Benchmarks -c Release
python3 scripts/benchmark_python.py
```

The test runner prints one `PASS name` or `FAIL name` line per test, the failure message under each failing test, and a summary line `N passed, M failed, T total`. Test names are `module/property` for unit tests and `shared/<file>/<case id>/<output>` for the shared cases.

Why a console runner and not `dotnet test` with xUnit: in the environment where the port was built, `dotnet test` could not start its test host (vstest timeout), so no xUnit test could run. The runner has no dependency and fits in under 100 lines (ADR-019).

## Layout

```
csharp/
├── QuantPricing.slnx                      # Solution: the three projects below
├── src/QuantPricing/                      # Class library (net10.0)
│   ├── QuantPricing.csproj
│   ├── BlackScholes.cs                    # Price + shared helpers (d1/d2, discounting, deterministic case)
│   ├── Greeks.cs                          # Delta, Gamma, Vega, Theta, Rho
│   ├── ImpliedVol.cs                      # ImpliedVolatility (safeguarded Newton), ArbitrageBounds, ImpliedVolatilityException
│   ├── MonteCarlo.cs                      # MonteCarloPrice, ConvergenceStudy, MonteCarloResult, ConvergenceRow
│   ├── Rates/
│   │   ├── YieldCurve.cs                  # Log-linear DF curve, flat-forward extrapolation
│   │   ├── Swaption.cs                    # Schedule, annuity, forward swap rate, Black-76, Black swaption, SwaptionType
│   │   └── HullWhite.cs                   # HullWhiteModel, bonds, bond options, Jamshidian, exact Monte Carlo
│   ├── OptionType.cs                      # enum Call / Put
│   ├── Validation.cs                      # Input checks and exception policy
│   ├── NormalDistribution.cs              # Erf, Erfc, Cdf, Pdf, Z95 (no Math.Erf in .NET)
│   ├── NormalGenerator.cs                 # Seeded Box-Muller normal draws
│   └── Numerics.cs                        # Compensated sum (math.fsum), Expm1 (math.expm1)
├── tests/QuantPricing.Tests/              # Console test runner
│   ├── Program.cs                         # Entry point: run tests, or --values for the cross-validation script
│   ├── TestFramework.cs                   # TestRunner and Check assertions
│   ├── SharedCases.cs                     # Reads tests/shared/*.json, one test per (case, output)
│   ├── EquityTests.cs                     # Normal distribution, Black-Scholes, Greeks, implied vol, Monte Carlo
│   └── RatesTests.cs                      # Yield curve, swaptions, Hull-White
└── benchmarks/QuantPricing.Benchmarks/    # Stopwatch benchmarks (see docs/benchmarks.md)
    └── Program.cs
```

All public types are in the single namespace `QuantPricing`. Every public member has an XML doc comment (the build fails otherwise: `GenerateDocumentationFile` with warnings as errors).

## API mapping (Python → C#)

| Python | C# | Notes |
|--------|----|-------|
| `price(spot, strike, rate, dividend_yield, volatility, expiry, option_type)` | `BlackScholes.Price(spot, strike, rate, dividendYield, volatility, expiry, optionType)` | `optionType` is `OptionType.Call` / `OptionType.Put` instead of `"call"` / `"put"` (ADR-017) |
| `delta`, `gamma`, `vega`, `theta`, `rho` | `Greeks.Delta`, `Gamma`, `Vega`, `Theta`, `Rho` | Same signature as `Price`; same unscaled conventions |
| `implied_volatility(market_price, ..., initial_guess=0.2, volatility_tolerance=1e-10, max_iterations=100)` | `ImpliedVol.ImpliedVolatility(marketPrice, ..., initialGuess: 0.2, volatilityTolerance: 1e-10, maxIterations: 100)` | Same defaults |
| `arbitrage_bounds(...) -> (lower, upper)` | `ImpliedVol.ArbitrageBounds(...) -> (double Lower, double Upper)` | Named tuple |
| `ImpliedVolatilityError` | `ImpliedVolatilityException` | |
| `monte_carlo_price(..., *, num_paths, seed, antithetic=False)` | `MonteCarlo.MonteCarloPrice(..., numPaths, seed, antithetic: false)` | Name the settings at the call site, as Python forces with keyword-only arguments |
| `convergence_study(..., *, path_counts, seed, antithetic=False)` | `MonteCarlo.ConvergenceStudy(..., pathCounts, seed, antithetic: false)` | Returns `IReadOnlyList<ConvergenceRow>` |
| `MonteCarloResult`, `ConvergenceRow` (frozen dataclasses) | `MonteCarloResult`, `ConvergenceRow` (`record`s) | `ConfidenceInterval` is a `(Lower, Upper)` tuple |
| `Z_95` | `NormalDistribution.Z95` | |
| `YieldCurve(tenors, discount_factors)`, `YieldCurve.from_zero_rates(...)` | `new YieldCurve(tenors, discountFactors)`, `YieldCurve.FromZeroRates(...)` | Inputs copied; `Tenors`, `DiscountFactors` read-only |
| `curve.discount_factor(t)`, `zero_rate`, `forward_rate`, `instantaneous_forward_rate` | `curve.DiscountFactor(t)`, `ZeroRate`, `ForwardRate`, `InstantaneousForwardRate` | |
| `fixed_leg_schedule`, `annuity`, `forward_swap_rate`, `black_formula`, `black_swaption_price` | `Swaption.FixedLegSchedule`, `Annuity`, `ForwardSwapRate`, `BlackFormula`, `BlackSwaptionPrice` | `SwaptionType.Payer` / `Receiver` instead of `"payer"` / `"receiver"` |
| `HullWhiteModel(curve, mean_reversion, volatility)` | `new HullWhiteModel(curve, meanReversion, volatility)` | Immutable class, validated in the constructor |
| `zero_coupon_bond_price(model, t, maturity, state=0.0)` | `HullWhite.ZeroCouponBondPrice(model, t, maturity, state: 0.0)` | |
| `zero_coupon_bond_option_price(model, expiry, bond_maturity, strike, option_type)` | `HullWhite.ZeroCouponBondOptionPrice(model, expiry, bondMaturity, strike, optionType)` | |
| `jamshidian_swaption_price(model, expiry, swap_tenor, strike, swaption_type, payments_per_year=1, notional=1.0)` | `HullWhite.JamshidianSwaptionPrice(model, expiry, swapTenor, strike, swaptionType, paymentsPerYear: 1, notional: 1.0)` | |
| `monte_carlo_swaption_price(model, expiry, swap_tenor, strike, swaption_type, payments_per_year=1, notional=1.0, *, num_paths, seed)` | `HullWhite.MonteCarloSwaptionPrice(model, expiry, swapTenor, strike, swaptionType, numPaths, seed, paymentsPerYear: 1, notional: 1.0)` | Required settings before the optional ones (C# rule) |

Errors (ADR-018): `ArgumentOutOfRangeException` where Python raises `ValueError` for a value outside its domain (NaN and infinities included), `ArgumentException` for inconsistent inputs (both derive from `ArgumentException`), `ArgumentNullException` for null curves or lists. There is no `TypeError`: the compiler checks the types.

Other differences, all documented in [docs/theory.md](../docs/theory.md) section 8: the normal CDF is computed by the library (ADR-016), the random numbers come from Box-Muller on `System.Random` so seeds are not portable (ADR-020), `math.fsum` is replaced by a compensated sum.

## Minimal usage

```csharp
using QuantPricing;

double call = BlackScholes.Price(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, OptionType.Call);
double vol = ImpliedVol.ImpliedVolatility(call, 100.0, 100.0, 0.05, 0.0, 1.0, OptionType.Call);

MonteCarloResult mc = MonteCarlo.MonteCarloPrice(100.0, 100.0, 0.05, 0.0, 0.20, 1.0, OptionType.Call,
    numPaths: 100_000, seed: 42, antithetic: true);

YieldCurve curve = YieldCurve.FromZeroRates(new[] { 1.0, 5.0, 10.0 }, new[] { 0.03, 0.035, 0.04 });
double black = Swaption.BlackSwaptionPrice(curve, 5.0, 5.0, 0.04, 0.20, SwaptionType.Payer, paymentsPerYear: 2);
var model = new HullWhiteModel(curve, meanReversion: 0.05, volatility: 0.01);
double hw = HullWhite.JamshidianSwaptionPrice(model, 5.0, 5.0, 0.04, SwaptionType.Payer, paymentsPerYear: 2);
```

## Validation

- **Unit tests** (44): every module, with independent references (CPython `math.erf`/`math.erfc`, closed forms, textbook values) and invariants (put-call parity, finite differences, round trips, Monte Carlo within 4 standard errors, payer-receiver parity, Jamshidian vs exact Monte Carlo).
- **Shared cases** (58 tests): every case and output of `tests/shared/black_scholes_cases.json`, `monte_carlo_cases.json` and `rates_cases.json`, at the tolerance written in the file, plus a file-format check. These are the files the Python tests read.
- **Cross-validation report**: `scripts/cross_validate.py`, results below.

### Cross-validation results (measured)

Output of `python3 scripts/cross_validate.py` on 2026-12-11 (Python 3.12.3, .NET 10.0.16). "Tolerance vs reference" is the tolerance of the shared case against its independent reference; both languages must pass it, and closed-form values must also agree with each other within 1e-12.

#### Black-Scholes and Greeks

| Case | Output | Reference | Python | C# | abs(Py - C#) | Tolerance vs reference | Pass |
|---|---|---|---|---|---|---|---|
| bs_atm_call_s100_k100 | price | 10.45058357 | 10.450583572185565 | 10.450583572185565 | 0.0e+00 | 1.0e-05 | yes |
| bs_atm_call_s100_k100 | delta | 0.6368306512 | 0.6368306511756191 | 0.6368306511756191 | 0.0e+00 | 6.4e-07 | yes |
| bs_atm_call_s100_k100 | gamma | 0.01876201734 | 0.018762017345846895 | 0.018762017345846895 | 0.0e+00 | 1.9e-08 | yes |
| bs_atm_call_s100_k100 | vega | 37.52403469 | 37.52403469169379 | 37.52403469169379 | 0.0e+00 | 3.8e-05 | yes |
| bs_atm_call_s100_k100 | theta | -6.414027546 | -6.414027546438197 | -6.414027546438197 | 0.0e+00 | 6.4e-06 | yes |
| bs_atm_call_s100_k100 | rho | 53.23248155 | 53.232481545376345 | 53.232481545376345 | 0.0e+00 | 5.3e-05 | yes |
| bs_atm_put_s100_k100 | price | 5.573526022 | 5.573526022256971 | 5.573526022256971 | 0.0e+00 | 5.6e-06 | yes |
| bs_atm_put_s100_k100 | delta | -0.3631693488 | -0.3631693488243809 | -0.3631693488243809 | 0.0e+00 | 3.6e-07 | yes |
| bs_atm_put_s100_k100 | gamma | 0.01876201734 | 0.018762017345846895 | 0.018762017345846895 | 0.0e+00 | 1.9e-08 | yes |
| bs_atm_put_s100_k100 | vega | 37.52403469 | 37.52403469169379 | 37.52403469169379 | 0.0e+00 | 3.8e-05 | yes |
| bs_atm_put_s100_k100 | theta | -1.657880424 | -1.657880423934626 | -1.657880423934626 | 0.0e+00 | 1.7e-06 | yes |
| bs_atm_put_s100_k100 | rho | -41.8904609 | -41.89046090469506 | -41.89046090469506 | 0.0e+00 | 4.2e-05 | yes |
| bs_hull_call_s42_k40 | price | 4.76 | 4.759422392871535 | 4.759422392871528 | 7.1e-15 | 1.0e-02 | yes |
| bs_hull_put_s42_k40 | price | 0.81 | 0.8085993729000958 | 0.8085993729000958 | 0.0e+00 | 1.0e-02 | yes |
| bs_hull_index_call_dividend_yield | price | 51.83 | 51.83295679649086 | 51.83295679649086 | 0.0e+00 | 1.0e-02 | yes |
| bs_expiry_zero_call_itm | price | 10.0 | 10.0 | 10.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_call_itm | delta | 1.0 | 1.0 | 1.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_call_itm | gamma | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_call_itm | vega | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_call_itm | theta | -2.8 | -2.8 | -2.8 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_call_itm | rho | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_put_otm | price | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_put_otm | delta | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_put_otm | gamma | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_put_otm | vega | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_put_otm | theta | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_expiry_zero_put_otm | rho | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_zero_vol_call_itm_forward | price | 4.877057549928599 | 4.877057549928594 | 4.877057549928594 | 0.0e+00 | 1.0e-09 | yes |
| bs_zero_vol_call_itm_forward | delta | 1.0 | 1.0 | 1.0 | 0.0e+00 | 1.0e-09 | yes |
| bs_zero_vol_call_itm_forward | gamma | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-09 | yes |
| bs_zero_vol_call_itm_forward | vega | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-09 | yes |
| bs_zero_vol_call_itm_forward | theta | -4.75614712250357 | -4.75614712250357 | -4.75614712250357 | 0.0e+00 | 1.0e-09 | yes |
| bs_zero_vol_call_itm_forward | rho | 95.1229424500714 | 95.1229424500714 | 95.1229424500714 | 0.0e+00 | 1.0e-09 | yes |
| bs_zero_vol_put_otm_forward | price | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_zero_vol_put_otm_forward | delta | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_zero_vol_put_otm_forward | gamma | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_zero_vol_put_otm_forward | vega | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_zero_vol_put_otm_forward | theta | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |
| bs_zero_vol_put_otm_forward | rho | 0.0 | 0.0 | 0.0 | 0.0e+00 | 1.0e-12 | yes |

#### Rates

| Case | Output | Reference | Python | C# | abs(Py - C#) | Tolerance vs reference | Pass |
|---|---|---|---|---|---|---|---|
| curve_df_pillar | value | 0.835270211411272 | 0.835270211411272 | 0.835270211411272 | 0.0e+00 | 1.0e-14 | yes |
| curve_df_between_pillars | value | 0.9526573393058348 | 0.9526573393058348 | 0.9526573393058348 | 0.0e+00 | 1.0e-14 | yes |
| curve_df_extrapolated | value | 0.1998876140751445 | 0.19988761407514452 | 0.19988761407514452 | 0.0e+00 | 1.0e-14 | yes |
| curve_zero_rate_before_first_pillar | value | 0.03 | 0.03000000000000003 | 0.03000000000000003 | 0.0e+00 | 1.0e-14 | yes |
| curve_forward_rate_1y_2y | value | 0.035619708799623284 | 0.035619708799623284 | 0.035619708799623284 | 0.0e+00 | 1.0e-14 | yes |
| swap_rate_flat_curve | value | 0.060909067907033876 | 0.06090906790703367 | 0.06090906790703367 | 0.0e+00 | 1.0e-14 | yes |
| black_swaption_hull_example | value | 2.07 | 2.070981703686803 | 2.070981703686803 | 0.0e+00 | 5.0e-03 | yes |
| hw_zero_coupon_fits_curve | value | 0.6223205284019417 | 0.6223205284019417 | 0.6223205284019417 | 0.0e+00 | 1.0e-14 | yes |
| hw_swaption_zero_volatility | value | 0.04400164494981923 | 0.044001644949828174 | 0.04400164494982816 | 1.4e-17 | 1.0e-14 | yes |
| hw_swaption_5x5_payer | value | 0.02758974535061464 | 0.027589745350607733 | 0.027589745350607733 | 0.0e+00 | 1.0e-11 | yes |
| hw_swaption_5x5_receiver | value | 0.026156875733003737 | 0.02615687573300498 | 0.02615687573300498 | 0.0e+00 | 1.0e-11 | yes |
| hw_swaption_1x5_receiver | value | 0.009360251637482985 | 0.009360251637481106 | 0.009360251637481266 | 1.6e-16 | 1.0e-11 | yes |
| hw_swaption_2x10_payer | value | 0.009130857348637497 | 0.009130857348640394 | 0.009130857348640496 | 1.0e-16 | 1.0e-11 | yes |

#### Monte Carlo (independent runs: different generators)

| Case | Reference | Python price (SE) | C# price (SE) | Py - C# in combined SE | Both within tolerance |
|---|---|---|---|---|---|
| mc_atm_call_plain | 10.45058357 | 10.466861 (0.046388) | 10.477828 (0.046402) | -0.17 | yes |
| mc_atm_call_antithetic | 10.45058357 | 10.486690 (0.032926) | 10.451281 (0.032715) | +0.76 | yes |
| mc_atm_put_plain | 5.573526022 | 5.580567 (0.027516) | 5.551690 (0.027317) | +0.74 | yes |
| mc_hull_index_call_antithetic | 51.83 | 51.834962 (0.098255) | 51.617579 (0.097618) | +1.57 | yes |
| mc_expiry_zero_put | 10.0 | 10.000000 (0.000000) | 10.000000 (0.000000) | 0 (deterministic) | yes |

Overall: all cases agree

Reading: 48 of the 52 closed-form outputs are bit-identical; the other four differ by 1.4e-17 to 7.1e-15 (different `exp`/`log`/erf code and summation order). Monte Carlo prices differ because the random streams differ; the difference is measured in combined standard errors and stays within ±2, and each language passes its own 4-SE check against the analytical price.

## Continuous integration (to be added by the owner)

The workflow below runs both test suites and the cross-validation on every push. It is not in the repository because the token used in Phase 5 could not push files under `.github/workflows/` (missing `workflow` scope, ADR-022). To enable it, save it as `.github/workflows/ci.yml` and push with a token that has that scope.

```yaml
name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - uses: actions/setup-dotnet@v4
        with:
          dotnet-version: "10.0.x"
      - name: Python tests
        run: PYTHONPATH=python python3 -m unittest discover -s python/tests
      - name: C# build
        run: dotnet build csharp/QuantPricing.slnx -c Release
      - name: C# tests
        run: dotnet run --project csharp/tests/QuantPricing.Tests -c Release --no-build
      - name: Python vs C# cross-validation
        run: python3 scripts/cross_validate.py
```

## Limitations

- No CI yet (see above).
- The test runner has no filtering, no parallelism and no per-test timing.
- Seeds are `int` and not portable across languages; `System.Random` treats seeds `s` and `-s` the same.
- `NormalDistribution` favours an explainable method over speed (up to about 30 series terms or 60 continued-fraction levels per call).
- Same model limits as the Python package (no calendars or day counts, single curve, European exercise only, Hull-White parameters not calibrated).
