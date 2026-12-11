# Oral Validation Guide

The final oral exam of the project, done in **one session**. The owner uses it to validate the oral exit criterion of every phase at once (see [roadmap.md](roadmap.md)): the whole project in 2 minutes without notes, then any module, picked at random, explained entirely, code included, in 2 minutes without rereading the code.

The answers themselves live in [interview-guide.md](interview-guide.md) (30-second pitch, 2-minute walkthrough, questions, trick question and pitfalls for every module), with the maths in [theory.md](theory.md) and the reasons for each choice in the decision log of [architecture.md](architecture.md). This guide sets the order, the timing, the figures and the pass criteria.

---

## 0. How to run the session

- **Duration**: about 4 hours of revision (section 1), then a 45-minute timed self-test (section 5). The self-test can be done on another day, but it must be done in one sitting.
- **Material**: this file, a timer, a sheet of paper (or a whiteboard), and a terminal at the repository root. A second person playing the interviewer is a plus, not a requirement.
- **Rule**: during the self-test, no document and no code may be open. Speaking out loud is mandatory: a silent "I know it" does not count.
- **Before starting**: re-run the evidence so that every figure you quote is one you have just seen.

```bash
PYTHONPATH=python python3 -m unittest discover -s python/tests          # 130 tests, OK
dotnet run --project csharp/tests/QuantPricing.Tests -c Release          # 102 passed, 0 failed
python3 examples/black_scholes_example.py
python3 examples/monte_carlo_example.py
python3 examples/rates_example.py
python3 scripts/cross_validate.py                                        # "Overall: all cases agree"
```

---

## 1. Revision order

Follow the dependency order of the code: each block reuses what the previous block established. For each step, read the 2-minute walkthrough in the interview guide, then open the code file and follow the call flow once, then say the walkthrough out loud without notes.

| # | Block | Read | Open in the code | Time |
|---|-------|------|------------------|------|
| 1 | Project design (Phase 1) | Interview guide Phase 1; ADR-001, ADR-002 | `tests/shared/black_scholes_cases.json` (one case: inputs, expected, tolerance, source) | 15 min |
| 2 | `black_scholes` | Theory §1; ADR-003, ADR-006 | `python/quant_pricing/black_scholes.py`: `price` → validation → `is_deterministic` → `d1_d2` → `norm_cdf` | 25 min |
| 3 | `greeks` | Theory §2; ADR-005 | `greeks.py`: one Greek end to end, then the deterministic branch | 20 min |
| 4 | `implied_vol` | Theory §3; ADR-004 | `implied_vol.py`: bounds → `_find_bracket` → loop | 25 min |
| 5 | `monte_carlo` | Theory §4; ADR-008 to ADR-011 | `monte_carlo.py`: `monte_carlo_price` → `simulate_samples` → `mean_and_standard_error` | 30 min |
| 6 | `yield_curve` | Theory §5; ADR-012, ADR-013 | `yield_curve.py`: `_segment` → `_segment_forward` → `_log_discount_factor` | 20 min |
| 7 | `swaption` | Theory §6 | `swaption.py`: `black_swaption_price` → `annuity` → `forward_swap_rate` → `black_formula` | 20 min |
| 8 | `hull_white` | Theory §7; ADR-014, ADR-015 | `hull_white.py`: `jamshidian_swaption_price` → `critical_state`; then `StateDiscountSampler` | 40 min |
| 9 | C# port and test runner | Theory §8; ADR-016 to ADR-020, ADR-022 | `csharp/src/QuantPricing/NormalDistribution.cs`, `csharp/tests/QuantPricing.Tests/SharedCases.cs` | 30 min |
| 10 | Benchmarks | `benchmarks.md`; ADR-021 | `csharp/benchmarks/QuantPricing.Benchmarks/Program.cs` (`Report`) | 15 min |
| 11 | Whole project | Section 2 below; theory §9; ADR-023 | — | 15 min |
| 12 | Figures | Section 4 below, read twice, then cover the value column and recite | — | 15 min |

After each block, answer the questions of that block in section 3 out loud before moving on.

---

## 2. Global pitch (2 minutes)

The script below is a model, not a text to memorise word for word. Each of its six beats must be present, in this order, with the figures.

