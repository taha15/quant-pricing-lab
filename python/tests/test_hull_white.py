"""Unit tests for quant_pricing.hull_white.

Test groups and the property each one establishes:
- Fit to the initial curve: P(0, T) from the model equals the curve's DF at
  every maturity (pillars, between pillars, extrapolated).
- Bond formula at t > 0: P(0, t) * E^t[P(t, T | x(t))] = P(0, T), checked by
  an independent numerical integration over the Gaussian state under the
  t-forward measure (no-arbitrage consistency of the formula, not a tautology).
- Building blocks: B(t, T) and the variances against their Ho-Lee limits for
  small a, and against definitions.
- Zero-coupon bond options: put-call parity, zero-volatility limit.
- Jamshidian swaption: agreement with an independent pricer (numerical
  integration of the payoff over the state, written in this file, without
  the critical state or the bond options of the library), payer-receiver
  parity, sigma -> 0 limit equal to Black with zero volatility, and the
  critical-state property sum c_i X_i = 1.
- Monte Carlo: within 4 standard errors of the closed form (ADR-011), the
  simulated discount factor averages to P(0, T), reproducibility.
- Invalid inputs.
"""

import math
import random
import unittest

from quant_pricing import (
    CALL,
    PAYER,
    PUT,
    RECEIVER,
    HullWhiteModel,
    YieldCurve,
    annuity,
    black_swaption_price,
    forward_swap_rate,
    jamshidian_swaption_price,
    monte_carlo_swaption_price,
    zero_coupon_bond_option_price,
    zero_coupon_bond_price,
)
from quant_pricing.hull_white import (
    StateDiscountSampler,
    coupon_bond_cashflows,
    coupon_bond_terms,
    critical_state,
)

CURVE = YieldCurve.from_zero_rates(
    [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0],
    [0.030, 0.031, 0.033, 0.034, 0.036, 0.037, 0.038, 0.039, 0.0395, 0.040],
)
MODEL = HullWhiteModel(CURVE, mean_reversion=0.05, volatility=0.01)
TOLERANCE_IN_STANDARD_ERRORS = 4.0

# expiry, swap tenor, payments per year, strike as a multiple of the forward swap rate
SWAPTION_GRID = [
    (1.0, 5.0, 1, 0.8),
    (1.0, 5.0, 1, 1.0),
    (5.0, 5.0, 2, 1.0),
    (5.0, 5.0, 2, 1.25),
    (2.0, 10.0, 1, 1.25),
]


def normal_density(x: float, mean: float, std: float) -> float:
    return math.exp(-0.5 * ((x - mean) / std) ** 2) / (std * math.sqrt(2.0 * math.pi))


def simpson(function, low: float, high: float, intervals: int = 400) -> float:
    """Composite Simpson rule (intervals must be even); error O(h^4) for smooth integrands."""
    h = (high - low) / intervals
    total = function(low) + function(high)
    for i in range(1, intervals):
        total += (4.0 if i % 2 else 2.0) * function(low + i * h)
    return total * h / 3.0


def forward_measure_state(model: HullWhiteModel, t: float) -> tuple[float, float]:
    """Mean and standard deviation of x(t) under the t-forward measure.

    Changing numeraire from the bank account to P(., t) shifts the drift of x
    by -sigma^2 B(s, t); integrating gives mean -Cov(x(t), integral of x) and
    the same variance as under the risk-neutral measure.
    """
    return -model.state_integral_covariance(t), math.sqrt(model.state_variance(t))


