"""Cross-validation of the Python and C# libraries on the shared JSON cases.

Usage (from the repository root):

    python3 scripts/cross_validate.py [--dotnet PATH_TO_DOTNET]

What it does:

1. Runs the C# test program in its ``--values`` mode
   (``dotnet run --project csharp/tests/QuantPricing.Tests -c Release -- --values``),
   which prints, for every (case, output) of tests/shared/*.json, the C# value and
   its standard error as tab-separated text.
2. Evaluates the same cases with the Python package ``quant_pricing``.
3. Prints a Markdown table per model family:
   - closed forms (Black-Scholes, Greeks, rates): Python value, C# value and
     |Python - C#|, next to the tolerance of the case against its reference;
   - Monte Carlo: both prices and standard errors and the difference in units of
     the combined standard error sqrt(SE_py^2 + SE_cs^2). Seeds are not portable
     (different generators), so the two runs are independent estimates: only
     this statistical distance is meaningful, not the raw difference.

Only the Python standard library is used. Exit code 0 if both sides pass every
case against its reference and every closed-form difference is below 1e-12,
1 otherwise.
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from quant_pricing import (  # noqa: E402  (import after the path set-up)
    HullWhiteModel,
    YieldCurve,
    annuity,
    black_swaption_price,
    delta,
    forward_swap_rate,
    gamma,
    jamshidian_swaption_price,
    monte_carlo_price,
    price,
    rho,
    theta,
    vega,
    zero_coupon_bond_price,
)

SHARED = ROOT / "tests" / "shared"
TEST_PROJECT = ROOT / "csharp" / "tests" / "QuantPricing.Tests"

# Largest |Python - C#| accepted on a closed-form output. Both sides implement the
# same formulas in double precision; they differ only by rounding (normal CDF
# implementation, summation order), far below this threshold.
CLOSED_FORM_AGREEMENT = 1e-12

BLACK_SCHOLES_FUNCTIONS = {
    "price": price, "delta": delta, "gamma": gamma, "vega": vega, "theta": theta, "rho": rho,
}


def load(name: str) -> dict:
    with (SHARED / name).open(encoding="utf-8") as handle:
        return json.load(handle)


def csharp_values(dotnet: str) -> dict:
    """{(file, case_id, output): (value, standard_error)} computed by the C# library."""
    command = [dotnet, "run", "--project", str(TEST_PROJECT), "-c", "Release", "--", "--values"]
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    values = {}
    for line in completed.stdout.splitlines():
        file, case_id, output, value, standard_error, _expected = line.split("\t")
        values[(file, case_id, output)] = (float(value), float(standard_error))
    return values


def allowed_error(tolerance: dict, expected: float, standard_error: float) -> float:
    kind, value = tolerance["type"], tolerance["value"]
    if kind == "absolute":
        return value
    if kind == "relative":
        return value * abs(expected)
    if kind == "standard_errors":
        return value * standard_error
    raise ValueError(f"unknown tolerance type {kind!r}")


def python_rates_value(case: dict, curves: dict) -> float:
    definition = curves[case["curve"]]
    curve = YieldCurve.from_zero_rates(definition["tenors"], definition["zero_rates"])
    name, inputs = case["function"], case["inputs"]
    if name in ("discount_factor", "zero_rate", "forward_rate"):
        return getattr(curve, name)(**inputs)
    swap_functions = {"forward_swap_rate": forward_swap_rate, "annuity": annuity,
                      "black_swaption_price": black_swaption_price}
    if name in swap_functions:
        return swap_functions[name](curve, **inputs)
    model = HullWhiteModel(curve, **case["model"])
    model_functions = {"zero_coupon_bond_price": zero_coupon_bond_price,
                       "jamshidian_swaption_price": jamshidian_swaption_price}
    return model_functions[name](model, **inputs)


def closed_form_rows(file: str, cases: list, evaluate, cs: dict) -> tuple[list[str], bool]:
    """Table rows for closed-form cases; evaluate(case, output) gives the Python value."""
    rows, ok = [], True
    for case in cases:
        for output, expected in case["expected"].items():
            py = evaluate(case, output)
            cs_value, _ = cs[(file, case["id"], output)]
            allowed = allowed_error(case["tolerance"], expected, 0.0)
            difference = abs(py - cs_value)
            passed = (abs(py - expected) <= allowed and abs(cs_value - expected) <= allowed
                      and difference <= CLOSED_FORM_AGREEMENT)
            ok = ok and passed
            rows.append(f"| {case['id']} | {output} | {expected!r} | {py!r} | {cs_value!r} | "
                        f"{difference:.1e} | {allowed:.1e} | {'yes' if passed else 'NO'} |")
    return rows, ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dotnet", default="dotnet", help="path to the dotnet executable")
    args = parser.parse_args()
    cs = csharp_values(args.dotnet)
    all_ok = True

    header = ("| Case | Output | Reference | Python | C# | abs(Py - C#) | Tolerance vs reference | Pass |\n"
              "|---|---|---|---|---|---|---|---|")

    bs = load("black_scholes_cases.json")
    rows, ok = closed_form_rows(
        "black_scholes", bs["cases"],
        lambda case, output: BLACK_SCHOLES_FUNCTIONS[output](**case["inputs"]), cs)
    all_ok &= ok
    print("### Black-Scholes and Greeks\n\n" + header + "\n" + "\n".join(rows) + "\n")

    rates = load("rates_cases.json")
    rows, ok = closed_form_rows(
        "rates", rates["cases"],
        lambda case, output: python_rates_value(case, rates["curves"]), cs)
    all_ok &= ok
    print("### Rates\n\n" + header + "\n" + "\n".join(rows) + "\n")

    print("### Monte Carlo (independent runs: different generators)\n")
    print("| Case | Reference | Python price (SE) | C# price (SE) | Py - C# in combined SE | Both within tolerance |")
    print("|---|---|---|---|---|---|")
    for case in load("monte_carlo_cases.json")["cases"]:
        expected = case["expected"]["price"]
        result = monte_carlo_price(**case["inputs"], **case["settings"])
        cs_price, cs_se = cs[("monte_carlo", case["id"], "price")]
        combined = math.sqrt(result.standard_error ** 2 + cs_se ** 2)
        distance = f"{(result.price - cs_price) / combined:+.2f}" if combined > 0 else "0 (deterministic)"
        passed = (abs(result.price - expected) <= allowed_error(case["tolerance"], expected, result.standard_error)
                  and abs(cs_price - expected) <= allowed_error(case["tolerance"], expected, cs_se))
        all_ok &= passed
        print(f"| {case['id']} | {expected!r} | {result.price:.6f} ({result.standard_error:.6f}) | "
              f"{cs_price:.6f} ({cs_se:.6f}) | {distance} | {'yes' if passed else 'NO'} |")

    print(f"\nOverall: {'all cases agree' if all_ok else 'DISAGREEMENT FOUND'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
