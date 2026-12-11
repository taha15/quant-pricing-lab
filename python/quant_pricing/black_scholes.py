"""Black-Scholes price of a European call or put with a continuous dividend yield.

Public function
---------------
price(spot, strike, rate, dividend_yield, volatility, expiry, option_type)

Shared helpers (also used by ``greeks.py`` and ``implied_vol.py``)
-------------------------------------------------------------------
- ``validate_market_inputs`` / ``validate_volatility`` / ``check_real_number``:
  input validation, done once at the public API boundary.
- ``norm_cdf`` / ``norm_pdf``: standard normal CDF and density.
- ``d1_d2``: the two Black-Scholes standardised moneyness terms.
- ``discounted_spot`` / ``discounted_strike``: S*exp(-qT) and K*exp(-rT).
- ``is_deterministic``: True when the total volatility sigma*sqrt(T) is zero.

Conventions
-----------
- ``rate`` (r) and ``dividend_yield`` (q) are continuously compounded decimals
  (0.05 means 5 %). They may be negative.
- ``volatility`` (sigma) is an annualised decimal (0.20 means 20 %).
- ``expiry`` (T) is the time to expiry in years.
- ``option_type`` is the string ``"call"`` or ``"put"`` (lower case).
- Prices are in the currency of the underlying.

Only the Python standard library is used (``math``).
"""

import math

CALL = "call"
PUT = "put"
OPTION_TYPES = (CALL, PUT)

# Constants of the normal distribution, computed once for readability.
SQRT_TWO = math.sqrt(2.0)
SQRT_TWO_PI = math.sqrt(2.0 * math.pi)


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def check_real_number(name: str, value: float) -> None:
    """Raise if ``value`` is not a finite real number.

    - ``TypeError`` if it is not an ``int`` or a ``float`` (``bool`` is
      rejected on purpose, although Python treats it as an ``int``).
    - ``ValueError`` if it is NaN or infinite.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a real number, got {type(value).__name__}")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}")


def validate_market_inputs(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    expiry: float,
    option_type: str,
) -> None:
    """Validate every input except the volatility.

    Rules: all numbers finite, spot > 0, strike > 0, expiry >= 0,
    option_type in {"call", "put"}. Rates and dividend yields may be negative.
    """
    check_real_number("spot", spot)
    check_real_number("strike", strike)
    check_real_number("rate", rate)
    check_real_number("dividend_yield", dividend_yield)
    check_real_number("expiry", expiry)
    if spot <= 0:
        raise ValueError(f"spot must be strictly positive, got {spot}")
    if strike <= 0:
        raise ValueError(f"strike must be strictly positive, got {strike}")
    if expiry < 0:
        raise ValueError(f"expiry must be non-negative (in years), got {expiry}")
    if option_type not in OPTION_TYPES:
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")


def validate_volatility(volatility: float) -> None:
    """Validate the volatility: finite and non-negative (zero is allowed)."""
    check_real_number("volatility", volatility)
    if volatility < 0:
        raise ValueError(f"volatility must be non-negative, got {volatility}")


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------

def norm_cdf(x: float) -> float:
    """Standard normal cumulative distribution function.

    Formula: N(x) = 0.5 * (1 + erf(x / sqrt(2))).

    ``math.erf`` is accurate to double precision. In the far left tail
    (x below about -8) the sum 1 + erf(...) loses relative precision because
    erf is close to -1, but the absolute error stays around 1e-16, which is
    negligible for prices. ``math.erfc`` would fix the relative error; see
    docs/theory.md.
    """
    return 0.5 * (1.0 + math.erf(x / SQRT_TWO))


def norm_pdf(x: float) -> float:
    """Standard normal density: phi(x) = exp(-x^2 / 2) / sqrt(2 * pi)."""
    return math.exp(-0.5 * x * x) / SQRT_TWO_PI


def discounted_spot(spot: float, dividend_yield: float, expiry: float) -> float:
    """S * exp(-q * T): today's value of receiving the share at expiry."""
    return spot * math.exp(-dividend_yield * expiry)


def discounted_strike(strike: float, rate: float, expiry: float) -> float:
    """K * exp(-r * T): today's value of paying the strike at expiry."""
    return strike * math.exp(-rate * expiry)


def is_deterministic(volatility: float, expiry: float) -> bool:
    """True when the total volatility sigma * sqrt(T) is zero.

    This happens when expiry == 0, when volatility == 0, or when the product
    underflows to 0.0. In that case the terminal spot is known for sure and
    d1, d2 cannot be computed (division by zero), so the callers use the
    deterministic formulas instead.
    """
    return volatility * math.sqrt(expiry) == 0.0


def d1_d2(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
) -> tuple[float, float]:
    """Return (d1, d2). Requires sigma * sqrt(T) > 0.

    d1 = (ln(S / K) + (r - q + sigma^2 / 2) * T) / (sigma * sqrt(T))
    d2 = d1 - sigma * sqrt(T)
    """
    total_volatility = volatility * math.sqrt(expiry)
    d1 = (
        math.log(spot / strike) + (rate - dividend_yield + 0.5 * volatility**2) * expiry
    ) / total_volatility
    d2 = d1 - total_volatility
    return d1, d2


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def price(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
) -> float:
    """Black-Scholes price of a European call or put.

    Formulas (S spot, K strike, r rate, q dividend yield, T expiry):

        call = S e^{-qT} N(d1) - K e^{-rT} N(d2)
        put  = K e^{-rT} N(-d2) - S e^{-qT} N(-d1)

    Deterministic case (sigma * sqrt(T) == 0, i.e. expiry == 0 or
    volatility == 0): the discounted forward payoff is known for sure, so

        call = max(S e^{-qT} - K e^{-rT}, 0)
        put  = max(K e^{-rT} - S e^{-qT}, 0)

    At expiry == 0 this is the intrinsic value max(S - K, 0) / max(K - S, 0).
    These are also the limits of the general formulas as sigma * sqrt(T) -> 0.

    Raises:
        TypeError: a numeric input is not an int or a float.
        ValueError: an input is outside its domain (see validate_market_inputs
            and validate_volatility).
    """
    validate_market_inputs(spot, strike, rate, dividend_yield, expiry, option_type)
    validate_volatility(volatility)

    spot_pv = discounted_spot(spot, dividend_yield, expiry)
    strike_pv = discounted_strike(strike, rate, expiry)

    if is_deterministic(volatility, expiry):
        if option_type == CALL:
            return max(spot_pv - strike_pv, 0.0)
        return max(strike_pv - spot_pv, 0.0)

    d1, d2 = d1_d2(spot, strike, rate, dividend_yield, volatility, expiry)
    if option_type == CALL:
        return spot_pv * norm_cdf(d1) - strike_pv * norm_cdf(d2)
    return strike_pv * norm_cdf(-d2) - spot_pv * norm_cdf(-d1)