def swaption_by_integration(model, expiry, tenor, strike, swaption_type, payments_per_year):
    """Independent swaption price: P(0, T0) * E^{T0}[max(+/-(1 - coupon bond(x)), 0)].

    The payoff is integrated directly over the Gaussian state with Simpson's
    rule. The kink of the payoff (where the coupon bond equals 1) is located
    by a bisection written here, and only the in-the-money side is
    integrated, so the integrand is smooth and Simpson converges like h^4
    (measured on the 5y x 5y ATM payer: error 1.8e-10, 7.0e-13, 6.0e-15 with
    400, 1600, 6400 intervals; 1600 is used). Uses
    only zero_coupon_bond_price from the library (tested on its own above).
    """
    mean, std = forward_measure_state(model, expiry)
    times, coupons = coupon_bond_cashflows(expiry, tenor, strike, payments_per_year)

    def swap_value(x):
        return 1.0 - sum(c * zero_coupon_bond_price(model, expiry, t, x) for c, t in zip(coupons, times))

    low, high = mean - 10.0 * std, mean + 10.0 * std
    left, right = low, high  # swap_value increases with x; find its zero
    for _ in range(200):
        middle = 0.5 * (left + right)
        if swap_value(middle) < 0.0:
            left = middle
        else:
            right = middle
    kink = 0.5 * (left + right)

    if swaption_type == PAYER:
        integral = simpson(lambda x: swap_value(x) * normal_density(x, mean, std), kink, high, 1600)
    else:
        integral = simpson(lambda x: -swap_value(x) * normal_density(x, mean, std), low, kink, 1600)
    return model.curve.discount_factor(expiry) * integral


class TestFitToInitialCurve(unittest.TestCase):
    def test_bond_price_at_time_zero_equals_curve(self):
        for maturity in (0.0, 0.25, 1.0, 2.7, 5.0, 12.3, 30.0, 45.0):
            with self.subTest(maturity=maturity):
                self.assertAlmostEqual(
                    zero_coupon_bond_price(MODEL, 0.0, maturity),
                    CURVE.discount_factor(maturity), places=15)

    def test_fit_holds_for_any_parameters(self):
        for a, sigma in [(0.01, 0.005), (0.3, 0.02), (1.0, 0.0)]:
            model = HullWhiteModel(CURVE, a, sigma)
            self.assertAlmostEqual(zero_coupon_bond_price(model, 0.0, 7.5), CURVE.discount_factor(7.5), places=15)

    def test_bond_price_at_maturity_is_one(self):
        for state in (-0.05, 0.0, 0.05):
            self.assertAlmostEqual(zero_coupon_bond_price(MODEL, 3.0, 3.0, state), 1.0, places=15)

    def test_future_bond_price_is_consistent_with_curve(self):
        # P(0, t) E^t[P(t, T | x)] must equal P(0, T): no arbitrage between
        # buying the T-bond today and buying it at t.
        for t, maturity in [(0.25, 0.5), (1.0, 5.0), (5.0, 30.0), (10.0, 40.0)]:
            mean, std = forward_measure_state(MODEL, t)
            expectation = simpson(
                lambda x: zero_coupon_bond_price(MODEL, t, maturity, x) * normal_density(x, mean, std),
                mean - 10.0 * std, mean + 10.0 * std)
            with self.subTest(t=t, maturity=maturity):
                self.assertAlmostEqual(
                    CURVE.discount_factor(t) * expectation / CURVE.discount_factor(maturity), 1.0, places=12)

    def test_bond_price_decreases_with_state(self):
        prices = [zero_coupon_bond_price(MODEL, 2.0, 7.0, x) for x in (-0.02, 0.0, 0.02)]
        self.assertGreater(prices[0], prices[1])
        self.assertGreater(prices[1], prices[2])

    def test_zero_volatility_gives_forward_discount(self):
        model = HullWhiteModel(CURVE, 0.1, 0.0)
        self.assertAlmostEqual(
            zero_coupon_bond_price(model, 2.0, 7.0),
            CURVE.discount_factor(7.0) / CURVE.discount_factor(2.0), places=15)


