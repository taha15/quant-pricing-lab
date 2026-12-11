"""Implied volatility: invert the Black-Scholes price for the volatility.

Public API
----------
implied_volatility(market_price, spot, strike, rate, dividend_yield, expiry,
                   option_type, initial_guess=0.2,
                   volatility_tolerance=1e-10, max_iterations=100)
arbitrage_bounds(spot, strike, rate, dividend_yield, expiry, option_type)
ImpliedVolatilityError

Method: safeguarded Newton-Raphson
----------------------------------
For T > 0 the price is a strictly increasing function of sigma, going from the
lower no-arbitrage bound (sigma = 0) to the upper bound (sigma -> infinity).
So a price strictly between the bounds has exactly one implied volatility.

1. Validate the inputs and check lower < market_price < upper.
2. Build a bracket [low, high] with price(low) < market_price <= price(high):
   low = 0 and high = 1.0, doubled until price(high) >= market_price.
3. Iterate from the initial guess:
   - shrink the bracket using the sign of price(sigma) - market_price;
   - try a Newton step sigma - (price - market_price) / vega;
   - if vega is zero or the Newton step leaves the bracket, take the
     midpoint of the bracket instead (a bisection step);
   - stop when the step is smaller than ``volatility_tolerance``.
4. Raise ImpliedVolatilityError if ``max_iterations`` is reached.

Newton converges quadratically near the root; the bracket guarantees that
every step stays in a region known to contain the root, so the method
cannot diverge or produce a negative volatility.
"""

from .black_scholes import (
    CALL,
    check_real_number,
    discounted_spot,
    discounted_strike,
    price,
    validate_market_inputs,
)
from .greeks import vega

DEFAULT_INITIAL_GUESS = 0.2
"""Starting volatility (20 %), a typical equity level."""

DEFAULT_VOLATILITY_TOLERANCE = 1e-10
"""Stop when one step changes the volatility by less than this (absolute)."""

DEFAULT_MAX_ITERATIONS = 100
"""Upper limit on solver iterations. Newton usually needs fewer than ten; pure
bisection from a bracket of width 1 reaches 1e-10 in about 34 halvings."""

INITIAL_UPPER_VOLATILITY = 1.0
"""First upper end of the bracket (100 % volatility)."""

MAX_UPPER_VOLATILITY = 1000.0
"""The bracket search gives up once the upper end reaches this level."""


class ImpliedVolatilityError(RuntimeError):
    """Raised when the solver cannot find the implied volatility
    (no convergence within max_iterations, or bracket search failed)."""


def arbitrage_bounds(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    expiry: float,
    option_type: str,
) -> tuple[float, float]:
    """No-arbitrage (lower, upper) bounds of a European option price.

    call: max(S e^{-qT} - K e^{-rT}, 0) <= C <= S e^{-qT}
    put:  max(K e^{-rT} - S e^{-qT}, 0) <= P <= K e^{-rT}

    The lower bound is the Black-Scholes price at sigma = 0, the upper bound
    its limit as sigma -> infinity.
    """
    validate_market_inputs(spot, strike, rate, dividend_yield, expiry, option_type)
    spot_pv = discounted_spot(spot, dividend_yield, expiry)
    strike_pv = discounted_strike(strike, rate, expiry)
    if option_type == CALL:
        return max(spot_pv - strike_pv, 0.0), spot_pv
    return max(strike_pv - spot_pv, 0.0), strike_pv


def _validate_solver_settings(
    initial_guess: float, volatility_tolerance: float, max_iterations: int
) -> None:
    check_real_number("initial_guess", initial_guess)
    check_real_number("volatility_tolerance", volatility_tolerance)
    if initial_guess <= 0:
        raise ValueError(f"initial_guess must be strictly positive, got {initial_guess}")
    if volatility_tolerance <= 0:
        raise ValueError(
            f"volatility_tolerance must be strictly positive, got {volatility_tolerance}"
        )
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int):
        raise TypeError(f"max_iterations must be an int, got {type(max_iterations).__name__}")
    if max_iterations < 1:
        raise ValueError(f"max_iterations must be at least 1, got {max_iterations}")


