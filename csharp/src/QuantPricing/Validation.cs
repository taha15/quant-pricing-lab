using System;

namespace QuantPricing;

/// <summary>
/// Input validation shared by every pricer, done once at the public API boundary
/// (port of <c>check_real_number</c>, <c>validate_market_inputs</c>,
/// <c>validate_volatility</c> and <c>check_time</c> in Python).
/// </summary>
/// <remarks>
/// Error policy (mirror of Python's ADR-006, adapted to .NET, ADR-018):
/// <list type="bullet">
/// <item><see cref="ArgumentOutOfRangeException"/> where Python raises <c>ValueError</c>
/// for a number outside its domain (NaN, infinity, spot &lt;= 0, ...).</item>
/// <item><see cref="ArgumentException"/> for inconsistent inputs (lists of different
/// lengths, unknown enum value, Greeks at the kink).</item>
/// <item><see cref="ArgumentNullException"/> for a null reference.</item>
/// </list>
/// Python's <c>TypeError</c> has no equivalent: the C# compiler rejects a string where a
/// double is expected.
/// </remarks>
internal static class Validation
{
    /// <summary>Throws if <paramref name="value"/> is NaN or infinite.</summary>
    public static void CheckFinite(string name, double value)
    {
        if (!double.IsFinite(value))
        {
            throw new ArgumentOutOfRangeException(name, value, $"{name} must be finite, got {value}");
        }
    }

    /// <summary>A time must be finite and &gt;= 0 (in years).</summary>
    public static void CheckTime(string name, double value)
    {
        CheckFinite(name, value);
        if (value < 0)
        {
            throw new ArgumentOutOfRangeException(name, value, $"{name} must be non-negative (in years), got {value}");
        }
    }

    /// <summary>Throws if a value is not strictly positive (after the finiteness check).</summary>
    public static void CheckStrictlyPositive(string name, double value)
    {
        CheckFinite(name, value);
        if (value <= 0)
        {
            throw new ArgumentOutOfRangeException(name, value, $"{name} must be strictly positive, got {value}");
        }
    }

    /// <summary>
    /// Rejects an <see cref="OptionType"/> value that is not Call or Put
    /// (possible in C# through a cast such as <c>(OptionType)7</c>).
    /// </summary>
    public static void CheckOptionType(OptionType optionType)
    {
        if (optionType != OptionType.Call && optionType != OptionType.Put)
        {
            throw new ArgumentException($"optionType must be Call or Put, got {(int)optionType}", nameof(optionType));
        }
    }

    /// <summary>
    /// Validates every Black-Scholes input except the volatility: all numbers finite,
    /// spot &gt; 0, strike &gt; 0, expiry &gt;= 0, option type Call or Put.
    /// Rates and dividend yields may be negative.
    /// </summary>
    public static void ValidateMarketInputs(
        double spot, double strike, double rate, double dividendYield, double expiry, OptionType optionType)
    {
        CheckStrictlyPositive("spot", spot);
        CheckStrictlyPositive("strike", strike);
        CheckFinite("rate", rate);
        CheckFinite("dividendYield", dividendYield);
        CheckTime("expiry", expiry);
        CheckOptionType(optionType);
    }

    /// <summary>The volatility must be finite and non-negative (zero is allowed).</summary>
    public static void ValidateVolatility(double volatility)
    {
        CheckFinite("volatility", volatility);
        if (volatility < 0)
        {
            throw new ArgumentOutOfRangeException(nameof(volatility), volatility, $"volatility must be non-negative, got {volatility}");
        }
    }
}
