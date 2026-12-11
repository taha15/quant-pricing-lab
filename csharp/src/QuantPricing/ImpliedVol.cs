using System;

namespace QuantPricing;

/// <summary>
/// Raised when the implied volatility solver cannot find the volatility (no convergence
/// within the iteration limit, or the bracket search hit its upper limit).
/// Port of Python's <c>ImpliedVolatilityError</c>.
/// </summary>
public sealed class ImpliedVolatilityException : Exception
{
    /// <summary>Creates the exception with an explanatory message.</summary>
    public ImpliedVolatilityException(string message) : base(message)
    {
    }
}

/// <summary>
/// Implied volatility by a safeguarded Newton-Raphson solver
/// (port of <c>python/quant_pricing/implied_vol.py</c>).
/// </summary>
/// <remarks>
/// For T &gt; 0 the price increases strictly with sigma from the lower no-arbitrage bound
/// (sigma = 0) to the upper bound (sigma -&gt; infinity), so a price strictly between them
/// has exactly one implied volatility. Steps: (1) validate and check the bounds;
/// (2) bracket [0, 1], doubling the upper end until its price reaches the target;
/// (3) Newton steps sigma - (price - target) / vega, replaced by the bracket midpoint
/// (bisection) when vega is zero or the step leaves the bracket; stop when one step moves
/// sigma by less than the tolerance.
/// </remarks>
public static class ImpliedVol
{
    /// <summary>Starting volatility (20 %), a typical equity level.</summary>
    public const double DefaultInitialGuess = 0.2;

    /// <summary>Stop when one step changes the volatility by less than this (absolute).</summary>
    public const double DefaultVolatilityTolerance = 1e-10;

    /// <summary>Iteration limit; Newton usually needs fewer than ten, bisection about 34.</summary>
    public const int DefaultMaxIterations = 100;

    /// <summary>First upper end of the bracket (100 % volatility).</summary>
    public const double InitialUpperVolatility = 1.0;

    /// <summary>The bracket search gives up once the upper end reaches this level.</summary>
    public const double MaxUpperVolatility = 1000.0;

    /// <summary>
    /// No-arbitrage (lower, upper) bounds of a European option price.
    /// Call: max(S e^{-qT} - K e^{-rT}, 0) &lt;= C &lt;= S e^{-qT};
    /// put: max(K e^{-rT} - S e^{-qT}, 0) &lt;= P &lt;= K e^{-rT}.
    /// </summary>
    /// <exception cref="ArgumentException">Invalid market inputs.</exception>
    public static (double Lower, double Upper) ArbitrageBounds(
        double spot, double strike, double rate, double dividendYield, double expiry, OptionType optionType)
    {
        Validation.ValidateMarketInputs(spot, strike, rate, dividendYield, expiry, optionType);
        double spotPv = BlackScholes.DiscountedSpot(spot, dividendYield, expiry);
        double strikePv = BlackScholes.DiscountedStrike(strike, rate, expiry);
        return optionType == OptionType.Call
            ? (Math.Max(spotPv - strikePv, 0.0), spotPv)
            : (Math.Max(strikePv - spotPv, 0.0), strikePv);
    }

