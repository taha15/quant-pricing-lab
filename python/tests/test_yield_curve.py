"""Unit tests for quant_pricing.yield_curve.

Test groups and the property each one establishes:
- Repricing of the inputs: DF and zero rates are exact at the pillars, DF(0) = 1
  (the curve reprices its input instruments, a roadmap exit criterion).
- Interpolation: between pillars DF equals the hand-computed geometric
  interpolation DF_i^(1-w) DF_{i+1}^w; forwards are constant on each segment.
- Monotonicity: with positive rates, DF decreases on a fine grid, inside and
  beyond the pillars.
- Extrapolation: flat forward after the last pillar, flat zero rate before
  the first one.
- Forward rates: definition (DF ratio) and consistency with the zero rates.
- Invalid inputs: types, lengths, ordering, signs, NaN.

Reference values are closed-form expressions evaluated in the test itself
(exp, log), independently of the interpolation code.
"""

import math
import unittest

from quant_pricing import YieldCurve

TENORS = [0.5, 1.0, 2.0, 5.0, 10.0]
ZERO_RATES = [0.030, 0.032, 0.035, 0.040, 0.042]


def make_curve() -> YieldCurve:
    return YieldCurve.from_zero_rates(TENORS, ZERO_RATES)


class TestPillars(unittest.TestCase):
    def test_discount_factor_at_zero_is_one(self):
        self.assertEqual(make_curve().discount_factor(0.0), 1.0)

    def test_exact_at_pillars(self):
        curve = make_curve()
        for tenor, rate in zip(TENORS, ZERO_RATES):
            with self.subTest(tenor=tenor):
                self.assertAlmostEqual(curve.discount_factor(tenor), math.exp(-rate * tenor), places=15)
                self.assertAlmostEqual(curve.zero_rate(tenor), rate, places=14)

    def test_constructor_from_discount_factors_matches(self):
        dfs = [math.exp(-r * t) for r, t in zip(ZERO_RATES, TENORS)]
        curve = YieldCurve(TENORS, dfs)
        for tenor, df in zip(TENORS, dfs):
            self.assertAlmostEqual(curve.discount_factor(tenor), df, places=15)
        self.assertEqual(curve.tenors, tuple(TENORS))


class TestInterpolation(unittest.TestCase):
    def test_log_linear_between_pillars(self):
        curve = make_curve()
        for i in range(len(TENORS) - 1):
            t1, t2 = TENORS[i], TENORS[i + 1]
            df1, df2 = math.exp(-ZERO_RATES[i] * t1), math.exp(-ZERO_RATES[i + 1] * t2)
            for w in (0.1, 0.5, 0.9):
                t = t1 + w * (t2 - t1)
                with self.subTest(t=t):
                    expected = df1 ** (1.0 - w) * df2**w
                    self.assertAlmostEqual(curve.discount_factor(t), expected, places=14)

    def test_first_segment_starts_from_today(self):
        # Between 0 and the first pillar: DF(t) = DF(T1)^(t / T1), i.e. a flat zero rate.
        curve = make_curve()
        for t in (0.01, 0.2, 0.4):
            self.assertAlmostEqual(curve.zero_rate(t), ZERO_RATES[0], places=14)
        self.assertAlmostEqual(curve.zero_rate(0.0), ZERO_RATES[0], places=14)

    def test_piecewise_constant_instantaneous_forward(self):
        curve = make_curve()
        for i in range(len(TENORS) - 1):
            t1, t2 = TENORS[i], TENORS[i + 1]
            expected = (ZERO_RATES[i + 1] * t2 - ZERO_RATES[i] * t1) / (t2 - t1)
            for t in (t1, 0.5 * (t1 + t2), t2 - 1e-9):
                with self.subTest(t=t):
                    self.assertAlmostEqual(curve.instantaneous_forward_rate(t), expected, places=12)

    def test_discount_factors_decrease_with_positive_forwards(self):
        curve = make_curve()
        grid = [0.05 * i for i in range(0, 301)]  # 0 to 15 years, beyond the last pillar
        values = [curve.discount_factor(t) for t in grid]
        for previous, current in zip(values, values[1:]):
            self.assertLess(current, previous)

    def test_negative_rates_are_allowed(self):
        curve = YieldCurve.from_zero_rates([1.0, 2.0], [-0.005, -0.002])
        self.assertGreater(curve.discount_factor(1.0), 1.0)
        self.assertAlmostEqual(curve.zero_rate(1.5), (-0.005 * 1.0 * 0.5 - 0.002 * 2.0 * 0.5) / 1.5, places=14)


