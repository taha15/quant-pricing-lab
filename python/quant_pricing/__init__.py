"""quant_pricing: derivatives pricing library.

Implemented (Phase 2):
- ``price``: Black-Scholes price of a European call or put (black_scholes.py).
- ``delta``, ``gamma``, ``vega``, ``theta``, ``rho``: analytical Greeks (greeks.py).
- ``implied_volatility``: safeguarded Newton-Raphson solver (implied_vol.py).

Planned: Monte Carlo simulation and interest-rate models (Black swaptions,
Hull-White). The API is mirrored by the C# port and validated against shared
JSON test cases in ``tests/shared/``.
"""

from .black_scholes import CALL, PUT, price
from .greeks import delta, gamma, rho, theta, vega
from .implied_vol import ImpliedVolatilityError, arbitrage_bounds, implied_volatility

__version__ = "0.2.0"

__all__ = [
    "CALL",
    "PUT",
    "price",
    "delta",
    "gamma",
    "vega",
    "theta",
    "rho",
    "implied_volatility",
    "arbitrage_bounds",
    "ImpliedVolatilityError",
]
