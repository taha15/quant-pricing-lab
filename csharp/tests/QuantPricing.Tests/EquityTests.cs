using System;
using System.Linq;

namespace QuantPricing.Tests;

/// <summary>
/// Normal distribution building blocks. References: CPython 3.12 <c>math.erf</c> and
/// <c>math.erfc</c> (an independent implementation), evaluated once and pasted here with all
/// their digits. N(x) references are 0.5 * math.erfc(-x / sqrt(2)): <c>statistics.NormalDist</c>
/// was rejected as a reference because it computes 0.5 * (1 + erf), which loses relative
/// accuracy in the left tail (7 digits at x = -6).
/// </summary>
internal static class NormalDistributionTests
{
    // (x, erf(x), erfc(x)) from CPython math.erf / math.erfc.
    private static readonly (double X, double Erf, double Erfc)[] ErfReferences =
    {
        (0.1, 0.1124629160182849, 0.8875370839817152),
        (0.5, 0.5204998778130465, 0.4795001221869535),
        (1.0, 0.8427007929497149, 0.15729920705028513),
        (1.5, 0.9661051464753108, 0.033894853524689274),
        (2.0, 0.9953222650189527, 0.004677734981047265),
        (2.5, 0.999593047982555, 0.0004069520174449589),
        (2.9, 0.9999589021219005, 4.109787809945886e-05),
        (3.0, 0.9999779095030014, 2.2090496998585438e-05),
        (3.5, 0.9999992569016276, 7.430983723414128e-07),
        (5.0, 0.9999999999984626, 1.5374597944280351e-12),
        (-0.7, -0.6778011938374184, 1.6778011938374184),
        (-2.2, -0.9981371537020182, 1.998137153702018),
        (-4.0, -0.9999999845827421, 1.999999984582742),
    };

    // (x, N(x)) = 0.5 * math.erfc(-x / math.sqrt(2)) in CPython.
    private static readonly (double X, double Cdf)[] CdfReferences =
    {
        (-6.0, 9.865876450377012e-10),
        (-3.0, 0.0013498980316300957),
        (-1.0, 0.15865525393145707),
        (0.15, 0.5596176923702425),
        (0.35, 0.636830651175619),
        (2.0, 0.9772498680518208),
    };

