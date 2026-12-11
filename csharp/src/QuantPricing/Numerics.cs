using System;
using System.Collections.Generic;

namespace QuantPricing;

/// <summary>
/// Two numerical building blocks that Python's standard library provides and .NET does not:
/// <c>math.fsum</c> (accurate summation) and <c>math.expm1</c> (exp(x) - 1 for small x).
/// </summary>
internal static class Numerics
{
    /// <summary>Below this |x|, <see cref="Expm1"/> uses its Taylor series.</summary>
    private const double Expm1SeriesLimit = 0.5;

    /// <summary>
    /// Compensated (Neumaier) summation, the C# stand-in for Python's <c>math.fsum</c>.
    /// </summary>
    /// <remarks>
    /// Each addition sum + v loses a rounding error; that error is recovered exactly as
    /// (sum - t) + v (or (v - t) + sum when |v| &gt; |sum|) and accumulated in a separate
    /// compensation term added at the end. The error bound no longer grows with the number of
    /// terms (about 2 ulp of the result instead of n ulp). <c>fsum</c> is exactly rounded;
    /// the difference between the two is far below every tolerance in the tests.
    /// Requires finite inputs (an infinity makes the compensation NaN).
    /// </remarks>
    public static double CompensatedSum(IEnumerable<double> values)
    {
        double sum = 0.0;
        double compensation = 0.0;
        foreach (double value in values)
        {
            double total = sum + value;
            if (Math.Abs(sum) >= Math.Abs(value))
            {
                compensation += (sum - total) + value;
            }
            else
            {
                compensation += (value - total) + sum;
            }
            sum = total;
        }
        return sum + compensation;
    }

    /// <summary>
    /// exp(x) - 1, accurate also for small |x| (port of Python's <c>math.expm1</c>).
    /// </summary>
    /// <remarks>
    /// For |x| &lt; 0.5 the Taylor series x + x^2/2! + x^3/3! + ... is summed until a term is
    /// below double precision (at most about 20 terms). Computing Math.Exp(x) - 1 directly
    /// would lose about log10(1/|x|) digits (all of them when x is below 1e-16). For
    /// |x| &gt;= 0.5 the subtraction loses less than one digit, so Math.Exp(x) - 1 is used.
    /// </remarks>
    public static double Expm1(double x)
    {
        if (Math.Abs(x) >= Expm1SeriesLimit)
        {
            return Math.Exp(x) - 1.0;
        }
        double term = x;
        double sum = x;
        for (int k = 2; k <= 40; k++)
        {
            term *= x / k;
            sum += term;
            if (Math.Abs(term) <= 1e-17 * Math.Abs(sum))
            {
                break;
            }
        }
        return sum;
    }
}
