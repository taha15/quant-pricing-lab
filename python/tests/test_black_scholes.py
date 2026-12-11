"""Unit tests for quant_pricing.black_scholes.

Test groups and the property each one establishes:
- Reference values: prices match values computed independently of the code
  (closed form evaluated by hand, textbook examples).
- Put-call parity: C - P = S e^{-qT} - K e^{-rT} on a grid (model-free invariant).
- No-arbitrage bounds and monotonicity in volatility.
- Edge cases: expiry == 0, volatility == 0, continuity of the limits.
- Invalid inputs: explicit TypeError / ValueError.

Run from the repository root:
    PYTHONPATH=quant-pricing-lab/python python3 -m unittest discover -s quant-pricing-lab/python/tests
"""

import math
import unittest

from quant_pricing import CALL, PUT, price
from quant_pricing.black_scholes import norm_cdf, norm_pdf

# (spot, strike, rate, dividend_yield, volatility, expiry)
GRID = [
    (100.0, 100.0, 0.05, 0.00, 0.20, 1.00),   # at the money
    (120.0, 100.0, 0.03, 0.01, 0.25, 0.50),   # call in the money
    (80.0, 100.0, 0.02, 0.03, 0.30, 2.00),    # call out of the money, dividend yield
    (100.0, 110.0, -0.01, 0.00, 0.15, 0.25),  # negative rate
    (100.0, 100.0, 0.00, 0.00, 0.60, 3.00),   # high volatility, long expiry
    (50.0, 100.0, 0.05, 0.00, 0.20, 0.10),    # deep out of the money call
    (200.0, 100.0, 0.05, 0.00, 0.20, 0.10),   # deep in the money call
]


class TestNormalDistribution(unittest.TestCase):
    def test_cdf_known_values(self):
        # Standard normal table values.
        self.assertEqual(norm_cdf(0.0), 0.5)
        self.assertAlmostEqual(norm_cdf(1.959963984540054), 0.975, places=12)
        self.assertAlmostEqual(norm_cdf(-1.959963984540054), 0.025, places=12)

    def test_cdf_symmetry(self):
        for x in (0.1, 0.5, 1.0, 2.5, 5.0):
            self.assertAlmostEqual(norm_cdf(x) + norm_cdf(-x), 1.0, places=14)

    def test_pdf_at_zero(self):
        self.assertAlmostEqual(norm_pdf(0.0), 1.0 / math.sqrt(2.0 * math.pi), places=15)


class TestReferenceValues(unittest.TestCase):
    def test_atm_call_and_put(self):
        # S=100 K=100 r=5% q=0 sigma=20% T=1: d1 = 0.35, d2 = 0.15.
        # Independent hand evaluation: call 10.45058357, put 5.573526022.
        # Commonly quoted textbook values: 10.4506 and 5.5735.
        call = price(100.0, 100.0, 0.05, 0.0, 0.2, 1.0, CALL)
        put = price(100.0, 100.0, 0.05, 0.0, 0.2, 1.0, PUT)
        self.assertAlmostEqual(call, 10.45058357, delta=1e-7)
        self.assertAlmostEqual(put, 5.573526022, delta=1e-7)

    def test_hull_textbook_example(self):
        # Hull, Options, Futures, and Other Derivatives, BSM worked example:
        # S=42 K=40 r=10% sigma=20% T=0.5 -> c = 4.76, p = 0.81 (2 decimals).
        self.assertAlmostEqual(price(42.0, 40.0, 0.1, 0.0, 0.2, 0.5, CALL), 4.76, delta=0.01)
        self.assertAlmostEqual(price(42.0, 40.0, 0.1, 0.0, 0.2, 0.5, PUT), 0.81, delta=0.01)

    def test_hull_index_option_with_dividend_yield(self):
        # Hull, options on stock indices worked example:
        # S=930 K=900 r=8% q=3% sigma=20% T=2/12 -> c = 51.83 (2 decimals).
        call = price(930.0, 900.0, 0.08, 0.03, 0.2, 2.0 / 12.0, CALL)
        self.assertAlmostEqual(call, 51.83, delta=0.01)


class TestInvariants(unittest.TestCase):
    def test_put_call_parity(self):
        for spot, strike, rate, q, vol, expiry in GRID:
            with self.subTest(spot=spot, strike=strike, rate=rate, q=q, vol=vol, expiry=expiry):
                call = price(spot, strike, rate, q, vol, expiry, CALL)
                put = price(spot, strike, rate, q, vol, expiry, PUT)
                forward_value = spot * math.exp(-q * expiry) - strike * math.exp(-rate * expiry)
                self.assertAlmostEqual(call - put, forward_value, delta=1e-9)

    def test_no_arbitrage_bounds(self):
        tolerance = 1e-12
        for spot, strike, rate, q, vol, expiry in GRID:
            with self.subTest(spot=spot, strike=strike, vol=vol, expiry=expiry):
                spot_pv = spot * math.exp(-q * expiry)
                strike_pv = strike * math.exp(-rate * expiry)
                call = price(spot, strike, rate, q, vol, expiry, CALL)
                put = price(spot, strike, rate, q, vol, expiry, PUT)
                self.assertGreaterEqual(call, max(spot_pv - strike_pv, 0.0) - tolerance)
                self.assertLessEqual(call, spot_pv + tolerance)
                self.assertGreaterEqual(put, max(strike_pv - spot_pv, 0.0) - tolerance)
                self.assertLessEqual(put, strike_pv + tolerance)

    def test_price_increases_with_volatility(self):
        for option_type in (CALL, PUT):
            prices = [price(100.0, 105.0, 0.02, 0.01, vol, 1.0, option_type)
                      for vol in (0.05, 0.1, 0.2, 0.4, 0.8)]
            with self.subTest(option_type=option_type):
                self.assertEqual(prices, sorted(prices))
                self.assertEqual(len(set(prices)), len(prices))