    public static void Register(TestRunner runner)
    {
        runner.Add("normal/erf_matches_cpython", () =>
        {
            foreach ((double x, double erf, _) in ErfReferences)
            {
                Check.Close(NormalDistribution.Erf(x), erf, 2e-15, $"erf({x})");
            }
        });
        runner.Add("normal/erfc_relative_accuracy_matches_cpython", () =>
        {
            foreach ((double x, _, double erfc) in ErfReferences)
            {
                // Continued fraction (x >= 2): near full precision. Series (|x| < 2): erfc = 1 - erf
                // loses relative accuracy as erf nears 1 (measured bound 1.7e-13 on [0, 2]).
                double tolerance = x >= NormalDistribution.SeriesLimit ? 1e-14 : 5e-13;
                Check.RelativeClose(NormalDistribution.Erfc(x), erfc, tolerance, $"erfc({x})");
            }
        });
        runner.Add("normal/cdf_matches_cpython", () =>
        {
            foreach ((double x, double cdf) in CdfReferences)
            {
                Check.RelativeClose(NormalDistribution.Cdf(x), cdf, 5e-13, $"N({x})");
            }
        });
        runner.Add("normal/cdf_symmetry_and_limits", () =>
        {
            Check.Equal(NormalDistribution.Cdf(0.0), 0.5, "N(0)");
            for (double x = -8.0; x <= 8.0; x += 0.25)
            {
                Check.Close(NormalDistribution.Cdf(x) + NormalDistribution.Cdf(-x), 1.0, 1e-15, $"N({x}) + N(-x)");
            }
            Check.Equal(NormalDistribution.Cdf(double.NegativeInfinity), 0.0, "N(-inf)");
            Check.Equal(NormalDistribution.Cdf(double.PositiveInfinity), 1.0, "N(+inf)");
            Check.True(double.IsNaN(NormalDistribution.Cdf(double.NaN)), "N(NaN) must be NaN");
        });
        runner.Add("normal/erf_is_continuous_at_series_limit", () =>
        {
            // The two methods must agree where they meet (x = 2), up to the series' rounding.
            double below = NormalDistribution.Erfc(Math.BitDecrement(NormalDistribution.SeriesLimit));
            double above = NormalDistribution.Erfc(NormalDistribution.SeriesLimit);
            Check.RelativeClose(below, above, 5e-13, "erfc on both sides of x = 2");
        });
        runner.Add("normal/pdf_at_zero_and_z95", () =>
        {
            Check.Close(NormalDistribution.Pdf(0.0), 1.0 / Math.Sqrt(2.0 * Math.PI), 1e-17, "phi(0)");
            // statistics.NormalDist().inv_cdf(0.975) = 1.9599639845400536.
            Check.Close(NormalDistribution.Z95, 1.9599639845400536, 1e-15, "Z95");
            Check.Close(NormalDistribution.Cdf(NormalDistribution.Z95), 0.975, 1e-15, "N(Z95)");
        });
        runner.Add("numerics/expm1_and_compensated_sum", () =>
        {
            // Invariants: expm1(x) ~ x + x^2/2 for tiny x; exp(x) - 1 at larger x.
            Check.RelativeClose(Numerics.Expm1(1e-10), 1e-10 + 0.5e-20, 1e-15, "expm1(1e-10)");
            Check.RelativeClose(Numerics.Expm1(-0.3), Math.Exp(-0.3) - 1.0, 1e-14, "expm1(-0.3)");
            Check.RelativeClose(Numerics.Expm1(2.0), Math.Exp(2.0) - 1.0, 1e-15, "expm1(2)");
            // 1 + 1e-16 * 10 + (-1): naive summation loses the small terms, the compensated sum keeps them.
            double[] values = new[] { 1.0 }.Concat(Enumerable.Repeat(1e-16, 10)).Append(-1.0).ToArray();
            Check.Close(Numerics.CompensatedSum(values), 1e-15, 1e-30, "compensated sum");
        });
    }
}

