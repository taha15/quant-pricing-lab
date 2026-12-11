using System;
using System.Collections.Generic;
using System.Linq;

namespace QuantPricing;

/// <summary>
/// Hull-White one-factor model fitted to an initial curve: dr = (theta(t) - a r) dt + sigma dW,
/// written as r = x + phi(t) with dx = -a x dt + sigma dW, x(0) = 0 (ADR-014).
/// Port of Python's frozen dataclass <c>HullWhiteModel</c>; a and sigma are inputs, not calibrated.
/// </summary>
public sealed class HullWhiteModel
{
    /// <summary>Creates and validates the model.</summary>
    /// <param name="curve">Initial discount curve P(0, T).</param>
    /// <param name="meanReversion">a &gt; 0, speed at which x is pulled back to 0 (per year).</param>
    /// <param name="volatility">sigma &gt;= 0, normal (absolute) volatility of the short rate (0.01 = 100 bp per sqrt(year)).</param>
    /// <exception cref="ArgumentNullException"><paramref name="curve"/> is null.</exception>
    /// <exception cref="ArgumentOutOfRangeException">a &lt;= 0 (a = 0 is Ho-Lee, other formulas), sigma &lt; 0, NaN or infinity.</exception>
    public HullWhiteModel(YieldCurve curve, double meanReversion, double volatility)
    {
        ArgumentNullException.ThrowIfNull(curve);
        Validation.CheckFinite(nameof(meanReversion), meanReversion);
        Validation.CheckFinite(nameof(volatility), volatility);
        if (meanReversion <= 0)
        {
            throw new ArgumentOutOfRangeException(nameof(meanReversion), meanReversion,
                $"meanReversion must be strictly positive, got {meanReversion} (a = 0 is the Ho-Lee model, which needs other formulas)");
        }
        if (volatility < 0)
        {
            throw new ArgumentOutOfRangeException(nameof(volatility), volatility, $"volatility must be non-negative, got {volatility}");
        }
        Curve = curve;
        MeanReversion = meanReversion;
        Volatility = volatility;
    }

    /// <summary>Initial discount curve P(0, T).</summary>
    public YieldCurve Curve { get; }

    /// <summary>Mean reversion a (per year).</summary>
    public double MeanReversion { get; }

    /// <summary>Short-rate volatility sigma (absolute).</summary>
    public double Volatility { get; }

    /// <summary>B(t, T) = (1 - exp(-a (T - t))) / a, computed with expm1 to stay accurate when a (T - t) is small.</summary>
    public double BondSensitivity(double t, double maturity)
        => -Numerics.Expm1(-MeanReversion * (maturity - t)) / MeanReversion;

    /// <summary>Var x(t) = sigma^2 (1 - exp(-2 a t)) / (2 a), given x(0) = 0.</summary>
    public double StateVariance(double t)
        => Volatility * Volatility * -Numerics.Expm1(-2.0 * MeanReversion * t) / (2.0 * MeanReversion);

    /// <summary>
    /// V(t, T) = sigma^2 / a^2 [tau - 2 B(tau) + (1 - exp(-2 a tau)) / (2 a)]: variance of the
    /// integral of x from t to T given x(t). The bracket cancels to about (a tau)^2 tau / 3
    /// for small a tau (about 2 log10(1 / (a tau)) digits lost), as in Python.
    /// </summary>
    public double IntegratedVariance(double t, double maturity)
    {
        double a = MeanReversion;
        double tau = maturity - t;
        double b = -Numerics.Expm1(-a * tau) / a;
        double b2 = -Numerics.Expm1(-2.0 * a * tau) / (2.0 * a);
        return Volatility * Volatility / (a * a) * (tau - 2.0 * b + b2);
    }

    /// <summary>Cov(x(t), integral of x from 0 to t) = sigma^2 / a [B(0, t) - (1 - exp(-2 a t)) / (2 a)].</summary>
    public double StateIntegralCovariance(double t)
    {
        double a = MeanReversion;
        double b = -Numerics.Expm1(-a * t) / a;
        double b2 = -Numerics.Expm1(-2.0 * a * t) / (2.0 * a);
        return Volatility * Volatility / a * (b - b2);
    }
}

/// <summary>
/// Hull-White pricers: zero-coupon bonds, options on them, European swaptions by Jamshidian's
/// decomposition and by exact Monte Carlo (port of <c>python/quant_pricing/hull_white.py</c>).
/// Python's module-level functions taking the model first become static methods taking the
/// model first.
/// </summary>
public static class HullWhite
{
    /// <summary>Bisection stops when the bracket on x* is narrower than this (1 bp is 1e-4).</summary>
    public const double CriticalStateTolerance = 1e-14;

