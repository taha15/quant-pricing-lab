"""Unit tests for quant_pricing.swaption (Black model on the forward swap rate).

Test groups and the property each one establishes:
- Schedule and annuity: payment times, accruals, annuity as a sum of
  discounted accruals.
- Forward swap rate: on a flat continuously compounded curve it equals the
  rate with the same compounding as the fixed leg (closed form); the forward
  swap has zero value at S.
- Cited reference: Hull's European swaption example (flat 6 %, 5y into 3y,
  semi-annual, 20 % volatility, notional 100: forward swap rate 6.0909 %,
  value 2.07).
- Payer-receiver parity: payer - receiver = A (S - K) on a grid (invariant).
- Limits: zero volatility or expiry gives the intrinsic value A max(S - K, 0);
  very large volatility tends to A S (payer); linearity in the notional.
- Black formula: agreement with Black-Scholes when F = S e^{(r-q)T}.
- Invalid inputs.
"""

import math
import unittest

from quant_pricing import (
    CALL,
    PAYER,
    PUT,
    RECEIVER,
    YieldCurve,
    annuity,
    black_formula,
    black_swaption_price,
    fixed_leg_schedule,
    forward_swap_rate,
    price,
)

FLAT_6 = YieldCurve.from_zero_rates([1.0, 30.0], [0.06, 0.06])
UPWARD = YieldCurve.from_zero_rates(
    [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0],
    [0.030, 0.031, 0.033, 0.034, 0.036, 0.037, 0.038, 0.039, 0.0395, 0.040],
)


