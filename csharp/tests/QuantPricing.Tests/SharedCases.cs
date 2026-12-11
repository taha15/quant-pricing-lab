using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;

namespace QuantPricing.Tests;

/// <summary>
/// One check read from tests/shared/*.json: which output of which case, how to compute it with
/// the C# library, the expected reference value and the tolerance.
/// </summary>
/// <param name="File">Model family: black_scholes, monte_carlo or rates.</param>
/// <param name="CaseId">Case id from the JSON file.</param>
/// <param name="Output">Output checked (price, delta, ..., value).</param>
/// <param name="Evaluate">Computes (value, standard error); the standard error is 0 for closed forms.</param>
/// <param name="Expected">Reference value from the JSON file.</param>
/// <param name="ToleranceType">absolute, relative or standard_errors.</param>
/// <param name="ToleranceValue">Tolerance value.</param>
internal sealed record SharedCheck(
    string File,
    string CaseId,
    string Output,
    Func<(double Value, double StandardError)> Evaluate,
    double Expected,
    string ToleranceType,
    double ToleranceValue)
{
    /// <summary>Allowed |actual - expected| for this check.</summary>
    public double AllowedError(double standardError) => ToleranceType switch
    {
        "absolute" => ToleranceValue,
        "relative" => ToleranceValue * Math.Abs(Expected),
        "standard_errors" => ToleranceValue * standardError,
        _ => throw new InvalidOperationException($"unknown tolerance type {ToleranceType}"),
    };
}

/// <summary>
/// Reads the language-agnostic cases in tests/shared/ (the same files as the Python tests) and
/// turns each (case, output) pair into a <see cref="SharedCheck"/>. The JSON uses Python's
/// snake_case argument names; this class maps them to the C# API.
/// </summary>
internal static class SharedCases
{
    private const string BlackScholesFile = "black_scholes_cases.json";
    private const string MonteCarloFile = "monte_carlo_cases.json";
    private const string RatesFile = "rates_cases.json";

    /// <summary>Adds the file-format checks and one test per shared check.</summary>
    public static void Register(TestRunner runner)
    {
        runner.Add("shared/files_are_well_formed", CheckFilesAreWellFormed);
        foreach (SharedCheck check in AllChecks())
        {
            runner.Add($"shared/{check.File}/{check.CaseId}/{check.Output}", () =>
            {
                (double value, double standardError) = check.Evaluate();
                double allowed = check.AllowedError(standardError);
                Check.True(Math.Abs(value - check.Expected) <= allowed,
                    $"got {value:R} (SE {standardError:R}), expected {check.Expected:R} within {allowed:R} "
                    + $"({check.ToleranceType} {check.ToleranceValue:R})");
            });
        }
    }

    /// <summary>
    /// --values mode: prints "file, case id, output, C# value, C# standard error, expected"
    /// as tab-separated lines (round-trip "R" format, so no digit is lost).
    /// </summary>
    public static int PrintValues()
    {
        foreach (SharedCheck check in AllChecks())
        {
            (double value, double standardError) = check.Evaluate();
            Console.WriteLine(string.Join('\t',
                check.File, check.CaseId, check.Output, value.ToString("R"), standardError.ToString("R"), check.Expected.ToString("R")));
        }
        return 0;
    }

    public static IEnumerable<SharedCheck> AllChecks()
        => BlackScholesChecks().Concat(MonteCarloChecks()).Concat(RatesChecks());

    // ------------------------------------------------------------------
    // Black-Scholes and Greeks
    // ------------------------------------------------------------------

    private delegate double PricingFunction(
        double spot, double strike, double rate, double dividendYield, double volatility, double expiry, OptionType optionType);

    private static readonly Dictionary<string, PricingFunction> BlackScholesFunctions = new()
    {
        ["price"] = BlackScholes.Price,
        ["delta"] = Greeks.Delta,
        ["gamma"] = Greeks.Gamma,
        ["vega"] = Greeks.Vega,
        ["theta"] = Greeks.Theta,
        ["rho"] = Greeks.Rho,
    };