/// <summary>Black-Scholes price: references, invariants and input validation.</summary>
internal static class BlackScholesTests
{
    public static void Register(TestRunner runner)
    {
        runner.Add("black_scholes/atm_reference", () =>
        {
            // Closed form evaluated independently (see tests/shared/black_scholes_cases.json).
            Check.RelativeClose(BlackScholes.Price(100, 100, 0.05, 0, 0.2, 1, OptionType.Call), 10.45058357, 1e-8);
            Check.RelativeClose(BlackScholes.Price(100, 100, 0.05, 0, 0.2, 1, OptionType.Put), 5.573526022, 1e-8);
        });
        runner.Add("black_scholes/put_call_parity", () =>
        {
            foreach (double spot in new[] { 50.0, 90.0, 100.0, 130.0 })
            foreach (double vol in new[] { 0.05, 0.2, 0.8 })
            foreach (double rate in new[] { -0.01, 0.03 })
            {
                double call = BlackScholes.Price(spot, 100, rate, 0.02, vol, 1.5, OptionType.Call);
                double put = BlackScholes.Price(spot, 100, rate, 0.02, vol, 1.5, OptionType.Put);
                double forward = spot * Math.Exp(-0.02 * 1.5) - 100 * Math.Exp(-rate * 1.5);
                Check.Close(call - put, forward, 1e-12, $"parity S={spot} vol={vol} r={rate}");
            }
        });
        runner.Add("black_scholes/bounds_and_monotonic_in_volatility", () =>
        {
            double previous = 0.0;
            foreach (double vol in new[] { 0.01, 0.1, 0.2, 0.5, 1.0, 2.0 })
            {
                double call = BlackScholes.Price(100, 110, 0.03, 0.01, vol, 2, OptionType.Call);
                Check.True(call > previous, $"call must increase with volatility at {vol}");
                Check.True(call <= 100 * Math.Exp(-0.01 * 2), "call <= S e^{-qT}");
                previous = call;
            }
        });
        runner.Add("black_scholes/deterministic_cases", () =>
        {
            Check.Equal(BlackScholes.Price(110, 100, 0.05, 0.02, 0.2, 0.0, OptionType.Call), 10.0, "expiry 0");
            Check.Close(BlackScholes.Price(100, 100, 0.05, 0.0, 0.0, 1.0, OptionType.Call),
                100 - 100 * Math.Exp(-0.05), 1e-12, "zero volatility");
            // Continuity: a tiny volatility gives almost the deterministic price.
            Check.Close(BlackScholes.Price(100, 100, 0.05, 0.0, 1e-8, 1.0, OptionType.Call),
                100 - 100 * Math.Exp(-0.05), 1e-9, "small volatility");
        });
        runner.Add("black_scholes/invalid_inputs_throw", () =>
        {
            Check.Throws<ArgumentOutOfRangeException>(() => BlackScholes.Price(0, 100, 0.05, 0, 0.2, 1, OptionType.Call), "spot 0");
            Check.Throws<ArgumentOutOfRangeException>(() => BlackScholes.Price(100, -1, 0.05, 0, 0.2, 1, OptionType.Call), "strike < 0");
            Check.Throws<ArgumentOutOfRangeException>(() => BlackScholes.Price(100, 100, double.NaN, 0, 0.2, 1, OptionType.Call), "NaN rate");
            Check.Throws<ArgumentOutOfRangeException>(() => BlackScholes.Price(100, 100, 0.05, 0, -0.2, 1, OptionType.Call), "vol < 0");
            Check.Throws<ArgumentOutOfRangeException>(() => BlackScholes.Price(100, 100, 0.05, 0, 0.2, -1, OptionType.Call), "expiry < 0");
            Check.Throws<ArgumentOutOfRangeException>(() => BlackScholes.Price(100, 100, 0.05, 0, double.PositiveInfinity, 1, OptionType.Call), "infinite vol");
            Check.Throws<ArgumentException>(() => BlackScholes.Price(100, 100, 0.05, 0, 0.2, 1, (OptionType)7), "undefined enum");
        });
    }
}

/// <summary>Greeks: references, central finite differences of the price, relations, kink.</summary>
internal static class GreeksTests
{
    private delegate double Function(double s, double k, double r, double q, double v, double t, OptionType o);