class TestScheduleAndAnnuity(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(fixed_leg_schedule(5.0, 3.0, 2), [5.5, 6.0, 6.5, 7.0, 7.5, 8.0])
        self.assertEqual(fixed_leg_schedule(0.0, 1.0, 1), [1.0])
        times = fixed_leg_schedule(1.0, 0.3, 10)
        self.assertEqual(len(times), 3)
        self.assertEqual(times[-1], 1.3)

    def test_annuity_is_sum_of_discounted_accruals(self):
        expected = sum(0.5 * math.exp(-0.06 * t) for t in (5.5, 6.0, 6.5, 7.0, 7.5, 8.0))
        self.assertAlmostEqual(annuity(FLAT_6, 5.0, 3.0, 2), expected, places=15)

    def test_forward_swap_rate_on_flat_curve(self):
        # Flat continuous rate r, period 1/m: S = m (e^{r/m} - 1), whatever the dates.
        for expiry, tenor, m in [(5.0, 3.0, 2), (1.0, 10.0, 1), (0.0, 2.0, 4)]:
            with self.subTest(expiry=expiry, tenor=tenor, m=m):
                expected = m * (math.exp(0.06 / m) - 1.0)
                self.assertAlmostEqual(forward_swap_rate(FLAT_6, expiry, tenor, m), expected, places=14)

    def test_forward_swap_has_zero_value_at_swap_rate(self):
        expiry, tenor = 2.0, 5.0
        rate = forward_swap_rate(UPWARD, expiry, tenor, 1)
        floating = UPWARD.discount_factor(expiry) - UPWARD.discount_factor(expiry + tenor)
        fixed = rate * annuity(UPWARD, expiry, tenor, 1)
        self.assertAlmostEqual(floating - fixed, 0.0, places=15)


class TestHullReference(unittest.TestCase):
    """J. C. Hull, Options, Futures, and Other Derivatives, chapter "Interest rate
    derivatives: the standard market models", European swaption example: flat
    LIBOR curve at 6 % continuously compounded, right to pay 6.2 % in a 3-year
    swap starting in 5 years, semi-annual payments, forward swap rate volatility
    20 %, principal 100 (million). Hull's figures: forward swap rate 6.0909 %
    (semi-annual compounding) and value 2.07 (million), both rounded. The
    annuity is checked against its closed form in TestScheduleAndAnnuity.
    """

    def test_forward_swap_rate(self):
        self.assertAlmostEqual(forward_swap_rate(FLAT_6, 5.0, 3.0, 2), 0.060909, delta=5e-7)

    def test_price(self):
        value = black_swaption_price(FLAT_6, 5.0, 3.0, 0.062, 0.20, PAYER, 2, 100.0)
        self.assertAlmostEqual(value, 2.07, delta=0.005)  # Hull rounds to 2 decimals


class TestParityAndLimits(unittest.TestCase):
    GRID = [
        (1.0, 5.0, 1, 0.8, 0.30),
        (1.0, 5.0, 1, 1.0, 0.30),
        (5.0, 5.0, 2, 1.25, 0.15),
        (2.0, 10.0, 1, 0.5, 0.50),
        (10.0, 20.0, 2, 1.5, 0.20),
    ]  # expiry, tenor, payments per year, strike as a multiple of S, volatility

    def test_payer_receiver_parity(self):
        for expiry, tenor, m, moneyness, vol in self.GRID:
            with self.subTest(expiry=expiry, tenor=tenor, moneyness=moneyness):
                rate = forward_swap_rate(UPWARD, expiry, tenor, m)
                strike = moneyness * rate
                level = annuity(UPWARD, expiry, tenor, m)
                payer = black_swaption_price(UPWARD, expiry, tenor, strike, vol, PAYER, m)
                receiver = black_swaption_price(UPWARD, expiry, tenor, strike, vol, RECEIVER, m)
                self.assertAlmostEqual(payer - receiver, level * (rate - strike), places=14)
                self.assertGreaterEqual(payer, max(level * (rate - strike), 0.0))

    def test_atm_payer_equals_receiver(self):
        rate = forward_swap_rate(UPWARD, 3.0, 7.0, 1)
        payer = black_swaption_price(UPWARD, 3.0, 7.0, rate, 0.25, PAYER)
        receiver = black_swaption_price(UPWARD, 3.0, 7.0, rate, 0.25, RECEIVER)
        self.assertAlmostEqual(payer, receiver, places=15)

    def test_zero_volatility_and_zero_expiry_give_intrinsic(self):
        for expiry, vol in [(5.0, 0.0), (0.0, 0.3)]:
            rate = forward_swap_rate(UPWARD, expiry, 5.0, 1)
            level = annuity(UPWARD, expiry, 5.0, 1)
            for strike in (0.8 * rate, 1.2 * rate):
                with self.subTest(expiry=expiry, strike=strike):
                    self.assertAlmostEqual(
                        black_swaption_price(UPWARD, expiry, 5.0, strike, vol, PAYER),
                        level * max(rate - strike, 0.0), places=15)
                    self.assertAlmostEqual(
                        black_swaption_price(UPWARD, expiry, 5.0, strike, vol, RECEIVER),
                        level * max(strike - rate, 0.0), places=15)

    def test_small_volatility_is_continuous(self):
        rate = forward_swap_rate(UPWARD, 5.0, 5.0, 1)
        level = annuity(UPWARD, 5.0, 5.0, 1)
        value = black_swaption_price(UPWARD, 5.0, 5.0, 0.9 * rate, 1e-6, PAYER)
        self.assertAlmostEqual(value, level * 0.1 * rate, places=12)

    def test_large_volatility_tends_to_annuity_times_rate(self):
        rate = forward_swap_rate(UPWARD, 5.0, 5.0, 1)
        level = annuity(UPWARD, 5.0, 5.0, 1)
        value = black_swaption_price(UPWARD, 5.0, 5.0, rate, 10.0, PAYER)
        # Upper bound A * S (the option is worth less than receiving S on the
        # annuity); at sigma sqrt(T) = 22 the gap is below double precision.
        self.assertLessEqual(value, level * rate)
        self.assertGreater(value, 0.999 * level * rate)

    def test_linear_in_notional(self):
        one = black_swaption_price(UPWARD, 2.0, 5.0, 0.04, 0.2, PAYER)
        million = black_swaption_price(UPWARD, 2.0, 5.0, 0.04, 0.2, PAYER, notional=1e6)
        self.assertAlmostEqual(million, 1e6 * one, delta=1e-9)

    def test_payer_increases_with_volatility_and_decreases_with_strike(self):
        values = [black_swaption_price(UPWARD, 2.0, 5.0, 0.04, v, PAYER) for v in (0.1, 0.2, 0.4)]
        self.assertLess(values[0], values[1])
        self.assertLess(values[1], values[2])
        strikes = [black_swaption_price(UPWARD, 2.0, 5.0, k, 0.2, PAYER) for k in (0.03, 0.04, 0.05)]
        self.assertGreater(strikes[0], strikes[1])
        self.assertGreater(strikes[1], strikes[2])


class TestBlackFormula(unittest.TestCase):
    def test_matches_black_scholes_with_forward(self):
        # Black-Scholes = e^{-rT} * Black(F = S e^{(r-q)T}).
        spot, strike, r, q, vol, expiry = 100.0, 95.0, 0.05, 0.02, 0.25, 1.5
        forward = spot * math.exp((r - q) * expiry)
        for option_type in (CALL, PUT):
            with self.subTest(option_type=option_type):
                black = math.exp(-r * expiry) * black_formula(forward, strike, vol, expiry, option_type)
                self.assertAlmostEqual(black, price(spot, strike, r, q, vol, expiry, option_type), places=12)


class TestInvalidInputs(unittest.TestCase):
    def test_errors(self):
        good = dict(curve=UPWARD, expiry=1.0, swap_tenor=5.0, strike=0.04, volatility=0.2,
                    swaption_type=PAYER, payments_per_year=1, notional=1.0)
        cases = [
            (dict(curve="curve"), TypeError),
            (dict(expiry=-1.0), ValueError),
            (dict(swap_tenor=0.0), ValueError),
            (dict(swap_tenor=2.3), ValueError),          # 2.3 years is not a whole number of annual periods
            (dict(payments_per_year=0), ValueError),
            (dict(payments_per_year=2.0), TypeError),
            (dict(payments_per_year=True), TypeError),
            (dict(strike=0.0), ValueError),
            (dict(strike=-0.01), ValueError),
            (dict(volatility=-0.1), ValueError),
            (dict(volatility=math.nan), ValueError),
            (dict(swaption_type="call"), ValueError),
            (dict(notional=0.0), ValueError),
            (dict(strike="0.04"), TypeError),
        ]
        for change, error in cases:
            with self.subTest(change=change):
                with self.assertRaises(error):
                    black_swaption_price(**{**good, **change})

    def test_negative_forward_swap_rate_is_rejected(self):
        curve = YieldCurve.from_zero_rates([1.0, 10.0], [-0.01, -0.01])
        with self.assertRaises(ValueError):
            black_swaption_price(curve, 1.0, 5.0, 0.01, 0.2, PAYER)


if __name__ == "__main__":
    unittest.main()