    private static IEnumerable<SharedCheck> BlackScholesChecks()
    {
        using JsonDocument document = Load(BlackScholesFile);
        var checks = new List<SharedCheck>();
        foreach (JsonElement testCase in document.RootElement.GetProperty("cases").EnumerateArray())
        {
            MarketInputs inputs = MarketInputs.From(testCase.GetProperty("inputs"));
            (string type, double tolerance) = Tolerance(testCase);
            foreach (JsonProperty expected in testCase.GetProperty("expected").EnumerateObject())
            {
                PricingFunction function = BlackScholesFunctions[expected.Name];
                checks.Add(new SharedCheck("black_scholes", Id(testCase), expected.Name,
                    () => (function(inputs.Spot, inputs.Strike, inputs.Rate, inputs.DividendYield,
                        inputs.Volatility, inputs.Expiry, inputs.OptionType), 0.0),
                    expected.Value.GetDouble(), type, tolerance));
            }
        }
        return checks;
    }

    // ------------------------------------------------------------------
    // Monte Carlo
    // ------------------------------------------------------------------

    private static IEnumerable<SharedCheck> MonteCarloChecks()
    {
        using JsonDocument document = Load(MonteCarloFile);
        var checks = new List<SharedCheck>();
        foreach (JsonElement testCase in document.RootElement.GetProperty("cases").EnumerateArray())
        {
            MarketInputs inputs = MarketInputs.From(testCase.GetProperty("inputs"));
            JsonElement settings = testCase.GetProperty("settings");
            int numPaths = settings.GetProperty("num_paths").GetInt32();
            int seed = settings.GetProperty("seed").GetInt32();
            bool antithetic = settings.GetProperty("antithetic").GetBoolean();
            (string type, double tolerance) = Tolerance(testCase);
            checks.Add(new SharedCheck("monte_carlo", Id(testCase), "price", () =>
            {
                MonteCarloResult result = MonteCarlo.MonteCarloPrice(
                    inputs.Spot, inputs.Strike, inputs.Rate, inputs.DividendYield, inputs.Volatility,
                    inputs.Expiry, inputs.OptionType, numPaths: numPaths, seed: seed, antithetic: antithetic);
                return (result.Price, result.StandardError);
            }, testCase.GetProperty("expected").GetProperty("price").GetDouble(), type, tolerance));
        }
        return checks;
    }

    // ------------------------------------------------------------------
    // Rates
    // ------------------------------------------------------------------

    private static IEnumerable<SharedCheck> RatesChecks()
    {
        using JsonDocument document = Load(RatesFile);
        JsonElement curves = document.RootElement.GetProperty("curves");
        var checks = new List<SharedCheck>();
        foreach (JsonElement testCase in document.RootElement.GetProperty("cases").EnumerateArray())
        {
            JsonElement definition = curves.GetProperty(testCase.GetProperty("curve").GetString()!);
            YieldCurve curve = YieldCurve.FromZeroRates(
                Doubles(definition.GetProperty("tenors")), Doubles(definition.GetProperty("zero_rates")));
            HullWhiteModel? model = testCase.TryGetProperty("model", out JsonElement m)
                ? new HullWhiteModel(curve, m.GetProperty("mean_reversion").GetDouble(), m.GetProperty("volatility").GetDouble())
                : null;
            string function = testCase.GetProperty("function").GetString()!;
            JsonElement inputs = testCase.GetProperty("inputs").Clone();
            (string type, double tolerance) = Tolerance(testCase);
            checks.Add(new SharedCheck("rates", Id(testCase), "value",
                () => (EvaluateRates(function, curve, model, inputs), 0.0),
                testCase.GetProperty("expected").GetProperty("value").GetDouble(), type, tolerance));
        }
        return checks;
    }

    /// <summary>Calls the C# method named (in Python spelling) by the case's "function" field.</summary>
    private static double EvaluateRates(string function, YieldCurve curve, HullWhiteModel? model, JsonElement inputs)
    {
        double D(string name) => inputs.GetProperty(name).GetDouble();
        int PaymentsPerYear() => inputs.TryGetProperty("payments_per_year", out JsonElement p) ? p.GetInt32() : 1;
        double Notional() => inputs.TryGetProperty("notional", out JsonElement n) ? n.GetDouble() : 1.0;
        SwaptionType Type() => ParseSwaptionType(inputs.GetProperty("swaption_type").GetString()!);

        return function switch
        {
            "discount_factor" => curve.DiscountFactor(D("t")),
            "zero_rate" => curve.ZeroRate(D("t")),
            "forward_rate" => curve.ForwardRate(D("start"), D("end")),
            "forward_swap_rate" => Swaption.ForwardSwapRate(curve, D("expiry"), D("swap_tenor"), PaymentsPerYear()),
            "annuity" => Swaption.Annuity(curve, D("expiry"), D("swap_tenor"), PaymentsPerYear()),
            "black_swaption_price" => Swaption.BlackSwaptionPrice(
                curve, D("expiry"), D("swap_tenor"), D("strike"), D("volatility"), Type(), PaymentsPerYear(), Notional()),
            "zero_coupon_bond_price" => HullWhite.ZeroCouponBondPrice(
                model!, D("t"), D("maturity"), inputs.TryGetProperty("state", out JsonElement s) ? s.GetDouble() : 0.0),
            "jamshidian_swaption_price" => HullWhite.JamshidianSwaptionPrice(
                model!, D("expiry"), D("swap_tenor"), D("strike"), Type(), PaymentsPerYear(), Notional()),
            _ => throw new InvalidOperationException($"unknown function {function}"),
        };
    }

