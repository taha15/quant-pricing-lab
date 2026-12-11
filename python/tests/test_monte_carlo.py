"""Unit tests for quant_pricing.monte_carlo.

Test groups and the property each one establishes:
- Convergence to Black-Scholes: on a grid of calls and puts, the Monte Carlo
  price is within 4 standard errors of the closed-form price (statistical
  tolerance, explained below), with and without antithetic variates.
- Standard error: it decreases like 1 / sqrt(N), and the confidence interval
  is exactly price -/+ 1.96 * standard error.
- Antithetic variates: on a documented case, they reduce the variance for the
  same number of payoff evaluations.
- Reproducibility: same seed, same result (bit for bit); different seeds,
  different results; the global ``random`` state is not touched.
- Edge cases: expiry 0, volatility 0 (exact price, zero standard error).
- Invalid inputs: market inputs (same rules as ``price``) and settings.

Why "4 standard errors" and not "inside the 95 % interval"?
If the code is correct, (MC - BS) / SE is approximately standard normal. A 95 %
interval misses the reference in 1 run out of 20, so a grid of 14 runs at
1.96 SE would be expected to contain a miss for some seeds: the test would
encode luck, not correctness. At 4 SE the two-sided probability of a miss is
about 6.3e-5 per run, so a failure points to a bug (a wrong drift, a missing
discount factor, a wrong variance formula), not to bad luck. The seeds are
fixed, so the tests are deterministic anyway; the 4-SE rule makes sure that
the chosen seed is not hand-picked to pass.

Run from the quant-pricing-lab folder:
    PYTHONPATH=python python3 -m unittest discover -s python/tests
"""

import math
import random
import statistics
import unittest

from quant_pricing import CALL, PUT, price
from quant_pricing.monte_carlo import (
    MIN_PATHS,
    MIN_PATHS_ANTITHETIC,
    Z_95,
    ConvergenceRow,
    MonteCarloResult,
    convergence_study,
    mean_and_standard_error,
    monte_carlo_price,
)

SEED = 42
NUM_PATHS = 100_000
TOLERANCE_IN_STANDARD_ERRORS = 4.0

# (spot, strike, rate, dividend_yield, volatility, expiry, option_type)
GRID = [
    (100.0, 100.0, 0.05, 0.00, 0.20, 1.00, CALL),        # reference ATM call
    (100.0, 100.0, 0.05, 0.00, 0.20, 1.00, PUT),         # reference ATM put
    (42.0, 40.0, 0.10, 0.00, 0.20, 0.50, CALL),          # Hull textbook example
    (42.0, 40.0, 0.10, 0.00, 0.20, 0.50, PUT),
    (930.0, 900.0, 0.08, 0.03, 0.20, 2.0 / 12.0, CALL),  # Hull index option, dividend yield
    (80.0, 100.0, 0.02, 0.03, 0.30, 2.00, CALL),         # OTM call, long expiry
    (120.0, 100.0, 0.03, 0.01, 0.25, 0.50, PUT),         # OTM put
]

ATM_CALL = (100.0, 100.0, 0.05, 0.0, 0.2, 1.0, CALL)


class TestConvergenceToBlackScholes(unittest.TestCase):
    def test_price_within_four_standard_errors(self):
        for case in GRID:
            reference = price(*case)
            for antithetic in (False, True):
                with self.subTest(case=case, antithetic=antithetic):
                    result = monte_carlo_price(*case, num_paths=NUM_PATHS, seed=SEED,
                                               antithetic=antithetic)
                    self.assertGreater(result.standard_error, 0.0)
                    distance = abs(result.price - reference) / result.standard_error
                    self.assertLessEqual(distance, TOLERANCE_IN_STANDARD_ERRORS,
                                         f"MC {result.price} vs BS {reference}, "
                                         f"SE {result.standard_error}")

    def test_standard_error_is_small_relative_to_price(self):
        # Guards against a test that passes only because the SE is huge:
        # at 100 000 paths the ATM call SE must be well below 1 % of the price.
        result = monte_carlo_price(*ATM_CALL, num_paths=NUM_PATHS, seed=SEED)
        self.assertLess(result.standard_error, 0.01 * price(*ATM_CALL))