class TestExtrapolation(unittest.TestCase):
    def test_flat_forward_after_last_pillar(self):
        curve = make_curve()
        last_forward = (ZERO_RATES[-1] * TENORS[-1] - ZERO_RATES[-2] * TENORS[-2]) / (TENORS[-1] - TENORS[-2])
        df_last = math.exp(-ZERO_RATES[-1] * TENORS[-1])
        for t in (10.0, 12.0, 30.0):
            with self.subTest(t=t):
                self.assertAlmostEqual(curve.instantaneous_forward_rate(t), last_forward, places=12)
                expected = df_last * math.exp(-last_forward * (t - TENORS[-1]))
                self.assertAlmostEqual(curve.discount_factor(t), expected, places=14)

    def test_single_pillar_is_a_flat_curve(self):
        curve = YieldCurve.from_zero_rates([1.0], [0.05])
        for t in (0.0, 0.3, 1.0, 7.0):
            self.assertAlmostEqual(curve.zero_rate(t), 0.05, places=14)


class TestForwardRates(unittest.TestCase):
    def test_definition(self):
        curve = make_curve()
        start, end = 1.0, 2.0
        expected = (math.exp(-0.032 * 1.0) / math.exp(-0.035 * 2.0) - 1.0) / 1.0
        self.assertAlmostEqual(curve.forward_rate(start, end), expected, places=14)

    def test_flat_curve_forward_is_simple_compounding_of_zero(self):
        curve = YieldCurve.from_zero_rates([1.0, 30.0], [0.06, 0.06])
        # Over half a year: (e^{0.03} - 1) / 0.5 for any start date.
        for start in (0.0, 3.0, 12.5):
            self.assertAlmostEqual(curve.forward_rate(start, start + 0.5), 2.0 * (math.exp(0.03) - 1.0), places=13)

    def test_forward_compounds_to_discount_ratio(self):
        curve = make_curve()
        for start, end in [(0.0, 0.7), (0.7, 3.0), (3.0, 11.0)]:
            forward = curve.forward_rate(start, end)
            ratio = curve.discount_factor(start) / curve.discount_factor(end)
            self.assertAlmostEqual(1.0 + forward * (end - start), ratio, places=14)


class TestInvalidInputs(unittest.TestCase):
    def test_constructor_errors(self):
        cases = [
            ([], [], ValueError),
            ([1.0, 2.0], [0.99], ValueError),
            ([0.0, 1.0], [1.0, 0.99], ValueError),
            ([-1.0], [1.01], ValueError),
            ([2.0, 1.0], [0.98, 0.99], ValueError),
            ([1.0, 1.0], [0.99, 0.98], ValueError),
            ([1.0], [0.0], ValueError),
            ([1.0], [-0.5], ValueError),
            ([1.0], [math.nan], ValueError),
            ([math.inf], [0.9], ValueError),
            ("1.0", [0.99], TypeError),
            ([1.0], [True], TypeError),
            ([1.0], ["0.99"], TypeError),
        ]
        for tenors, dfs, error in cases:
            with self.subTest(tenors=tenors, dfs=dfs):
                with self.assertRaises(error):
                    YieldCurve(tenors, dfs)

    def test_from_zero_rates_errors(self):
        with self.assertRaises(ValueError):
            YieldCurve.from_zero_rates([1.0, 2.0], [0.03])
        with self.assertRaises(TypeError):
            YieldCurve.from_zero_rates([1.0], None)

    def test_query_errors(self):
        curve = make_curve()
        with self.assertRaises(ValueError):
            curve.discount_factor(-0.1)
        with self.assertRaises(ValueError):
            curve.zero_rate(math.nan)
        with self.assertRaises(TypeError):
            curve.discount_factor("1")
        with self.assertRaises(ValueError):
            curve.forward_rate(2.0, 2.0)
        with self.assertRaises(ValueError):
            curve.forward_rate(2.0, 1.0)


if __name__ == "__main__":
    unittest.main()
