"""Simple yield curve: discount factors, zero rates and forward rates.

Public API
----------
- ``YieldCurve(tenors, discount_factors)``: an immutable curve built from
  pillar maturities (in years) and their discount factors.
- ``YieldCurve.from_zero_rates(tenors, zero_rates)``: same curve built from
  continuously compounded zero rates, DF(T) = exp(-z(T) * T).
- ``curve.discount_factor(t)``: DF(t) at any maturity t >= 0.
- ``curve.zero_rate(t)``: continuously compounded zero rate z(t) = -ln DF(t) / t.
- ``curve.forward_rate(start, end)``: simply compounded forward rate
  F(start, end) = (DF(start) / DF(end) - 1) / (end - start).
- ``curve.instantaneous_forward_rate(t)``: f(0, t) = -d ln DF / dt.

Interpolation: log-linear on discount factors
---------------------------------------------
Between two pillars t_i < t < t_{i+1}, ln DF is interpolated linearly:

    ln DF(t) = (1 - w) ln DF(t_i) + w ln DF(t_{i+1}),   w = (t - t_i) / (t_{i+1} - t_i)

so DF(t) = DF(t_i)^(1 - w) * DF(t_{i+1})^w. Equivalently the instantaneous
forward rate is constant on each segment, equal to
ln(DF(t_i) / DF(t_{i+1})) / (t_{i+1} - t_i). A pillar at t = 0 with DF = 1 is
always added, so the first segment runs from 0 to the first tenor.

Why this choice: it reproduces the pillars exactly, keeps every DF positive,
keeps DF decreasing whenever the pillars imply non-negative forwards, gives
piecewise-constant forward rates that are easy to read and explain, and is
local (moving one pillar only changes the two adjacent segments). Linear
interpolation on zero rates or on DF was rejected (see docs/theory.md,
section 5).

Extrapolation beyond the last tenor: the forward rate of the last segment is
kept constant ("flat forward"), i.e. the log-linear line of the last segment
is extended. With a single pillar this is a flat zero rate.

Conventions: time in years (no calendar and no day count: a maturity is
already a year fraction), rates as decimals, zero rates continuously
compounded, forward rates simply compounded over [start, end].

Only the Python standard library is used (``math``, ``bisect``).
"""

import bisect
import math

from .black_scholes import check_real_number


def _as_float_list(name: str, values) -> list[float]:
    """Check that ``values`` is a non-empty list or tuple of finite numbers."""
    if not isinstance(values, (list, tuple)):
        raise TypeError(f"{name} must be a list or tuple of numbers, got {type(values).__name__}")
    if len(values) == 0:
        raise ValueError(f"{name} must not be empty")
    for index, value in enumerate(values):
        check_real_number(f"{name}[{index}]", value)
    return [float(value) for value in values]


def check_time(name: str, value: float) -> None:
    """A time must be a finite real number >= 0 (in years)."""
    check_real_number(name, value)
    if value < 0:
        raise ValueError(f"{name} must be non-negative (in years), got {value}")


