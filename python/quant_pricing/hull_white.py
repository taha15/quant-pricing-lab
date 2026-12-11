"""Hull-White one-factor short-rate model: bonds, bond options, European swaptions.

Public API
----------
- ``HullWhiteModel(curve, mean_reversion, volatility)``: frozen dataclass with
  the initial curve and the parameters a > 0 and sigma >= 0 (given, not
  calibrated: see docs/theory.md, section 7).
- ``zero_coupon_bond_price(model, t, maturity, state)``: P(t, T) given the
  state x(t).
- ``zero_coupon_bond_option_price(model, expiry, bond_maturity, strike, option_type)``:
  today's price of a European call/put on a zero-coupon bond (closed form).
- ``jamshidian_swaption_price(model, expiry, swap_tenor, strike, swaption_type,
  payments_per_year=1, notional=1.0)``: European swaption, closed form by
  Jamshidian's decomposition.
- ``monte_carlo_swaption_price(model, expiry, swap_tenor, strike, swaption_type,
  payments_per_year=1, notional=1.0, *, num_paths, seed)``: the same swaption
  by exact Monte Carlo simulation, returning a ``MonteCarloResult`` with a
  standard error. Used to validate the closed form.

Model
-----
Under the risk-neutral measure

    dr(t) = (theta(t) - a r(t)) dt + sigma dW(t)

The code works with the deviation x(t) = r(t) - phi(t), where phi is a
deterministic function chosen so that the model reprices the initial curve:

    dx = -a x dt + sigma dW,   x(0) = 0          (Ornstein-Uhlenbeck, mean 0)

theta(t) and phi(t) never need to be computed: every formula below uses the
curve only through today's discount factors P(0, T). This is equivalent to
the textbook A(t,T) / B(t,T) form (see docs/theory.md, section 7).

Notation (tau = T - t):

    B(t, T)  = (1 - exp(-a tau)) / a                    sensitivity of ln P(t,T) to x(t)
    Var x(t) = sigma^2 (1 - exp(-2 a t)) / (2 a)
    V(t, T)  = sigma^2 / a^2 * [tau - 2 B(tau) + (1 - exp(-2 a tau)) / (2 a)]
             = variance of the integral of x from t to T, given x(t)

Zero-coupon bond (exact fit: P(0, T) is returned at t = 0, x = 0):

    P(t, T) = P(0, T) / P(0, t) * exp(0.5 [V(t,T) - V(0,T) + V(0,t)] - B(t,T) x(t))

Option at time 0 on a zero-coupon bond (expiry T, bond maturity S, strike K):
the forward bond price P(T, S) is lognormal under the T-forward measure with
total volatility sigma_P = B(T, S) * sqrt(Var x(T)), so

    call = P(0, T) * Black(F = P(0,S) / P(0,T), K, sigma_P)       (and put likewise)

Jamshidian: a payer swaption is a put on a coupon bond paying c_i = K tau_i
at T_i (plus 1 at T_n) with strike 1. All bond prices decrease with x, so
there is one x* where the coupon bond is worth exactly 1; the put on the
coupon bond is then a sum of puts on zero-coupon bonds with strikes
X_i = P(T_0, T_i | x*).

Conventions are those of ``swaption.py``: single curve, times in years,
accruals as differences of payment times, swap starting at the expiry,
"payer"/"receiver", prices per ``notional``.

Only the Python standard library is used (``math``, ``random``, ``dataclasses``).
"""

import math
import random
from dataclasses import dataclass

from .black_scholes import CALL, PUT, check_real_number
from .monte_carlo import Z_95, MonteCarloResult, mean_and_standard_error, validate_simulation_settings
from .swaption import (
    PAYER,
    accrual_fractions,
    black_formula,
    fixed_leg_schedule,
    validate_curve,
    validate_swaption_type,
)
from .yield_curve import YieldCurve, check_time

# Root search for Jamshidian's critical state x* (an absolute rate deviation).
# 1e-14 is far below any meaningful rate move (1 basis point is 1e-4) and
# above the spacing of doubles near |x| ~ 1, so bisection can reach it.
CRITICAL_STATE_TOLERANCE = 1e-14
# Initial bracket [-1, 1] (a +/- 100 % rate move), doubled at most this many
# times (up to +/- 1024) before giving up.
MAX_BRACKET_DOUBLINGS = 10
# Bisection halves the bracket at each step: about 48 steps from the usual
# width 2 to 1e-14, about 58 from the widest bracket 2048 (log2(2048 / 1e-14)).
# The cap of 200 is only a guard: it also ends the loop if |x*| is so large
# that the spacing of doubles there exceeds the tolerance.
MAX_BISECTION_STEPS = 200