    /// <summary>Initial bracket [-1, 1] is doubled at most this many times (up to +/- 1024).</summary>
    public const int MaxBracketDoublings = 10;

    /// <summary>Guard on bisection steps (about 48 needed from width 2 to 1e-14).</summary>
    public const int MaxBisectionSteps = 200;

    /// <summary>
    /// P(t, T | x(t) = state) = P(0,T)/P(0,t) * exp(0.5 [V(t,T) - V(0,T) + V(0,t)] - B(t,T) x).
    /// At t = 0, x = 0 this is exactly the curve's discount factor.
    /// </summary>
    /// <exception cref="ArgumentNullException"><paramref name="model"/> is null.</exception>
    /// <exception cref="ArgumentException">t &lt; 0, maturity &lt; t, or a non-finite input.</exception>
    public static double ZeroCouponBondPrice(HullWhiteModel model, double t, double maturity, double state = 0.0)
    {
        ArgumentNullException.ThrowIfNull(model);
        Validation.CheckTime(nameof(t), t);
        Validation.CheckTime(nameof(maturity), maturity);
        Validation.CheckFinite(nameof(state), state);
        if (maturity < t)
        {
            throw new ArgumentException($"maturity must be >= t, got t={t}, maturity={maturity}");
        }
        (double level, double sensitivity) = BondPriceCoefficients(model, t, maturity);
        return level * Math.Exp(-sensitivity * state);
    }

    /// <summary>
    /// Today's price of a European call or put expiring at T on the zero-coupon bond maturing at S:
    /// sigma_P = B(T, S) sqrt(Var x(T)), call = P(0,T) * Black(F = P(0,S)/P(0,T), K, sigma_P).
    /// </summary>
    /// <exception cref="ArgumentException">expiry &lt; 0, bondMaturity &lt; expiry, strike &lt;= 0, or invalid option type.</exception>
    public static double ZeroCouponBondOptionPrice(
        HullWhiteModel model, double expiry, double bondMaturity, double strike, OptionType optionType)
    {
        ArgumentNullException.ThrowIfNull(model);
        Validation.CheckTime(nameof(expiry), expiry);
        Validation.CheckTime(nameof(bondMaturity), bondMaturity);
        if (bondMaturity < expiry)
        {
            throw new ArgumentException($"bondMaturity must be >= expiry, got expiry={expiry}, bondMaturity={bondMaturity}");
        }
        double discountToExpiry = model.Curve.DiscountFactor(expiry);
        double forwardBond = model.Curve.DiscountFactor(bondMaturity) / discountToExpiry;
        double totalVolatility = model.BondSensitivity(expiry, bondMaturity) * Math.Sqrt(model.StateVariance(expiry));
        // BlackFormula takes (volatility, expiry) and only uses sigma * sqrt(T); at expiry 0 it is 0 anyway.
        double blackVolatility = expiry > 0 ? totalVolatility / Math.Sqrt(expiry) : 0.0;
        return discountToExpiry * Swaption.BlackFormula(forwardBond, strike, blackVolatility, expiry, optionType);
    }

    /// <summary>
    /// European swaption by Jamshidian's decomposition: (1) coupon bond c_i = K tau_i at T_i plus
    /// 1 at T_n; (2) x* where it is worth 1; (3) strikes X_i = P(T_0, T_i | x*); (4) payer =
    /// notional * sum c_i ZeroBondPut(T_0, T_i, X_i), receiver with calls.
    /// </summary>
    /// <exception cref="ArgumentException">Invalid model, swap terms, strike (&gt; 0), notional or swaption type.</exception>
    public static double JamshidianSwaptionPrice(
        HullWhiteModel model, double expiry, double swapTenor, double strike,
        SwaptionType swaptionType, int paymentsPerYear = 1, double notional = 1.0)
    {
        ValidateSwaptionInputs(model, strike, notional, swaptionType);
        (double[] times, double[] coupons) = CouponBondCashflows(expiry, swapTenor, strike, paymentsPerYear);
        double xStar = CriticalState(CouponBondTerms(model, expiry, times, coupons));
        OptionType optionType = swaptionType == SwaptionType.Payer ? OptionType.Put : OptionType.Call;
        double total = Numerics.CompensatedSum(times.Select((t, i) =>
            coupons[i] * ZeroCouponBondOptionPrice(
                model, expiry, t, ZeroCouponBondPrice(model, expiry, t, xStar), optionType)));
        return notional * total;
    }