class TestEdgeCases(unittest.TestCase):
    def test_expiry_zero_is_intrinsic_value(self):
        self.assertEqual(price(110.0, 100.0, 0.05, 0.02, 0.2, 0.0, CALL), 10.0)
        self.assertEqual(price(110.0, 100.0, 0.05, 0.02, 0.2, 0.0, PUT), 0.0)
        self.assertEqual(price(90.0, 100.0, 0.05, 0.02, 0.2, 0.0, CALL), 0.0)
        self.assertEqual(price(90.0, 100.0, 0.05, 0.02, 0.2, 0.0, PUT), 10.0)
        self.assertEqual(price(100.0, 100.0, 0.05, 0.02, 0.2, 0.0, CALL), 0.0)
        self.assertEqual(price(100.0, 100.0, 0.05, 0.02, 0.2, 0.0, PUT), 0.0)

    def test_zero_volatility_is_discounted_forward_payoff(self):
        spot, strike, rate, q, expiry = 100.0, 100.0, 0.05, 0.01, 1.0
        spot_pv = spot * math.exp(-q * expiry)
        strike_pv = strike * math.exp(-rate * expiry)
        self.assertAlmostEqual(price(spot, strike, rate, q, 0.0, expiry, CALL),
                               spot_pv - strike_pv, delta=1e-12)
        self.assertEqual(price(spot, strike, rate, q, 0.0, expiry, PUT), 0.0)

    def test_small_volatility_converges_to_zero_volatility_price(self):
        # Off the kink, the general formula must tend to the deterministic one.
        for spot in (90.0, 110.0):
            for option_type in (CALL, PUT):
                with self.subTest(spot=spot, option_type=option_type):
                    limit = price(spot, 100.0, 0.03, 0.01, 0.0, 1.0, option_type)
                    near = price(spot, 100.0, 0.03, 0.01, 1e-6, 1.0, option_type)
                    self.assertAlmostEqual(near, limit, delta=1e-10)

    def test_small_expiry_converges_to_intrinsic_value(self):
        for spot in (90.0, 110.0):
            for option_type in (CALL, PUT):
                with self.subTest(spot=spot, option_type=option_type):
                    intrinsic = price(spot, 100.0, 0.05, 0.0, 0.2, 0.0, option_type)
                    near = price(spot, 100.0, 0.05, 0.0, 0.2, 1e-10, option_type)
                    self.assertAlmostEqual(near, intrinsic, delta=1e-6)

    def test_very_high_volatility_tends_to_upper_bound(self):
        spot, strike, rate, q, expiry = 100.0, 100.0, 0.05, 0.02, 1.0
        call = price(spot, strike, rate, q, 50.0, expiry, CALL)
        self.assertAlmostEqual(call, spot * math.exp(-q * expiry), delta=1e-9)

    def test_integer_inputs_are_accepted(self):
        self.assertAlmostEqual(price(100, 100, 0, 0, 0.2, 1, CALL),
                               price(100.0, 100.0, 0.0, 0.0, 0.2, 1.0, CALL), delta=1e-15)


class TestInvalidInputs(unittest.TestCase):
    VALID = dict(spot=100.0, strike=100.0, rate=0.05, dividend_yield=0.0,
                 volatility=0.2, expiry=1.0, option_type=CALL)

    def _price_with(self, **overrides):
        arguments = dict(self.VALID)
        arguments.update(overrides)
        return price(**arguments)

    def test_value_errors(self):
        bad_values = [
            {"spot": 0.0}, {"spot": -1.0},
            {"strike": 0.0}, {"strike": -5.0},
            {"volatility": -0.1},
            {"expiry": -0.5},
            {"rate": float("nan")}, {"dividend_yield": float("inf")},
            {"spot": float("inf")}, {"volatility": float("nan")},
            {"option_type": "Call"}, {"option_type": "straddle"}, {"option_type": None},
        ]
        for override in bad_values:
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    self._price_with(**override)

    def test_type_errors(self):
        for override in ({"spot": "100"}, {"volatility": None}, {"expiry": True}):
            with self.subTest(override=override):
                with self.assertRaises(TypeError):
                    self._price_with(**override)


if __name__ == "__main__":
    unittest.main()