def _find_bracket(
    market_price: float,
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    expiry: float,
    option_type: str,
) -> tuple[float, float]:
    """Return (low, high) with price(low) < market_price <= price(high).

    low starts at 0 (price = lower bound < market_price, checked by the caller).
    high starts at 1.0 and doubles until its price reaches the market price.
    """
    low = 0.0
    high = INITIAL_UPPER_VOLATILITY
    while price(spot, strike, rate, dividend_yield, high, expiry, option_type) < market_price:
        if high >= MAX_UPPER_VOLATILITY:
            raise ImpliedVolatilityError(
                f"implied volatility is above {high}: market_price {market_price} is "
                "too close to the upper no-arbitrage bound"
            )
        low = high
        high = 2.0 * high
    return low, high


def implied_volatility(
    market_price: float,
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    expiry: float,
    option_type: str,
    initial_guess: float = DEFAULT_INITIAL_GUESS,
    volatility_tolerance: float = DEFAULT_VOLATILITY_TOLERANCE,
    max_iterations: int = DEFAULT_MAX_ITERATIONS,
) -> float:
    """Volatility sigma such that price(..., sigma, ...) == market_price.

    Args:
        market_price: observed option price, strictly between the no-arbitrage
            bounds returned by ``arbitrage_bounds``.
        spot, strike, rate, dividend_yield, expiry, option_type: as in
            ``black_scholes.price``; expiry must be strictly positive.
        initial_guess: starting volatility; replaced by the bracket midpoint
            if it lies outside the bracket.
        volatility_tolerance: convergence threshold on the size of one step.
        max_iterations: maximum number of Newton or bisection steps.

    Returns:
        The implied volatility as an annualised decimal.

    Raises:
        TypeError: a numeric input has the wrong type.
        ValueError: invalid input, expiry == 0 (the price no longer depends on
            volatility), or market_price outside the open no-arbitrage
            interval (lower, upper).
        ImpliedVolatilityError: no convergence within max_iterations, or the
            implied volatility is above the bracket search limit.
    """
    check_real_number("market_price", market_price)
    validate_market_inputs(spot, strike, rate, dividend_yield, expiry, option_type)
    _validate_solver_settings(initial_guess, volatility_tolerance, max_iterations)
    if expiry == 0:
        raise ValueError(
            "implied volatility is undefined at expiry == 0: the price does not depend on volatility"
        )

    lower_bound, upper_bound = arbitrage_bounds(
        spot, strike, rate, dividend_yield, expiry, option_type
    )
    if market_price <= lower_bound:
        raise ValueError(
            f"market_price {market_price} is at or below the no-arbitrage lower bound "
            f"{lower_bound} for this {option_type}: no positive implied volatility exists"
        )
    if market_price >= upper_bound:
        raise ValueError(
            f"market_price {market_price} is at or above the no-arbitrage upper bound "
            f"{upper_bound} for this {option_type}: no finite implied volatility exists"
        )

    low, high = _find_bracket(
        market_price, spot, strike, rate, dividend_yield, expiry, option_type
    )
    sigma = initial_guess
    if not low < sigma < high:
        sigma = 0.5 * (low + high)

    for _ in range(max_iterations):
        price_error = (
            price(spot, strike, rate, dividend_yield, sigma, expiry, option_type) - market_price
        )
        if price_error == 0.0:
            return sigma

        # The price increases with sigma, so the sign of the error tells on
        # which side of the root sigma lies.
        if price_error > 0.0:
            high = sigma
        else:
            low = sigma

        option_vega = vega(spot, strike, rate, dividend_yield, sigma, expiry, option_type)
        use_newton = False
        if option_vega > 0.0:
            candidate = sigma - price_error / option_vega
            use_newton = low < candidate < high
        if not use_newton:
            candidate = 0.5 * (low + high)

        if abs(candidate - sigma) <= volatility_tolerance:
            return candidate
        sigma = candidate

    raise ImpliedVolatilityError(
        f"implied volatility did not converge in {max_iterations} iterations "
        f"(last estimate {sigma}, bracket [{low}, {high}])"
    )
