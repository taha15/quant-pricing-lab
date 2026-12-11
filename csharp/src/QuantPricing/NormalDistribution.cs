using System;

namespace QuantPricing;

/// <summary>
/// Standard normal distribution: CDF, density, and the error functions they are built on.
/// </summary>
/// <remarks>
/// <para>
/// Why this class exists: Python has <c>math.erf</c>, but .NET's <see cref="Math"/> has no
/// error function. Rather than add a NuGet package (MathNet.Numerics) or copy a table of
/// rational-approximation coefficients that cannot be explained, erf and erfc are computed
/// from two textbook expansions that need no magic constants (ADR-016):
/// </para>
/// <list type="number">
/// <item>Power series, for |x| &lt; 2 (all terms positive, so no cancellation):
/// erf(x) = 2/sqrt(pi) * exp(-x^2) * sum_{n&gt;=0} 2^n x^(2n+1) / (1*3*5*...*(2n+1)).</item>
/// <item>Laplace continued fraction, for x &gt;= 2:
/// erfc(x) = exp(-x^2)/sqrt(pi) * 1 / (x + (1/2) / (x + (2/2) / (x + (3/2) / (x + ...)))).</item>
/// </list>
/// <para>
/// Measured accuracy against CPython's <c>math.erf</c>/<c>math.erfc</c> (Python prototype of
/// the same code, 1 000 points per unit of x): |erf error| &lt;= 1.2e-15 on [0, 3]; relative
/// erfc error &lt;= 1.1e-15 on [2, 3] and &lt;= 3e-14 on [3, 20] (the error of exp(-x^2) grows
/// with x^2); relative error of 1 - erf on [0, 2] &lt;= 1.7e-13 (cancellation as erf nears 1,
/// which is why the switch is at 2 and not later). The unit tests re-check reference points.
/// </para>
/// </remarks>
public static class NormalDistribution
{
    /// <summary>97.5 % quantile of N(0, 1): a 95 % two-sided confidence interval is mean +/- Z95 * SE.</summary>
    public const double Z95 = 1.959963984540054;

    /// <summary>Below this |x| erf uses the power series, from it on erfc uses the continued fraction.</summary>
    public const double SeriesLimit = 2.0;

    /// <summary>
    /// Number of partial fractions evaluated in the continued fraction. Measured: for x &gt;= 2
    /// depths 60 and 80 give the same accuracy (1.1e-15 relative), while starting at x = 1.5
    /// depth 60 is only good to 2e-13; the fraction converges faster as x grows.
    /// </summary>
    public const int ContinuedFractionDepth = 60;

    /// <summary>
    /// The series stops when a term is below this fraction of the running sum, i.e. below
    /// double precision (about 2.2e-16). At |x| = 3 that took 45 terms, so fewer below 2.
    /// </summary>
    private const double SeriesRelativeTolerance = 1e-17;

    /// <summary>Guard on the series length (never reached for |x| &lt; 2).</summary>
    private const int MaxSeriesTerms = 200;

    private static readonly double SqrtTwo = Math.Sqrt(2.0);
    private static readonly double SqrtPi = Math.Sqrt(Math.PI);
    private static readonly double SqrtTwoPi = Math.Sqrt(2.0 * Math.PI);

    /// <summary>
    /// Standard normal CDF N(x) = 0.5 * erfc(-x / sqrt(2)).
    /// </summary>
    /// <remarks>
    /// Same function as Python's 0.5 * (1 + erf(x / sqrt(2))), written with erfc so that the
    /// left tail keeps its relative accuracy (no 1 + (-0.99999...) cancellation).
    /// </remarks>
    public static double Cdf(double x) => 0.5 * Erfc(-x / SqrtTwo);

    /// <summary>Standard normal density phi(x) = exp(-x^2 / 2) / sqrt(2 pi).</summary>
    public static double Pdf(double x) => Math.Exp(-0.5 * x * x) / SqrtTwoPi;

    /// <summary>Error function erf(x) = 2/sqrt(pi) * integral from 0 to x of exp(-t^2) dt.</summary>
    public static double Erf(double x)
    {
        if (double.IsNaN(x))
        {
            return double.NaN;
        }
        if (Math.Abs(x) < SeriesLimit)
        {
            return ErfSeries(x);
        }
        // |x| >= 2: erf is within 4.7e-3 of +/-1; take it from the accurate erfc.
        return x > 0 ? 1.0 - ErfcContinuedFraction(x) : ErfcContinuedFraction(-x) - 1.0;
    }

    /// <summary>Complementary error function erfc(x) = 1 - erf(x).</summary>
    public static double Erfc(double x)
    {
        if (double.IsNaN(x))
        {
            return double.NaN;
        }
        if (Math.Abs(x) < SeriesLimit)
        {
            return 1.0 - ErfSeries(x);
        }
        // erfc(-x) = 2 - erfc(x).
        return x > 0 ? ErfcContinuedFraction(x) : 2.0 - ErfcContinuedFraction(-x);
    }

    /// <summary>
    /// erf(x) = 2/sqrt(pi) * exp(-x^2) * sum_{n&gt;=0} t_n with t_0 = x and
    /// t_n = t_{n-1} * 2 x^2 / (2n + 1). Every term has the sign of x, so the sum has no
    /// cancellation (unlike the alternating Taylor series of erf).
    /// </summary>
    private static double ErfSeries(double x)
    {
        double term = x;
        double sum = x;
        double twoXSquared = 2.0 * x * x;
        for (int n = 1; n <= MaxSeriesTerms; n++)
        {
            if (Math.Abs(term) <= SeriesRelativeTolerance * Math.Abs(sum))
            {
                break;
            }
            term *= twoXSquared / (2 * n + 1);
            sum += term;
        }
        return 2.0 / SqrtPi * Math.Exp(-x * x) * sum;
    }

    /// <summary>
    /// erfc(x) for x &gt;= 2 by the continued fraction, evaluated from the bottom up:
    /// start with tail = 0 at level <see cref="ContinuedFractionDepth"/>, then
    /// tail = (k / 2) / (x + tail) for k = depth, ..., 1, and finally
    /// erfc = exp(-x^2) / sqrt(pi) / (x + tail).
    /// </summary>
    private static double ErfcContinuedFraction(double x)
    {
        double tail = 0.0;
        for (int k = ContinuedFractionDepth; k >= 1; k--)
        {
            tail = (k / 2.0) / (x + tail);
        }
        return Math.Exp(-x * x) / SqrtPi / (x + tail);
    }
}
