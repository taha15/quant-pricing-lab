"""Monte Carlo price of a European call or put under Black-Scholes (GBM).

Public API
----------
- ``monte_carlo_price(spot, strike, rate, dividend_yield, volatility, expiry,
  option_type, *, num_paths, seed, antithetic=False) -> MonteCarloResult``
- ``convergence_study(spot, strike, rate, dividend_yield, volatility, expiry,
  option_type, *, path_counts, seed, antithetic=False) -> list[ConvergenceRow]``
- ``MonteCarloResult`` and ``ConvergenceRow``: frozen dataclasses holding the
  results.

Model
-----
Under the risk-neutral measure the spot follows a geometric Brownian motion
dS = (r - q) S dt + sigma S dW. Its exact solution at expiry is

    S_T = S * exp((r - q - sigma^2 / 2) * T + sigma * sqrt(T) * Z),  Z ~ N(0, 1)

so one normal draw per path gives an exact sample of S_T: there is no time
stepping and no discretisation error for a European payoff.

Estimator
---------
price = exp(-r T) * mean(payoff(S_T)) over the samples. The standard error is
the sample standard deviation divided by sqrt(number of samples), and the 95 %
confidence interval is price +/- 1.96 * standard error.

With antithetic variates each normal draw Z is used twice, as Z and -Z, and
the sample is the average of the two payoffs. The pairs are independent of
each other, but the two paths of a pair are not, so the standard error is
computed on the num_paths / 2 pair averages, never on the num_paths payoffs.

Conventions are those of ``black_scholes.price``: decimals for rates, dividend
yields and volatilities, expiry in years, option_type "call" or "put".

Only the Python standard library is used (``math``, ``random``,
``dataclasses``).
"""

import math
import random
from dataclasses import dataclass

from .black_scholes import (
    CALL,
    is_deterministic,
    price as black_scholes_price,
    validate_market_inputs,
    validate_volatility,
)

# 97.5 % quantile of the standard normal distribution, N^{-1}(0.975).
# A two-sided 95 % confidence interval is mean +/- Z_95 * standard_error.
# Equal to statistics.NormalDist().inv_cdf(0.975) (checked in the tests).
Z_95 = 1.959963984540054

# Smallest path counts that leave at least two independent samples, which the
# sample variance needs (it divides by n - 1).
MIN_PATHS = 2
MIN_PATHS_ANTITHETIC = 4


@dataclass(frozen=True)
class MonteCarloResult:
    """Result of a Monte Carlo pricing run.

    Attributes:
        price: discounted Monte Carlo estimate of the option price.
        standard_error: estimated standard deviation of ``price`` itself
            (sample standard deviation / sqrt(number of independent samples)).
        confidence_interval: (lower, upper) 95 % confidence interval,
            price -/+ 1.96 * standard_error.
        num_paths: number of simulated terminal spots (payoff evaluations).
        num_samples: number of independent samples used by the estimator:
            num_paths, or num_paths / 2 with antithetic variates.
        antithetic: whether antithetic variates were used.
    """

    price: float
    standard_error: float
    confidence_interval: tuple[float, float]
    num_paths: int
    num_samples: int
    antithetic: bool