class YieldCurve:
    """Discount curve with log-linear interpolation on discount factors.

    The object is immutable in practice: the pillars are stored as tuples and
    no method changes them.

    Args:
        tenors: pillar maturities in years, strictly increasing, all > 0.
        discount_factors: DF at each tenor, all > 0. They do not have to be
            decreasing (negative rates are allowed), but they must be positive.

    Raises:
        TypeError: an argument is not a list/tuple of real numbers.
        ValueError: empty or mismatched lists, a tenor <= 0, tenors not
            strictly increasing, a DF <= 0, or a NaN/infinite value.
    """

    def __init__(self, tenors, discount_factors):
        tenor_list = _as_float_list("tenors", tenors)
        df_list = _as_float_list("discount_factors", discount_factors)
        if len(tenor_list) != len(df_list):
            raise ValueError(
                f"tenors and discount_factors must have the same length, got "
                f"{len(tenor_list)} and {len(df_list)}"
            )
        if tenor_list[0] <= 0:
            raise ValueError(f"tenors must be strictly positive, got {tenor_list[0]}")
        for previous, current in zip(tenor_list, tenor_list[1:]):
            if current <= previous:
                raise ValueError(f"tenors must be strictly increasing, got {previous} then {current}")
        for value in df_list:
            if value <= 0:
                raise ValueError(f"discount factors must be strictly positive, got {value}")

        # Pillar (0, DF = 1) is added so that DF(0) = 1 and the first segment
        # interpolates from today. Stored as log DF, the interpolated quantity.
        self._times = (0.0, *tenor_list)
        self._log_dfs = (0.0, *(math.log(value) for value in df_list))
        self.tenors = tuple(tenor_list)
        self.discount_factors = tuple(df_list)

    @classmethod
    def from_zero_rates(cls, tenors, zero_rates) -> "YieldCurve":
        """Build a curve from continuously compounded zero rates.

        DF(T_i) = exp(-z_i * T_i). Zero rates may be negative.
        """
        tenor_list = _as_float_list("tenors", tenors)
        rate_list = _as_float_list("zero_rates", zero_rates)
        if len(tenor_list) != len(rate_list):
            raise ValueError(
                f"tenors and zero_rates must have the same length, got "
                f"{len(tenor_list)} and {len(rate_list)}"
            )
        return cls(tenor_list, [math.exp(-rate * tenor) for rate, tenor in zip(rate_list, tenor_list)])

    def __repr__(self) -> str:
        return f"YieldCurve(tenors={list(self.tenors)}, discount_factors={list(self.discount_factors)})"

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _segment(self, t: float) -> int:
        """Index i of the segment [times[i], times[i+1]] used for maturity t.

        For t beyond the last pillar the last segment is returned (flat
        forward extrapolation). A pillar itself belongs to the segment on its
        right, except the last pillar, which belongs to the last segment.
        """
        last_segment = len(self._times) - 2
        index = bisect.bisect_right(self._times, t) - 1
        return min(index, last_segment)

    def _segment_forward(self, index: int) -> float:
        """Constant instantaneous forward rate on segment ``index``."""
        start, end = self._times[index], self._times[index + 1]
        return (self._log_dfs[index] - self._log_dfs[index + 1]) / (end - start)

    def _log_discount_factor(self, t: float) -> float:
        """ln DF(t): linear in t on each segment, extended linearly after the last pillar."""
        index = self._segment(t)
        start = self._times[index]
        return self._log_dfs[index] - self._segment_forward(index) * (t - start)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def discount_factor(self, t: float) -> float:
        """DF(t), the value today of 1 paid at time t (years, t >= 0). DF(0) = 1."""
        check_time("t", t)
        return math.exp(self._log_discount_factor(t))

    def zero_rate(self, t: float) -> float:
        """Continuously compounded zero rate z(t) = -ln DF(t) / t.

        At t = 0 the ratio is 0/0; its limit, the instantaneous forward rate
        of the first segment, is returned.
        """
        check_time("t", t)
        if t == 0.0:
            return self._segment_forward(0)
        return -self._log_discount_factor(t) / t

    def forward_rate(self, start: float, end: float) -> float:
        """Simply compounded forward rate over [start, end]:

            F = (DF(start) / DF(end) - 1) / (end - start)

        This is the rate K that makes a forward rate agreement paying
        K * (end - start) at ``end`` against 1 borrowed at ``start`` worth zero.

        Raises:
            ValueError: start < 0 or end <= start.
        """
        check_time("start", start)
        check_time("end", end)
        if end <= start:
            raise ValueError(f"end must be greater than start, got start={start}, end={end}")
        return (self.discount_factor(start) / self.discount_factor(end) - 1.0) / (end - start)

    def instantaneous_forward_rate(self, t: float) -> float:
        """f(0, t) = -d ln DF(t) / dt: piecewise constant with log-linear interpolation.

        At a pillar the derivative jumps; the value of the segment on the
        right is returned (the last segment's value at and beyond the last pillar).
        """
        check_time("t", t)
        return self._segment_forward(self._segment(t))
