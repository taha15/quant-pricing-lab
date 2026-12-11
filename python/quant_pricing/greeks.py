"""Analytical Black-Scholes Greeks of a European call or put.

Public functions (same signature as ``black_scholes.price``)
-------------------------------------------------------------
delta, gamma, vega, theta, rho

Every function takes ``option_type`` even when the Greek does not depend on
it (gamma and vega are identical for calls and puts). The uniform signature
keeps the API simple to call, to test from the shared JSON cases and to port
to C#.

Conventions (no rescaling is applied)
-------------------------------------
- delta = dV/dS, per unit of spot.
- gamma = d2V/dS2, per unit of spot squared.
- vega  = dV/dsigma, per unit of volatility (1.00 = 100 vol points).
  Divide by 100 for the change per 1 volatility point.
- theta = dV/dt = -dV/dT, per year of calendar time. It is the change in value
  as time passes with everything else fixed, so it is usually negative for a
  long option. Divide by 365 (or 252) for a per-day figure.
- rho   = dV/dr, per unit of rate (1.00 = 100 %). Divide by 100 for the change
  per 1 % move in the rate.

Deterministic case (sigma * sqrt(T) == 0)
-----------------------------------------
The price is then max(+/-(S e^{-qT} - K e^{-rT}), 0), a piecewise-linear
function of the inputs. Off the kink the Greeks are the exact derivatives of
that function, which are also the limits of the analytical formulas:
gamma = vega = 0, and delta, theta, rho come from the linear branch.
At the kink (S e^{-qT} == K e^{-rT}, for example S == K at expiry) the price
is not differentiable in spot, so every Greek raises ValueError instead of
returning an arbitrary convention.
"""

import math

from .black_scholes import (
    CALL,
    d1_d2,
    discounted_spot,
    discounted_strike,
    is_deterministic,
    norm_cdf,
    norm_pdf,
    validate_market_inputs,
    validate_volatility,
)


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _validate(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
) -> None:
    """Same validation as ``black_scholes.price``."""
    validate_market_inputs(spot, strike, rate, dividend_yield, expiry, option_type)
    validate_volatility(volatility)


def _deterministic_in_the_money(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    expiry: float,
    option_type: str,
) -> bool:
    """Deterministic case only: True if the option finishes in the money.

    Compares S e^{-qT} with K e^{-rT}. Raises ValueError at the kink, where
    the price has no derivative with respect to spot.
    """
    spot_pv = discounted_spot(spot, dividend_yield, expiry)
    strike_pv = discounted_strike(strike, rate, expiry)
    if spot_pv == strike_pv:
        raise ValueError(
            "Greeks are undefined when volatility * sqrt(expiry) == 0 and "
            "spot * exp(-dividend_yield * expiry) == strike * exp(-rate * expiry): "
            "the price has a kink there (for example spot == strike at expiry)"
        )
    if option_type == CALL:
        return spot_pv > strike_pv
    return strike_pv > spot_pv


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def delta(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
) -> float:
    """dV/dS.

    call: e^{-qT} N(d1)        put: -e^{-qT} N(-d1)
    Deterministic case: +e^{-qT} (call ITM), -e^{-qT} (put ITM), 0 (OTM).
    """
    _validate(spot, strike, rate, dividend_yield, volatility, expiry, option_type)
    dividend_discount = math.exp(-dividend_yield * expiry)

    if is_deterministic(volatility, expiry):
        if not _deterministic_in_the_money(spot, strike, rate, dividend_yield, expiry, option_type):
            return 0.0
        return dividend_discount if option_type == CALL else -dividend_discount

    d1, _ = d1_d2(spot, strike, rate, dividend_yield, volatility, expiry)
    if option_type == CALL:
        return dividend_discount * norm_cdf(d1)
    return -dividend_discount * norm_cdf(-d1)


def gamma(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
) -> float:
    """d2V/dS2, identical for calls and puts.

    gamma = e^{-qT} phi(d1) / (S sigma sqrt(T))
    Deterministic case: 0 (off the kink).
    """
    _validate(spot, strike, rate, dividend_yield, volatility, expiry, option_type)

    if is_deterministic(volatility, expiry):
        _deterministic_in_the_money(spot, strike, rate, dividend_yield, expiry, option_type)
        return 0.0

    d1, _ = d1_d2(spot, strike, rate, dividend_yield, volatility, expiry)
    dividend_discount = math.exp(-dividend_yield * expiry)
    return dividend_discount * norm_pdf(d1) / (spot * volatility * math.sqrt(expiry))


def vega(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
) -> float:
    """dV/dsigma per unit of volatility, identical for calls and puts.

    vega = S e^{-qT} phi(d1) sqrt(T)
    Deterministic case: 0 (off the kink).
    """
    _validate(spot, strike, rate, dividend_yield, volatility, expiry, option_type)

    if is_deterministic(volatility, expiry):
        _deterministic_in_the_money(spot, strike, rate, dividend_yield, expiry, option_type)
        return 0.0

    d1, _ = d1_d2(spot, strike, rate, dividend_yield, volatility, expiry)
    return discounted_spot(spot, dividend_yield, expiry) * norm_pdf(d1) * math.sqrt(expiry)


def theta(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
) -> float:
    """dV/dt = -dV/dT, per year of calendar time.

    Let A = -S e^{-qT} phi(d1) sigma / (2 sqrt(T))   (pure time decay).
    call: A - r K e^{-rT} N(d2) + q S e^{-qT} N(d1)
    put:  A + r K e^{-rT} N(-d2) - q S e^{-qT} N(-d1)
    Deterministic case: call ITM q S e^{-qT} - r K e^{-rT},
                        put ITM  r K e^{-rT} - q S e^{-qT}, OTM 0.
    """
    _validate(spot, strike, rate, dividend_yield, volatility, expiry, option_type)
    spot_pv = discounted_spot(spot, dividend_yield, expiry)
    strike_pv = discounted_strike(strike, rate, expiry)

    if is_deterministic(volatility, expiry):
        if not _deterministic_in_the_money(spot, strike, rate, dividend_yield, expiry, option_type):
            return 0.0
        if option_type == CALL:
            return dividend_yield * spot_pv - rate * strike_pv
        return rate * strike_pv - dividend_yield * spot_pv

    d1, d2 = d1_d2(spot, strike, rate, dividend_yield, volatility, expiry)
    time_decay = -spot_pv * norm_pdf(d1) * volatility / (2.0 * math.sqrt(expiry))
    if option_type == CALL:
        return time_decay - rate * strike_pv * norm_cdf(d2) + dividend_yield * spot_pv * norm_cdf(d1)
    return time_decay + rate * strike_pv * norm_cdf(-d2) - dividend_yield * spot_pv * norm_cdf(-d1)


def rho(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
) -> float:
    """dV/dr per unit of rate.

    call: K T e^{-rT} N(d2)        put: -K T e^{-rT} N(-d2)
    Deterministic case: +K T e^{-rT} (call ITM), -K T e^{-rT} (put ITM), 0 (OTM).
    """
    _validate(spot, strike, rate, dividend_yield, volatility, expiry, option_type)
    strike_pv = discounted_strike(strike, rate, expiry)

    if is_deterministic(volatility, expiry):
        if not _deterministic_in_the_money(spot, strike, rate, dividend_yield, expiry, option_type):
            return 0.0
        return expiry * strike_pv if option_type == CALL else -expiry * strike_pv

    _, d2 = d1_d2(spot, strike, rate, dividend_yield, volatility, expiry)
    if option_type == CALL:
        return expiry * strike_pv * norm_cdf(d2)
    return -expiry * strike_pv * norm_cdf(-d2)
