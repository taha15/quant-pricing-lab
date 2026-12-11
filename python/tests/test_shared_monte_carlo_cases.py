"""Runs the shared Python/C# Monte Carlo cases in tests/shared/monte_carlo_cases.json.

Each case gives the market inputs, the simulation settings (num_paths, seed,
antithetic), an analytical reference price, a tolerance and its source.
The check is statistical: |MC price - reference| <= k * standard error of the
same run ("standard_errors" tolerance), or an absolute tolerance for
deterministic cases. The C# test suite (Phase 5) will load the same file.
"""

import json
import unittest
from pathlib import Path

from quant_pricing import monte_carlo_price

# python/tests/ -> parents[2] is the quant-pricing-lab root.
CASES_FILE = Path(__file__).resolve().parents[2] / "tests" / "shared" / "monte_carlo_cases.json"

TOLERANCE_TYPES = ("standard_errors", "absolute")


def within_tolerance(price: float, standard_error: float, expected: float, tolerance: dict) -> bool:
    """standard_errors: |p - e| <= value * SE. absolute: |p - e| <= value."""
    if tolerance["type"] == "standard_errors":
        return abs(price - expected) <= tolerance["value"] * standard_error
    if tolerance["type"] == "absolute":
        return abs(price - expected) <= tolerance["value"]
    raise ValueError(f"unknown tolerance type {tolerance['type']!r}")


def load_cases() -> dict:
    with CASES_FILE.open(encoding="utf-8") as handle:
        return json.load(handle)


class TestSharedMonteCarloCases(unittest.TestCase):
    def test_cases_file_is_well_formed(self):
        data = load_cases()
        self.assertEqual(data["model"], "monte_carlo")
        self.assertGreater(len(data["cases"]), 0)
        identifiers = [case["id"] for case in data["cases"]]
        self.assertEqual(len(identifiers), len(set(identifiers)), "case ids must be unique")
        for case in data["cases"]:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["source"])
                self.assertIn(case["tolerance"]["type"], TOLERANCE_TYPES)
                self.assertEqual(set(case["settings"]), {"num_paths", "seed", "antithetic"})
                self.assertEqual(set(case["expected"]), {"price"})

    def test_shared_cases(self):
        for case in load_cases()["cases"]:
            with self.subTest(case=case["id"]):
                result = monte_carlo_price(**case["inputs"], **case["settings"])
                expected = case["expected"]["price"]
                self.assertTrue(
                    within_tolerance(result.price, result.standard_error, expected,
                                     case["tolerance"]),
                    f"{case['id']}: got {result.price} (SE {result.standard_error}), "
                    f"expected {expected} ({case['tolerance']['type']} "
                    f"{case['tolerance']['value']})",
                )


if __name__ == "__main__":
    unittest.main()
