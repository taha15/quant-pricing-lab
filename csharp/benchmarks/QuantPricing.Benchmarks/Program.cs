using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Runtime.InteropServices;

namespace QuantPricing.Benchmarks;

/// <summary>
/// Wall-clock benchmarks of the C# library, with the same workloads, repeat count and
/// statistics as scripts/benchmark_python.py (protocol in docs/benchmarks.md):
/// each workload runs <see cref="WarmUpRuns"/> times untimed (so that the tiered JIT has
/// recompiled the hot methods with full optimisations), then <see cref="Repeats"/> timed
/// times; the median and the minimum are reported.
/// </summary>
internal static class Program
{
    private const int WarmUpRuns = 3;
    private const int Repeats = 7;
    private const int BlackScholesPricings = 100_000;
    private const int MonteCarloPaths = 200_000;
    private const int JamshidianPricings = 1_000;

    private static int Main()
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        Console.WriteLine($"Runtime: {RuntimeInformation.FrameworkDescription}, {RuntimeInformation.OSDescription}, "
                          + $"{Environment.ProcessorCount} logical CPUs, Release build: {!IsDebugBuild()}");
        Console.WriteLine($"Repeats: {Repeats} timed runs after {WarmUpRuns} warm-up runs; times in milliseconds");
        Console.WriteLine();
        Console.WriteLine("| Workload | Median (ms) | Min (ms) | Per unit (median) | Checksum |");
        Console.WriteLine("|---|---|---|---|---|");

        Report($"Black-Scholes price x {BlackScholesPricings:N0}", BlackScholesPricings, "pricing", BlackScholesLoop);
        Report($"Monte Carlo {MonteCarloPaths:N0} paths, plain", MonteCarloPaths, "path",
            () => MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: MonteCarloPaths, seed: 42).Price);
        Report($"Monte Carlo {MonteCarloPaths:N0} paths, antithetic", MonteCarloPaths, "path",
            () => MonteCarlo.MonteCarloPrice(100, 100, 0.05, 0, 0.2, 1, OptionType.Call, numPaths: MonteCarloPaths, seed: 42, antithetic: true).Price);
        Report($"Hull-White Jamshidian 5y x 5y x {JamshidianPricings:N0}", JamshidianPricings, "pricing", JamshidianLoop);
        return 0;
    }

    /// <summary>
    /// 100 000 calls with strikes cycling over 50..149, so the work cannot be hoisted out of the
    /// loop; the prices are summed and the sum printed (checksum), so the calls cannot be removed.
    /// </summary>
    private static double BlackScholesLoop()
    {
        double sum = 0.0;
        for (int i = 0; i < BlackScholesPricings; i++)
        {
            sum += BlackScholes.Price(100.0, 50.0 + i % 100, 0.05, 0.01, 0.2, 1.0, OptionType.Call);
        }
        return sum;
    }

    private static double JamshidianLoop()
    {
        YieldCurve curve = YieldCurve.FromZeroRates(
            new[] { 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0 },
            new[] { 0.030, 0.031, 0.033, 0.034, 0.036, 0.037, 0.038, 0.039, 0.0395, 0.040 });
        var model = new HullWhiteModel(curve, 0.05, 0.01);
        double sum = 0.0;
        for (int i = 0; i < JamshidianPricings; i++)
        {
            sum += HullWhite.JamshidianSwaptionPrice(model, 5.0, 5.0, 0.04, SwaptionType.Payer, 2);
        }
        return sum;
    }

    private static void Report(string name, int units, string unitName, Func<double> workload)
    {
        double checksum = 0.0;
        for (int run = 0; run < WarmUpRuns; run++)
        {
            checksum = workload(); // warm-up: JIT compilation (tier 0 then tier 1), first-call costs
        }
        var timesMs = new List<double>();
        for (int run = 0; run < Repeats; run++)
        {
            var stopwatch = Stopwatch.StartNew();
            checksum = workload();
            stopwatch.Stop();
            timesMs.Add(stopwatch.Elapsed.TotalMilliseconds);
        }
        timesMs.Sort();
        double median = timesMs[Repeats / 2];
        double perUnitMicroseconds = median * 1000.0 / units;
        Console.WriteLine($"| {name} | {median:F2} | {timesMs.First():F2} | {perUnitMicroseconds:G4} µs/{unitName} | {checksum:G12} |");
    }

    private static bool IsDebugBuild()
    {
#if DEBUG
        return true;
#else
        return false;
#endif
    }
}