    public static void Register(TestRunner runner)
    {
        runner.Add("greeks/atm_reference", () =>
        {
            Check.RelativeClose(Greeks.Delta(100, 100, 0.05, 0, 0.2, 1, OptionType.Call), 0.6368306512, 1e-8);
            Check.RelativeClose(Greeks.Gamma(100, 100, 0.05, 0, 0.2, 1, OptionType.Call), 0.01876201734, 1e-8);
            Check.RelativeClose(Greeks.Vega(100, 100, 0.05, 0, 0.2, 1, OptionType.Call), 37.52403469, 1e-8);
            Check.RelativeClose(Greeks.Theta(100, 100, 0.05, 0, 0.2, 1, OptionType.Call), -6.414027546, 1e-8);
            Check.RelativeClose(Greeks.Rho(100, 100, 0.05, 0, 0.2, 1, OptionType.Call), 53.23248155, 1e-8);
        });
        runner.Add("greeks/match_central_finite_differences", () =>
        {
            const double s = 95, k = 100, r = 0.04, q = 0.015, v = 0.25, t = 0.75;
            foreach (OptionType o in new[] { OptionType.Call, OptionType.Put })
            {
                double P(double ss, double rr, double vv, double tt) => BlackScholes.Price(ss, k, rr, q, vv, tt, o);
                double h = 1e-4;
                Check.Close(Greeks.Delta(s, k, r, q, v, t, o), (P(s + h, r, v, t) - P(s - h, r, v, t)) / (2 * h), 1e-7, $"delta {o}");
                double hs = 1e-2;
                Check.Close(Greeks.Gamma(s, k, r, q, v, t, o), (P(s + hs, r, v, t) - 2 * P(s, r, v, t) + P(s - hs, r, v, t)) / (hs * hs), 1e-6, $"gamma {o}");
                Check.Close(Greeks.Vega(s, k, r, q, v, t, o), (P(s, r, v + h, t) - P(s, r, v - h, t)) / (2 * h), 1e-6, $"vega {o}");
                Check.Close(Greeks.Rho(s, k, r, q, v, t, o), (P(s, r + h, v, t) - P(s, r - h, v, t)) / (2 * h), 1e-6, $"rho {o}");
                // theta = dV/dt = -dV/dT.
                Check.Close(Greeks.Theta(s, k, r, q, v, t, o), -(P(s, r, v, t + h) - P(s, r, v, t - h)) / (2 * h), 1e-6, $"theta {o}");
            }
        });
        runner.Add("greeks/call_put_relations", () =>
        {
            const double s = 105, k = 100, r = 0.03, q = 0.01, v = 0.3, t = 2;
            Check.Close(Greeks.Delta(s, k, r, q, v, t, OptionType.Call) - Greeks.Delta(s, k, r, q, v, t, OptionType.Put),
                Math.Exp(-q * t), 1e-14, "delta parity");
            Check.Close(Greeks.Gamma(s, k, r, q, v, t, OptionType.Call), Greeks.Gamma(s, k, r, q, v, t, OptionType.Put), 1e-15, "gamma");
            Check.Close(Greeks.Vega(s, k, r, q, v, t, OptionType.Call), Greeks.Vega(s, k, r, q, v, t, OptionType.Put), 1e-12, "vega");
        });
        runner.Add("greeks/deterministic_and_kink", () =>
        {
            Check.Equal(Greeks.Delta(110, 100, 0.05, 0.02, 0.2, 0.0, OptionType.Call), 1.0, "delta ITM at expiry");
            Check.Equal(Greeks.Gamma(110, 100, 0.05, 0.02, 0.2, 0.0, OptionType.Put), 0.0, "gamma OTM at expiry");
            Check.Throws<ArgumentException>(() => Greeks.Delta(100, 100, 0.05, 0.0, 0.2, 0.0, OptionType.Call), "kink S == K at expiry");
            Check.Throws<ArgumentException>(() => Greeks.Vega(100, 100, 0.0, 0.0, 0.0, 1.0, OptionType.Put), "kink at zero volatility");
            Check.Throws<ArgumentOutOfRangeException>(() => Greeks.Rho(-1, 100, 0.05, 0.0, 0.2, 1.0, OptionType.Put), "spot < 0");
        });
    }
}

