using System;

namespace QuantPricing;

/// <summary>
/// Analytical Black-Scholes Greeks (port of <c>python/quant_pricing/greeks.py</c>).
/// Every method has the same signature as <see cref="BlackScholes.Price"/>.
/// </summary>
/// <remarks>
/// Conventions (no rescaling, as in Python): delta = dV/dS; gamma = d2V/dS2;
/// vega = dV/dsigma per unit of volatility; theta = dV/dt = -dV/dT per year of calendar
/// time; rho = dV/dr per unit of rate.
/// Deterministic case (sigma * sqrt(T) == 0): the exact derivatives of the piecewise-linear
/// price (gamma = vega = 0). At the kink S e^{-qT} == K e^{-rT} the price is not
/// differentiable and every Greek throws <see cref="ArgumentException"/>.
/// </remarks>
public static class Greeks
{
    /// <summary>delta = dV/dS. Call: e^{-qT} N(d1); put: -e^{-qT} N(-d1).</summary>
    /// <exception cref="ArgumentException">Invalid input, or the deterministic kink.</exception>
    public static double Delta(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType)
    {
        Validate(spot, strike, rate, dividendYield, volatility, expiry, optionType);
        double dividendDiscount = Math.Exp(-dividendYield * expiry);

        if (BlackScholes.IsDeterministic(volatility, expiry))
        {
            if (!DeterministicInTheMoney(spot, strike, rate, dividendYield, expiry, optionType))
            {
                return 0.0;
            }
            return optionType == OptionType.Call ? dividendDiscount : -dividendDiscount;
        }

        (double d1, _) = BlackScholes.D1D2(spot, strike, rate, dividendYield, volatility, expiry);
        return optionType == OptionType.Call
            ? dividendDiscount * NormalDistribution.Cdf(d1)
            : -dividendDiscount * NormalDistribution.Cdf(-d1);
    }

    /// <summary>gamma = d2V/dS2 = e^{-qT} phi(d1) / (S sigma sqrt(T)), same for calls and puts.</summary>
    /// <exception cref="ArgumentException">Invalid input, or the deterministic kink.</exception>
    public static double Gamma(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType)
    {
        Validate(spot, strike, rate, dividendYield, volatility, expiry, optionType);

        if (BlackScholes.IsDeterministic(volatility, expiry))
        {
            DeterministicInTheMoney(spot, strike, rate, dividendYield, expiry, optionType);
            return 0.0;
        }

        (double d1, _) = BlackScholes.D1D2(spot, strike, rate, dividendYield, volatility, expiry);
        double dividendDiscount = Math.Exp(-dividendYield * expiry);
        return dividendDiscount * NormalDistribution.Pdf(d1) / (spot * volatility * Math.Sqrt(expiry));
    }

    /// <summary>vega = dV/dsigma = S e^{-qT} phi(d1) sqrt(T), per unit of volatility.</summary>
    /// <exception cref="ArgumentException">Invalid input, or the deterministic kink.</exception>
    public static double Vega(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType)
    {
        Validate(spot, strike, rate, dividendYield, volatility, expiry, optionType);

        if (BlackScholes.IsDeterministic(volatility, expiry))
        {
            DeterministicInTheMoney(spot, strike, rate, dividendYield, expiry, optionType);
            return 0.0;
        }

        (double d1, _) = BlackScholes.D1D2(spot, strike, rate, dividendYield, volatility, expiry);
        return BlackScholes.DiscountedSpot(spot, dividendYield, expiry) * NormalDistribution.Pdf(d1) * Math.Sqrt(expiry);
    }

    /// <summary>
    /// theta = dV/dt = -dV/dT per year. With A = -S e^{-qT} phi(d1) sigma / (2 sqrt(T)):
    /// call = A - r K e^{-rT} N(d2) + q S e^{-qT} N(d1);
    /// put = A + r K e^{-rT} N(-d2) - q S e^{-qT} N(-d1).
    /// </summary>
    /// <exception cref="ArgumentException">Invalid input, or the deterministic kink.</exception>
    public static double Theta(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType)
    {
        Validate(spot, strike, rate, dividendYield, volatility, expiry, optionType);
        double spotPv = BlackScholes.DiscountedSpot(spot, dividendYield, expiry);
        double strikePv = BlackScholes.DiscountedStrike(strike, rate, expiry);

        if (BlackScholes.IsDeterministic(volatility, expiry))
        {
            if (!DeterministicInTheMoney(spot, strike, rate, dividendYield, expiry, optionType))
            {
                return 0.0;
            }
            return optionType == OptionType.Call
                ? dividendYield * spotPv - rate * strikePv
                : rate * strikePv - dividendYield * spotPv;
        }

        (double d1, double d2) = BlackScholes.D1D2(spot, strike, rate, dividendYield, volatility, expiry);
        double timeDecay = -spotPv * NormalDistribution.Pdf(d1) * volatility / (2.0 * Math.Sqrt(expiry));
        if (optionType == OptionType.Call)
        {
            return timeDecay - rate * strikePv * NormalDistribution.Cdf(d2)
                   + dividendYield * spotPv * NormalDistribution.Cdf(d1);
        }
        return timeDecay + rate * strikePv * NormalDistribution.Cdf(-d2)
               - dividendYield * spotPv * NormalDistribution.Cdf(-d1);
    }

    /// <summary>rho = dV/dr per unit of rate. Call: K T e^{-rT} N(d2); put: -K T e^{-rT} N(-d2).</summary>
    /// <exception cref="ArgumentException">Invalid input, or the deterministic kink.</exception>
    public static double Rho(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType)
    {
        Validate(spot, strike, rate, dividendYield, volatility, expiry, optionType);
        double strikePv = BlackScholes.DiscountedStrike(strike, rate, expiry);

        if (BlackScholes.IsDeterministic(volatility, expiry))
        {
            if (!DeterministicInTheMoney(spot, strike, rate, dividendYield, expiry, optionType))
            {
                return 0.0;
            }
            return optionType == OptionType.Call ? expiry * strikePv : -expiry * strikePv;
        }

        (_, double d2) = BlackScholes.D1D2(spot, strike, rate, dividendYield, volatility, expiry);
        return optionType == OptionType.Call
            ? expiry * strikePv * NormalDistribution.Cdf(d2)
            : -expiry * strikePv * NormalDistribution.Cdf(-d2);
    }

    /// <summary>Same validation as <see cref="BlackScholes.Price"/>.</summary>
    private static void Validate(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType)
    {
        Validation.ValidateMarketInputs(spot, strike, rate, dividendYield, expiry, optionType);
        Validation.ValidateVolatility(volatility);
    }

    /// <summary>
    /// Deterministic case only: true if the option finishes in the money (compares
    /// S e^{-qT} with K e^{-rT}). Throws at the kink, where the price has no derivative.
    /// </summary>
    private static bool DeterministicInTheMoney(
        double spot, double strike, double rate, double dividendYield, double expiry, OptionType optionType)
    {
        double spotPv = BlackScholes.DiscountedSpot(spot, dividendYield, expiry);
        double strikePv = BlackScholes.DiscountedStrike(strike, rate, expiry);
        if (spotPv == strikePv)
        {
            throw new ArgumentException(
                "Greeks are undefined when volatility * sqrt(expiry) == 0 and "
                + "spot * exp(-dividendYield * expiry) == strike * exp(-rate * expiry): "
                + "the price has a kink there (for example spot == strike at expiry)");
        }
        return optionType == OptionType.Call ? spotPv > strikePv : strikePv > spotPv;
    }
}