> **1. What it is (15 s).** Quant Pricing Lab is a derivatives pricing library that I wrote twice, in Python and in C#, with the same API. Python is the research side, C# the production side. The code is readable rather than clever, and every choice is in a decision log.
>
> **2. What it prices (25 s).** Three blocks. Equity closed forms: Black-Scholes with dividends, the five Greeks, and implied volatility by a safeguarded Newton-Raphson. Simulation: a European Monte Carlo with exact GBM sampling, antithetic variates and a standard error on every price. Rates: a log-linear yield curve, Black swaptions under the annuity measure, and Hull-White one-factor fitted to the curve, with Jamshidian's formula for swaptions and an exact Monte Carlo to check it.
>
> **3. How I know it is right (30 s).** No expected value comes from my own code. The references are textbook examples, closed forms evaluated by hand, and an independent numerical integration for Hull-White. They sit in shared JSON files with their source and tolerance, and both languages test against the same files. On top of that I test invariants (put-call parity, payer-receiver parity, the fit to the curve) and convergence (Monte Carlo within 4 standard errors of the closed form).
>
> **4. Results (25 s).** 130 Python tests and 102 C# tests pass. Hull's swaption example comes out at 2.0710 against 2.07 in the book. Jamshidian matches the independent integration to 1e-11 and the Monte Carlo within 4 standard errors. Python and C# agree to 7e-15 on the closed forms. For the same scalar algorithms, C# is 8 to 17 times faster.
>
> **5. Limits (15 s).** European exercise only: I deferred Bermudans on purpose, because they need a lattice. A single curve, no day counts, no smile, and Hull-White's a and σ are inputs, not calibrated.
>
> **6. Next (10 s).** A Bermudan on a Hull-White trinomial tree, tested against Jamshidian, then calibration of σ to co-terminal swaptions.

---

## 3. Questions per module

For each module: give the 2-minute walkthrough first (eight beats: purpose, API, structure, algorithm, choices, errors, tests, limits), then answer these questions in 30 seconds each. The **key points** are what the answer must contain; the full answers are in [interview-guide.md](interview-guide.md).

### Phase 1: project design
| Question | Key points |
|----------|------------|
| Why two languages? | Research vs production; the port is an independent check of the Python code (ADR-001) |
| How do you know a price is correct? | Independent references + invariants + convergence; then cross-language agreement |
| Why shared JSON files? | One source of truth, a cited source per case, no drift between the suites (ADR-002) |
| Why compare Python and C# if both pass the JSON? | The reference tolerances are loose (0.005 for Hull's 2.07); direct comparison is at rounding level |

### `black_scholes`
| Question | Key points |
|----------|------------|
| Meaning of N(d1) and N(d2)? | N(d2): risk-neutral probability of exercise; e^{−qT}N(d1): delta (probability under the share measure) |
| What happens at σ = 0 or T = 0? | σ√T = 0 branch: discounted deterministic payoff; T = 0 gives the intrinsic value; continuous limit |
| Why `math.erf`? | One line, standard library; weakness in the far left tail (`erfc` is better), fixed in C# |
| What is validated and how? | `TypeError` for non-numbers incl. `bool`; `ValueError` for NaN/∞, S or K ≤ 0, σ or T < 0, unknown type; negative rates allowed |
| Trick: is an ATM call worthless at σ = 0? | No: S − K e^{−rT} = 4.877 with r = 5 % |

### `greeks`
| Question | Key points |
|----------|------------|
| Units of vega and theta? | Raw derivatives: vega per unit of vol (÷100 per point), theta = ∂V/∂t per year (÷365 per day) |
| How are they tested? | Central finite differences of `price`, hand references, call/put relations |
| What the finite-difference test cannot catch | An error inside `price` itself, which the derivative would share |
| When is theta positive? | Deep ITM put (or call with a high q): the carry term dominates |
| Trick: delta of an ATM call at expiry? | Undefined (kink): the function raises `ValueError` |

