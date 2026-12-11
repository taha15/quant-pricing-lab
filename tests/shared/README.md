# Shared test cases (Python and C#)

This folder holds **language-agnostic test cases** in JSON. The Python test suite (`unittest`, via `python/tests/test_shared_*.py`) and the C# test suite (the console runner `csharp/tests/QuantPricing.Tests`, file `SharedCases.cs`, Phase 5) both load the same files, so the two implementations are validated against identical inputs and expectations.

## Principles

- **One source of truth.** A test case is written once and consumed by both languages.
- **Independent references.** Expected values come from a cited external source or from a checkable invariant, never from the output of either implementation alone.
- **Explicit tolerances.** Every case states its tolerance and whether it is absolute or relative.
- **Traceability.** Every case documents where its expected value comes from.

## Base format

One file per model family (`black_scholes_cases.json`, `monte_carlo_cases.json`, `rates_cases.json`), each containing a list of cases. The base format below was written in Phase 1; the refinements of each phase are listed further down:

```json
{
  "model": "<model family>",
  "version": 1,
  "cases": [
    {
      "id": "<unique case id>",
      "description": "<what this case checks>",
      "function": "<API function under test>",
      "inputs": { "<parameter>": "<value>" },
      "expected": { "<output>": "<reference value>" },
      "tolerance": { "type": "absolute | relative", "value": "<tolerance>" },
      "source": "<reference: book, page/table, closed form, or invariant>"
    }
  ]
}
```

For Monte Carlo cases, `expected` holds the analytical reference, and the check is statistical: the reference must fall within a confidence interval built from the reported standard error.

## Files

| File | Phase | Content |
|------|-------|---------|
| `black_scholes_cases.json` | 2 | Prices and Greeks: reference ATM call/put, Hull textbook examples, expiry 0 and volatility 0 cases |
| `rates_cases.json` | 4 | Yield curve (DF at, between and beyond pillars, zero rate, forward rate), forward swap rate, Hull's Black swaption example, Hull-White fit to the curve, Hull-White swaptions (σ = 0 closed form and four cases from independent numerical integration) |
| `monte_carlo_cases.json` | 3 | Monte Carlo prices checked statistically against analytical references: ATM call (plain and antithetic), ATM put, Hull index call with dividend yield, expiry 0 |

## Format used in Phase 2 (`black_scholes_cases.json`)

The planned format was refined so that one case can check several outputs computed from the same inputs:

- `inputs` holds the keyword arguments of the API (`spot`, `strike`, `rate`, `dividend_yield`, `volatility`, `expiry`, `option_type`).
- `expected` maps **API function names** (`price`, `delta`, `gamma`, `vega`, `theta`, `rho`) to their expected value; the runner calls each function with `inputs`. A case may list only some outputs (e.g. textbook examples give only the price).
- `tolerance` applies to every output of the case: `absolute` means |actual − expected| ≤ value, `relative` means |actual − expected| ≤ value × |expected|.
- Greeks use the library conventions: vega per unit of volatility, theta = ∂V/∂t per year, rho per unit of rate.
- The top-level `conventions` field repeats these rules for readers of the file alone.

## Format used in Phase 3 (`monte_carlo_cases.json`)

Same structure as the Black-Scholes file, with these differences:

- `settings` holds the keyword-only simulation settings of `monte_carlo_price`: `num_paths`, `seed`, `antithetic`.
- `expected.price` is always an **analytical** reference (closed form evaluated independently of the code, or a cited textbook value), never a stored Monte Carlo output.
- Tolerance type `standard_errors`: the check is |MC price − expected| ≤ value × SE, where SE is the standard error returned by the same run. All stochastic cases use 4 SE: a correct estimator misses with probability about 6.3e-5 per case, so a failure points to a bug, not to bad luck (ADR-011 in [docs/architecture.md](../../docs/architecture.md)). Rounded textbook references are used only where the rounding is far below one SE (Hull's 51.83: rounding ≤ 0.005, SE about 0.1).
- Tolerance type `absolute` is kept for deterministic cases (expiry 0), whose standard error is 0.
- Seeds are not portable: Python's `random.Random` and .NET's `System.Random` produce different draws for the same seed. The C# runner applies the statistical check with its own standard error and never compares its prices to Python's (ADR-020).

## Format used in Phase 4 (`rates_cases.json`)

- `curves` (top level) defines each curve once by `tenors` and continuously compounded `zero_rates`; a case refers to it by name in `curve`. Both languages must build it with the same interpolation (log-linear on DF, pillar (0, 1), flat-forward extrapolation).
- `function` names one API function: a curve method (`discount_factor`, `zero_rate`, `forward_rate`), a swap function taking the curve first (`forward_swap_rate`, `annuity`, `black_swaption_price`), or a Hull-White function taking the model first (`zero_coupon_bond_price`, `jamshidian_swaption_price`); `inputs` holds its keyword arguments.
- `model` gives the Hull-White parameters (`mean_reversion`, `volatility`) when needed.
- `expected.value` is a single number; tolerances are all `absolute`. Closed-form cases use 1e-14; Hull's example 0.005 (the textbook rounds to 2 decimals); the Hull-White swaptions 1e-11, their values coming from an independent numerical integration of the payoff (`swaption_by_integration` in `python/tests/test_hull_white.py`, 6400 Simpson intervals), not from Jamshidian's formula. These four values were also re-derived outside the library with NumPy/SciPy in the textbook short-rate formulation (differences ≤ 3e-15).

## Consumption by the C# runner (Phase 5)

`csharp/tests/QuantPricing.Tests/SharedCases.cs` reads the three files with `System.Text.Json`, finds them by walking up from the test binary to the folder that contains `tests/shared/`, and turns every (case, expected output) pair into one named test `shared/<model>/<case id>/<output>`. The JSON keeps Python's snake_case names; the runner maps them to the C# parameters (`dividend_yield` → `dividendYield`, `"call"` → `OptionType.Call`, `"payer"` → `SwaptionType.Payer`, `function: "jamshidian_swaption_price"` → `HullWhite.JamshidianSwaptionPrice`). Tolerances are applied exactly as written. The same program, run with `--values`, prints the C# value of every case; `scripts/cross_validate.py` uses it to compare Python and C# case by case.
