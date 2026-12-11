using System;
using System.Collections.Generic;
using System.Linq;

namespace QuantPricing;

/// <summary>
/// Result of a Monte Carlo pricing run (port of Python's frozen dataclass
/// <c>MonteCarloResult</c>; a C# record is immutable in the same way).
/// </summary>
/// <param name="Price">Discounted Monte Carlo estimate of the price.</param>
/// <param name="StandardError">Standard deviation of the estimate itself: sample standard deviation / sqrt(NumSamples).</param>
/// <param name="ConfidenceInterval">95 % confidence interval, Price -/+ 1.96 * StandardError.</param>
/// <param name="NumPaths">Number of simulated terminal values (payoff evaluations).</param>
/// <param name="NumSamples">Number of independent samples: NumPaths, or NumPaths / 2 with antithetic variates.</param>
/// <param name="Antithetic">Whether antithetic variates were used.</param>
public sealed record MonteCarloResult(
    double Price,
    double StandardError,
    (double Lower, double Upper) ConfidenceInterval,
    int NumPaths,
    int NumSamples,
    bool Antithetic);

/// <summary>One line of a convergence study: one Monte Carlo run against Black-Scholes.</summary>
/// <param name="NumPaths">Number of simulated paths of this run.</param>
/// <param name="Price">Monte Carlo price.</param>
/// <param name="StandardError">Standard error of the Monte Carlo price.</param>
/// <param name="BlackScholesPrice">Closed-form reference price.</param>
/// <param name="Error">Price - BlackScholesPrice (signed).</param>
/// <param name="ErrorInStandardErrors">Error / StandardError (0 when the standard error is 0).</param>
/// <param name="ReferenceInInterval">True if the reference lies in the 95 % confidence interval.</param>
public sealed record ConvergenceRow(
    int NumPaths,
    double Price,
    double StandardError,
    double BlackScholesPrice,
    double Error,
    double ErrorInStandardErrors,
    bool ReferenceInInterval);

/// <summary>
/// Monte Carlo price of a European call or put under Black-Scholes (GBM)
/// (port of <c>python/quant_pricing/monte_carlo.py</c>).
/// </summary>
/// <remarks>
/// Exact one-step simulation: S_T = S exp((r - q - sigma^2/2) T + sigma sqrt(T) Z), Z ~ N(0, 1),
/// so there is no discretisation error. price = e^{-rT} * mean(payoff). With antithetic
/// variates each Z is used as Z and -Z and the sample is the average of the two payoffs; the
/// standard error is computed on the NumPaths / 2 pair averages, which are independent.
/// </remarks>
public static class MonteCarlo
{
    /// <summary>Smallest path count: the sample variance divides by n - 1, so n &gt;= 2.</summary>
    public const int MinPaths = 2;

    /// <summary>Smallest path count with antithetic variates: at least two complete pairs.</summary>
    public const int MinPathsAntithetic = 4;

    /// <summary>
    /// Monte Carlo price of a European call or put.
    /// </summary>
    /// <remarks>
    /// The first seven arguments are those of <see cref="BlackScholes.Price"/>. Python makes the
    /// settings keyword-only; in C# they are ordinary parameters and call sites name them
    /// (<c>numPaths: 100_000, seed: 42</c>). Deterministic case (sigma * sqrt(T) == 0): the
    /// exact price is returned with a standard error of 0 and no random number is drawn.
    /// </remarks>
    /// <param name="spot">Spot price.</param>
    /// <param name="strike">Strike.</param>
    /// <param name="rate">Risk-free rate.</param>
    /// <param name="dividendYield">Dividend yield.</param>
    /// <param name="volatility">Volatility.</param>
    /// <param name="expiry">Time to expiry in years.</param>
    /// <param name="optionType">Call or Put.</param>
    /// <param name="numPaths">Number of simulated terminal spots; even and &gt;= 4 with antithetic variates.</param>
    /// <param name="seed">Seed of a private generator: same inputs and seed, same result.</param>
    /// <param name="antithetic">Use antithetic variates.</param>
    /// <exception cref="ArgumentException">Invalid market input or simulation setting.</exception>
    public static MonteCarloResult MonteCarloPrice(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType,
        int numPaths, int seed, bool antithetic = false)
    {
        Validation.ValidateMarketInputs(spot, strike, rate, dividendYield, expiry, optionType);
        Validation.ValidateVolatility(volatility);
        ValidateSimulationSettings(numPaths, antithetic);

        int numSamples = antithetic ? numPaths / 2 : numPaths;

        if (BlackScholes.IsDeterministic(volatility, expiry))
        {
            double exact = BlackScholes.Price(spot, strike, rate, dividendYield, volatility, expiry, optionType);
            return new MonteCarloResult(exact, 0.0, (exact, exact), numPaths, numSamples, antithetic);
        }

        var generator = new NormalGenerator(seed);
        double[] samples = SimulateSamples(
            spot, strike, rate, dividendYield, volatility, expiry, optionType, numSamples, generator, antithetic);
        (double meanPayoff, double payoffStandardError) = MeanAndStandardError(samples);

        double discountFactor = Math.Exp(-rate * expiry);
        double estimate = discountFactor * meanPayoff;
        double standardError = discountFactor * payoffStandardError;
        double halfWidth = NormalDistribution.Z95 * standardError;
        return new MonteCarloResult(
            estimate, standardError, (estimate - halfWidth, estimate + halfWidth), numPaths, numSamples, antithetic);
    }

