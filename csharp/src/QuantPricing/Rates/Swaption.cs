using System;
using System.Linq;

namespace QuantPricing;

/// <summary>
/// Swaption type. Python uses the strings "payer" and "receiver" (ADR-017).
/// </summary>
public enum SwaptionType
{
    /// <summary>Right to enter a swap paying the fixed rate K (a call on the swap rate).</summary>
    Payer,

    /// <summary>Right to enter a swap receiving the fixed rate K (a put on the swap rate).</summary>
    Receiver,
}

/// <summary>
/// European swaption under the Black (lognormal) model on the forward swap rate
/// (port of <c>python/quant_pricing/swaption.py</c>).
/// </summary>
/// <remarks>
/// Payer = notional * A * [S N(d1) - K N(d2)], receiver = notional * A * [K N(-d2) - S N(-d1)],
/// with A the annuity and S the forward swap rate (annuity measure). Single curve, swap
/// starting at the option expiry, accruals = differences of payment times, no day count.
/// </remarks>
public static class Swaption
{
    /// <summary>
    /// Tolerance to decide that swapTenor * paymentsPerYear is a whole number despite binary
    /// floating point (0.3 * 10 is 3.0000000000000004).
    /// </summary>
    public const double WholeNumberTolerance = 1e-9;

    /// <summary>
    /// Payment times T_i = expiry + i / paymentsPerYear, i = 1..n, the last one set to
    /// expiry + swapTenor exactly (computed directly, not by repeated addition).
    /// </summary>
    /// <exception cref="ArgumentException">Invalid swap terms (see <see cref="ValidateSwapTerms"/>).</exception>
    public static double[] FixedLegSchedule(double expiry, double swapTenor, int paymentsPerYear)
    {
        int count = ValidateSwapTerms(expiry, swapTenor, paymentsPerYear);
        var times = new double[count];
        for (int i = 1; i < count; i++)
        {
            times[i - 1] = expiry + (double)i / paymentsPerYear;
        }
        times[count - 1] = expiry + swapTenor;
        return times;
    }

    /// <summary>A = sum_i tau_i DF(T_i): today's value of 1 per year paid on the fixed leg.</summary>
    /// <exception cref="ArgumentNullException"><paramref name="curve"/> is null.</exception>
    /// <exception cref="ArgumentException">Invalid swap terms.</exception>
    public static double Annuity(YieldCurve curve, double expiry, double swapTenor, int paymentsPerYear = 1)
    {
        ArgumentNullException.ThrowIfNull(curve);
        double[] times = FixedLegSchedule(expiry, swapTenor, paymentsPerYear);
        double[] taus = AccrualFractions(expiry, times);
        return Numerics.CompensatedSum(times.Select((t, i) => taus[i] * curve.DiscountFactor(t)));
    }

    /// <summary>
    /// Forward swap rate S = (DF(T_0) - DF(T_n)) / A: the floating leg is worth DF(T_0) - DF(T_n)
    /// in a single-curve setting, and S makes the fixed leg S * A worth the same.
    /// </summary>
    /// <exception cref="ArgumentNullException"><paramref name="curve"/> is null.</exception>
    /// <exception cref="ArgumentException">Invalid swap terms.</exception>
    public static double ForwardSwapRate(YieldCurve curve, double expiry, double swapTenor, int paymentsPerYear = 1)
    {
        double level = Annuity(curve, expiry, swapTenor, paymentsPerYear);
        double floatingLeg = curve.DiscountFactor(expiry) - curve.DiscountFactor(expiry + swapTenor);
        return floatingLeg / level;
    }

    /// <summary>
    /// Undiscounted Black-76 value of a call or put on a lognormal forward F:
    /// call = F N(d1) - K N(d2), put = K N(-d2) - F N(-d1),
    /// d1 = (ln(F/K) + sigma^2 T / 2) / (sigma sqrt(T)), d2 = d1 - sigma sqrt(T).
    /// If sigma sqrt(T) == 0 the intrinsic value max(+/-(F - K), 0) is returned.
    /// </summary>
    /// <exception cref="ArgumentException">forward &lt;= 0, strike &lt;= 0, volatility &lt; 0, expiry &lt; 0, or invalid option type.</exception>
    public static double BlackFormula(double forward, double strike, double volatility, double expiry, OptionType optionType)
    {
        Validation.CheckStrictlyPositive(nameof(forward), forward);
        Validation.CheckStrictlyPositive(nameof(strike), strike);
        Validation.ValidateVolatility(volatility);
        Validation.CheckTime(nameof(expiry), expiry);
        Validation.CheckOptionType(optionType);

        double totalVolatility = volatility * Math.Sqrt(expiry);
        if (totalVolatility == 0.0)
        {
            return optionType == OptionType.Call ? Math.Max(forward - strike, 0.0) : Math.Max(strike - forward, 0.0);
        }

        double d1 = (Math.Log(forward / strike) + 0.5 * totalVolatility * totalVolatility) / totalVolatility;
        double d2 = d1 - totalVolatility;
        if (optionType == OptionType.Call)
        {
            return forward * NormalDistribution.Cdf(d1) - strike * NormalDistribution.Cdf(d2);
        }
        return strike * NormalDistribution.Cdf(-d2) - forward * NormalDistribution.Cdf(-d1);
    }

