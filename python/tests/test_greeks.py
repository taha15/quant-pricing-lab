"""Unit tests for quant_pricing.greeks.

Test groups and the property each one establishes:
- Reference values: Greeks at S=K=100, r=5%, q=0, sigma=20%, T=1 match a
  closed-form evaluation done independently of the code.
- Finite differences: every analytical Greek matches a central finite
  difference of ``price`` on a grid of calls and puts (checks the formulas
  and the sign/scaling conventions against the pricer).
- Call/put relations: delta_call - delta_put = e^{-qT}; gamma and vega equal.
- Deterministic case (expiry == 0 or volatility == 0): exact derivatives of
  the deterministic price, continuity with small volatility, and ValueError
  at the kink.
- Invalid inputs are rejected like in ``price``.
"""

import math
import unittest

from quant_pricing import CALL, PUT, delta, gamma, price, rho, theta, vega

# (spot, strike, rate, dividend_yield, volatility, expiry)
GRID = [
    (100.0, 100.0, 0.05, 0.00, 0.20, 1.00),   # at the money
    (120.0, 100.0, 0.03, 0.01, 0.25, 0.50),   # call in the money
    (80.0, 100.0, 0.02, 0.03, 0.30, 2.00),    # call out of the money, dividend yield
    (100.0, 110.0, -0.01, 0.00, 0.15, 0.25),  # negative rate, short expiry
    (100.0, 100.0, 0.00, 0.00, 0.60, 3.00),   # high volatility, long expiry
]

# Relative bump for spot, absolute bumps for volatility, rate and expiry.
# Chosen so that truncation error (O(h^2)) and rounding error (O(eps / h) or
# O(eps / h^2) for gamma) both stay well below the test tolerance.
SPOT_BUMP_RELATIVE = 1e-4
VOL_BUMP = 1e-4
RATE_BUMP = 1e-4
EXPIRY_BUMP = 1e-4

FD_REL_TOL = 1e-5
FD_ABS_TOL = 1e-6


def finite_difference(name, spot, strike, rate, q, vol, expiry, option_type):
    """Central finite difference of ``price`` for one Greek, with the same
    conventions as the analytical Greeks (theta = -dV/dT).

    Computed one Greek at a time so that, for example, the volatility bump is
    never applied when volatility == 0 (vol - h would be negative)."""
    def p(s=spot, r=rate, v=vol, t=expiry):
        return price(s, strike, r, q, v, t, option_type)

    h_spot = SPOT_BUMP_RELATIVE * spot
    if name == "delta":
        return (p(s=spot + h_spot) - p(s=spot - h_spot)) / (2.0 * h_spot)
    if name == "gamma":
        return (p(s=spot + h_spot) - 2.0 * p() + p(s=spot - h_spot)) / h_spot**2
    if name == "vega":
        return (p(v=vol + VOL_BUMP) - p(v=vol - VOL_BUMP)) / (2.0 * VOL_BUMP)
    if name == "theta":
        return -(p(t=expiry + EXPIRY_BUMP) - p(t=expiry - EXPIRY_BUMP)) / (2.0 * EXPIRY_BUMP)
    if name == "rho":
        return (p(r=rate + RATE_BUMP) - p(r=rate - RATE_BUMP)) / (2.0 * RATE_BUMP)
    raise ValueError(f"unknown Greek {name!r}")


ANALYTICAL = {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta, "rho": rho}


