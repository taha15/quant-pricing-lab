"""Runs the shared Python/C# test cases in tests/shared/black_scholes_cases.json.

Each case gives the inputs, the expected outputs (one key per API function:
price, delta, gamma, vega, theta, rho), a tolerance and the source of the
expected values. The C# test suite (Phase 5) will load the same file.
"""

import json
import unittest
from pathlib import Path

from quant_pricing import delta, gamma, price, rho, theta, vega

# python/tests/test_shared_cases.py -> parents[2] is the quant-pricing-lab root.
CASES_FILE = Path(__file__).resolve().parents[2] / "tests" / "shared" / "black_scholes_cases.json"

FUNCTIONS = {
    "price": price,
    "delta": delta,
    "gamma": gamma,
    "vega": vega,
    "theta": theta,
    "rho": rho,
}


def within_tolerance(actual: float, expected: float, tolerance: dict) -> bool:
    """Absolute: |a - e| <= value. Relative: |a - e| <= value * |e|."""
    if tolerance["type"] == "absolute":
        return abs(actual - expected) <= tolerance["value"]
    if tolerance["type"] == "relative":
        return abs(actual - expected) <= tolerance["value"] * abs(expected)
    raise ValueError(f"unknown tolerance type {tolerance['type']!r}")


class TestSharedBlackScholesCases(unittest.TestCase):
    def test_cases_file_is_well_formed(self):
        with CASES_FILE.open(encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(data["model"], "black_scholes")
        self.assertGreater(len(data["cases"]), 0)
        identifiers = [case["id"] for case in data["cases"]]
        self.assertEqual(len(identifiers), len(set(identifiers)), "case ids must be unique")
        for case in data["cases"]:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["source"])
                self.assertIn(case["tolerance"]["type"], ("absolute", "relative"))
                for name in case["expected"]:
                    self.assertIn(name, FUNCTIONS)

    def test_shared_cases(self):
        with CASES_FILE.open(encoding="utf-8") as handle:
            data = json.load(handle)
        for case in data["cases"]:
            for name, expected in case["expected"].items():
                with self.subTest(case=case["id"], output=name):
                    actual = FUNCTIONS[name](**case["inputs"])
                    self.assertTrue(
                        within_tolerance(actual, expected, case["tolerance"]),
                        f"{case['id']} {name}: got {actual}, expected {expected} "
                        f"({case['tolerance']['type']} tolerance {case['tolerance']['value']})",
                    )


if __name__ == "__main__":
    unittest.main()
