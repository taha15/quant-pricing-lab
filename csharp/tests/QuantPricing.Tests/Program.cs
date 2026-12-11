using System;
using System.Globalization;

namespace QuantPricing.Tests;

/// <summary>
/// Entry point of the C# test suite.
/// <list type="bullet">
/// <item>No argument: runs every unit test and every shared JSON case; exit code 0 if all
/// pass, 1 otherwise.</item>
/// <item><c>--values</c>: runs no test; prints, as tab-separated lines, the value the C#
/// library computes for every shared case. Used by <c>scripts/cross_validate.py</c>.</item>
/// </list>
/// </summary>
internal static class Program
{
    private static int Main(string[] args)
    {
        CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

        if (args.Length == 1 && args[0] == "--values")
        {
            return SharedCases.PrintValues();
        }
        if (args.Length > 0)
        {
            Console.Error.WriteLine("usage: QuantPricing.Tests [--values]");
            return 2;
        }

        var runner = new TestRunner();
        NormalDistributionTests.Register(runner);
        BlackScholesTests.Register(runner);
        GreeksTests.Register(runner);
        ImpliedVolTests.Register(runner);
        MonteCarloTests.Register(runner);
        YieldCurveTests.Register(runner);
        SwaptionTests.Register(runner);
        HullWhiteTests.Register(runner);
        SharedCases.Register(runner);
        return runner.Run();
    }
}