class TestBuildingBlocks(unittest.TestCase):
    def test_bond_sensitivity(self):
        self.assertAlmostEqual(MODEL.bond_sensitivity(1.0, 6.0), (1 - math.exp(-0.25)) / 0.05, places=14)
        self.assertEqual(MODEL.bond_sensitivity(3.0, 3.0), 0.0)

    def test_small_mean_reversion_tends_to_ho_lee(self):
        # a -> 0: B -> tau, Var x(t) -> sigma^2 t, V(0, T) -> sigma^2 T^3 / 3.
        # The first-order corrections are relative -a tau / 2, -a t and
        # -3 a T / 4 (Taylor expansion), so with a T = 1e-3 the relative gap
        # must be below 1e-3.
        model = HullWhiteModel(CURVE, 1e-4, 0.01)
        tau = 10.0
        self.assertAlmostEqual(model.bond_sensitivity(0.0, tau) / tau, 1.0, delta=1e-3)
        self.assertAlmostEqual(model.state_variance(tau) / (0.01**2 * tau), 1.0, delta=1e-3)
        self.assertAlmostEqual(model.integrated_variance(0.0, tau) / (0.01**2 * tau**3 / 3), 1.0, delta=1e-3)

    def test_integrated_variance_by_quadrature(self):
        # V(0, T) = sigma^2 * integral from 0 to T of B(s, T)^2 ds (Ito isometry).
        T = 8.0
        quadrature = MODEL.volatility**2 * simpson(lambda s: MODEL.bond_sensitivity(s, T) ** 2, 0.0, T)
        self.assertAlmostEqual(MODEL.integrated_variance(0.0, T), quadrature, delta=1e-12)

    def test_covariance_by_quadrature(self):
        # Cov(x(t), integral of x) = sigma^2 * integral of exp(-a (t - s)) B(s, t) ds.
        t = 6.0
        a = MODEL.mean_reversion
        quadrature = MODEL.volatility**2 * simpson(
            lambda s: math.exp(-a * (t - s)) * MODEL.bond_sensitivity(s, t), 0.0, t)
        self.assertAlmostEqual(MODEL.state_integral_covariance(t), quadrature, delta=1e-12)


class TestZeroCouponBondOption(unittest.TestCase):
    def test_put_call_parity(self):
        for expiry, maturity, strike in [(1.0, 5.0, 0.85), (2.0, 3.0, 0.97), (5.0, 20.0, 0.6)]:
            call = zero_coupon_bond_option_price(MODEL, expiry, maturity, strike, CALL)
            put = zero_coupon_bond_option_price(MODEL, expiry, maturity, strike, PUT)
            parity = CURVE.discount_factor(maturity) - strike * CURVE.discount_factor(expiry)
            with self.subTest(expiry=expiry, maturity=maturity):
                self.assertAlmostEqual(call - put, parity, places=15)

    def test_zero_volatility_gives_intrinsic_forward_value(self):
        model = HullWhiteModel(CURVE, 0.1, 0.0)
        forward_value = CURVE.discount_factor(5.0) - 0.85 * CURVE.discount_factor(1.0)
        self.assertAlmostEqual(
            zero_coupon_bond_option_price(model, 1.0, 5.0, 0.85, CALL), max(forward_value, 0.0), places=15)

    def test_option_at_expiry_zero_is_intrinsic(self):
        value = zero_coupon_bond_option_price(MODEL, 0.0, 2.0, 0.9, CALL)
        self.assertAlmostEqual(value, CURVE.discount_factor(2.0) - 0.9, places=15)

    def test_option_on_bond_maturing_at_expiry(self):
        # Bond worth 1 at expiry for sure: call = P(0, T) max(1 - K, 0).
        value = zero_coupon_bond_option_price(MODEL, 3.0, 3.0, 0.9, CALL)
        self.assertAlmostEqual(value, CURVE.discount_factor(3.0) * 0.1, places=15)