    /// <summary>
    /// The same European swaption by exact Monte Carlo (validation of the closed form): each
    /// path samples (x(T_0), discount factor to T_0) exactly, values the swap at T_0 with the
    /// closed-form bond prices and keeps discount * max(+/-(1 - coupon bond), 0).
    /// If Var x(T_0) = 0 the closed form is returned with a standard error of 0.
    /// </summary>
    /// <exception cref="ArgumentException">As <see cref="JamshidianSwaptionPrice"/>, plus numPaths &gt;= 2.</exception>
    public static MonteCarloResult MonteCarloSwaptionPrice(
        HullWhiteModel model, double expiry, double swapTenor, double strike,
        SwaptionType swaptionType, int numPaths, int seed, int paymentsPerYear = 1, double notional = 1.0)
    {
        ValidateSwaptionInputs(model, strike, notional, swaptionType);
        MonteCarlo.ValidateSimulationSettings(numPaths, antithetic: false);
        (double[] times, double[] coupons) = CouponBondCashflows(expiry, swapTenor, strike, paymentsPerYear);

        if (model.StateVariance(expiry) == 0.0)
        {
            double exact = JamshidianSwaptionPrice(model, expiry, swapTenor, strike, swaptionType, paymentsPerYear, notional);
            return new MonteCarloResult(exact, 0.0, (exact, exact), numPaths, numPaths, false);
        }

        (double Weight, double Sensitivity)[] terms = CouponBondTerms(model, expiry, times, coupons);
        var sampler = StateDiscountSampler.ForDate(model, expiry);
        double sign = swaptionType == SwaptionType.Payer ? 1.0 : -1.0;
        var generator = new NormalGenerator(seed);
        var samples = new double[numPaths];
        for (int i = 0; i < numPaths; i++)
        {
            (double state, double discount) = sampler.Sample(generator);
            // Payer value at T_0 per unit notional: floating leg (worth 1) minus coupon bond.
            double swapValue = 1.0 - CouponBondValue(terms, state);
            samples[i] = discount * Math.Max(sign * swapValue, 0.0);
        }
        (double mean, double standardError) = MonteCarlo.MeanAndStandardError(samples);

        double estimate = notional * mean;
        double scaledError = notional * standardError;
        double halfWidth = NormalDistribution.Z95 * scaledError;
        return new MonteCarloResult(estimate, scaledError, (estimate - halfWidth, estimate + halfWidth), numPaths, numPaths, false);
    }

    /// <summary>
    /// (A, B) such that P(t, T | x) = A exp(-B x), with A = P(0,T)/P(0,t) exp(0.5 [V(t,T) - V(0,T) + V(0,t)])
    /// and B = B(t, T). They do not depend on the state, so they are computed once per bond.
    /// </summary>
    internal static (double Level, double Sensitivity) BondPriceCoefficients(HullWhiteModel model, double t, double maturity)
    {
        double forwardDiscount = model.Curve.DiscountFactor(maturity) / model.Curve.DiscountFactor(t);
        double convexity = 0.5 * (model.IntegratedVariance(t, maturity)
                                  - model.IntegratedVariance(0.0, maturity)
                                  + model.IntegratedVariance(0.0, t));
        return (forwardDiscount * Math.Exp(convexity), model.BondSensitivity(t, maturity));
    }

    /// <summary>Payment times T_i and coupons c_i = K tau_i, plus 1 (the notional) at T_n.</summary>
    internal static (double[] Times, double[] Coupons) CouponBondCashflows(
        double expiry, double swapTenor, double strike, int paymentsPerYear)
    {
        double[] times = Swaption.FixedLegSchedule(expiry, swapTenor, paymentsPerYear);
        double[] coupons = Swaption.AccrualFractions(expiry, times).Select(tau => strike * tau).ToArray();
        coupons[^1] += 1.0;
        return (times, coupons);
    }

    /// <summary>One (c_i A_i, B_i) pair per cash flow: coupon bond value at T_0 given x is sum c_i A_i exp(-B_i x).</summary>
    internal static (double Weight, double Sensitivity)[] CouponBondTerms(
        HullWhiteModel model, double expiry, double[] times, double[] coupons)
    {
        var terms = new (double Weight, double Sensitivity)[times.Length];
        for (int i = 0; i < times.Length; i++)
        {
            (double level, double sensitivity) = BondPriceCoefficients(model, expiry, times[i]);
            terms[i] = (coupons[i] * level, sensitivity);
        }
        return terms;
    }

