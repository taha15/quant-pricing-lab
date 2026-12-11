"""Phase 4 example: yield curve, forward swap rate, Black and Hull-White swaptions.

Run from the repository root:
    python3 examples/rates_example.py

All market data are synthetic (an upward-sloping curve made up for the
example) except Hull's textbook swaption, which reproduces a cited example.
"""

import sys
import time
from pathlib import Path

# Make the package importable without installing it:
# examples/ -> parents[1] is the repository root, which contains python/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from quant_pricing import (  # noqa: E402  (import after the sys.path change)
    PAYER,
    RECEIVER,
    HullWhiteModel,
    YieldCurve,
    annuity,
    black_swaption_price,
    forward_swap_rate,
    jamshidian_swaption_price,
    monte_carlo_swaption_price,
    zero_coupon_bond_price,
)

TENORS = [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0]
ZERO_RATES = [0.030, 0.031, 0.033, 0.034, 0.036, 0.037, 0.038, 0.039, 0.0395, 0.040]


def show_curve(curve: YieldCurve) -> None:
    print("1. Yield curve (log-linear on discount factors, flat forward beyond 30y)")
    print(f"   {'T':>6} {'DF(T)':>10} {'zero (cont.)':>13} {'inst. fwd':>10}")
    for t in (0.0, 0.5, 1.5, 5.0, 12.3, 30.0, 40.0):
        print(f"   {t:6.2f} {curve.discount_factor(t):10.6f} {curve.zero_rate(t):13.4%} "
              f"{curve.instantaneous_forward_rate(t):10.4%}")
    print(f"   Forward rate 1y-2y (simple): {curve.forward_rate(1.0, 2.0):.4%}\n")


def show_swap(curve: YieldCurve, expiry: float, tenor: float, frequency: int) -> float:
    rate = forward_swap_rate(curve, expiry, tenor, frequency)
    level = annuity(curve, expiry, tenor, frequency)
    print(f"2. Forward swap {expiry:g}y into {tenor:g}y, {frequency} payments a year")
    print(f"   annuity A = {level:.6f}, forward swap rate S = {rate:.4%}\n")
    return rate


def show_hull_example() -> None:
    flat = YieldCurve.from_zero_rates([1.0, 30.0], [0.06, 0.06])
    value = black_swaption_price(flat, 5.0, 3.0, 0.062, 0.20, PAYER, 2, 100.0)
    print("3. Hull's textbook swaption (flat 6 %, 5y into 3y, K = 6.2 %, vol 20 %, notional 100)")
    print(f"   forward swap rate {forward_swap_rate(flat, 5.0, 3.0, 2):.4%}  (Hull: 6.0909 %)")
    print(f"   Black payer value {value:.4f}  (Hull: 2.07)\n")


def show_swaptions(curve: YieldCurve, model: HullWhiteModel, expiry, tenor, frequency, rate) -> None:
    print(f"4. {expiry:g}y x {tenor:g}y swaptions: Black (20 % lognormal vol) vs Hull-White "
          f"(a = {model.mean_reversion}, sigma = {model.volatility})")
    print(f"   {'strike':>8} {'type':>9} {'Black':>10} {'HW Jamshidian':>14} "
          f"{'HW Monte Carlo':>15} {'SE':>9} {'|err|/SE':>8}")
    for strike in (0.8 * rate, rate, 1.25 * rate):
        for swaption_type in (PAYER, RECEIVER):
            black = black_swaption_price(curve, expiry, tenor, strike, 0.20, swaption_type, frequency)
            closed = jamshidian_swaption_price(model, expiry, tenor, strike, swaption_type, frequency)
            mc = monte_carlo_swaption_price(
                model, expiry, tenor, strike, swaption_type, frequency, num_paths=100_000, seed=2024)
            print(f"   {strike:8.4%} {swaption_type:>9} {black:10.6f} {closed:14.6f} "
                  f"{mc.price:15.6f} {mc.standard_error:9.6f} "
                  f"{abs(mc.price - closed) / mc.standard_error:8.2f}")
    print("   (Black and Hull-White are different models: with these parameters they need not agree.)\n")


def main() -> None:
    curve = YieldCurve.from_zero_rates(TENORS, ZERO_RATES)
    show_curve(curve)
    expiry, tenor, frequency = 5.0, 5.0, 2
    rate = show_swap(curve, expiry, tenor, frequency)
    show_hull_example()

    model = HullWhiteModel(curve, mean_reversion=0.05, volatility=0.01)
    print("   Hull-White fit to the curve: P(0, T) - DF(T) = "
          + ", ".join(f"{zero_coupon_bond_price(model, 0.0, t) - curve.discount_factor(t):.1e}"
                      for t in (1.0, 7.5, 30.0)) + "\n")
    start = time.perf_counter()
    show_swaptions(curve, model, expiry, tenor, frequency, rate)
    print(f"   Section 4 run time: {time.perf_counter() - start:.2f} s")


if __name__ == "__main__":
    main()