class TestStandardErrorAndInterval(unittest.TestCase):
    def test_confidence_interval_is_price_plus_minus_z_times_se(self):
        result = monte_carlo_price(*ATM_CALL, num_paths=10_000, seed=SEED)
        lower, upper = result.confidence_interval
        self.assertAlmostEqual(lower, result.price - Z_95 * result.standard_error, delta=1e-12)
        self.assertAlmostEqual(upper, result.price + Z_95 * result.standard_error, delta=1e-12)

    def test_z_95_is_the_normal_quantile(self):
        # Independent check of the constant with the standard library.
        self.assertAlmostEqual(Z_95, statistics.NormalDist().inv_cdf(0.975), delta=1e-12)

    def test_standard_error_decreases_like_one_over_sqrt_n(self):
        # SE * sqrt(N) estimates the payoff standard deviation, a constant.
        # Across N = 4 000 ... 256 000 it must stay within 10 % of its value
        # at the largest N (the SE estimate itself fluctuates by a few % at
        # N = 4 000, so 10 % is a loose but meaningful bound; a code that
        # forgot the sqrt or divided by N would be off by a factor 8 or more).
        rows = convergence_study(*ATM_CALL, path_counts=[4_000, 16_000, 64_000, 256_000],
                                 seed=2024)
        scaled = [row.standard_error * math.sqrt(row.num_paths) for row in rows]
        for row, value in zip(rows, scaled):
            with self.subTest(num_paths=row.num_paths):
                self.assertAlmostEqual(value / scaled[-1], 1.0, delta=0.10)

    def test_mean_and_standard_error_on_known_sample(self):
        # Sample 1, 2, 3, 4: mean 2.5, unbiased variance 5/3, SE = sqrt(5/3 / 4).
        mean, standard_error = mean_and_standard_error([1.0, 2.0, 3.0, 4.0])
        self.assertEqual(mean, 2.5)
        self.assertAlmostEqual(standard_error, math.sqrt(5.0 / 12.0), delta=1e-15)

    def test_num_samples_and_flags(self):
        plain = monte_carlo_price(*ATM_CALL, num_paths=1_000, seed=SEED)
        paired = monte_carlo_price(*ATM_CALL, num_paths=1_000, seed=SEED, antithetic=True)
        self.assertIsInstance(plain, MonteCarloResult)
        self.assertEqual((plain.num_paths, plain.num_samples, plain.antithetic), (1_000, 1_000, False))
        self.assertEqual((paired.num_paths, paired.num_samples, paired.antithetic), (1_000, 500, True))


class TestAntitheticVariates(unittest.TestCase):
    def test_antithetic_reduces_variance_atm_call(self):
        # Documented case: reference ATM call, 100 000 payoff evaluations each.
        # A call payoff is increasing in Z, so payoff(Z) and payoff(-Z) are
        # negatively correlated and the pair average has less than half the
        # variance of a single payoff (see docs/theory.md, section 4).
        # Measured: variance ratio about 0.50 with seed 42.
        plain = monte_carlo_price(*ATM_CALL, num_paths=NUM_PATHS, seed=SEED)
        paired = monte_carlo_price(*ATM_CALL, num_paths=NUM_PATHS, seed=SEED, antithetic=True)
        variance_ratio = (paired.standard_error / plain.standard_error) ** 2
        self.assertLess(variance_ratio, 0.75)

    def test_antithetic_never_increases_variance_for_vanilla_payoffs(self):
        # Call and put payoffs are monotone in Z, so the reduction holds on the
        # whole grid (the gain varies: small for the OTM put of Hull's example).
        for case in GRID:
            with self.subTest(case=case):
                plain = monte_carlo_price(*case, num_paths=NUM_PATHS, seed=SEED)
                paired = monte_carlo_price(*case, num_paths=NUM_PATHS, seed=SEED, antithetic=True)
                self.assertLess(paired.standard_error, plain.standard_error)