@dataclass(frozen=True)
class HullWhiteModel:
    """Hull-White one-factor model fitted to an initial curve.

    Attributes:
        curve: initial discount curve P(0, T).
        mean_reversion: a > 0, speed at which x is pulled back to 0 (per year).
        volatility: sigma >= 0, normal (absolute) volatility of the short
            rate, e.g. 0.01 means 1 % (100 basis points) per sqrt(year).

    Raises (at construction):
        TypeError: curve is not a YieldCurve, or a parameter is not a real number.
        ValueError: mean_reversion <= 0, volatility < 0, or NaN/infinite.
    """

    curve: YieldCurve
    mean_reversion: float
    volatility: float

    def __post_init__(self):
        validate_curve(self.curve)
        check_real_number("mean_reversion", self.mean_reversion)
        check_real_number("volatility", self.volatility)
        if self.mean_reversion <= 0:
            raise ValueError(
                f"mean_reversion must be strictly positive, got {self.mean_reversion} "
                "(a = 0 is the Ho-Lee model, which needs other formulas)"
            )
        if self.volatility < 0:
            raise ValueError(f"volatility must be non-negative, got {self.volatility}")

    # ------------------------------------------------------------------
    # Deterministic building blocks of the model
    # ------------------------------------------------------------------

    def bond_sensitivity(self, t: float, maturity: float) -> float:
        """B(t, T) = (1 - exp(-a (T - t))) / a.

        ``math.expm1`` computes exp(y) - 1 accurately for small y, so B stays
        accurate when a (T - t) is small (B tends to T - t as a -> 0).
        """
        a = self.mean_reversion
        return -math.expm1(-a * (maturity - t)) / a

    def state_variance(self, t: float) -> float:
        """Var x(t) = sigma^2 (1 - exp(-2 a t)) / (2 a), given x(0) = 0."""
        a = self.mean_reversion
        return self.volatility**2 * (-math.expm1(-2.0 * a * t)) / (2.0 * a)

    def integrated_variance(self, t: float, maturity: float) -> float:
        """V(t, T) = sigma^2 / a^2 * [tau - 2 B(tau) + (1 - exp(-2 a tau)) / (2 a)].

        Variance of the integral of x from t to T, given x(t). The bracket is
        a difference of terms of size tau that cancel to about (a tau)^2 tau / 3
        when a tau is small: about 2 * log10(1 / (a tau)) significant digits
        are lost (e.g. 6 digits at a tau = 1e-3). Documented in the theory notes.
        """
        a = self.mean_reversion
        tau = maturity - t
        b = -math.expm1(-a * tau) / a
        b2 = -math.expm1(-2.0 * a * tau) / (2.0 * a)
        return self.volatility**2 / a**2 * (tau - 2.0 * b + b2)

    def state_integral_covariance(self, t: float) -> float:
        """Cov(x(t), integral of x from 0 to t) = sigma^2 / a * [B(0,t) - (1 - exp(-2 a t)) / (2 a)].

        Needed by the exact Monte Carlo simulation of (x(t), integral of x).
        """
        a = self.mean_reversion
        b = -math.expm1(-a * t) / a
        b2 = -math.expm1(-2.0 * a * t) / (2.0 * a)
        return self.volatility**2 / a * (b - b2)


# ---------------------------------------------------------------------------
# Zero-coupon bonds and options on them
# ---------------------------------------------------------------------------

def bond_price_coefficients(model: HullWhiteModel, t: float, maturity: float) -> tuple[float, float]:
    """(A, B) such that P(t, T | x) = A * exp(-B * x).

        A = P(0, T) / P(0, t) * exp(0.5 [V(t,T) - V(0,T) + V(0,t)])
        B = B(t, T)

    A and B do not depend on the state, so a caller that prices the same
    bond for many states (root search, Monte Carlo) computes them once.
    Inputs are assumed valid (checked by the public functions).
    """
    curve = model.curve
    forward_discount = curve.discount_factor(maturity) / curve.discount_factor(t)
    convexity = 0.5 * (
        model.integrated_variance(t, maturity)
        - model.integrated_variance(0.0, maturity)
        + model.integrated_variance(0.0, t)
    )
    return forward_discount * math.exp(convexity), model.bond_sensitivity(t, maturity)