class TestReferenceValues(unittest.TestCase):
    """S=100 K=100 r=5% q=0 sigma=20% T=1, d1 = 0.35, d2 = 0.15.
    Hand evaluation with N(0.35) = 0.6368306512, N(0.15) = 0.5596176924,
    phi(0.35) = 0.3752403469, exp(-0.05) = 0.9512294245."""

    INPUTS = (100.0, 100.0, 0.05, 0.0, 0.2, 1.0)

    EXPECTED = {
        CALL: {"delta": 0.6368306512, "gamma": 0.01876201734, "vega": 37.52403469,
               "theta": -6.414027546, "rho": 53.23248155},
        PUT: {"delta": -0.3631693488, "gamma": 0.01876201734, "vega": 37.52403469,
              "theta": -1.657880424, "rho": -41.89046090},
    }

    def test_reference_greeks(self):
        for option_type, expected in self.EXPECTED.items():
            for name, value in expected.items():
                with self.subTest(option_type=option_type, greek=name):
                    actual = ANALYTICAL[name](*self.INPUTS, option_type)
                    self.assertTrue(math.isclose(actual, value, rel_tol=1e-6),
                                    f"{name}: {actual} != {value}")


class TestFiniteDifferences(unittest.TestCase):
    def test_analytical_matches_central_differences(self):
        for spot, strike, rate, q, vol, expiry in GRID:
            for option_type in (CALL, PUT):
                for name, function in ANALYTICAL.items():
                    with self.subTest(spot=spot, strike=strike, vol=vol, expiry=expiry,
                                      option_type=option_type, greek=name):
                        analytical = function(spot, strike, rate, q, vol, expiry, option_type)
                        numerical = finite_difference(name, spot, strike, rate, q, vol,
                                                      expiry, option_type)
                        self.assertTrue(
                            math.isclose(analytical, numerical,
                                         rel_tol=FD_REL_TOL, abs_tol=FD_ABS_TOL),
                            f"{name}: analytical {analytical} vs finite difference {numerical}",
                        )


class TestCallPutRelations(unittest.TestCase):
    def test_relations(self):
        for spot, strike, rate, q, vol, expiry in GRID:
            args = (spot, strike, rate, q, vol, expiry)
            with self.subTest(args=args):
                self.assertAlmostEqual(delta(*args, CALL) - delta(*args, PUT),
                                       math.exp(-q * expiry), delta=1e-12)
                self.assertAlmostEqual(gamma(*args, CALL), gamma(*args, PUT), delta=1e-15)
                self.assertAlmostEqual(vega(*args, CALL), vega(*args, PUT), delta=1e-12)

    def test_signs(self):
        for spot, strike, rate, q, vol, expiry in GRID:
            args = (spot, strike, rate, q, vol, expiry)
            with self.subTest(args=args):
                self.assertGreater(delta(*args, CALL), 0.0)
                self.assertLess(delta(*args, PUT), 0.0)
                self.assertGreater(gamma(*args, CALL), 0.0)
                self.assertGreater(vega(*args, CALL), 0.0)


