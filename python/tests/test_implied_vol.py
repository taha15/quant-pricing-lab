"""Unit tests for quant_pricing.implied_vol.

Test groups and the property each one establishes:
- Round-trip: sigma -> price -> implied_volatility returns sigma, on a grid
  of calls and puts (ATM, ITM, OTM, dividend yield, negative rate, low and
  high volatility, short expiry).
- Reference prices: the 4-decimal textbook prices 10.4506 / 5.5735 give back
  sigma = 20 % within the precision implied by the rounding.
- Robustness: convergence from poor initial guesses (forces the bisection
  fallback when Newton would leave the bracket or vega is tiny).
- Errors: prices outside the no-arbitrage bounds, expiry == 0, invalid solver
  settings, non-convergence.
"""

import math
import unittest

from quant_pricing import (
    CALL,
    PUT,
    ImpliedVolatilityError,
    arbitrage_bounds,
    implied_volatility,
    price,
)

# (spot, strike, rate, dividend_yield, volatility, expiry, option_type)
ROUND_TRIP_CASES = [
    (100.0, 100.0, 0.05, 0.00, 0.20, 1.00, CALL),        # ATM call
    (100.0, 100.0, 0.05, 0.00, 0.20, 1.00, PUT),         # ATM put
    (120.0, 100.0, 0.03, 0.01, 0.25, 0.50, CALL),        # ITM call
    (120.0, 100.0, 0.03, 0.01, 0.25, 0.50, PUT),         # OTM put
    (90.0, 110.0, 0.02, 0.00, 0.30, 2.00, CALL),         # OTM call
    (80.0, 100.0, 0.05, 0.02, 0.35, 1.00, PUT),          # ITM put, dividend yield
    (110.0, 100.0, 0.01, 0.00, 0.15, 0.75, PUT),         # OTM put, low vol
    (100.0, 100.0, 0.00, 0.00, 1.50, 1.00, CALL),        # very high vol
    (100.0, 100.0, 0.00, 0.00, 0.05, 0.25, CALL),        # very low vol
    (100.0, 102.0, 0.03, 0.00, 0.40, 1.0 / 52.0, CALL),  # one-week expiry
    (100.0, 105.0, -0.005, 0.00, 0.20, 1.00, PUT),       # negative rate
]


class TestRoundTrip(unittest.TestCase):
    def test_round_trip(self):
        for spot, strike, rate, q, vol, expiry, option_type in ROUND_TRIP_CASES:
            with self.subTest(spot=spot, strike=strike, vol=vol, expiry=expiry,
                              option_type=option_type):
                target = price(spot, strike, rate, q, vol, expiry, option_type)
                implied = implied_volatility(target, spot, strike, rate, q, expiry, option_type)
                self.assertAlmostEqual(implied, vol, delta=1e-8)
                repriced = price(spot, strike, rate, q, implied, expiry, option_type)
                self.assertAlmostEqual(repriced, target, delta=1e-8)

    def test_poor_initial_guesses(self):
        for spot, strike, rate, q, vol, expiry, option_type in ROUND_TRIP_CASES:
            target = price(spot, strike, rate, q, vol, expiry, option_type)
            for guess in (1e-4, 3.0, 50.0):
                with self.subTest(spot=spot, strike=strike, vol=vol, option_type=option_type,
                                  guess=guess):
                    implied = implied_volatility(target, spot, strike, rate, q, expiry,
                                                 option_type, initial_guess=guess)
                    self.assertAlmostEqual(implied, vol, delta=1e-8)


class TestReferencePrices(unittest.TestCase):
    def test_textbook_prices_give_twenty_percent(self):
        # 10.4506 and 5.5735 are rounded to 4 decimals (error <= 5e-5); with
        # vega = 37.52 the implied volatility error is at most about 1.4e-6.
        call_vol = implied_volatility(10.4506, 100.0, 100.0, 0.05, 0.0, 1.0, CALL)
        put_vol = implied_volatility(5.5735, 100.0, 100.0, 0.05, 0.0, 1.0, PUT)
        self.assertAlmostEqual(call_vol, 0.2, delta=2e-6)
        self.assertAlmostEqual(put_vol, 0.2, delta=2e-6)