@dataclass(frozen=True)
class ConvergenceRow:
    """One line of a convergence study: one Monte Carlo run against Black-Scholes.

    Attributes:
        num_paths: number of simulated paths of this run.
        price: Monte Carlo price.
        standard_error: standard error of the Monte Carlo price.
        black_scholes_price: closed-form reference price.
        error: price - black_scholes_price (signed).
        error_in_standard_errors: error / standard_error, i.e. how many
            standard errors the estimate is away from the reference
            (0.0 when the standard error is 0, which only happens in the
            deterministic case where the error is also 0).
        reference_in_interval: True if the Black-Scholes price lies in the
            95 % confidence interval.
    """

    num_paths: int
    price: float
    standard_error: float
    black_scholes_price: float
    error: float
    error_in_standard_errors: float
    reference_in_interval: bool


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def check_integer(name: str, value: int) -> None:
    """Raise ``TypeError`` if ``value`` is not an ``int`` (``bool`` rejected)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int, got {type(value).__name__}")


def validate_simulation_settings(num_paths: int, seed: int, antithetic: bool) -> None:
    """Validate the Monte Carlo settings.

    Rules: ``num_paths`` is an int >= 2 (>= 4 and even with antithetic
    variates, so that the paths form at least two complete pairs); ``seed`` is
    an int (any value, negative included); ``antithetic`` is a bool.
    """
    if not isinstance(antithetic, bool):
        raise TypeError(f"antithetic must be a bool, got {type(antithetic).__name__}")
    check_integer("seed", seed)
    check_integer("num_paths", num_paths)
    if antithetic:
        if num_paths < MIN_PATHS_ANTITHETIC:
            raise ValueError(
                f"num_paths must be at least {MIN_PATHS_ANTITHETIC} with antithetic "
                f"variates, got {num_paths}"
            )
        if num_paths % 2 != 0:
            raise ValueError(f"num_paths must be even with antithetic variates, got {num_paths}")
    elif num_paths < MIN_PATHS:
        raise ValueError(f"num_paths must be at least {MIN_PATHS}, got {num_paths}")


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------

def payoff(terminal_spot: float, strike: float, option_type: str) -> float:
    """Undiscounted payoff at expiry: max(S_T - K, 0) for a call, max(K - S_T, 0) for a put."""
    if option_type == CALL:
        return max(terminal_spot - strike, 0.0)
    return max(strike - terminal_spot, 0.0)


def mean_and_standard_error(samples: list[float]) -> tuple[float, float]:
    """Return (sample mean, standard error of the mean) of independent samples.

    mean           = sum(x_i) / n
    sample var s^2 = sum((x_i - mean)^2) / (n - 1)     (unbiased estimator)
    standard error = s / sqrt(n)

    Two passes over the data (mean first, then squared deviations) avoid the
    cancellation of the one-pass formula E[x^2] - E[x]^2. ``math.fsum`` adds
    the terms without accumulating rounding errors. Requires n >= 2.
    """
    n = len(samples)
    mean = math.fsum(samples) / n
    variance = math.fsum((x - mean) ** 2 for x in samples) / (n - 1)
    return mean, math.sqrt(variance / n)


def simulate_samples(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
    num_samples: int,
    generator: random.Random,
    antithetic: bool,
) -> list[float]:
    """Draw ``num_samples`` independent undiscounted payoff samples.

    Each sample uses one standard normal draw Z and the exact GBM solution
    S_T = S * exp(drift + diffusion * Z), with
    drift = (r - q - sigma^2 / 2) * T and diffusion = sigma * sqrt(T).

    Without antithetic variates the sample is payoff(S_T(Z)).
    With antithetic variates it is 0.5 * (payoff(S_T(Z)) + payoff(S_T(-Z))).
    """
    drift = (rate - dividend_yield - 0.5 * volatility**2) * expiry
    diffusion = volatility * math.sqrt(expiry)
    samples = []
    for _ in range(num_samples):
        z = generator.normalvariate(0.0, 1.0)
        value = payoff(spot * math.exp(drift + diffusion * z), strike, option_type)
        if antithetic:
            mirrored = payoff(spot * math.exp(drift - diffusion * z), strike, option_type)
            value = 0.5 * (value + mirrored)
        samples.append(value)
    return samples


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def monte_carlo_price(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
    *,
    num_paths: int,
    seed: int,
    antithetic: bool = False,
) -> MonteCarloResult:
    """Monte Carlo price of a European call or put under Black-Scholes.

    The first seven arguments are those of ``black_scholes.price``. The
    simulation settings are keyword-only so that a call site always shows them:

    - ``num_paths``: number of simulated terminal spots (payoff evaluations).
      With ``antithetic=True`` it must be even: num_paths / 2 normal draws are
      made, each used as Z and -Z, so both settings cost the same number of
      payoff evaluations and can be compared fairly.
    - ``seed``: integer seed of a private ``random.Random`` generator. The same
      inputs and seed always give the same result; the global ``random``
      module state is neither read nor changed.
    - ``antithetic``: use antithetic variates.

    Algorithm:
        1. Validate the market inputs (as in ``price``) and the settings.
        2. Deterministic case (sigma * sqrt(T) == 0, i.e. expiry 0 or
           volatility 0): S_T is known, every path would give the same payoff,
           so return the exact Black-Scholes deterministic price with a
           standard error of 0. No random number is drawn.
        3. Otherwise draw the payoff samples (``simulate_samples``), take their
           mean and standard error, and discount both by exp(-r T).
        4. 95 % confidence interval: price -/+ Z_95 * standard_error.

    Raises:
        TypeError: a numeric input is not a number, or a setting has the wrong
            type (num_paths and seed must be int, antithetic must be bool).
        ValueError: an input is outside its domain (same rules as ``price``),
            or num_paths is too small, or odd with antithetic variates.
    """
    validate_market_inputs(spot, strike, rate, dividend_yield, expiry, option_type)
    validate_volatility(volatility)
    validate_simulation_settings(num_paths, seed, antithetic)

    num_samples = num_paths // 2 if antithetic else num_paths

    if is_deterministic(volatility, expiry):
        exact = black_scholes_price(
            spot, strike, rate, dividend_yield, volatility, expiry, option_type
        )
        return MonteCarloResult(
            price=exact,
            standard_error=0.0,
            confidence_interval=(exact, exact),
            num_paths=num_paths,
            num_samples=num_samples,
            antithetic=antithetic,
        )

    generator = random.Random(seed)
    samples = simulate_samples(
        spot, strike, rate, dividend_yield, volatility, expiry, option_type,
        num_samples, generator, antithetic,
    )
    mean_payoff, payoff_standard_error = mean_and_standard_error(samples)

    discount_factor = math.exp(-rate * expiry)
    estimate = discount_factor * mean_payoff
    standard_error = discount_factor * payoff_standard_error
    half_width = Z_95 * standard_error
    return MonteCarloResult(
        price=estimate,
        standard_error=standard_error,
        confidence_interval=(estimate - half_width, estimate + half_width),
        num_paths=num_paths,
        num_samples=num_samples,
        antithetic=antithetic,
    )


def convergence_study(
    spot: float,
    strike: float,
    rate: float,
    dividend_yield: float,
    volatility: float,
    expiry: float,
    option_type: str,
    *,
    path_counts: list[int],
    seed: int,
    antithetic: bool = False,
) -> list[ConvergenceRow]:
    """Run ``monte_carlo_price`` for each path count and compare with Black-Scholes.

    Every run uses the same ``seed``, so a larger run reuses the draws of a
    smaller one and adds new ones: the table shows one Monte Carlo estimate
    converging as N grows, rather than unrelated runs. The standard error is
    expected to fall like 1 / sqrt(N) (a factor 2 for 4 times more paths).

    Raises:
        TypeError: ``path_counts`` is not a list or tuple, or as in
            ``monte_carlo_price``.
        ValueError: ``path_counts`` is empty, or as in ``monte_carlo_price``.
    """
    if not isinstance(path_counts, (list, tuple)):
        raise TypeError(
            f"path_counts must be a list or tuple of int, got {type(path_counts).__name__}"
        )
    if len(path_counts) == 0:
        raise ValueError("path_counts must not be empty")

    reference = black_scholes_price(
        spot, strike, rate, dividend_yield, volatility, expiry, option_type
    )
    rows = []
    for num_paths in path_counts:
        result = monte_carlo_price(
            spot, strike, rate, dividend_yield, volatility, expiry, option_type,
            num_paths=num_paths, seed=seed, antithetic=antithetic,
        )
        error = result.price - reference
        if result.standard_error > 0.0:
            error_in_standard_errors = error / result.standard_error
        else:
            error_in_standard_errors = 0.0
        lower, upper = result.confidence_interval
        rows.append(
            ConvergenceRow(
                num_paths=num_paths,
                price=result.price,
                standard_error=result.standard_error,
                black_scholes_price=reference,
                error=error,
                error_in_standard_errors=error_in_standard_errors,
                reference_in_interval=lower <= reference <= upper,
            )
        )
    return rows
