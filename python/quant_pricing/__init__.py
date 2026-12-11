"""quant_pricing: derivatives pricing library.

Implemented (Phase 2):
- ``price``: Black-Scholes price of a European call or put (black_scholes.py).
- ``delta``, ``gamma``, ``vega``, ``theta``, ``rho``: analytical Greeks (greeks.py).
- ``implied_volatility``: safeguarded Newton-Raphson solver (implied_vol.py).

Implemented (Phase 3):
- ``monte_carlo_price``: Monte Carlo price of a European call or put under
  GBM, exact one-step simulation, optional antithetic variates, explicit seed;
  returns a ``MonteCarloResult`` (price, standard error, 95 % confidence
  interval, path counts) (monte_carlo.py).
- ``convergence_study``: Monte Carlo vs Black-Scholes for growing path counts,
  one ``ConvergenceRow`` per run (monte_carlo.py).

Planned: interest-rate models (Black swaptions, Hull-White). The API is
mirrored by the C# port and validated against shared JSON test cases in
``tests/shared/``.
"""

from .black_scholes import CALL, PUT, price
from .greeks import delta, gamma, rho, theta, vega
from .implied_vol import ImpliedVolatilityError, arbitrage_bounds, implied_volatility
from .monte_carlo import (
    ConvergenceRow,
    MonteCarloResult,
    convergence_study,
    monte_carlo_price,
)

__version__ = "0.3.0"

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
    "monte_carlo_price",
    "convergence_study",
    "MonteCarloResult",
    "ConvergenceRow",
]
