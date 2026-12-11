namespace QuantPricing;

/// <summary>
/// European option type. Python uses the strings "call" and "put"; C# uses an enum so
/// that a typo is a compile-time error instead of a runtime <c>ValueError</c> (ADR-017).
/// </summary>
public enum OptionType
{
    /// <summary>Right to buy at the strike: payoff max(S_T - K, 0).</summary>
    Call,

    /// <summary>Right to sell at the strike: payoff max(K - S_T, 0).</summary>
    Put,
}