def zero_coupon_bond_price(
    model: HullWhiteModel, t: float, maturity: float, state: float = 0.0
) -> float:
    """P(t, T | x(t) = state), the price at time t of 1 paid at T.

        P(t, T) = P(0, T) / P(0, t) * exp(0.5 [V(t,T) - V(0,T) + V(0,t)] - B(t,T) x)

    At t = 0 (where x = 0) this is exactly the curve's discount factor.
    Derivation: E[exp(-integral of r)] must equal P(0, T) for every T, which
    fixes exp(-integral of phi); the conditional expectation given x(t) then
    gives the formula (docs/theory.md, section 7).

    Raises:
        TypeError: model is not a HullWhiteModel, or a non-numeric input.
        ValueError: t < 0, maturity < t, or a non-finite input.
    """
    if not isinstance(model, HullWhiteModel):
        raise TypeError(f"model must be a HullWhiteModel, got {type(model).__name__}")
    check_time("t", t)
    check_time("maturity", maturity)
    check_real_number("state", state)
    if maturity < t:
        raise ValueError(f"maturity must be >= t, got t={t}, maturity={maturity}")
    level, sensitivity = bond_price_coefficients(model, t, maturity)
    return level * math.exp(-sensitivity * state)


def zero_coupon_bond_option_price(
    model: HullWhiteModel, expiry: float, bond_maturity: float, strike: float, option_type: str
) -> float:
    """Today's price of a European call or put, expiring at T, on the zero-coupon bond maturing at S.

        sigma_P = B(T, S) * sqrt(Var x(T))
        call    = P(0, T) * Black(F, K, sigma_P),  F = P(0, S) / P(0, T)

    i.e. call = P(0,S) N(h) - K P(0,T) N(h - sigma_P),
    h = ln(P(0,S) / (K P(0,T))) / sigma_P + sigma_P / 2   (Jamshidian 1989).
    Put-call parity: call - put = P(0, S) - K P(0, T).

    Raises:
        ValueError: expiry < 0, bond_maturity < expiry, strike <= 0, or
            option_type not "call"/"put".
    """
    if not isinstance(model, HullWhiteModel):
        raise TypeError(f"model must be a HullWhiteModel, got {type(model).__name__}")
    check_time("expiry", expiry)
    check_time("bond_maturity", bond_maturity)
    if bond_maturity < expiry:
        raise ValueError(
            f"bond_maturity must be >= expiry, got expiry={expiry}, bond_maturity={bond_maturity}"
        )
    discount_to_expiry = model.curve.discount_factor(expiry)
    forward_bond = model.curve.discount_factor(bond_maturity) / discount_to_expiry
    total_volatility = model.bond_sensitivity(expiry, bond_maturity) * math.sqrt(
        model.state_variance(expiry)
    )
    # black_formula takes (volatility, expiry) and only uses their product
    # sigma * sqrt(T); at expiry 0 the total volatility is 0 anyway.
    black_volatility = total_volatility / math.sqrt(expiry) if expiry > 0 else 0.0
    return discount_to_expiry * black_formula(
        forward_bond, strike, black_volatility, expiry, option_type
    )


# ---------------------------------------------------------------------------
# European swaption: Jamshidian decomposition
# ---------------------------------------------------------------------------

def validate_swaption_inputs(model, strike: float, notional: float, swaption_type: str) -> None:
    """Checks shared by the closed-form and Monte Carlo swaption pricers."""
    if not isinstance(model, HullWhiteModel):
        raise TypeError(f"model must be a HullWhiteModel, got {type(model).__name__}")
    validate_swaption_type(swaption_type)
    check_real_number("strike", strike)
    if strike <= 0:
        raise ValueError(
            f"strike must be strictly positive (positive coupons keep the coupon bond "
            f"decreasing in x), got {strike}"
        )
    check_real_number("notional", notional)
    if notional <= 0:
        raise ValueError(f"notional must be strictly positive, got {notional}")


def coupon_bond_cashflows(
    expiry: float, swap_tenor: float, strike: float, payments_per_year: int
) -> tuple[list[float], list[float]]:
    """Payment times T_i and coupons c_i = K tau_i, plus 1 (the notional) at T_n.

    The fixed leg plus the notional repaid at T_n is a coupon bond; the
    floating leg plus that notional is worth exactly 1 at T_0 (single curve).
    """
    times = fixed_leg_schedule(expiry, swap_tenor, payments_per_year)
    coupons = [strike * tau for tau in accrual_fractions(expiry, times)]
    coupons[-1] += 1.0
    return times, coupons