    /// <summary>
    /// Price of a European payer or receiver swaption under Black's model:
    /// schedule -&gt; annuity A -&gt; forward swap rate S -&gt; Black formula on S (payer = call,
    /// receiver = put) -&gt; times A * notional.
    /// </summary>
    /// <param name="curve">Discount and projection curve.</param>
    /// <param name="expiry">Option expiry in years, also the start of the swap.</param>
    /// <param name="swapTenor">Length of the underlying swap in years.</param>
    /// <param name="strike">Fixed rate K of the swap (decimal, &gt; 0).</param>
    /// <param name="volatility">Black (lognormal) volatility of the forward swap rate.</param>
    /// <param name="swaptionType">Payer or Receiver.</param>
    /// <param name="paymentsPerYear">Fixed-leg frequency (1 annual, 2 semi-annual, ...).</param>
    /// <param name="notional">Notional (&gt; 0); the price is linear in it.</param>
    /// <exception cref="ArgumentException">Invalid input (see the building blocks).</exception>
    public static double BlackSwaptionPrice(
        YieldCurve curve, double expiry, double swapTenor, double strike, double volatility,
        SwaptionType swaptionType, int paymentsPerYear = 1, double notional = 1.0)
    {
        CheckSwaptionType(swaptionType);
        Validation.CheckStrictlyPositive(nameof(notional), notional);
        double level = Annuity(curve, expiry, swapTenor, paymentsPerYear);
        double swapRate = ForwardSwapRate(curve, expiry, swapTenor, paymentsPerYear);
        OptionType optionType = swaptionType == SwaptionType.Payer ? OptionType.Call : OptionType.Put;
        return notional * level * BlackFormula(swapRate, strike, volatility, expiry, optionType);
    }

    /// <summary>
    /// Validates the swap terms and returns the number of fixed payments n: expiry &gt;= 0,
    /// swapTenor &gt; 0, paymentsPerYear &gt;= 1, swapTenor * paymentsPerYear whole (within
    /// <see cref="WholeNumberTolerance"/>) so that all periods have the same length.
    /// </summary>
    internal static int ValidateSwapTerms(double expiry, double swapTenor, int paymentsPerYear)
    {
        Validation.CheckTime(nameof(expiry), expiry);
        Validation.CheckStrictlyPositive(nameof(swapTenor), swapTenor);
        if (paymentsPerYear < 1)
        {
            throw new ArgumentOutOfRangeException(nameof(paymentsPerYear), paymentsPerYear, $"paymentsPerYear must be at least 1, got {paymentsPerYear}");
        }
        double exactCount = swapTenor * paymentsPerYear;
        double count = Math.Round(exactCount);
        if (count < 1 || Math.Abs(exactCount - count) > WholeNumberTolerance)
        {
            throw new ArgumentException(
                $"swapTenor * paymentsPerYear must be a whole number of periods, got {swapTenor} * {paymentsPerYear} = {exactCount}");
        }
        return (int)count;
    }

    /// <summary>tau_i = T_i - T_{i-1} with T_0 = expiry (year fractions, no day count).</summary>
    internal static double[] AccrualFractions(double expiry, double[] paymentTimes)
    {
        var taus = new double[paymentTimes.Length];
        double previous = expiry;
        for (int i = 0; i < paymentTimes.Length; i++)
        {
            taus[i] = paymentTimes[i] - previous;
            previous = paymentTimes[i];
        }
        return taus;
    }

    /// <summary>Rejects a <see cref="SwaptionType"/> value that is not Payer or Receiver.</summary>
    internal static void CheckSwaptionType(SwaptionType swaptionType)
    {
        if (swaptionType != SwaptionType.Payer && swaptionType != SwaptionType.Receiver)
        {
            throw new ArgumentException($"swaptionType must be Payer or Receiver, got {(int)swaptionType}", nameof(swaptionType));
        }
    }
}
