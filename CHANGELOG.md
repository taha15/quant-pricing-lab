# Changelog

One entry per phase. Versions follow the package version (`python/quant_pricing/__init__.py` and `csharp/src/QuantPricing/QuantPricing.csproj`). Before 1.0.0 the minor version tracked the last completed phase. Test counts are cumulative.

## 1.0.0: Phase 6, final documentation

- README rewritten as the project's front page: pitch, skills demonstrated, phase table, Python/C# architecture, how to run both sides, verified results with their sources, limitations and extensions.
- `docs/interview-guide.md` completed: Phase 1 section, 2-minute walkthrough for every module, pitfalls per phase, project-level questions.
- New `docs/oral-validation.md`: one-session oral validation of the whole project (revision order, global pitch, questions per module, figures to know, timed self-test, pass criteria).
- `docs/theory.md`, `docs/architecture.md` (ADR-023) and `docs/roadmap.md` brought up to date; stale statements about planned work removed.
- Consistency fixes: run commands that pointed to an old `quant-pricing-lab/` folder, the leftover "planned" wording in `tests/shared/README.md` and `examples/README.md`, and one figure in `csharp/README.md`.
- Version set to 1.0.0 in both languages. No pricing code changed; Python 130 tests and C# 102 tests pass.

## 0.5.0: Phase 5, C# port, cross-validation, benchmarks

- C# (.NET 10) port of every model with the same API, no NuGet dependency: own `Erf`/`Erfc` (series and continued fraction), Box-Muller generator, compensated summation, `Expm1` (ADR-016 to ADR-020).
- Console test runner: 44 unit tests and 58 checks from the shared JSON files (102 tests) (ADR-019).
- `scripts/cross_validate.py`: closed forms agree to 7.1e-15 at worst; Monte Carlo agrees statistically.
- Stopwatch benchmarks in both languages: C# 8× to 17× faster (ADR-021, `docs/benchmarks.md`).
- CI workflow documented but not pushed (ADR-022).

## 0.4.0: Phase 4, interest rates

- `yield_curve.py`: log-linear interpolation on discount factors, flat-forward extrapolation (ADR-013).
- `swaption.py`: schedule, annuity, forward swap rate, Black-76, payer/receiver swaptions; Hull's example reproduced (2.0710 vs 2.07).
- `hull_white.py`: Hull-White one-factor in the state x = r − φ, bonds, bond options, Jamshidian swaptions, exact Monte Carlo check (ADR-014). Bermudan swaptions deferred (ADR-015).
- Shared cases `tests/shared/rates_cases.json`. 130 Python tests.

## 0.3.0: Phase 3, Monte Carlo

- `monte_carlo.py`: exact one-step GBM, antithetic variates, standard error and 95 % interval, mandatory seed, `MonteCarloResult` dataclass, convergence study (ADR-008 to ADR-011).
- Shared cases `tests/shared/monte_carlo_cases.json` with a 4-standard-error tolerance. 67 Python tests.

## 0.2.0: Phase 2, Black-Scholes, Greeks, implied volatility

- `black_scholes.py`, `greeks.py`, `implied_vol.py` (ADR-003 to ADR-007).
- Shared cases `tests/shared/black_scholes_cases.json`. 41 Python tests.

## 0.1.0: Phase 1, project skeleton

- Repository layout, license, working rules, roadmap, documentation skeletons, decision log (ADR-001, ADR-002).