def coupon_bond_terms(
    model: HullWhiteModel, expiry: float, times: list[float], coupons: list[float]
) -> list[tuple[float, float]]:
    """One (c_i * A_i, B_i) pair per cash flow, so that the coupon bond value
    at T_0 = expiry given x is sum_i c_i A_i exp(-B_i x).

    Computed once per swaption and reused for every state (root search,
    Monte Carlo paths).
    """
    terms = []
    for coupon, t in zip(coupons, times):
        level, sensitivity = bond_price_coefficients(model, expiry, t)
        terms.append((coupon * level, sensitivity))
    return terms


def coupon_bond_value(terms: list[tuple[float, float]], state: float) -> float:
    """Value at T_0 of the coupon bond given x(T_0) = state: sum_i c_i A_i exp(-B_i x).

    An overflow in exp means the bond is astronomically valuable (x very
    negative); math.inf is returned so that the root search still sees a
    value above 1.
    """
    try:
        return math.fsum(weight * math.exp(-sensitivity * state) for weight, sensitivity in terms)
    except OverflowError:
        return math.inf


def critical_state(terms: list[tuple[float, float]]) -> float:
    """Jamshidian's x*: the state at which the coupon bond is worth exactly 1.

    The coupon bond value is strictly decreasing in x (every B(T_0, T_i) > 0
    and every coupon > 0), from +infinity to 0, so the root exists and is
    unique. Method: bracket [-1, 1], doubled until the value is above 1 at
    the left end and below 1 at the right end, then bisection until the
    bracket is narrower than CRITICAL_STATE_TOLERANCE.

    Raises:
        ArithmeticError: no bracket within +/- 2^MAX_BRACKET_DOUBLINGS (only
            possible for absurd inputs).
    """
    def excess_value(state: float) -> float:
        """Coupon bond value minus the strike 1: positive left of x*, negative right of it."""
        return coupon_bond_value(terms, state) - 1.0

    low, high = -1.0, 1.0
    doublings = 0
    while not (excess_value(low) > 0.0 and excess_value(high) < 0.0):
        if doublings == MAX_BRACKET_DOUBLINGS:
            raise ArithmeticError(f"could not bracket the critical state within [{low}, {high}]")
        low, high = 2.0 * low, 2.0 * high
        doublings += 1

    for _ in range(MAX_BISECTION_STEPS):
        if high - low <= CRITICAL_STATE_TOLERANCE:
            break
        middle = 0.5 * (low + high)
        if excess_value(middle) > 0.0:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


def jamshidian_swaption_price(
    model: HullWhiteModel,
    expiry: float,
    swap_tenor: float,
    strike: float,
    swaption_type: str,
    payments_per_year: int = 1,
    notional: float = 1.0,
) -> float:
    """European swaption price under Hull-White, by Jamshidian's decomposition.

    Algorithm:
        1. Coupon bond: c_i = K tau_i at T_i, plus 1 at T_n.
        2. x* such that sum_i c_i P(T_0, T_i | x*) = 1 (``critical_state``).
        3. Strikes X_i = P(T_0, T_i | x*), which sum (weighted by c_i) to 1.
        4. payer    = notional * sum_i c_i * ZeroBondPut(T_0, T_i, X_i)
           receiver = notional * sum_i c_i * ZeroBondCall(T_0, T_i, X_i)

    Why step 4 is exact: in a one-factor model every P(T_0, T_i | x) moves in
    the same direction as x, so the coupon bond is above 1 exactly when each
    zero-coupon bond is above its strike X_i, and max(1 - sum c_i P_i, 0) =
    sum c_i max(X_i - P_i, 0) path by path.

    Raises:
        TypeError / ValueError: invalid model, swap terms, strike (must be
            > 0), notional or swaption_type.
    """
    validate_swaption_inputs(model, strike, notional, swaption_type)
    times, coupons = coupon_bond_cashflows(expiry, swap_tenor, strike, payments_per_year)
    x_star = critical_state(coupon_bond_terms(model, expiry, times, coupons))
    option_type = PUT if swaption_type == PAYER else CALL
    total = math.fsum(
        coupon * zero_coupon_bond_option_price(
            model, expiry, t, zero_coupon_bond_price(model, expiry, t, x_star), option_type
        )
        for coupon, t in zip(coupons, times)
    )
    return notional * total


