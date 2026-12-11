using System;

namespace QuantPricing;

/// <summary>
/// Black-Scholes price of a European call or put with a continuous dividend yield
/// (port of <c>python/quant_pricing/black_scholes.py</c>).
/// </summary>
/// <remarks>
/// Conventions (identical to Python): rate r and dividend yield q are continuously
/// compounded decimals (may be negative), volatility sigma is an annualised decimal, expiry
/// T is in years, prices are in the currency of the underlying.
/// The internal helpers (<see cref="D1D2"/>, <see cref="DiscountedSpot"/>, ...) are shared
/// with <see cref="Greeks"/>, <see cref="ImpliedVol"/> and <see cref="MonteCarlo"/>.
/// </remarks>
public static class BlackScholes
{
    /// <summary>
    /// Black-Scholes price of a European call or put.
    /// </summary>
    /// <remarks>
    /// call = S e^{-qT} N(d1) - K e^{-rT} N(d2);  put = K e^{-rT} N(-d2) - S e^{-qT} N(-d1).
    /// Deterministic case (sigma * sqrt(T) == 0, i.e. expiry 0 or volatility 0):
    /// call = max(S e^{-qT} - K e^{-rT}, 0), put = max(K e^{-rT} - S e^{-qT}, 0),
    /// the limit of the general formula; at expiry 0 this is the intrinsic value.
    /// </remarks>
    /// <param name="spot">Spot price S, &gt; 0.</param>
    /// <param name="strike">Strike K, &gt; 0.</param>
    /// <param name="rate">Continuously compounded risk-free rate r (decimal).</param>
    /// <param name="dividendYield">Continuous dividend yield q (decimal).</param>
    /// <param name="volatility">Annualised volatility sigma (decimal), &gt;= 0.</param>
    /// <param name="expiry">Time to expiry T in years, &gt;= 0.</param>
    /// <param name="optionType">Call or Put.</param>
    /// <returns>The option price.</returns>
    /// <exception cref="ArgumentException">An input is outside its domain (see <see cref="Validation"/>).</exception>
    public static double Price(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType)
    {
        Validation.ValidateMarketInputs(spot, strike, rate, dividendYield, expiry, optionType);
        Validation.ValidateVolatility(volatility);

        double spotPv = DiscountedSpot(spot, dividendYield, expiry);
        double strikePv = DiscountedStrike(strike, rate, expiry);

        if (IsDeterministic(volatility, expiry))
        {
            return optionType == OptionType.Call
                ? Math.Max(spotPv - strikePv, 0.0)
                : Math.Max(strikePv - spotPv, 0.0);
        }

        (double d1, double d2) = D1D2(spot, strike, rate, dividendYield, volatility, expiry);
        if (optionType == OptionType.Call)
        {
            return spotPv * NormalDistribution.Cdf(d1) - strikePv * NormalDistribution.Cdf(d2);
        }
        return strikePv * NormalDistribution.Cdf(-d2) - spotPv * NormalDistribution.Cdf(-d1);
    }

    /// <summary>S * exp(-q T): today's value of receiving the share at expiry.</summary>
    internal static double DiscountedSpot(double spot, double dividendYield, double expiry)
        => spot * Math.Exp(-dividendYield * expiry);

    /// <summary>K * exp(-r T): today's value of paying the strike at expiry.</summary>
    internal static double DiscountedStrike(double strike, double rate, double expiry)
        => strike * Math.Exp(-rate * expiry);

    /// <summary>
    /// True when the total volatility sigma * sqrt(T) is zero (expiry 0, volatility 0, or an
    /// underflow of the product): the terminal spot is then known and d1, d2 are undefined.
    /// </summary>
    internal static bool IsDeterministic(double volatility, double expiry)
        => volatility * Math.Sqrt(expiry) == 0.0;

    /// <summary>
    /// d1 = (ln(S/K) + (r - q + sigma^2/2) T) / (sigma sqrt(T)), d2 = d1 - sigma sqrt(T).
    /// Requires sigma * sqrt(T) &gt; 0.
    /// </summary>
    internal static (double D1, double D2) D1D2(
        double spot, double strike, double rate, double dividendYield, double volatility, double expiry)
    {
        double totalVolatility = volatility * Math.Sqrt(expiry);
        double d1 = (Math.Log(spot / strike) + (rate - dividendYield + 0.5 * volatility * volatility) * expiry)
                    / totalVolatility;
        return (d1, d1 - totalVolatility);
    }
}