class TestJamshidianSwaption(unittest.TestCase):
    def test_matches_independent_integration(self):
        # The reference has a quadrature error of about 1e-12 with 1600
        # intervals (see swaption_by_integration); prices are 0.004 to 0.09,
        # so 1e-11 is a relative agreement of about 1e-9 or better.
        for expiry, tenor, m, moneyness in SWAPTION_GRID:
            strike = moneyness * forward_swap_rate(CURVE, expiry, tenor, m)
            for swaption_type in (PAYER, RECEIVER):
                with self.subTest(expiry=expiry, tenor=tenor, moneyness=moneyness, type=swaption_type):
                    closed_form = jamshidian_swaption_price(MODEL, expiry, tenor, strike, swaption_type, m)
                    reference = swaption_by_integration(MODEL, expiry, tenor, strike, swaption_type, m)
                    self.assertAlmostEqual(closed_form, reference, delta=1e-11)

    def test_payer_receiver_parity(self):
        for expiry, tenor, m, moneyness in SWAPTION_GRID:
            rate = forward_swap_rate(CURVE, expiry, tenor, m)
            strike = moneyness * rate
            payer = jamshidian_swaption_price(MODEL, expiry, tenor, strike, PAYER, m)
            receiver = jamshidian_swaption_price(MODEL, expiry, tenor, strike, RECEIVER, m)
            with self.subTest(expiry=expiry, tenor=tenor, moneyness=moneyness):
                # Exact identity; 1e-13 allows for rounding in sums of about 20 terms.
                self.assertAlmostEqual(payer - receiver, annuity(CURVE, expiry, tenor, m) * (rate - strike), delta=1e-13)

    def test_critical_state_makes_coupon_bond_worth_one(self):
        times, coupons = coupon_bond_cashflows(5.0, 5.0, 0.04, 2)
        x_star = critical_state(coupon_bond_terms(MODEL, 5.0, times, coupons))
        value = sum(c * zero_coupon_bond_price(MODEL, 5.0, t, x_star) for c, t in zip(coupons, times))
        self.assertAlmostEqual(value, 1.0, places=13)

    def test_small_volatility_tends_to_black_with_zero_volatility(self):
        # sigma -> 0: no randomness, the swaption is worth its intrinsic value
        # on the forward swap rate, which is Black's price at zero volatility.
        for sigma in (0.0, 1e-9):
            model = HullWhiteModel(CURVE, 0.05, sigma)
            for moneyness in (0.8, 1.25):
                strike = moneyness * forward_swap_rate(CURVE, 2.0, 5.0, 1)
                for swaption_type in (PAYER, RECEIVER):
                    with self.subTest(sigma=sigma, moneyness=moneyness, type=swaption_type):
                        self.assertAlmostEqual(
                            jamshidian_swaption_price(model, 2.0, 5.0, strike, swaption_type),
                            black_swaption_price(CURVE, 2.0, 5.0, strike, 0.0, swaption_type),
                            places=12)

    def test_expiry_zero_is_intrinsic(self):
        rate = forward_swap_rate(CURVE, 0.0, 5.0, 1)
        level = annuity(CURVE, 0.0, 5.0, 1)
        value = jamshidian_swaption_price(MODEL, 0.0, 5.0, 0.9 * rate, PAYER)
        self.assertAlmostEqual(value, level * 0.1 * rate, places=14)

    def test_increases_with_volatility(self):
        strike = forward_swap_rate(CURVE, 2.0, 5.0, 1)
        values = [jamshidian_swaption_price(HullWhiteModel(CURVE, 0.05, s), 2.0, 5.0, strike, PAYER)
                  for s in (0.005, 0.01, 0.02)]
        self.assertLess(values[0], values[1])
        self.assertLess(values[1], values[2])

    def test_linear_in_notional(self):
        one = jamshidian_swaption_price(MODEL, 2.0, 5.0, 0.04, PAYER)
        self.assertAlmostEqual(jamshidian_swaption_price(MODEL, 2.0, 5.0, 0.04, PAYER, notional=100.0),
                               100.0 * one, places=12)