class TestDeterministicCase(unittest.TestCase):
    def test_zero_volatility_in_the_money_call(self):
        spot, strike, rate, q, expiry = 110.0, 100.0, 0.05, 0.02, 1.0
        args = (spot, strike, rate, q, 0.0, expiry, CALL)
        spot_pv = spot * math.exp(-q * expiry)
        strike_pv = strike * math.exp(-rate * expiry)
        self.assertAlmostEqual(delta(*args), math.exp(-q * expiry), delta=1e-15)
        self.assertEqual(gamma(*args), 0.0)
        self.assertEqual(vega(*args), 0.0)
        self.assertAlmostEqual(theta(*args), q * spot_pv - rate * strike_pv, delta=1e-12)
        self.assertAlmostEqual(rho(*args), expiry * strike_pv, delta=1e-12)

    def test_zero_volatility_in_the_money_put(self):
        spot, strike, rate, q, expiry = 90.0, 100.0, 0.05, 0.02, 1.0
        args = (spot, strike, rate, q, 0.0, expiry, PUT)
        spot_pv = spot * math.exp(-q * expiry)
        strike_pv = strike * math.exp(-rate * expiry)
        self.assertAlmostEqual(delta(*args), -math.exp(-q * expiry), delta=1e-15)
        self.assertEqual(gamma(*args), 0.0)
        self.assertEqual(vega(*args), 0.0)
        self.assertAlmostEqual(theta(*args), rate * strike_pv - q * spot_pv, delta=1e-12)
        self.assertAlmostEqual(rho(*args), -expiry * strike_pv, delta=1e-12)

    def test_deterministic_out_of_the_money_greeks_are_zero(self):
        cases = [
            (90.0, 100.0, 0.05, 0.02, 0.0, 1.0, CALL),
            (110.0, 100.0, 0.05, 0.02, 0.0, 1.0, PUT),
            (90.0, 100.0, 0.05, 0.02, 0.2, 0.0, CALL),
        ]
        for args in cases:
            for name, function in ANALYTICAL.items():
                with self.subTest(args=args, greek=name):
                    self.assertEqual(function(*args), 0.0)

    def test_deterministic_greeks_match_finite_differences(self):
        # With sigma = 0 the price is linear in S, r and (piecewise) T away from
        # the kink, so central differences of price must match exactly enough.
        # Vega is not bumped here: volatility - h would be negative.
        for spot, option_type in ((110.0, CALL), (90.0, PUT)):
            for name in ("delta", "gamma", "theta", "rho"):
                with self.subTest(option_type=option_type, greek=name):
                    analytical = ANALYTICAL[name](spot, 100.0, 0.05, 0.02, 0.0, 1.0, option_type)
                    numerical = finite_difference(name, spot, 100.0, 0.05, 0.02, 0.0, 1.0,
                                                  option_type)
                    self.assertTrue(math.isclose(analytical, numerical,
                                                 rel_tol=FD_REL_TOL, abs_tol=FD_ABS_TOL))

    def test_small_volatility_converges_to_deterministic_greeks(self):
        for spot, option_type in ((110.0, CALL), (90.0, PUT), (90.0, CALL)):
            for name, function in ANALYTICAL.items():
                with self.subTest(spot=spot, option_type=option_type, greek=name):
                    limit = function(spot, 100.0, 0.05, 0.02, 0.0, 1.0, option_type)
                    near = function(spot, 100.0, 0.05, 0.02, 1e-6, 1.0, option_type)
                    self.assertAlmostEqual(near, limit, delta=1e-9)

    def test_expiry_zero_in_the_money_call(self):
        args = (110.0, 100.0, 0.05, 0.02, 0.2, 0.0, CALL)
        self.assertEqual(delta(*args), 1.0)
        self.assertEqual(gamma(*args), 0.0)
        self.assertEqual(vega(*args), 0.0)
        self.assertAlmostEqual(theta(*args), 0.02 * 110.0 - 0.05 * 100.0, delta=1e-12)
        self.assertEqual(rho(*args), 0.0)

    def test_kink_raises(self):
        kinks = [
            (100.0, 100.0, 0.05, 0.02, 0.2, 0.0),  # at the money at expiry
            (100.0, 100.0, 0.05, 0.05, 0.0, 1.0),  # zero vol, S e^{-qT} == K e^{-rT}
        ]
        for args in kinks:
            for option_type in (CALL, PUT):
                for name, function in ANALYTICAL.items():
                    with self.subTest(args=args, option_type=option_type, greek=name):
                        with self.assertRaises(ValueError):
                            function(*args, option_type)


class TestInvalidInputs(unittest.TestCase):
    def test_rejected_like_price(self):
        bad = [
            (0.0, 100.0, 0.05, 0.0, 0.2, 1.0, CALL),
            (100.0, -1.0, 0.05, 0.0, 0.2, 1.0, CALL),
            (100.0, 100.0, 0.05, 0.0, -0.2, 1.0, PUT),
            (100.0, 100.0, 0.05, 0.0, 0.2, -1.0, PUT),
            (100.0, 100.0, float("nan"), 0.0, 0.2, 1.0, CALL),
            (100.0, 100.0, 0.05, 0.0, 0.2, 1.0, "binary"),
        ]
        for args in bad:
            for name, function in ANALYTICAL.items():
                with self.subTest(args=args, greek=name):
                    with self.assertRaises(ValueError):
                        function(*args)


if __name__ == "__main__":
    unittest.main()