    /// <summary>
    /// Coupon bond value at T_0 given x(T_0) = state: sum c_i A_i exp(-B_i x). If a term
    /// overflows to +infinity (x very negative) +infinity is returned, as Python does, so the
    /// root search still sees a value above 1 (the compensated sum would turn it into NaN).
    /// </summary>
    internal static double CouponBondValue(IReadOnlyList<(double Weight, double Sensitivity)> terms, double state)
    {
        var values = new double[terms.Count];
        for (int i = 0; i < terms.Count; i++)
        {
            values[i] = terms[i].Weight * Math.Exp(-terms[i].Sensitivity * state);
            if (double.IsPositiveInfinity(values[i]))
            {
                return double.PositiveInfinity;
            }
        }
        return Numerics.CompensatedSum(values);
    }

    /// <summary>
    /// Jamshidian's x*: the state at which the coupon bond is worth exactly 1. The value
    /// decreases strictly in x (all B_i &gt; 0, all coupons &gt; 0), so the root is unique.
    /// Bracket [-1, 1] doubled until value(low) &gt; 1 &gt; value(high), then bisection.
    /// </summary>
    /// <exception cref="ArithmeticException">No bracket within +/- 2^MaxBracketDoublings.</exception>
    internal static double CriticalState(IReadOnlyList<(double Weight, double Sensitivity)> terms)
    {
        double ExcessValue(double state) => CouponBondValue(terms, state) - 1.0;

        double low = -1.0;
        double high = 1.0;
        int doublings = 0;
        while (!(ExcessValue(low) > 0.0 && ExcessValue(high) < 0.0))
        {
            if (doublings == MaxBracketDoublings)
            {
                throw new ArithmeticException($"could not bracket the critical state within [{low}, {high}]");
            }
            low *= 2.0;
            high *= 2.0;
            doublings++;
        }

        for (int step = 0; step < MaxBisectionSteps; step++)
        {
            if (high - low <= CriticalStateTolerance)
            {
                break;
            }
            double middle = 0.5 * (low + high);
            if (ExcessValue(middle) > 0.0)
            {
                low = middle;
            }
            else
            {
                high = middle;
            }
        }
        return 0.5 * (low + high);
    }

    /// <summary>Checks shared by the closed-form and Monte Carlo swaption pricers.</summary>
    private static void ValidateSwaptionInputs(HullWhiteModel model, double strike, double notional, SwaptionType swaptionType)
    {
        ArgumentNullException.ThrowIfNull(model);
        Swaption.CheckSwaptionType(swaptionType);
        Validation.CheckStrictlyPositive(nameof(strike), strike);
        Validation.CheckStrictlyPositive(nameof(notional), notional);
    }

    /// <summary>
    /// Exact joint sampler of (x(T), exp(-integral of r from 0 to T)): x and I = integral of x
    /// are jointly Gaussian (mean 0, variances Var x and V(0, T), covariance C), built from two
    /// independent normals by a Cholesky factorisation:
    /// x = sqrt(Var x) Z1, I = C / sqrt(Var x) Z1 + sqrt(V - C^2 / Var x) Z2.
    /// Discount = P(0, T) exp(-V / 2) exp(-I), so that its expectation is P(0, T).
    /// </summary>
    private sealed record StateDiscountSampler(
        double StateStd, double IntegralLoading, double IntegralResidualStd, double DiscountLevel)
    {
        public static StateDiscountSampler ForDate(HullWhiteModel model, double expiry)
        {
            double varianceX = model.StateVariance(expiry);
            double varianceIntegral = model.IntegratedVariance(0.0, expiry);
            double covariance = model.StateIntegralCovariance(expiry);
            double stateStd = Math.Sqrt(varianceX);
            // Conditional variance of I given x; can be a tiny negative number by rounding.
            double residualVariance = Math.Max(varianceIntegral - covariance * covariance / varianceX, 0.0);
            return new StateDiscountSampler(
                stateStd,
                covariance / stateStd,
                Math.Sqrt(residualVariance),
                model.Curve.DiscountFactor(expiry) * Math.Exp(-0.5 * varianceIntegral));
        }

        public (double State, double Discount) Sample(NormalGenerator generator)
        {
            double z1 = generator.NextStandardNormal();
            double z2 = generator.NextStandardNormal();
            double integral = IntegralLoading * z1 + IntegralResidualStd * z2;
            return (StateStd * z1, DiscountLevel * Math.Exp(-integral));
        }
    }
}
