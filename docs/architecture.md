# Architecture

> Status: planned design (Phase 1). Module names may change during implementation. This document will be updated to match what is actually built.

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
- Inputs are validated at the public API boundary; internal helpers assume valid inputs. The exact policy (exceptions raised, messages) is defined in Phase 2 and recorded in the decision log.
- Pure functions: no global state, no hidden caching; randomness only through an explicit seed or generator argument.
- Dependencies are kept minimal and each one is justified (for example the normal CDF); a core algorithm is never delegated to a library the owner cannot describe.

## Planned Python modules (`python/quant_pricing/`)

| Module | Phase | Responsibility |
|--------|-------|----------------|
| `black_scholes.py` | 2 | European call/put prices under Black-Scholes |
| `greeks.py` | 2 | Analytical Greeks (Delta, Gamma, Vega, Theta, Rho) |
| `implied_vol.py` | 2 | Implied volatility solver |
| `monte_carlo.py` | 3 | GBM path simulation, European MC pricer, antithetic variates, standard error |
| `rates/curve.py` | 4 | Yield curve: discount factors, zero and forward rates, interpolation |
| `rates/swaption_black.py` | 4 | European swaption under the Black model |
| `rates/hull_white.py` | 4 | Hull-White 1F: bond prices, European swaption, Bermudan (if in scope) |

## Planned C# projects (`csharp/`)

| Project | Responsibility |
|---------|----------------|
| `QuantPricing` | Class library mirroring the Python modules (`BlackScholes`, `Greeks`, `ImpliedVol`, `MonteCarlo`, `Rates.Curve`, `Rates.SwaptionBlack`, `Rates.HullWhite`) |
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
        Python (pytest)        C# (dotnet test)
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
