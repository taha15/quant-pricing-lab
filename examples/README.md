# Examples

Runnable examples, added phase by phase. Each example states its inputs and links to the relevant section of [docs/theory.md](../docs/theory.md).

## Available

| Phase | File | What it shows |
|-------|------|---------------|
| 2 | [`black_scholes_example.py`](black_scholes_example.py) | Price and the five Greeks of a call and a put (S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1), put-call parity check, implied volatility recovered from the call price |

Run from the folder that contains `quant-pricing-lab/`:

```bash
python3 quant-pricing-lab/examples/black_scholes_example.py
```

No installation is needed: the script adds `python/` to the import path itself.

## Planned

| Phase | Planned example |
|-------|-----------------|
| 2 (optional) | Plot the Greeks as a function of spot (would need a plotting library, not added in Phase 2) |
| 3 | Monte Carlo price vs Black-Scholes: convergence and confidence interval as N grows |
| 3 | Variance reduction from antithetic variates |
| 4 | Build a yield curve and display discount factors and forward rates |
| 4 | Price a European swaption with Black and with Hull-White |
| 4 | Bermudan vs European swaption (if in scope) |
| 5 | Same example run in Python and C#, side-by-side results and timings |