/// <summary>Implied volatility: round trips, bounds and failures.</summary>
internal static class ImpliedVolTests
{
    public static void Register(TestRunner runner)
    {
        runner.Add("implied_vol/round_trip", () =>
        {
            foreach (OptionType o in new[] { OptionType.Call, OptionType.Put })
            // Strikes and volatilities keep a visible time value: deep in the money at a very low
            // volatility the price rounds to the lower bound and no implied volatility exists.
            foreach (double strike in new[] { 80.0, 100.0, 125.0 })
            foreach (double vol in new[] { 0.1, 0.2, 0.6, 1.5 })
            {
                double price = BlackScholes.Price(100, strike, 0.03, 0.01, vol, 1.0, o);
                double implied = ImpliedVol.ImpliedVolatility(price, 100, strike, 0.03, 0.01, 1.0, o);
                // A price-space check: the solver tolerance is on sigma, the price must match closely.
                Check.Close(BlackScholes.Price(100, strike, 0.03, 0.01, implied, 1.0, o), price, 1e-9 * Math.Max(1.0, price), $"{o} K={strike} vol={vol}");
            }
        });
        runner.Add("implied_vol/textbook_prices_and_poor_guess", () =>
        {
            double atm = BlackScholes.Price(100, 100, 0.05, 0, 0.2, 1, OptionType.Call);
            Check.Close(ImpliedVol.ImpliedVolatility(atm, 100, 100, 0.05, 0, 1, OptionType.Call), 0.2, 1e-10, "ATM call");
            Check.Close(ImpliedVol.ImpliedVolatility(atm, 100, 100, 0.05, 0, 1, OptionType.Call, initialGuess: 5.0), 0.2, 1e-10, "guess 500 %");
        });
        runner.Add("implied_vol/invalid_inputs_and_failures", () =>
        {
            (double lower, double upper) = ImpliedVol.ArbitrageBounds(100, 100, 0.05, 0, 1, OptionType.Call);
            Check.Close(lower, 100 - 100 * Math.Exp(-0.05), 1e-12, "lower bound");
            Check.Equal(upper, 100.0, "upper bound");
            Check.Throws<ArgumentOutOfRangeException>(() => ImpliedVol.ImpliedVolatility(lower, 100, 100, 0.05, 0, 1, OptionType.Call), "at lower bound");
            Check.Throws<ArgumentOutOfRangeException>(() => ImpliedVol.ImpliedVolatility(upper, 100, 100, 0.05, 0, 1, OptionType.Call), "at upper bound");
            Check.Throws<ArgumentOutOfRangeException>(() => ImpliedVol.ImpliedVolatility(5, 100, 100, 0.05, 0, 0, OptionType.Call), "expiry 0");
            Check.Throws<ArgumentOutOfRangeException>(() => ImpliedVol.ImpliedVolatility(10, 100, 100, 0.05, 0, 1, OptionType.Call, maxIterations: 0), "maxIterations 0");
            Check.Throws<ImpliedVolatilityException>(
                () => ImpliedVol.ImpliedVolatility(10.45, 100, 100, 0.05, 0, 1, OptionType.Call, volatilityTolerance: 1e-300, maxIterations: 2),
                "no convergence in 2 iterations");
            // Same case as Python: ATM call, r = q = 0, T = 1e-6 years. A price of 99 (upper bound
            // 100) needs sigma sqrt(T) of about 5.15, i.e. sigma about 5150, above the 1000 limit.
            Check.Throws<ImpliedVolatilityException>(
                () => ImpliedVol.ImpliedVolatility(99.0, 100, 100, 0.0, 0.0, 1e-6, OptionType.Call), "above search limit");
        });
    }
}