class TestArbitrageBounds(unittest.TestCase):
    def test_bounds_values(self):
        spot, strike, rate, q, expiry = 100.0, 90.0, 0.05, 0.02, 1.0
        spot_pv = spot * math.exp(-q * expiry)
        strike_pv = strike * math.exp(-rate * expiry)
        self.assertEqual(arbitrage_bounds(spot, strike, rate, q, expiry, CALL),
                         (spot_pv - strike_pv, spot_pv))
        self.assertEqual(arbitrage_bounds(spot, strike, rate, q, expiry, PUT),
                         (0.0, strike_pv))

    def test_price_outside_bounds_raises_value_error(self):
        spot, strike, rate, q, expiry = 100.0, 90.0, 0.05, 0.02, 1.0
        call_low, call_high = arbitrage_bounds(spot, strike, rate, q, expiry, CALL)
        put_low, put_high = arbitrage_bounds(spot, strike, rate, q, expiry, PUT)
        bad = [
            (call_low - 0.01, CALL),  # below the lower bound
            (call_low, CALL),         # exactly at the lower bound (sigma = 0)
            (call_high, CALL),        # at the upper bound (sigma = infinity)
            (call_high + 1.0, CALL),  # above the upper bound
            (-1.0, PUT),              # negative price
            (put_low, PUT),           # zero price
            (put_high, PUT),
            (put_high + 1.0, PUT),
        ]
        for market_price, option_type in bad:
            with self.subTest(market_price=market_price, option_type=option_type):
                with self.assertRaises(ValueError):
                    implied_volatility(market_price, spot, strike, rate, q, expiry, option_type)


class TestErrors(unittest.TestCase):
    ARGS = (10.0, 100.0, 100.0, 0.05, 0.0, 1.0, CALL)

    def test_expiry_zero_raises(self):
        with self.assertRaises(ValueError):
            implied_volatility(5.0, 100.0, 100.0, 0.05, 0.0, 0.0, CALL)

    def test_invalid_market_inputs_raise(self):
        bad = [
            (10.0, 0.0, 100.0, 0.05, 0.0, 1.0, CALL),
            (10.0, 100.0, -100.0, 0.05, 0.0, 1.0, CALL),
            (10.0, 100.0, 100.0, 0.05, 0.0, -1.0, CALL),
            (float("nan"), 100.0, 100.0, 0.05, 0.0, 1.0, CALL),
            (10.0, 100.0, 100.0, 0.05, 0.0, 1.0, "american"),
        ]
        for args in bad:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    implied_volatility(*args)

    def test_invalid_solver_settings_raise(self):
        with self.assertRaises(ValueError):
            implied_volatility(*self.ARGS, initial_guess=0.0)
        with self.assertRaises(ValueError):
            implied_volatility(*self.ARGS, volatility_tolerance=0.0)
        with self.assertRaises(ValueError):
            implied_volatility(*self.ARGS, max_iterations=0)
        with self.assertRaises(TypeError):
            implied_volatility(*self.ARGS, max_iterations=10.5)
        with self.assertRaises(TypeError):
            implied_volatility("10", 100.0, 100.0, 0.05, 0.0, 1.0, CALL)

    def test_non_convergence_raises(self):
        # True volatility 30 %, initial guess 20 %, one iteration only:
        # the first step is far larger than the tolerance.
        target = price(100.0, 100.0, 0.05, 0.0, 0.3, 1.0, CALL)
        with self.assertRaises(ImpliedVolatilityError):
            implied_volatility(target, 100.0, 100.0, 0.05, 0.0, 1.0, CALL, max_iterations=1)

    def test_volatility_above_search_limit_raises(self):
        # ATM call, r = q = 0, expiry 1e-6 years: price = S (2 N(sigma sqrt(T) / 2) - 1).
        # A price of 99 (upper bound 100) needs sigma sqrt(T) of about 5.15, i.e.
        # sigma of about 5150, above the search limit: the bracket search must give up.
        with self.assertRaises(ImpliedVolatilityError):
            implied_volatility(99.0, 100.0, 100.0, 0.0, 0.0, 1e-6, CALL)


if __name__ == "__main__":
    unittest.main()