    /// <summary>
    /// Volatility sigma such that <see cref="BlackScholes.Price"/>(..., sigma, ...) == marketPrice.
    /// </summary>
    /// <param name="marketPrice">Observed price, strictly inside the no-arbitrage bounds.</param>
    /// <param name="spot">Spot price, as in <see cref="BlackScholes.Price"/>.</param>
    /// <param name="strike">Strike.</param>
    /// <param name="rate">Risk-free rate.</param>
    /// <param name="dividendYield">Dividend yield.</param>
    /// <param name="expiry">Time to expiry in years, must be &gt; 0.</param>
    /// <param name="optionType">Call or Put.</param>
    /// <param name="initialGuess">Starting volatility; replaced by the bracket midpoint if outside the bracket.</param>
    /// <param name="volatilityTolerance">Convergence threshold on the size of one step.</param>
    /// <param name="maxIterations">Maximum number of Newton or bisection steps.</param>
    /// <returns>The implied volatility as an annualised decimal.</returns>
    /// <exception cref="ArgumentException">Invalid input, expiry 0, or a price outside the open bounds.</exception>
    /// <exception cref="ImpliedVolatilityException">No convergence, or volatility above the search limit.</exception>
    public static double ImpliedVolatility(
        double marketPrice, double spot, double strike, double rate, double dividendYield,
        double expiry, OptionType optionType,
        double initialGuess = DefaultInitialGuess,
        double volatilityTolerance = DefaultVolatilityTolerance,
        int maxIterations = DefaultMaxIterations)
    {
        Validation.CheckFinite(nameof(marketPrice), marketPrice);
        Validation.ValidateMarketInputs(spot, strike, rate, dividendYield, expiry, optionType);
        Validation.CheckStrictlyPositive(nameof(initialGuess), initialGuess);
        Validation.CheckStrictlyPositive(nameof(volatilityTolerance), volatilityTolerance);
        if (maxIterations < 1)
        {
            throw new ArgumentOutOfRangeException(nameof(maxIterations), maxIterations, $"maxIterations must be at least 1, got {maxIterations}");
        }
        if (expiry == 0)
        {
            throw new ArgumentOutOfRangeException(nameof(expiry), expiry,
                "implied volatility is undefined at expiry == 0: the price does not depend on volatility");
        }

        (double lowerBound, double upperBound) = ArbitrageBounds(spot, strike, rate, dividendYield, expiry, optionType);
        if (marketPrice <= lowerBound)
        {
            throw new ArgumentOutOfRangeException(nameof(marketPrice), marketPrice,
                $"marketPrice {marketPrice} is at or below the no-arbitrage lower bound {lowerBound}: no positive implied volatility exists");
        }
        if (marketPrice >= upperBound)
        {
            throw new ArgumentOutOfRangeException(nameof(marketPrice), marketPrice,
                $"marketPrice {marketPrice} is at or above the no-arbitrage upper bound {upperBound}: no finite implied volatility exists");
        }

        (double low, double high) = FindBracket(marketPrice, spot, strike, rate, dividendYield, expiry, optionType);
        double sigma = initialGuess;
        if (!(low < sigma && sigma < high))
        {
            sigma = 0.5 * (low + high);
        }

        for (int iteration = 0; iteration < maxIterations; iteration++)
        {
            double priceError = BlackScholes.Price(spot, strike, rate, dividendYield, sigma, expiry, optionType) - marketPrice;
            if (priceError == 0.0)
            {
                return sigma;
            }

            // The price increases with sigma: the sign of the error says which side of the root sigma is on.
            if (priceError > 0.0)
            {
                high = sigma;
            }
            else
            {
                low = sigma;
            }

            double optionVega = Greeks.Vega(spot, strike, rate, dividendYield, sigma, expiry, optionType);
            double candidate = 0.0;
            bool useNewton = false;
            if (optionVega > 0.0)
            {
                candidate = sigma - priceError / optionVega;
                useNewton = low < candidate && candidate < high;
            }
            if (!useNewton)
            {
                candidate = 0.5 * (low + high);
            }

            if (Math.Abs(candidate - sigma) <= volatilityTolerance)
            {
                return candidate;
            }
            sigma = candidate;
        }

        throw new ImpliedVolatilityException(
            $"implied volatility did not converge in {maxIterations} iterations (last estimate {sigma}, bracket [{low}, {high}])");
    }

    /// <summary>
    /// Returns (low, high) with price(low) &lt; marketPrice &lt;= price(high): low starts at 0,
    /// high at 1.0 and doubles until its price reaches the market price.
    /// </summary>
    private static (double Low, double High) FindBracket(
        double marketPrice, double spot, double strike, double rate, double dividendYield,
        double expiry, OptionType optionType)
    {
        double low = 0.0;
        double high = InitialUpperVolatility;
        while (BlackScholes.Price(spot, strike, rate, dividendYield, high, expiry, optionType) < marketPrice)
        {
            if (high >= MaxUpperVolatility)
            {
                throw new ImpliedVolatilityException(
                    $"implied volatility is above {high}: marketPrice {marketPrice} is too close to the upper no-arbitrage bound");
            }
            low = high;
            high = 2.0 * high;
        }
        return (low, high);
    }
}
