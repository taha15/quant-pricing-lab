"""European swaption under the Black (lognormal) model on the forward swap rate.

Public API
----------
- ``fixed_leg_schedule(expiry, swap_tenor, payments_per_year)``: payment times
  T_1 < ... < T_n of the fixed leg of a swap starting at ``expiry``.
- ``annuity(curve, expiry, swap_tenor, payments_per_year)``:
  A = sum_i tau_i * DF(T_i), the value today of receiving 1 per year on the
  fixed leg (tau_i = T_i - T_{i-1}, T_0 = expiry).
- ``forward_swap_rate(curve, expiry, swap_tenor, payments_per_year)``:
  S = (DF(T_0) - DF(T_n)) / A, the fixed rate that makes the forward swap
  worth zero today.
- ``black_formula(forward, strike, volatility, expiry, option_type)``:
  undiscounted Black-76 call/put value on a lognormal forward.
- ``black_swaption_price(curve, expiry, swap_tenor, strike, volatility,
  swaption_type, payments_per_year=1, notional=1.0)``: swaption price.

Pricing formula (annuity measure)
---------------------------------
A payer swaption (right to pay fixed K) pays at expiry A(T_0) * max(S(T_0) - K, 0).
Taking the annuity as numeraire, S is a martingale; assuming it is lognormal
with volatility sigma gives Black's formula:

    payer    = notional * A * [S N(d1) - K N(d2)]
    receiver = notional * A * [K N(-d2) - S N(-d1)]
    d1 = (ln(S / K) + sigma^2 T / 2) / (sigma sqrt(T)),  d2 = d1 - sigma sqrt(T)

Parity: payer - receiver = notional * A * (S - K), the value of the forward swap.

Conventions
-----------
- Single curve: the same curve discounts and projects the floating leg, so
  the floating leg is worth DF(T_0) - DF(T_n) (no basis spread).
- Times in years; accrual fractions tau_i are differences of payment times
  (no calendar, no day count, no business-day adjustment).
- The swap starts at the option expiry (no spot lag) and pays fixed
  ``payments_per_year`` times a year; ``swap_tenor * payments_per_year`` must
  be a whole number.
- ``swaption_type`` is "payer" (right to pay fixed) or "receiver" (right to
  receive fixed). Prices are per ``notional``.
- Lognormal model: forward swap rate and strike must be strictly positive.

Only the Python standard library is used (``math``).
"""

import math

from .black_scholes import CALL, PUT, check_real_number, norm_cdf
from .yield_curve import YieldCurve, check_time

PAYER = "payer"
RECEIVER = "receiver"
SWAPTION_TYPES = (PAYER, RECEIVER)

# Tolerance used to decide that swap_tenor * payments_per_year is a whole
# number despite binary floating point (e.g. 2.5 * 2 is exact, but 0.3 * 10
# gives 3.0000000000000004).
WHOLE_NUMBER_TOLERANCE = 1e-9


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def validate_curve(curve) -> None:
    """Raise ``TypeError`` if ``curve`` is not a YieldCurve."""
    if not isinstance(curve, YieldCurve):
        raise TypeError(f"curve must be a YieldCurve, got {type(curve).__name__}")


def validate_swap_terms(expiry: float, swap_tenor: float, payments_per_year: int) -> int:
    """Validate the swap terms and return the number of fixed payments n.

    Rules: expiry >= 0; swap_tenor > 0; payments_per_year is an int >= 1;
    swap_tenor * payments_per_year is a whole number (within
    WHOLE_NUMBER_TOLERANCE), so that all periods have the same length.
    """
    check_time("expiry", expiry)
    check_real_number("swap_tenor", swap_tenor)
    if swap_tenor <= 0:
        raise ValueError(f"swap_tenor must be strictly positive, got {swap_tenor}")
    if isinstance(payments_per_year, bool) or not isinstance(payments_per_year, int):
        raise TypeError(
            f"payments_per_year must be an int, got {type(payments_per_year).__name__}"
        )
    if payments_per_year < 1:
        raise ValueError(f"payments_per_year must be at least 1, got {payments_per_year}")
    exact_count = swap_tenor * payments_per_year
    count = round(exact_count)
    if count < 1 or abs(exact_count - count) > WHOLE_NUMBER_TOLERANCE:
        raise ValueError(
            f"swap_tenor * payments_per_year must be a whole number of periods, "
            f"got {swap_tenor} * {payments_per_year} = {exact_count}"
        )
    return count


def validate_swaption_type(swaption_type: str) -> None:
    if swaption_type not in SWAPTION_TYPES:
        raise ValueError(f"swaption_type must be 'payer' or 'receiver', got {swaption_type!r}")


# ---------------------------------------------------------------------------
# Swap building blocks
# ---------------------------------------------------------------------------

def fixed_leg_schedule(expiry: float, swap_tenor: float, payments_per_year: int) -> list[float]:
    """Payment times T_i = expiry + i / payments_per_year, i = 1..n.

    Computed as expiry + i / m (not by repeated addition) so that rounding
    errors do not accumulate; the last time is set to expiry + swap_tenor exactly.
    """
    count = validate_swap_terms(expiry, swap_tenor, payments_per_year)
    times = [expiry + i / payments_per_year for i in range(1, count)]
    times.append(expiry + swap_tenor)
    return times