/// <summary>Monte Carlo: statistical agreement with Black-Scholes, reproducibility, error scaling.</summary>
internal static class MonteCarloTests
{
    public static void Register(TestRunner runner)
    {
        runner.Add("monte_carlo/within_four_standard_errors", () =>
        {
            foreach (bool antithetic in new[] { false, true })
            foreach (OptionType o in new[] { OptionType.Call, OptionType.Put })
            {
                MonteCarloResult result = MonteCarlo.MonteCarloPrice(100, 105, 0.03, 0.01, 0.25, 1.5, o, numPaths: 50_000, seed: 11, antithetic: antithetic);
                double reference = BlackScholes.Price(100, 105, 0.03, 0.01, 0.25, 1.5, o);
                Check.Close(result.Price, reference, 4 * result.StandardError, $"{o} antithetic={antithetic}");
            }
        });
        runner.Add("monte_carlo/result_fields", () =>
        {
            MonteCarloResult r = MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 1000, seed: 3, antithetic: true);
            Check.Equal(r.NumPaths, 1000, "NumPaths");
            Check.Equal(r.NumSamples, 500, "NumSamples");
            Check.True(r.Antithetic, "Antithetic");
            Check.Close(r.ConfidenceInterval.Lower, r.Price - NormalDistribution.Z95 * r.StandardError, 1e-14, "CI lower");
            Check.Close(r.ConfidenceInterval.Upper, r.Price + NormalDistribution.Z95 * r.StandardError, 1e-14, "CI upper");
        });
        runner.Add("monte_carlo/same_seed_same_result_other_seed_differs", () =>
        {
            MonteCarloResult a = MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 2000, seed: 42);
            MonteCarloResult b = MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 2000, seed: 42);
            MonteCarloResult c = MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 2000, seed: 43);
            Check.Equal(a, b, "same seed");
            Check.True(a.Price != c.Price, "different seeds must give different prices");
        });
        runner.Add("monte_carlo/standard_error_scales_like_one_over_sqrt_n", () =>
        {
            double se1 = MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 20_000, seed: 5).StandardError;
            double se4 = MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 80_000, seed: 5).StandardError;
            // 4x the paths: ratio 2 in expectation; the sample standard deviation varies by about 1 % here.
            Check.Close(se1 / se4, 2.0, 0.1, "SE ratio");
        });
        runner.Add("monte_carlo/antithetic_reduces_standard_error_atm_call", () =>
        {
            double plain = MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 100_000, seed: 42).StandardError;
            double anti = MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 100_000, seed: 42, antithetic: true).StandardError;
            Check.True(anti < plain, $"antithetic SE {anti} must be below plain SE {plain} at equal payoff evaluations");
        });
        runner.Add("monte_carlo/normal_generator_moments", () =>
        {
            var generator = new NormalGenerator(2024);
            const int n = 200_000;
            double[] draws = Enumerable.Range(0, n).Select(_ => generator.NextStandardNormal()).ToArray();
            (double mean, double standardError) = MonteCarlo.MeanAndStandardError(draws);
            Check.Close(mean, 0.0, 4.0 / Math.Sqrt(n), "mean of N(0,1) draws");
            double sampleStd = standardError * Math.Sqrt(n);
            // Var of the sample variance of N(0,1) is 2/(n-1): 4 SE of the std is about 4 * sqrt(1/(2n)).
            Check.Close(sampleStd, 1.0, 4.0 * Math.Sqrt(0.5 / n), "std of N(0,1) draws");
        });
        runner.Add("monte_carlo/deterministic_case_and_convergence_study", () =>
        {
            MonteCarloResult r = MonteCarlo.MonteCarloPrice(90, 100, 0.05, 0.02, 0.2, 0.0, OptionType.Put, numPaths: 10, seed: 1);
            Check.Equal(r.Price, 10.0, "expiry 0 price");
            Check.Equal(r.StandardError, 0.0, "expiry 0 SE");
            var rows = MonteCarlo.ConvergenceStudy(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, new[] { 1_000, 4_000, 16_000 }, seed: 9);
            Check.Equal(rows.Count, 3, "rows");
            Check.True(rows[2].StandardError < rows[0].StandardError, "SE falls as N grows");
            foreach (ConvergenceRow row in rows)
            {
                Check.Close(row.Error, row.Price - row.BlackScholesPrice, 1e-15, "error field");
            }
        });
        runner.Add("monte_carlo/invalid_settings_throw", () =>
        {
            Check.Throws<ArgumentOutOfRangeException>(() => MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 1, seed: 1), "1 path");
            Check.Throws<ArgumentOutOfRangeException>(() => MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 7, seed: 1, antithetic: true), "odd antithetic");
            Check.Throws<ArgumentOutOfRangeException>(() => MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: 2, seed: 1, antithetic: true), "2 antithetic");
            Check.Throws<ArgumentOutOfRangeException>(() => MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 0, OptionType.Call, numPaths: 1, seed: 1), "settings checked in deterministic case");
            Check.Throws<ArgumentException>(() => MonteCarlo.ConvergenceStudy(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, Array.Empty<int>(), seed: 1), "empty path counts");
        });
    }
}
