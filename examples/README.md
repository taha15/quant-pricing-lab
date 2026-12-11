# Examples

Runnable examples, added phase by phase. Each example states its inputs and links to the relevant section of [docs/theory.md](../docs/theory.md).

## Available

| Phase | File | What it shows |
|-------|------|---------------|
| 2 | [`black_scholes_example.py`](black_scholes_example.py) | Price and the five Greeks of a call and a put (S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1), put-call parity check, implied volatility recovered from the call price |
| 3 | [`monte_carlo_example.py`](monte_carlo_example.py) | Monte Carlo vs Black-Scholes for the same call and put (plain and antithetic, 100 000 paths, seed 42): price, error, standard error, 95 % interval, run time; convergence tables from 1 000 to 256 000 paths with SE·√N (see [theory.md](../docs/theory.md#4-monte-carlo-phase-3), "Measured convergence") |

Run from the repository root:

```bash
python3 examples/black_scholes_example.py
python3 examples/monte_carlo_example.py
```

No installation is needed: the scripts add `python/` to the import path themselves.

## Planned

| Phase | Planned example |
|-------|-----------------|
| 2 (optional) | Plot the Greeks as a function of spot (would need a plotting library, not added in Phase 2) |
| 4 | Build a yield curve and display discount factors and forward rates |
| 4 | Price a European swaption with Black and with Hull-White |
| 4 | Bermudan vs European swaption (if in scope) |
| 5 | Same example run in Python and C#, side-by-side results and timings |
