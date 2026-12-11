# Examples

Runnable examples, added phase by phase. Each example states its inputs and links to the relevant section of [docs/theory.md](../docs/theory.md).

## Available

| Phase | File | What it shows |
|-------|------|---------------|
| 2 | [`black_scholes_example.py`](black_scholes_example.py) | Price and the five Greeks of a call and a put (S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1), put-call parity check, implied volatility recovered from the call price |
| 3 | [`monte_carlo_example.py`](monte_carlo_example.py) | Monte Carlo vs Black-Scholes for the same call and put (plain and antithetic, 100 000 paths, seed 42): price, error, standard error, 95 % interval, run time; convergence tables from 1 000 to 256 000 paths with SE·√N (see [theory.md](../docs/theory.md#4-monte-carlo-phase-3), "Measured convergence") |
| 4 | [`rates_example.py`](rates_example.py) | Yield curve table (DF, zero, instantaneous forward, extrapolation); 5y×5y annuity and forward swap rate; Hull's textbook swaption (6.0909 %, 2.07); Hull-White fit to the curve; 5y×5y swaptions at three strikes: Black vs Hull-White Jamshidian vs Hull-White Monte Carlo with standard errors (see [theory.md](../docs/theory.md#7-hull-white-one-factor-phase-4)) |

Run from the repository root:

```bash
python3 examples/black_scholes_example.py
python3 examples/monte_carlo_example.py
python3 examples/rates_example.py
```

No installation is needed: the scripts add `python/` to the import path themselves.

## Possible extensions

All the examples planned during the phases are delivered: the yield curve and the Black vs Hull-White swaption comparison are in `rates_example.py`, and the Python vs C# comparison is done by `scripts/cross_validate.py` and the benchmark programs (see the main [README](../README.md)). Not done, and listed as extensions:

| Idea | Why it is not in v1.0.0 |
|------|-------------------------|
| Plot the Greeks as a function of spot | Would need a plotting library; the project uses the standard library only |
| Bermudan vs European swaption | Bermudan swaptions are deferred (ADR-015 in [docs/architecture.md](../docs/architecture.md)) |
| A C# examples project | The C# usage is shown in [csharp/README.md](../csharp/README.md); the console test runner and the benchmarks already exercise the whole API |