    /// <summary>
    /// Runs <see cref="MonteCarloPrice"/> for each path count with the same seed and compares it
    /// with Black-Scholes. The same seed means a larger run reuses the draws of a smaller one.
    /// </summary>
    /// <exception cref="ArgumentNullException"><paramref name="pathCounts"/> is null.</exception>
    /// <exception cref="ArgumentException"><paramref name="pathCounts"/> is empty, or as in <see cref="MonteCarloPrice"/>.</exception>
    public static IReadOnlyList<ConvergenceRow> ConvergenceStudy(
        double spot, double strike, double rate, double dividendYield,
        double volatility, double expiry, OptionType optionType,
        IReadOnlyList<int> pathCounts, int seed, bool antithetic = false)
    {
        ArgumentNullException.ThrowIfNull(pathCounts);
        if (pathCounts.Count == 0)
        {
            throw new ArgumentException("pathCounts must not be empty", nameof(pathCounts));
        }

        double reference = BlackScholes.Price(spot, strike, rate, dividendYield, volatility, expiry, optionType);
        var rows = new List<ConvergenceRow>();
        foreach (int numPaths in pathCounts)
        {
            MonteCarloResult result = MonteCarloPrice(
                spot, strike, rate, dividendYield, volatility, expiry, optionType,
                numPaths: numPaths, seed: seed, antithetic: antithetic);
            double error = result.Price - reference;
            double errorInStandardErrors = result.StandardError > 0.0 ? error / result.StandardError : 0.0;
            bool inInterval = result.ConfidenceInterval.Lower <= reference && reference <= result.ConfidenceInterval.Upper;
            rows.Add(new ConvergenceRow(
                numPaths, result.Price, result.StandardError, reference, error, errorInStandardErrors, inInterval));
        }
        return rows;
    }

    /// <summary>
    /// Validates the settings: numPaths &gt;= 2, or &gt;= 4 and even with antithetic variates.
    /// (Python also checks the types of the settings; the C# compiler does that here.)
    /// </summary>
    internal static void ValidateSimulationSettings(int numPaths, bool antithetic)
    {
        if (antithetic)
        {
            if (numPaths < MinPathsAntithetic)
            {
                throw new ArgumentOutOfRangeException(nameof(numPaths), numPaths,
                    $"numPaths must be at least {MinPathsAntithetic} with antithetic variates, got {numPaths}");
            }
            if (numPaths % 2 != 0)
            {
                throw new ArgumentOutOfRangeException(nameof(numPaths), numPaths,
                    $"numPaths must be even with antithetic variates, got {numPaths}");
            }
        }
        else if (numPaths < MinPaths)
        {
            throw new ArgumentOutOfRangeException(nameof(numPaths), numPaths, $"numPaths must be at least {MinPaths}, got {numPaths}");
        }
    }

    /// <summary>Undiscounted payoff: max(S_T - K, 0) for a call, max(K - S_T, 0) for a put.</summary>
    internal static double Payoff(double terminalSpot, double strike, OptionType optionType)
        => optionType == OptionType.Call
            ? Math.Max(terminalSpot - strike, 0.0)
            : Math.Max(strike - terminalSpot, 0.0);

    /// <summary>
    /// (sample mean, standard error of the mean) of independent samples, in two passes:
    /// mean = sum / n, then s^2 = sum((x - mean)^2) / (n - 1) and SE = s / sqrt(n).
    /// Two passes avoid the cancellation of E[x^2] - E[x]^2; compensated sums replace
    /// Python's <c>math.fsum</c>. Requires n &gt;= 2.
    /// </summary>
    internal static (double Mean, double StandardError) MeanAndStandardError(double[] samples)
    {
        int n = samples.Length;
        double mean = Numerics.CompensatedSum(samples) / n;
        double variance = Numerics.CompensatedSum(samples.Select(x => (x - mean) * (x - mean))) / (n - 1);
        return (mean, Math.Sqrt(variance / n));
    }

    /// <summary>
    /// Draws <paramref name="numSamples"/> independent undiscounted payoff samples:
    /// payoff(S_T(Z)), or 0.5 * (payoff(S_T(Z)) + payoff(S_T(-Z))) with antithetic variates.
    /// </summary>
    private static double[] SimulateSamples(
        double spot, double strike, double rate, double dividendYield, double volatility, double expiry,
        OptionType optionType, int numSamples, NormalGenerator generator, bool antithetic)
    {
        double drift = (rate - dividendYield - 0.5 * volatility * volatility) * expiry;
        double diffusion = volatility * Math.Sqrt(expiry);
        var samples = new double[numSamples];
        for (int i = 0; i < numSamples; i++)
        {
            double z = generator.NextStandardNormal();
            double value = Payoff(spot * Math.Exp(drift + diffusion * z), strike, optionType);
            if (antithetic)
            {
                double mirrored = Payoff(spot * Math.Exp(drift - diffusion * z), strike, optionType);
                value = 0.5 * (value + mirrored);
            }
            samples[i] = value;
        }
        return samples;
    }
}
