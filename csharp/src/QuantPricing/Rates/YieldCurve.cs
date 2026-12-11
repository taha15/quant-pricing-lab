using System;
using System.Collections.Generic;
using System.Linq;

namespace QuantPricing;

/// <summary>
/// Discount curve with log-linear interpolation on discount factors and flat-forward
/// extrapolation (port of <c>python/quant_pricing/yield_curve.py</c>, ADR-013).
/// </summary>
/// <remarks>
/// A pillar (0, DF = 1) is always added. Between pillars t_i &lt; t &lt; t_{i+1},
/// ln DF(t) is linear in t, i.e. the instantaneous forward rate is constant on each segment,
/// equal to ln(DF(t_i) / DF(t_{i+1})) / (t_{i+1} - t_i). After the last pillar the last
/// segment's forward is kept. Times in years (no calendar, no day count), zero rates
/// continuously compounded, forward rates simply compounded.
/// The object is immutable: the input arrays are copied and never exposed for writing.
/// </remarks>
public sealed class YieldCurve
{
    // Pillar times with 0 prepended, and ln DF at each of them (ln 1 = 0 at time 0).
    private readonly double[] _times;
    private readonly double[] _logDiscountFactors;

    /// <summary>Builds a curve from pillar maturities and their discount factors.</summary>
    /// <param name="tenors">Pillar maturities in years, strictly increasing, all &gt; 0.</param>
    /// <param name="discountFactors">DF at each tenor, all &gt; 0 (need not be decreasing: negative rates are allowed).</param>
    /// <exception cref="ArgumentNullException">An argument is null.</exception>
    /// <exception cref="ArgumentException">Empty or mismatched lists, tenor &lt;= 0, tenors not increasing, DF &lt;= 0, NaN or infinity.</exception>
    public YieldCurve(IReadOnlyList<double> tenors, IReadOnlyList<double> discountFactors)
    {
        double[] tenorArray = CopyFinite(nameof(tenors), tenors);
        double[] dfArray = CopyFinite(nameof(discountFactors), discountFactors);
        if (tenorArray.Length != dfArray.Length)
        {
            throw new ArgumentException(
                $"tenors and discountFactors must have the same length, got {tenorArray.Length} and {dfArray.Length}");
        }
        if (tenorArray[0] <= 0)
        {
            throw new ArgumentOutOfRangeException(nameof(tenors), tenorArray[0], $"tenors must be strictly positive, got {tenorArray[0]}");
        }
        for (int i = 1; i < tenorArray.Length; i++)
        {
            if (tenorArray[i] <= tenorArray[i - 1])
            {
                throw new ArgumentException(
                    $"tenors must be strictly increasing, got {tenorArray[i - 1]} then {tenorArray[i]}", nameof(tenors));
            }
        }
        foreach (double value in dfArray)
        {
            if (value <= 0)
            {
                throw new ArgumentOutOfRangeException(nameof(discountFactors), value, $"discount factors must be strictly positive, got {value}");
            }
        }

        _times = new double[tenorArray.Length + 1];
        _logDiscountFactors = new double[tenorArray.Length + 1];
        for (int i = 0; i < tenorArray.Length; i++)
        {
            _times[i + 1] = tenorArray[i];
            _logDiscountFactors[i + 1] = Math.Log(dfArray[i]);
        }
        Tenors = Array.AsReadOnly(tenorArray);
        DiscountFactors = Array.AsReadOnly(dfArray);
    }

    /// <summary>Pillar maturities in years (read-only copy of the input).</summary>
    public IReadOnlyList<double> Tenors { get; }

    /// <summary>Discount factors at the pillars (read-only copy of the input).</summary>
    public IReadOnlyList<double> DiscountFactors { get; }

    /// <summary>
    /// Builds a curve from continuously compounded zero rates: DF(T_i) = exp(-z_i T_i).
    /// Zero rates may be negative.
    /// </summary>
    /// <exception cref="ArgumentException">Same rules as the constructor.</exception>
    public static YieldCurve FromZeroRates(IReadOnlyList<double> tenors, IReadOnlyList<double> zeroRates)
    {
        double[] tenorArray = CopyFinite(nameof(tenors), tenors);
        double[] rateArray = CopyFinite(nameof(zeroRates), zeroRates);
        if (tenorArray.Length != rateArray.Length)
        {
            throw new ArgumentException(
                $"tenors and zeroRates must have the same length, got {tenorArray.Length} and {rateArray.Length}");
        }
        double[] dfs = tenorArray.Select((tenor, i) => Math.Exp(-rateArray[i] * tenor)).ToArray();
        return new YieldCurve(tenorArray, dfs);
    }

