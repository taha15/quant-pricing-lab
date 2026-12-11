# Shared test cases (Python and C#)

This folder holds **language-agnostic test cases** in JSON. The Python test suite (`unittest`, via `python/tests/test_shared_cases.py`) and the C# test suite (`dotnet test`, Phase 5) both load the same files, so the two implementations are validated against identical inputs and expectations.

## Principles

- **One source of truth.** A test case is written once and consumed by both languages.
- **Independent references.** Expected values come from a cited external source or from a checkable invariant, never from the output of either implementation alone.
- **Explicit tolerances.** Every case states its tolerance and whether it is absolute or relative.
- **Traceability.** Every case documents where its expected value comes from.

## Planned format

One file per model family (e.g. `black_scholes.json`, `implied_vol.json`, `monte_carlo.json`, `swaption_black.json`, `hull_white.json`), each containing a list of cases:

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

For Monte Carlo cases, `expected` will hold the analytical reference, and the check is statistical: the reference must fall within a confidence interval built from the reported standard error.

## Files

| File | Phase | Content |
|------|-------|---------|
| `black_scholes_cases.json` | 2 | Prices and Greeks: reference ATM call/put, Hull textbook examples, expiry 0 and volatility 0 cases |

## Format used in Phase 2 (`black_scholes_cases.json`)

The planned format was refined so that one case can check several outputs computed from the same inputs:

- `inputs` holds the keyword arguments of the API (`spot`, `strike`, `rate`, `dividend_yield`, `volatility`, `expiry`, `option_type`).
- `expected` maps **API function names** (`price`, `delta`, `gamma`, `vega`, `theta`, `rho`) to their expected value; the runner calls each function with `inputs`. A case may list only some outputs (e.g. textbook examples give only the price).
- `tolerance` applies to every output of the case: `absolute` means |actual − expected| ≤ value, `relative` means |actual − expected| ≤ value × |expected|.
- Greeks use the library conventions: vega per unit of volatility, theta = ∂V/∂t per year, rho per unit of rate.
- The top-level `conventions` field repeats these rules for readers of the file alone.