    // ------------------------------------------------------------------
    // File format checks and helpers
    // ------------------------------------------------------------------

    private static void CheckFilesAreWellFormed()
    {
        foreach ((string file, string model) in new[]
                 { (BlackScholesFile, "black_scholes"), (MonteCarloFile, "monte_carlo"), (RatesFile, "rates") })
        {
            using JsonDocument document = Load(file);
            Check.Equal(document.RootElement.GetProperty("model").GetString(), model, file);
            List<string> ids = document.RootElement.GetProperty("cases").EnumerateArray().Select(Id).ToList();
            Check.True(ids.Count > 0, $"{file}: no case");
            Check.Equal(ids.Distinct().Count(), ids.Count, $"{file}: case ids must be unique");
            foreach (JsonElement testCase in document.RootElement.GetProperty("cases").EnumerateArray())
            {
                Check.True(!string.IsNullOrWhiteSpace(testCase.GetProperty("source").GetString()), $"{file}/{Id(testCase)}: no source");
            }
        }
    }

    /// <summary>The 7 Black-Scholes inputs of a case, in the C# types.</summary>
    private sealed record MarketInputs(
        double Spot, double Strike, double Rate, double DividendYield, double Volatility, double Expiry, OptionType OptionType)
    {
        public static MarketInputs From(JsonElement inputs) => new(
            inputs.GetProperty("spot").GetDouble(),
            inputs.GetProperty("strike").GetDouble(),
            inputs.GetProperty("rate").GetDouble(),
            inputs.GetProperty("dividend_yield").GetDouble(),
            inputs.GetProperty("volatility").GetDouble(),
            inputs.GetProperty("expiry").GetDouble(),
            ParseOptionType(inputs.GetProperty("option_type").GetString()!));
    }

    private static OptionType ParseOptionType(string text) => text switch
    {
        "call" => OptionType.Call,
        "put" => OptionType.Put,
        _ => throw new InvalidOperationException($"unknown option_type {text}"),
    };

    private static SwaptionType ParseSwaptionType(string text) => text switch
    {
        "payer" => SwaptionType.Payer,
        "receiver" => SwaptionType.Receiver,
        _ => throw new InvalidOperationException($"unknown swaption_type {text}"),
    };

    private static string Id(JsonElement testCase) => testCase.GetProperty("id").GetString()!;

    private static (string Type, double Value) Tolerance(JsonElement testCase)
    {
        JsonElement tolerance = testCase.GetProperty("tolerance");
        return (tolerance.GetProperty("type").GetString()!, tolerance.GetProperty("value").GetDouble());
    }

    private static double[] Doubles(JsonElement array) => array.EnumerateArray().Select(e => e.GetDouble()).ToArray();

    private static JsonDocument Load(string fileName)
        => JsonDocument.Parse(File.ReadAllText(Path.Combine(RepositoryPaths.SharedCasesDirectory, fileName)));
}

/// <summary>Locates tests/shared/ by walking up from the test binary's folder to the repository root.</summary>
internal static class RepositoryPaths
{
    public static string SharedCasesDirectory { get; } = FindSharedCasesDirectory();

    private static string FindSharedCasesDirectory()
    {
        DirectoryInfo? directory = new(AppContext.BaseDirectory);
        while (directory is not null)
        {
            string candidate = Path.Combine(directory.FullName, "tests", "shared");
            if (File.Exists(Path.Combine(candidate, "black_scholes_cases.json")))
            {
                return candidate;
            }
            directory = directory.Parent;
        }
        throw new DirectoryNotFoundException($"tests/shared not found above {AppContext.BaseDirectory}");
    }
}
