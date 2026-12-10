# Shared test cases (Python and C#)

This folder will hold **language-agnostic test cases** in JSON. The Python test suite (`pytest`) and the C# test suite (`dotnet test`) both load the same files, so the two implementations are validated against identical inputs and expectations.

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

> _No test cases yet. The first ones will be added in Phase 2. The format may be refined then and will be documented here._