class TestReproducibility(unittest.TestCase):
    def test_same_seed_same_result(self):
        for antithetic in (False, True):
            with self.subTest(antithetic=antithetic):
                first = monte_carlo_price(*ATM_CALL, num_paths=2_000, seed=7, antithetic=antithetic)
                second = monte_carlo_price(*ATM_CALL, num_paths=2_000, seed=7, antithetic=antithetic)
                self.assertEqual(first, second)

    def test_different_seeds_different_results(self):
        first = monte_carlo_price(*ATM_CALL, num_paths=2_000, seed=7)
        second = monte_carlo_price(*ATM_CALL, num_paths=2_000, seed=8)
        self.assertNotEqual(first.price, second.price)

    def test_global_random_state_is_untouched(self):
        random.seed(123)
        expected_next = random.random()
        random.seed(123)
        monte_carlo_price(*ATM_CALL, num_paths=1_000, seed=SEED)
        self.assertEqual(random.random(), expected_next)

    def test_convergence_study_rows(self):
        rows = convergence_study(*ATM_CALL, path_counts=[1_000, 4_000], seed=SEED)
        self.assertEqual([row.num_paths for row in rows], [1_000, 4_000])
        for row in rows:
            with self.subTest(num_paths=row.num_paths):
                self.assertIsInstance(row, ConvergenceRow)
                single = monte_carlo_price(*ATM_CALL, num_paths=row.num_paths, seed=SEED)
                self.assertEqual(row.price, single.price)
                self.assertEqual(row.black_scholes_price, price(*ATM_CALL))
                self.assertAlmostEqual(row.error, row.price - row.black_scholes_price, delta=1e-15)
                self.assertAlmostEqual(row.error_in_standard_errors,
                                       row.error / row.standard_error, delta=1e-12)


class TestEdgeCases(unittest.TestCase):
    def test_expiry_zero_is_intrinsic_value_with_zero_error(self):
        for spot, option_type, expected in ((110.0, CALL, 10.0), (110.0, PUT, 0.0),
                                            (90.0, CALL, 0.0), (90.0, PUT, 10.0)):
            with self.subTest(spot=spot, option_type=option_type):
                result = monte_carlo_price(spot, 100.0, 0.05, 0.02, 0.2, 0.0, option_type,
                                           num_paths=10, seed=SEED)
                self.assertEqual(result.price, expected)
                self.assertEqual(result.standard_error, 0.0)
                self.assertEqual(result.confidence_interval, (expected, expected))

    def test_zero_volatility_is_discounted_forward_payoff(self):
        spot, strike, rate, q, expiry = 100.0, 100.0, 0.05, 0.01, 1.0
        expected = spot * math.exp(-q * expiry) - strike * math.exp(-rate * expiry)
        result = monte_carlo_price(spot, strike, rate, q, 0.0, expiry, CALL,
                                   num_paths=10, seed=SEED, antithetic=True)
        self.assertAlmostEqual(result.price, expected, delta=1e-12)
        self.assertEqual(result.standard_error, 0.0)
        self.assertEqual(result.num_samples, 5)

    def test_deterministic_case_matches_black_scholes_exactly(self):
        rows = convergence_study(100.0, 90.0, 0.03, 0.0, 0.0, 1.0, CALL,
                                 path_counts=[10, 100], seed=SEED)
        for row in rows:
            self.assertEqual(row.error, 0.0)
            self.assertEqual(row.error_in_standard_errors, 0.0)
            self.assertTrue(row.reference_in_interval)

    def test_small_volatility_is_close_to_deterministic_price(self):
        # Continuity: sigma = 1e-6 goes through the simulation branch and must
        # land next to the sigma = 0 price (spread of S_T is about 1e-4).
        deterministic = price(110.0, 100.0, 0.03, 0.01, 0.0, 1.0, CALL)
        result = monte_carlo_price(110.0, 100.0, 0.03, 0.01, 1e-6, 1.0, CALL,
                                   num_paths=1_000, seed=SEED)
        self.assertAlmostEqual(result.price, deterministic, delta=1e-5)

    def test_minimum_path_counts_are_accepted(self):
        monte_carlo_price(*ATM_CALL, num_paths=MIN_PATHS, seed=SEED)
        monte_carlo_price(*ATM_CALL, num_paths=MIN_PATHS_ANTITHETIC, seed=SEED, antithetic=True)

    def test_deep_out_of_the_money_with_no_paths_in_the_money(self):
        # K = 250, S = 100, sigma = 20 %, T = 1: d2 is about -4.4, so a path
        # ends in the money with probability about 5e-6 and 1 000 paths almost
        # surely all pay 0. The estimate is then 0 with SE 0, although the
        # Black-Scholes price (about 4.8e-5) is > 0: the reported SE does not
        # see the events that were never sampled. This documents a known limit
        # of plain Monte Carlo on rare events (fix: importance sampling).
        result = monte_carlo_price(100.0, 250.0, 0.05, 0.0, 0.2, 1.0, CALL,
                                   num_paths=1_000, seed=SEED)
        self.assertEqual(result.price, 0.0)
        self.assertEqual(result.standard_error, 0.0)
        self.assertGreater(price(100.0, 250.0, 0.05, 0.0, 0.2, 1.0, CALL), 0.0)