# ---------------------------------------------------------------------------
# European swaption: exact Monte Carlo (validation of the closed form)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class StateDiscountSampler:
    """Exact joint sampler of (x(T), exp(-integral of r from 0 to T)) for one date T.

    x(T) and I(T) = integral of x from 0 to T are jointly Gaussian with mean
    0, variances Var x(T) and V(0, T), and covariance C(T); they are built
    from two independent standard normals Z1, Z2 (Cholesky factorisation):

        x = sqrt(Var x) * Z1
        I = C / sqrt(Var x) * Z1 + sqrt(V - C^2 / Var x) * Z2

    The discount factor is exp(-integral of phi) * exp(-I), and
    exp(-integral of phi) = P(0, T) * exp(-V(0, T) / 2), because
    E[exp(-I)] = exp(V / 2) must give back P(0, T).

    The four coefficients are computed once by ``for_date`` and reused for
    every path. Requires Var x(T) > 0.
    """

    state_std: float            # sqrt(Var x)
    integral_loading: float     # C / sqrt(Var x)
    integral_residual_std: float  # sqrt(V - C^2 / Var x)
    discount_level: float       # P(0, T) * exp(-V / 2)

    @classmethod
    def for_date(cls, model: HullWhiteModel, expiry: float) -> "StateDiscountSampler":
        variance_x = model.state_variance(expiry)
        variance_integral = model.integrated_variance(0.0, expiry)
        covariance = model.state_integral_covariance(expiry)
        state_std = math.sqrt(variance_x)
        # Conditional variance of I given x; can be a tiny negative number by rounding.
        residual_variance = max(variance_integral - covariance**2 / variance_x, 0.0)
        return cls(
            state_std=state_std,
            integral_loading=covariance / state_std,
            integral_residual_std=math.sqrt(residual_variance),
            discount_level=model.curve.discount_factor(expiry) * math.exp(-0.5 * variance_integral),
        )

    def sample(self, generator: random.Random) -> tuple[float, float]:
        """Return one (state x(T), discount factor exp(-integral of r)) sample."""
        z1 = generator.normalvariate(0.0, 1.0)
        z2 = generator.normalvariate(0.0, 1.0)
        state = self.state_std * z1
        integral = self.integral_loading * z1 + self.integral_residual_std * z2
        return state, self.discount_level * math.exp(-integral)


def monte_carlo_swaption_price(
    model: HullWhiteModel,
    expiry: float,
    swap_tenor: float,
    strike: float,
    swaption_type: str,
    payments_per_year: int = 1,
    notional: float = 1.0,
    *,
    num_paths: int,
    seed: int,
) -> MonteCarloResult:
    """Monte Carlo price of the same European swaption, with its standard error.

    Each path samples (x(T_0), discount factor to T_0) exactly
    (``StateDiscountSampler``: no time stepping, no discretisation
    bias), values the swap at T_0 with the closed-form bond prices, and keeps
    discount * max(+/-(1 - sum_i c_i P(T_0, T_i | x)), 0). Plain Monte Carlo
    only (no antithetic variates); seed and generator policy as in
    ``monte_carlo.monte_carlo_price``.

    If Var x(T_0) = 0 (expiry 0 or volatility 0) nothing is random: the
    closed-form price is returned with a standard error of 0.

    Raises:
        TypeError / ValueError: as ``jamshidian_swaption_price``, plus the
            simulation settings (num_paths int >= 2, seed int).
    """
    validate_swaption_inputs(model, strike, notional, swaption_type)
    validate_simulation_settings(num_paths, seed, False)
    times, coupons = coupon_bond_cashflows(expiry, swap_tenor, strike, payments_per_year)

    if model.state_variance(expiry) == 0.0:
        exact = jamshidian_swaption_price(
            model, expiry, swap_tenor, strike, swaption_type, payments_per_year, notional
        )
        return MonteCarloResult(
            price=exact,
            standard_error=0.0,
            confidence_interval=(exact, exact),
            num_paths=num_paths,
            num_samples=num_paths,
            antithetic=False,
        )

    terms = coupon_bond_terms(model, expiry, times, coupons)
    sampler = StateDiscountSampler.for_date(model, expiry)
    sign = 1.0 if swaption_type == PAYER else -1.0
    generator = random.Random(seed)
    samples = []
    for _ in range(num_paths):
        state, discount = sampler.sample(generator)
        # Payer value at T_0 per unit notional: floating leg (1) minus coupon bond.
        swap_value = 1.0 - coupon_bond_value(terms, state)
        samples.append(discount * max(sign * swap_value, 0.0))
    mean, standard_error = mean_and_standard_error(samples)

    estimate = notional * mean
    standard_error = notional * standard_error
    half_width = Z_95 * standard_error
    return MonteCarloResult(
        price=estimate,
        standard_error=standard_error,
        confidence_interval=(estimate - half_width, estimate + half_width),
        num_paths=num_paths,
        num_samples=num_paths,
        antithetic=False,
    )
