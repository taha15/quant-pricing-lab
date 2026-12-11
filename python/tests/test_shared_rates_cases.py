"""Runs the shared Python/C# interest-rate cases in tests/shared/rates_cases.json.

Each case names a curve (defined once at the top of the file), optionally
Hull-White parameters, the API function under test and its keyword inputs,
an expected value with an absolute tolerance, and the source of that value.
The C# test suite (Phase 5) will load the same file.
"""

import json
import unittest
from pathlib import Path

from quant_pricing import (
    HullWhiteModel,
    YieldCurve,
    annuity,
    black_swaption_price,
    forward_swap_rate,
    jamshidian_swaption_price,
    zero_coupon_bond_price,
)

# python/tests/ -> parents[2] is the repository root.
CASES_FILE = Path(__file__).resolve().parents[2] / "tests" / "shared" / "rates_cases.json"

CURVE_FUNCTIONS = ("discount_factor", "zero_rate", "forward_rate")
SWAP_FUNCTIONS = {
    "forward_swap_rate": forward_swap_rate,
    "annuity": annuity,
    "black_swaption_price": black_swaption_price,
}
MODEL_FUNCTIONS = {
    "zero_coupon_bond_price": zero_coupon_bond_price,
    "jamshidian_swaption_price": jamshidian_swaption_price,
}


def load_cases() -> dict:
    with CASES_FILE.open(encoding="utf-8") as handle:
        return json.load(handle)


def evaluate(case: dict, curves: dict) -> float:
    """Call the API function named by the case with its inputs."""
    definition = curves[case["curve"]]
    curve = YieldCurve.from_zero_rates(definition["tenors"], definition["zero_rates"])
    name = case["function"]
    if name in CURVE_FUNCTIONS:
        return getattr(curve, name)(**case["inputs"])
    if name in SWAP_FUNCTIONS:
        return SWAP_FUNCTIONS[name](curve, **case["inputs"])
    if name in MODEL_FUNCTIONS:
        model = HullWhiteModel(curve, **case["model"])
        return MODEL_FUNCTIONS[name](model, **case["inputs"])
    raise ValueError(f"unknown function {name!r}")


class TestSharedRatesCases(unittest.TestCase):
    def test_cases_file_is_well_formed(self):
        data = load_cases()
        self.assertEqual(data["model"], "rates")
        self.assertGreater(len(data["cases"]), 0)
        identifiers = [case["id"] for case in data["cases"]]
        self.assertEqual(len(identifiers), len(set(identifiers)), "case ids must be unique")
        known = set(CURVE_FUNCTIONS) | set(SWAP_FUNCTIONS) | set(MODEL_FUNCTIONS)
        for case in data["cases"]:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["source"])
                self.assertIn(case["function"], known)
                self.assertIn(case["curve"], data["curves"])
                self.assertEqual(case["tolerance"]["type"], "absolute")
                self.assertEqual(set(case["expected"]), {"value"})

    def test_shared_cases(self):
        data = load_cases()
        for case in data["cases"]:
            with self.subTest(case=case["id"]):
                actual = evaluate(case, data["curves"])
                self.assertAlmostEqual(
                    actual, case["expected"]["value"], delta=case["tolerance"]["value"],
                    msg=f"{case['id']}: {case['source']}")


if __name__ == "__main__":
    unittest.main()