### `implied_vol`
| Question | Key points |
|----------|------------|
| Algorithm? | Bounds check → bracket [0, high] by doubling → Newton with analytical vega → bisection if the step leaves the bracket |
| Why not pure Newton? | Diverges or goes negative when vega is small |
| Stopping rule and why | Volatility step ≤ 1e-10, not a price tolerance (which depends on the price's scale) |
| What if it fails? | `ImpliedVolatilityError` with the last estimate; never a silent number |
| Trick: price below the lower bound? | No implied vol exists (arbitrage): `ValueError` naming the bound |

### `monte_carlo`
| Question | Key points |
|----------|------------|
| Why no time steps? | Exact GBM solution, path-independent payoff: one exact step, no bias |
| Standard error with antithetics? | On the N/2 pair averages, which are independent |
| Why 4 SE and not the 95 % interval? | 1.96 fails once in 20 for correct code; 4 SE has a miss probability of about 6.3e-5 |
| When do antithetics not help? | Payoffs that are symmetric (even) in Z; little gain when most paths pay 0 |
| Why is the seed mandatory and keyword-only? | Reproducibility is required, not optional; `100_000, 42` cannot be swapped by position |
| Trick: interval misses at 1 000 paths, bug? | No: expected once in 20, and the rows share their first draws; a bug is a bias that does not shrink |

### `yield_curve`
| Question | Key points |
|----------|------------|
| Interpolation and why | Linear in ln DF, so piecewise-constant forwards; positive DFs, local, readable |
| Extrapolation | Flat forward from the last segment (same formula, no special case) |
| Why a class? | Validated once, immutable, a type the other modules can check |
| Negative rates? | Allowed (DF > 1); only DF ≤ 0 is rejected |
| Trick: exact at pillars, so it reprices its swaps? | Here the pillars are the inputs; a bootstrapped curve reprices its swaps only with the same interpolation |

### `swaption`
| Question | Key points |
|----------|------------|
| Why Black under the annuity measure? | S = floating leg / A is a martingale with A as numeraire; payoff A·max(S − K, 0) |
| Payer: call or put? | Call on the swap rate = put on a coupon bond |
| Parity | Payer − receiver = A(S − K), the forward swap |
| Negative rates? | Lognormal model undefined for S ≤ 0 or K ≤ 0 → `ValueError`; fix: Bachelier or shifted lognormal |
| Trick: where is the discounting? | Inside A; multiplying by DF(T_0) again would discount twice |

### `hull_white`
| Question | Key points |
|----------|------------|
| Role of a and σ | σ absolute vol of r (1 % = 100 bp); a pulls rates back and damps long-rate volatility |
| Why does it fit the curve? | θ(t) absorbs the curve; in the x-state formula P(0, T) is returned exactly for any a, σ |
| Jamshidian in one minute | One factor → bonds monotone in x → unique x* → coupon-bond put = sum of zero-bond puts |
| How is it tested without a textbook value? | Independent integration (1e-11), exact Monte Carlo (4 SE), NumPy/SciPy re-derivation (3e-15), invariants |
| Why bisection for x*? | Monotone function, bracket found by doubling: cannot fail, no derivative needed |
| Why is the Bermudan deferred? | Needs continuation values per state: lattice or regression, a module of its own (ADR-015) |
| Trick: it fits all bonds, so it is calibrated? | Only θ(t); a and σ need option prices |

### C# port and test runner
| Question | Key points |
|----------|------------|
| Why do Python and C# differ in the last bits? | Different `exp`/`log`/erf code and summation order; max 7.1e-15 |
| Normal CDF without a library? | Positive-term series below 2, Laplace continued fraction (60 levels) above; N = ½erfc(−x/√2) |
| Why not xUnit? | `dotnet test` could not start its test host; console runner < 100 lines, exit code 0/1 (ADR-019) |
| Why do the Monte Carlo prices differ for the same seed? | Different uniform generators and normal algorithms; the check is statistical |
| Trick: they agree to 1e-15, so it is correct? | Agreement proves the port; correctness comes from the independent references |

### Benchmarks
| Question | Key points |
|----------|------------|
| Protocol | Same workloads; 3 warm-ups, 7 timed runs, median and minimum, checksum; 3 program runs |
| Results and why | 8× (BS) to 17× (MC antithetic); JIT-compiled code on unboxed doubles vs interpreted bytecode |
| Why 3 warm-ups? | With 1, the C# medians were unstable (tiered JIT) |
| Trick: write everything in C#? | Plain-Python loops only, no NumPy; one machine; a narrow conclusion |

### Whole project
| Question | Key points |
|----------|------------|
| What would break in production? | Conventions (day counts, multi-curve), negative rates in Black, no calibration or smile, scalar speed, no CI |
| What next? | Bermudan tree, σ calibration, Bachelier, CI; longer term Heston, local vol, multi-curve, xVA |
| Decision to change with hindsight? | `erf` → `erfc` in Python (ADR-003); an `all_greeks` function (ADR-005) |

---

## 4. Figures to know by heart

Every figure below was re-checked for v1.0.0 by running the command or reading the file in the "Source" column. Quote them with their context (inputs, units) or not at all.

### Project
| Figure | Value | Source |
|--------|-------|--------|
| Python tests | 130 (10 test files) | `python -m unittest discover` |
| C# tests | 102 = 44 unit + 58 shared (57 outputs + 1 file-format test) | C# runner summary line |
| Shared outputs per file | 39 Black-Scholes/Greeks, 5 Monte Carlo, 13 rates | `scripts/cross_validate.py` |
| Decision log | ADR-001 to ADR-023 | `architecture.md` |
| Version | 1.0.0 | `__init__.py`, `QuantPricing.csproj` |

### Black-Scholes, Greeks, implied volatility (S = K = 100, r = 5 %, q = 0, σ = 20 %, T = 1)
| Figure | Value | Source |
|--------|-------|--------|
| d1, d2 | 0.35, 0.15 | Theory §1 (hand evaluation) |
| Call, put | 10.4506, 5.5735 | `black_scholes_example.py`; reference 10.45058357 / 5.573526022 |
| Parity C − P | 4.8771 = 100 − 100e^{−0.05} | Same example |
| Delta call / put | 0.6368 / −0.3632 | Same example |
| Gamma | 0.01876 | Same example |
| Vega | 37.52 per unit of vol (0.3752 per vol point) | Same example |
| Theta call / put | −6.414 / −1.658 per year | Same example |
| Rho call / put | 53.23 / −41.89 per unit of rate | Same example |
| Hull's examples | 4.76 / 0.81 (S = 42, K = 40, r = 10 %, T = 0.5); index call 51.83 | Hull; code 4.7594 / 0.8086 / 51.8330 |
| Implied vol settings | tolerance 1e-10, max 100 iterations, bracket up to 1000 | `implied_vol.py` constants |

### Monte Carlo
| Figure | Value | Source |
|--------|-------|--------|
| Call, 100 000 paths, seed 42 | plain 10.4669 (SE 0.0464); antithetic 10.4867 (SE 0.0329) | `monte_carlo_example.py` |
| SE·√N | ≈ 14.7 to 15.2 plain, ≈ 10.3 to 10.5 antithetic | Convergence tables, seed 2024 |
| Variance ratio antithetic / plain | ≈ 0.50 on the ATM call (0.25 to 0.80 across the test grid) | Theory §4 |
| Test rule | abs(MC − BS) ≤ 4 SE; miss probability ≈ 6.3e-5 | ADR-011 |
| Z_95 | 1.959964 | `monte_carlo.py` |
| Paths for SE = 0.01 | ≈ 2.2 million plain, ≈ 1.1 million antithetic | (14.7 / 0.01)², (10.4 / 0.01)² |

### Rates
| Figure | Value | Source |
|--------|-------|--------|
| Hull's swaption | forward swap rate 6.0909 %, value 2.0710 (book 2.07) | `rates_example.py` |
| Example 5y×5y semi-annual | A = 3.749398, S = 4.0382 % | Same example |
| ATM payer, a = 5 %, σ = 1 % | Jamshidian 0.026871, MC 0.026892 (SE 0.000112), Black at 20 % 0.026790 | Same example |
| Hull-White fit | P(0, T) = DF(T) to 1e-15 | `test_hull_white.py` |
| Jamshidian checks | integration 1e-11; NumPy/SciPy 3e-15; MC within 4 SE | Theory §7 |
| x* search | bisection to 1e-14, about 48 halvings | Theory §7 |
| Speed of one swaption | about 0.2 ms in Python (Jamshidian); 16 µs in C# | Theory §7; `benchmarks.md` |

### C# port and benchmarks
| Figure | Value | Source |
|--------|-------|--------|
| Cross-validation, closed forms | 48 of 52 bit-identical, max difference 7.1e-15 (Hull's call) | `cross_validate.py` |
| Cross-validation, Monte Carlo | −0.17 to +1.57 combined SE | `cross_validate.py` |
| erf in C# | series below 2, continued fraction above (60 levels); erf error ≤ 1.2e-15 in absolute value | Theory §8 |
| Speed-up C# vs Python | BS 8.1×, Jamshidian 13.1×, MC plain 14.2×, MC antithetic 17.1× | `benchmarks.md` |
| Black-Scholes per price | 0.28 µs C#, 2.3 µs Python | `benchmarks.md` |

---

## 5. Timed self-test (45 minutes)

Do it in one sitting, with everything closed. Time each part, and write the times and the misses on the record sheet (section 7).

| Part | Task | Time limit |
|------|------|------------|
| A | Global pitch (section 2), out loud | 2 min (stop at 2:15) |
| B | Three modules drawn at random (command below): full 2-minute walkthrough each | 3 × 2 min |
| C | For each drawn module, its trick question from the interview guide (read by the interviewer, or drawn from section 3) | 3 × 1 min |
| D | Whiteboard, without notes: (1) d1, d2 and the call formula; (2) the antithetic variance formula and why it helps for monotone payoffs; (3) the forward swap rate and the Black swaption formula; (4) Jamshidian's decomposition in four lines | 4 × 3 min |
| E | Rapid fire: 15 figures from section 4, chosen at random by covering the value column | 15 × 15 s |
| F | Two project questions: "what would break in production?" and "what would you change with hindsight?" | 2 × 1 min |
| G | Code question: for one drawn module, list from memory its public function signature, the exceptions it raises and on which inputs, and the names of its test groups | 3 min |

Random draw (run once, before starting part B):

```bash
python3 -c "import random; print(random.sample(['black_scholes','greeks','implied_vol','monte_carlo','yield_curve','swaption','hull_white','csharp_port','benchmarks'], 3))"
```

The total, including transitions, is about 45 minutes. If one part runs far over time, stop it and count it as failed; do not stretch the session.

---

## 6. Pass criteria

The project, and every phase with it, is validated when **all** of the following hold in one self-test session.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | Global pitch | ≤ 2 min 15 s, all six beats present, at least four correct figures, no wrong figure |
| 2 | Module walkthroughs | Each of the three drawn modules in ≤ 2 min 15 s, with all eight beats (purpose, API, structure, algorithm, choices, errors, tests, limits); at most one beat weak, none missing |
| 3 | Code, not only maths | In each walkthrough: the public signature, at least one exception with its trigger, and at least one test group with what it proves |
| 4 | Trick questions | 3 of 3 answered correctly |
| 5 | Whiteboard | 4 of 4 derivations correct (minor notation slips allowed) |
| 6 | Figures | At least 13 of 15 correct; **zero invented figures** (saying "I don't remember" is fine, a wrong number stated as fact is not) |
| 7 | Project questions | Both answers name concrete items (e.g. day counts, multi-curve, ADR-003) |
| 8 | Honesty about limits | The limits (European only, single curve, not calibrated, CI not active) come up without prompting at least once |

**Failure rule**: any missed criterion means re-studying the blocks concerned (section 1), then redoing the whole self-test after at least one day, with a new random draw. Over two or three sessions, every module should have been drawn at least once. Keep drawing until it has, or explain the modules never drawn as additional part-B items.

**Signing off**: when the criteria are met, record the date in the record sheet, replace "owner oral validation pending" by "validated on <date>" in the phase headings of [roadmap.md](roadmap.md), and mention the validation in the README phase table.

---

## 7. Record sheet

Copy this table for each attempt.

| Date | Part | Item | Time | Result (pass / weak / fail) | What to re-study |
|------|------|------|------|-----------------------------|------------------|
| | A | Global pitch | | | |
| | B | Module 1: … | | | |
| | B | Module 2: … | | | |
| | B | Module 3: … | | | |
| | C | Trick questions | | / 3 | |
| | D | Whiteboard | | / 4 | |
| | E | Figures | | / 15 | |
| | F | Project questions | | / 2 | |
| | G | Code question | | | |
| | | **Overall** | | | |
