# C# port: `QuantPricing`

Planned for **Phase 5**. The C# library ports every model from the Python package, with the **same API** and the **same test cases**.

## Planned solution layout

```
csharp/
├── QuantPricing.sln
├── src/QuantPricing/               # Class library
│   ├── BlackScholes.cs
│   ├── Greeks.cs
│   ├── ImpliedVol.cs
│   ├── MonteCarlo.cs
│   └── Rates/
│       ├── Curve.cs
│       ├── SwaptionBlack.cs
│       └── HullWhite.cs
├── tests/QuantPricing.Tests/       # Unit tests and shared JSON case runner
└── benchmarks/QuantPricing.Benchmarks/  # BenchmarkDotNet
```

## API mapping

Names follow .NET conventions (PascalCase) but keep the same semantics, inputs and outputs as Python. For example, `black_scholes.price(...)` in Python maps to `BlackScholes.Price(...)` in C#. The full mapping table will be added in Phase 5.

## Validation

- **Unit tests**: run with `dotnet test`.
- **Shared test cases**: the test project loads the JSON files from `tests/shared/`, the same files used by the Python tests.
- **Continuous integration**: a GitHub Actions workflow will run both the Python and the C# test suites on every push.
- **Cross-validation report**: Python vs C# differences per case, with explanations.

## Running

> _To be completed in Phase 5._
