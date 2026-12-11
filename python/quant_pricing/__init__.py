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

Implemented (Phase 4, interest rates):
- ``YieldCurve``: discount factors, zero and forward rates, log-linear
  interpolation on discount factors, flat-forward extrapolation (yield_curve.py).
- ``fixed_leg_schedule``, ``annuity``, ``forward_swap_rate``, ``black_formula``,
  ``black_swaption_price``: European payer/receiver swaption under Black's
  model on the forward swap rate (swaption.py).
- ``HullWhiteModel``, ``zero_coupon_bond_price``, ``zero_coupon_bond_option_price``,
  ``jamshidian_swaption_price``, ``monte_carlo_swaption_price``: Hull-White
  one-factor model fitted to the curve, closed-form bond options, European
  swaptions by Jamshidian's decomposition, and an exact Monte Carlo check
  (hull_white.py).

Planned: Bermudan swaptions (deferred, see docs/roadmap.md). The API is
mirrored by the C# port in ``csharp/`` (Phase 5); both languages are
validated against the shared JSON test cases in ``tests/shared/`` and
compared case by case by ``scripts/cross_validate.py``.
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
from .yield_curve import YieldCurve
from .swaption import (
    PAYER,
    RECEIVER,
    annuity,
    black_formula,
    black_swaption_price,
    fixed_leg_schedule,
    forward_swap_rate,
)
from .hull_white import (
    HullWhiteModel,
    jamshidian_swaption_price,
    monte_carlo_swaption_price,
    zero_coupon_bond_option_price,
    zero_coupon_bond_price,
)

__version__ = "1.0.0"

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
    "YieldCurve",
    "PAYER",
    "RECEIVER",
    "fixed_leg_schedule",
    "annuity",
    "forward_swap_rate",
    "black_formula",
    "black_swaption_price",
    "HullWhiteModel",
    "zero_coupon_bond_price",
    "zero_coupon_bond_option_price",
    "jamshidian_swaption_price",
    "monte_carlo_swaption_price",
]