def accrual_fractions(expiry: float, payment_times: list[float]) -> list[float]:
    """tau_i = T_i - T_{i-1} with T_0 = expiry (year fractions, no day count)."""
    previous = [expiry, *payment_times[:-1]]
    return [end - start for start, end in zip(previous, payment_times)]


def annuity(curve: YieldCurve, expiry: float, swap_tenor: float, payments_per_year: int = 1) -> float:
    """A = sum_i tau_i * DF(T_i): PV today of 1 per year paid on the fixed leg."""
    validate_curve(curve)
    times = fixed_leg_schedule(expiry, swap_tenor, payments_per_year)
    taus = accrual_fractions(expiry, times)
    return math.fsum(tau * curve.discount_factor(t) for tau, t in zip(taus, times))


def forward_swap_rate(
    curve: YieldCurve, expiry: float, swap_tenor: float, payments_per_year: int = 1
) -> float:
    """S = (DF(T_0) - DF(T_n)) / A.

    Single-curve argument: a floating leg paying the forward rate on each
    period is worth DF(T_0) - DF(T_n) (receive 1 at T_0, repay 1 at T_n), and
    S is the fixed rate for which the fixed leg S * A has the same value.
    """
    level = annuity(curve, expiry, swap_tenor, payments_per_year)
    floating_leg = curve.discount_factor(expiry) - curve.discount_factor(expiry + swap_tenor)
    return floating_leg / level


# ---------------------------------------------------------------------------
# Black formula
# ---------------------------------------------------------------------------

def black_formula(
    forward: float, strike: float, volatility: float, expiry: float, option_type: str
) -> float:
    """Undiscounted Black-76 value of a call or put on a lognormal forward F.

        call = F N(d1) - K N(d2)
        put  = K N(-d2) - F N(-d1)
        d1 = (ln(F / K) + sigma^2 T / 2) / (sigma sqrt(T)),  d2 = d1 - sigma sqrt(T)

    If sigma * sqrt(T) == 0 the forward is not random and the value is the
    intrinsic value max(F - K, 0) or max(K - F, 0) (limit of the formula).
    Used by ``black_swaption_price`` (forward = swap rate) and by the
    Hull-White bond option (forward = bond forward price).

    Raises:
        ValueError: forward <= 0, strike <= 0, volatility < 0, expiry < 0, or
            option_type not "call"/"put".
    """
    check_real_number("forward", forward)
    check_real_number("strike", strike)
    check_real_number("volatility", volatility)
    check_time("expiry", expiry)
    if forward <= 0:
        raise ValueError(f"forward must be strictly positive for a lognormal model, got {forward}")
    if strike <= 0:
        raise ValueError(f"strike must be strictly positive for a lognormal model, got {strike}")
    if volatility < 0:
        raise ValueError(f"volatility must be non-negative, got {volatility}")
    if option_type not in (CALL, PUT):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")

    total_volatility = volatility * math.sqrt(expiry)
    if total_volatility == 0.0:
        if option_type == CALL:
            return max(forward - strike, 0.0)
        return max(strike - forward, 0.0)

    d1 = (math.log(forward / strike) + 0.5 * total_volatility**2) / total_volatility
    d2 = d1 - total_volatility
    if option_type == CALL:
        return forward * norm_cdf(d1) - strike * norm_cdf(d2)
    return strike * norm_cdf(-d2) - forward * norm_cdf(-d1)


# ---------------------------------------------------------------------------
# Public pricing function
# ---------------------------------------------------------------------------

def black_swaption_price(
    curve: YieldCurve,
    expiry: float,
    swap_tenor: float,
    strike: float,
    volatility: float,
    swaption_type: str,
    payments_per_year: int = 1,
    notional: float = 1.0,
) -> float:
    """Price of a European payer or receiver swaption under Black's model.

    Steps: schedule -> annuity A -> forward swap rate S -> Black formula on S
    (a payer swaption is a call on S, a receiver a put) -> times A * notional.

    Args:
        curve: discount (and projection) curve.
        expiry: option expiry in years, also the start of the swap.
        swap_tenor: length of the underlying swap in years.
        strike: fixed rate K of the underlying swap (decimal, > 0).
        volatility: Black (lognormal) volatility of the forward swap rate.
        swaption_type: "payer" or "receiver".
        payments_per_year: fixed-leg frequency (1 annual, 2 semi-annual, ...).
        notional: notional amount (> 0); the price scales linearly with it.

    Raises:
        TypeError / ValueError: see ``validate_curve``, ``validate_swap_terms`` and ``black_formula``;
            also notional <= 0 or an unknown swaption_type.
    """
    validate_swaption_type(swaption_type)
    check_real_number("notional", notional)
    if notional <= 0:
        raise ValueError(f"notional must be strictly positive, got {notional}")
    level = annuity(curve, expiry, swap_tenor, payments_per_year)
    swap_rate = forward_swap_rate(curve, expiry, swap_tenor, payments_per_year)
    option_type = CALL if swaption_type == PAYER else PUT
    return notional * level * black_formula(swap_rate, strike, volatility, expiry, option_type)