class TestInvalidInputs(unittest.TestCase):
    VALID = dict(spot=100.0, strike=100.0, rate=0.05, dividend_yield=0.0,
                 volatility=0.2, expiry=1.0, option_type=CALL,
                 num_paths=100, seed=SEED, antithetic=False)

    def _run_with(self, **overrides):
        arguments = dict(self.VALID)
        arguments.update(overrides)
        return monte_carlo_price(**arguments)

    def test_value_errors(self):
        bad_values = [
            {"spot": 0.0}, {"strike": -1.0}, {"volatility": -0.1}, {"expiry": -1.0},
            {"rate": float("nan")}, {"option_type": "Call"},
            {"num_paths": 1}, {"num_paths": 0}, {"num_paths": -10},
            {"num_paths": 2, "antithetic": True},
            {"num_paths": 101, "antithetic": True},
        ]
        for override in bad_values:
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    self._run_with(**override)

    def test_type_errors(self):
        bad_types = [
            {"spot": "100"}, {"volatility": None},
            {"num_paths": 100.0}, {"num_paths": True},
            {"seed": None}, {"seed": 1.5}, {"seed": True},
            {"antithetic": 1}, {"antithetic": None},
        ]
        for override in bad_types:
            with self.subTest(override=override):
                with self.assertRaises(TypeError):
                    self._run_with(**override)

    def test_settings_are_validated_in_the_deterministic_case(self):
        with self.assertRaises(ValueError):
            self._run_with(expiry=0.0, num_paths=1)

    def test_settings_are_keyword_only(self):
        with self.assertRaises(TypeError):
            monte_carlo_price(*ATM_CALL, 100, SEED)  # noqa: the call itself is the test

    def test_convergence_study_invalid_path_counts(self):
        with self.assertRaises(ValueError):
            convergence_study(*ATM_CALL, path_counts=[], seed=SEED)
        with self.assertRaises(TypeError):
            convergence_study(*ATM_CALL, path_counts=1_000, seed=SEED)
        with self.assertRaises(ValueError):
            convergence_study(*ATM_CALL, path_counts=[1_000, 1], seed=SEED)


if __name__ == "__main__":
    unittest.main()