    /// <summary>DF(t), today's value of 1 paid at time t (years, t &gt;= 0). DF(0) = 1.</summary>
    /// <exception cref="ArgumentOutOfRangeException">t &lt; 0, NaN or infinite.</exception>
    public double DiscountFactor(double t)
    {
        Validation.CheckTime(nameof(t), t);
        return Math.Exp(LogDiscountFactor(t));
    }

    /// <summary>
    /// Continuously compounded zero rate z(t) = -ln DF(t) / t. At t = 0 (0/0) the limit,
    /// the forward rate of the first segment, is returned.
    /// </summary>
    /// <exception cref="ArgumentOutOfRangeException">t &lt; 0, NaN or infinite.</exception>
    public double ZeroRate(double t)
    {
        Validation.CheckTime(nameof(t), t);
        if (t == 0.0)
        {
            return SegmentForward(0);
        }
        return -LogDiscountFactor(t) / t;
    }

    /// <summary>
    /// Simply compounded forward rate over [start, end]: F = (DF(start) / DF(end) - 1) / (end - start).
    /// </summary>
    /// <exception cref="ArgumentException">start &lt; 0, or end &lt;= start.</exception>
    public double ForwardRate(double start, double end)
    {
        Validation.CheckTime(nameof(start), start);
        Validation.CheckTime(nameof(end), end);
        if (end <= start)
        {
            throw new ArgumentException($"end must be greater than start, got start={start}, end={end}");
        }
        return (DiscountFactor(start) / DiscountFactor(end) - 1.0) / (end - start);
    }

    /// <summary>
    /// Instantaneous forward f(0, t) = -d ln DF / dt, piecewise constant. At a pillar the value
    /// of the segment on the right is returned (the last segment's at and after the last pillar).
    /// </summary>
    /// <exception cref="ArgumentOutOfRangeException">t &lt; 0, NaN or infinite.</exception>
    public double InstantaneousForwardRate(double t)
    {
        Validation.CheckTime(nameof(t), t);
        return SegmentForward(Segment(t));
    }

    /// <inheritdoc/>
    public override string ToString()
        => $"YieldCurve(tenors=[{string.Join(", ", Tenors)}], discountFactors=[{string.Join(", ", DiscountFactors)}])";

    /// <summary>
    /// Index i of the segment [times[i], times[i+1]] used for maturity t: the last pillar
    /// time &lt;= t (Python's bisect_right(times, t) - 1), capped at the last segment for
    /// extrapolation. <see cref="Array.BinarySearch(Array, object)"/> returns the index when t is a
    /// pillar, else the bitwise complement of the index of the first larger pillar.
    /// </summary>
    private int Segment(double t)
    {
        int lastSegment = _times.Length - 2;
        int found = Array.BinarySearch(_times, t);
        int index = found >= 0 ? found : ~found - 1;
        return Math.Min(index, lastSegment);
    }

    /// <summary>Constant instantaneous forward rate on segment <paramref name="index"/>.</summary>
    private double SegmentForward(int index)
        => (_logDiscountFactors[index] - _logDiscountFactors[index + 1]) / (_times[index + 1] - _times[index]);

    /// <summary>ln DF(t): linear in t on each segment, extended linearly after the last pillar.</summary>
    private double LogDiscountFactor(double t)
    {
        int index = Segment(t);
        return _logDiscountFactors[index] - SegmentForward(index) * (t - _times[index]);
    }

    /// <summary>Checks a non-null, non-empty list of finite numbers and returns a private copy.</summary>
    private static double[] CopyFinite(string name, IReadOnlyList<double> values)
    {
        ArgumentNullException.ThrowIfNull(values, name);
        if (values.Count == 0)
        {
            throw new ArgumentException($"{name} must not be empty", name);
        }
        double[] copy = values.ToArray();
        for (int i = 0; i < copy.Length; i++)
        {
            Validation.CheckFinite($"{name}[{i}]", copy[i]);
        }
        return copy;
    }
}
