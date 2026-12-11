using System;

namespace QuantPricing;

/// <summary>
/// Seeded generator of independent standard normal draws, by the Box-Muller transform on a
/// private <see cref="Random"/> (ADR-020).
/// </summary>
/// <remarks>
/// <para>
/// Box-Muller: if U1, U2 are independent uniforms on (0, 1], then with
/// R = sqrt(-2 ln U1) and angle = 2 pi U2, the numbers R cos(angle) and R sin(angle) are two
/// independent N(0, 1) draws. The first is returned, the second is kept and returned by the
/// next call, so every uniform pair gives two normals.
/// </para>
/// <para>
/// Why not Python's algorithm: Python's <c>random.normalvariate</c> uses the
/// Kinderman-Monahan ratio-of-uniforms method on a Mersenne Twister; .NET's
/// <see cref="Random"/> is a different generator anyway, so the draws could not match even
/// with the same algorithm. Seeds are therefore not portable between the two languages and
/// Monte Carlo cross-validation is statistical (ADR-011). .NET 10 has no built-in normal
/// sampler on <see cref="Random"/>; Box-Muller is the simplest exact method to explain.
/// </para>
/// <para>
/// <c>new Random(seed)</c> with an explicit seed uses .NET's documented legacy
/// seeded algorithm, so a given seed gives the same stream on every run and machine.
/// </para>
/// </remarks>
public sealed class NormalGenerator
{
    private readonly Random _uniform;
    private double _spare;
    private bool _hasSpare;

    /// <summary>Creates a generator whose sequence is fixed by <paramref name="seed"/>.</summary>
    public NormalGenerator(int seed)
    {
        _uniform = new Random(seed);
    }

    /// <summary>Returns the next standard normal draw.</summary>
    public double NextStandardNormal()
    {
        if (_hasSpare)
        {
            _hasSpare = false;
            return _spare;
        }
        // NextDouble() is in [0, 1); 1 - NextDouble() is in (0, 1], so the log is finite.
        double u1 = 1.0 - _uniform.NextDouble();
        double u2 = _uniform.NextDouble();
        double radius = Math.Sqrt(-2.0 * Math.Log(u1));
        double angle = 2.0 * Math.PI * u2;
        _spare = radius * Math.Sin(angle);
        _hasSpare = true;
        return radius * Math.Cos(angle);
    }
}