class TestMonteCarlo(unittest.TestCase):
    NUM_PATHS = 50_000

    def test_agrees_with_jamshidian_within_four_standard_errors(self):
        for expiry, tenor, m, moneyness in SWAPTION_GRID:
            strike = moneyness * forward_swap_rate(CURVE, expiry, tenor, m)
            for swaption_type in (PAYER, RECEIVER):
                closed_form = jamshidian_swaption_price(MODEL, expiry, tenor, strike, swaption_type, m)
                result = monte_carlo_swaption_price(
                    MODEL, expiry, tenor, strike, swaption_type, m, num_paths=self.NUM_PATHS, seed=42)
                with self.subTest(expiry=expiry, tenor=tenor, moneyness=moneyness, type=swaption_type):
                    self.assertLessEqual(abs(result.price - closed_form),
                                         TOLERANCE_IN_STANDARD_ERRORS * result.standard_error)
                    # The error bar itself must be small, so the test cannot pass by being vague.
                    self.assertLess(result.standard_error, 0.03 * closed_form)

    def test_simulated_discount_factor_averages_to_curve(self):
        generator = random.Random(7)
        for expiry in (1.0, 10.0):
            sampler = StateDiscountSampler.for_date(MODEL, expiry)
            draws = [sampler.sample(generator) for _ in range(self.NUM_PATHS)]
            discounts = [d for _, d in draws]
            states = [x for x, _ in draws]
            mean = sum(discounts) / len(discounts)
            std = math.sqrt(sum((d - mean) ** 2 for d in discounts) / (len(discounts) - 1))
            with self.subTest(expiry=expiry):
                self.assertLessEqual(abs(mean - CURVE.discount_factor(expiry)),
                                     TOLERANCE_IN_STANDARD_ERRORS * std / math.sqrt(len(discounts)))
                state_mean = sum(states) / len(states)
                state_std = math.sqrt(MODEL.state_variance(expiry))
                self.assertLessEqual(abs(state_mean),
                                     TOLERANCE_IN_STANDARD_ERRORS * state_std / math.sqrt(len(states)))

    def test_reproducible(self):
        args = (MODEL, 2.0, 5.0, 0.04, PAYER)
        first = monte_carlo_swaption_price(*args, num_paths=1000, seed=3)
        self.assertEqual(first, monte_carlo_swaption_price(*args, num_paths=1000, seed=3))
        self.assertNotEqual(first.price, monte_carlo_swaption_price(*args, num_paths=1000, seed=4).price)

    def test_zero_volatility_returns_exact_price(self):
        model = HullWhiteModel(CURVE, 0.05, 0.0)
        result = monte_carlo_swaption_price(model, 2.0, 5.0, 0.03, PAYER, num_paths=10, seed=1)
        self.assertEqual(result.standard_error, 0.0)
        self.assertEqual(result.price, jamshidian_swaption_price(model, 2.0, 5.0, 0.03, PAYER))

    def test_settings_are_validated(self):
        with self.assertRaises(ValueError):
            monte_carlo_swaption_price(MODEL, 2.0, 5.0, 0.04, PAYER, num_paths=1, seed=1)
        with self.assertRaises(TypeError):
            monte_carlo_swaption_price(MODEL, 2.0, 5.0, 0.04, PAYER, num_paths=100, seed=1.5)
        with self.assertRaises(TypeError):
            monte_carlo_swaption_price(MODEL, 2.0, 5.0, 0.04, PAYER, 1, 1.0, 100, 1)  # keyword-only


class TestInvalidInputs(unittest.TestCase):
    def test_model_construction(self):
        cases = [
            (dict(curve="curve"), TypeError),
            (dict(mean_reversion=0.0), ValueError),
            (dict(mean_reversion=-0.1), ValueError),
            (dict(volatility=-0.01), ValueError),
            (dict(volatility=math.inf), ValueError),
            (dict(mean_reversion="0.1"), TypeError),
        ]
        good = dict(curve=CURVE, mean_reversion=0.05, volatility=0.01)
        for change, error in cases:
            with self.subTest(change=change):
                with self.assertRaises(error):
                    HullWhiteModel(**{**good, **change})

    def test_bond_and_option_errors(self):
        with self.assertRaises(ValueError):
            zero_coupon_bond_price(MODEL, 5.0, 4.0)
        with self.assertRaises(ValueError):
            zero_coupon_bond_price(MODEL, -1.0, 4.0)
        with self.assertRaises(TypeError):
            zero_coupon_bond_price("model", 1.0, 4.0)
        with self.assertRaises(ValueError):
            zero_coupon_bond_option_price(MODEL, 5.0, 4.0, 0.9, CALL)
        with self.assertRaises(ValueError):
            zero_coupon_bond_option_price(MODEL, 1.0, 4.0, 0.0, CALL)
        with self.assertRaises(ValueError):
            zero_coupon_bond_option_price(MODEL, 1.0, 4.0, 0.9, "payer")

    def test_swaption_errors(self):
        good = dict(model=MODEL, expiry=1.0, swap_tenor=5.0, strike=0.04, swaption_type=PAYER,
                    payments_per_year=1, notional=1.0)
        cases = [
            (dict(model=CURVE), TypeError),
            (dict(strike=0.0), ValueError),
            (dict(strike=-0.01), ValueError),
            (dict(swaption_type="put"), ValueError),
            (dict(notional=-1.0), ValueError),
            (dict(expiry=-1.0), ValueError),
            (dict(swap_tenor=2.5), ValueError),
            (dict(payments_per_year=0), ValueError),
        ]
        for change, error in cases:
            with self.subTest(change=change):
                with self.assertRaises(error):
                    jamshidian_swaption_price(**{**good, **change})


if __name__ == "__main__":
    unittest.main()
