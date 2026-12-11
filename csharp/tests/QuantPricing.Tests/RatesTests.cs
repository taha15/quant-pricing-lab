using System;
using System.Linq;

namespace QuantPricing.Tests;

/// <summary>Curves used by the rates tests (same as tests/shared/rates_cases.json).</summary>
internal static class TestCurves
{
    public static YieldCurve Upward() => YieldCurve.FromZeroRates(
        new[] { 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0 },
        new[] { 0.030, 0.031, 0.033, 0.034, 0.036, 0.037, 0.038, 0.039, 0.0395, 0.040 });

    public static YieldCurve Flat(double rate) => YieldCurve.FromZeroRates(new[] { 1.0, 30.0 }, new[] { rate, rate });
}

/// <summary>Yield curve: exactness at pillars, interpolation, extrapolation, validation.</summary>
internal static class YieldCurveTests
{
    public static void Register(TestRunner runner)
    {
        runner.Add("yield_curve/pillars_and_today", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            Check.Equal(curve.DiscountFactor(0.0), 1.0, "DF(0)");
            for (int i = 0; i < curve.Tenors.Count; i++)
            {
                Check.RelativeClose(curve.DiscountFactor(curve.Tenors[i]), curve.DiscountFactors[i], 1e-15, $"pillar {curve.Tenors[i]}");
            }
        });
        runner.Add("yield_curve/log_linear_and_flat_forward", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            // Closed forms (see rates_cases.json): halfway 1y-2y, and 10y beyond the last pillar.
            Check.Close(curve.DiscountFactor(1.5), Math.Exp(-0.0485), 1e-15, "DF(1.5)");
            Check.Close(curve.DiscountFactor(40.0), Math.Exp(-1.61), 1e-15, "DF(40)");
            Check.Close(curve.InstantaneousForwardRate(35.0), 0.041, 1e-14, "flat forward");
            Check.Close(curve.ZeroRate(0.0), 0.03, 1e-15, "zero rate at 0");
            // Piecewise constant forward inside a segment.
            Check.Close(curve.InstantaneousForwardRate(1.2), curve.InstantaneousForwardRate(1.9), 1e-15, "forward in [1, 2]");
        });
        runner.Add("yield_curve/forward_rate_compounds_to_discount_ratio", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            foreach ((double s, double e) in new[] { (0.0, 0.5), (1.3, 4.2), (12.0, 33.0) })
            {
                double f = curve.ForwardRate(s, e);
                Check.Close(1.0 + f * (e - s), curve.DiscountFactor(s) / curve.DiscountFactor(e), 1e-14, $"[{s}, {e}]");
            }
        });
        runner.Add("yield_curve/negative_rates_and_immutability", () =>
        {
            double[] tenors = { 1.0, 2.0 };
            double[] dfs = { 1.005, 1.012 };
            var curve = new YieldCurve(tenors, dfs);
            Check.True(curve.ZeroRate(1.0) < 0.0, "negative zero rate allowed");
            dfs[0] = 0.5;
            Check.RelativeClose(curve.DiscountFactor(1.0), 1.005, 1e-15, "input copied");
        });
        runner.Add("yield_curve/invalid_inputs_throw", () =>
        {
            Check.Throws<ArgumentException>(() => new YieldCurve(new[] { 1.0, 1.0 }, new[] { 0.9, 0.8 }), "tenors not increasing");
            Check.Throws<ArgumentOutOfRangeException>(() => new YieldCurve(new[] { 0.0, 1.0 }, new[] { 0.9, 0.8 }), "tenor 0");
            Check.Throws<ArgumentOutOfRangeException>(() => new YieldCurve(new[] { 1.0 }, new[] { 0.0 }), "DF 0");
            Check.Throws<ArgumentException>(() => new YieldCurve(new[] { 1.0, 2.0 }, new[] { 0.9 }), "length mismatch");
            Check.Throws<ArgumentException>(() => new YieldCurve(Array.Empty<double>(), Array.Empty<double>()), "empty");
            Check.Throws<ArgumentNullException>(() => new YieldCurve(null!, new[] { 0.9 }), "null");
            Check.Throws<ArgumentOutOfRangeException>(() => YieldCurve.FromZeroRates(new[] { 1.0 }, new[] { double.NaN }), "NaN rate");
            YieldCurve curve = TestCurves.Upward();
            Check.Throws<ArgumentOutOfRangeException>(() => curve.DiscountFactor(-1.0), "t < 0");
            Check.Throws<ArgumentException>(() => curve.ForwardRate(2.0, 2.0), "end == start");
        });
    }
}

/// <summary>Black swaptions: schedule, annuity, parity, limits, validation.</summary>
internal static class SwaptionTests
{
    public static void Register(TestRunner runner)
    {
        runner.Add("swaption/schedule_and_annuity", () =>
        {
            double[] times = Swaption.FixedLegSchedule(5.0, 3.0, 2);
            Check.Equal(times.Length, 6, "count");
            Check.Equal(times[0], 5.5, "first");
            Check.Equal(times[^1], 8.0, "last exact");
            YieldCurve curve = TestCurves.Flat(0.06);
            double expected = times.Sum(t => 0.5 * Math.Exp(-0.06 * t));
            Check.Close(Swaption.Annuity(curve, 5.0, 3.0, 2), expected, 1e-15, "annuity");
        });
        runner.Add("swaption/forward_swap_has_zero_value", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            double s = Swaption.ForwardSwapRate(curve, 2.0, 7.0, 2);
            double fixedLeg = s * Swaption.Annuity(curve, 2.0, 7.0, 2);
            double floatingLeg = curve.DiscountFactor(2.0) - curve.DiscountFactor(9.0);
            Check.Close(fixedLeg, floatingLeg, 1e-15, "fixed leg = floating leg at the swap rate");
        });
        runner.Add("swaption/payer_receiver_parity_and_atm", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            double a = Swaption.Annuity(curve, 3.0, 5.0, 1);
            double s = Swaption.ForwardSwapRate(curve, 3.0, 5.0, 1);
            foreach (double k in new[] { 0.02, 0.04, 0.06 })
            {
                double payer = Swaption.BlackSwaptionPrice(curve, 3.0, 5.0, k, 0.25, SwaptionType.Payer);
                double receiver = Swaption.BlackSwaptionPrice(curve, 3.0, 5.0, k, 0.25, SwaptionType.Receiver);
                Check.Close(payer - receiver, a * (s - k), 1e-15, $"parity K={k}");
            }
            Check.Close(Swaption.BlackSwaptionPrice(curve, 3.0, 5.0, s, 0.25, SwaptionType.Payer),
                Swaption.BlackSwaptionPrice(curve, 3.0, 5.0, s, 0.25, SwaptionType.Receiver), 1e-15, "ATM payer = receiver");
        });
        runner.Add("swaption/limits_and_linearity", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            double a = Swaption.Annuity(curve, 3.0, 5.0, 1);
            double s = Swaption.ForwardSwapRate(curve, 3.0, 5.0, 1);
            Check.Close(Swaption.BlackSwaptionPrice(curve, 3.0, 5.0, 0.03, 0.0, SwaptionType.Payer), a * Math.Max(s - 0.03, 0), 1e-15, "zero vol");
            Check.Close(Swaption.BlackSwaptionPrice(curve, 3.0, 5.0, 0.03, 0.2, SwaptionType.Payer, notional: 1e6),
                1e6 * Swaption.BlackSwaptionPrice(curve, 3.0, 5.0, 0.03, 0.2, SwaptionType.Payer), 1e-9, "notional");
            // Black-76 = Black-Scholes on the forward with r = q = 0.
            Check.Close(Swaption.BlackFormula(105, 100, 0.3, 2.0, OptionType.Call),
                BlackScholes.Price(105, 100, 0.0, 0.0, 0.3, 2.0, OptionType.Call), 1e-12, "Black vs Black-Scholes");
        });
        runner.Add("swaption/invalid_inputs_throw", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            Check.Throws<ArgumentException>(() => Swaption.FixedLegSchedule(1.0, 2.5, 1), "2.5 years annual");
            Check.Throws<ArgumentOutOfRangeException>(() => Swaption.FixedLegSchedule(1.0, 2.0, 0), "0 payments per year");
            Check.Throws<ArgumentOutOfRangeException>(() => Swaption.BlackSwaptionPrice(curve, 1.0, 2.0, -0.01, 0.2, SwaptionType.Payer), "negative strike");
            Check.Throws<ArgumentOutOfRangeException>(() => Swaption.BlackSwaptionPrice(curve, 1.0, 2.0, 0.03, 0.2, SwaptionType.Payer, notional: 0), "notional 0");
            Check.Throws<ArgumentException>(() => Swaption.BlackSwaptionPrice(curve, 1.0, 2.0, 0.03, 0.2, (SwaptionType)9), "undefined enum");
            Check.Throws<ArgumentNullException>(() => Swaption.Annuity(null!, 1.0, 2.0), "null curve");
            YieldCurve negative = YieldCurve.FromZeroRates(new[] { 1.0, 10.0 }, new[] { -0.01, -0.01 });
            Check.Throws<ArgumentOutOfRangeException>(() => Swaption.BlackSwaptionPrice(negative, 1.0, 5.0, 0.01, 0.2, SwaptionType.Payer), "negative forward swap rate");
        });
    }
}

/// <summary>Hull-White: fit to the curve, bond options, Jamshidian vs Monte Carlo, validation.</summary>
internal static class HullWhiteTests
{
    public static void Register(TestRunner runner)
    {
        runner.Add("hull_white/bond_price_fits_curve", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            foreach ((double a, double sigma) in new[] { (0.05, 0.01), (0.5, 0.03), (1e-3, 0.02) })
            {
                var model = new HullWhiteModel(curve, a, sigma);
                foreach (double t in new[] { 0.3, 2.0, 12.3, 35.0 })
                {
                    Check.Close(HullWhite.ZeroCouponBondPrice(model, 0.0, t), curve.DiscountFactor(t), 1e-15, $"a={a} T={t}");
                }
            }
        });
        runner.Add("hull_white/bond_price_properties", () =>
        {
            var model = new HullWhiteModel(TestCurves.Upward(), 0.05, 0.01);
            Check.Close(HullWhite.ZeroCouponBondPrice(model, 4.0, 4.0, 0.02), 1.0, 1e-15, "P(T, T) = 1");
            Check.True(HullWhite.ZeroCouponBondPrice(model, 2.0, 7.0, 0.01) < HullWhite.ZeroCouponBondPrice(model, 2.0, 7.0, -0.01), "decreasing in x");
            var flat = new HullWhiteModel(TestCurves.Upward(), 0.05, 0.0);
            Check.Close(HullWhite.ZeroCouponBondPrice(flat, 2.0, 7.0), flat.Curve.DiscountFactor(7.0) / flat.Curve.DiscountFactor(2.0), 1e-15, "sigma 0: forward discount");
            Check.RelativeClose(model.BondSensitivity(1.0, 3.0), (1 - Math.Exp(-0.1)) / 0.05, 1e-15, "B(t, T)");
        });
        runner.Add("hull_white/bond_option_parity", () =>
        {
            var model = new HullWhiteModel(TestCurves.Upward(), 0.1, 0.015);
            YieldCurve c = model.Curve;
            foreach (double k in new[] { 0.8, 0.9, 1.0 })
            {
                double call = HullWhite.ZeroCouponBondOptionPrice(model, 2.0, 6.0, k, OptionType.Call);
                double put = HullWhite.ZeroCouponBondOptionPrice(model, 2.0, 6.0, k, OptionType.Put);
                Check.Close(call - put, c.DiscountFactor(6.0) - k * c.DiscountFactor(2.0), 1e-15, $"K={k}");
            }
        });
        runner.Add("hull_white/jamshidian_parity_and_critical_state", () =>
        {
            var model = new HullWhiteModel(TestCurves.Upward(), 0.05, 0.01);
            double a = Swaption.Annuity(model.Curve, 5.0, 5.0, 2);
            double s = Swaption.ForwardSwapRate(model.Curve, 5.0, 5.0, 2);
            double payer = HullWhite.JamshidianSwaptionPrice(model, 5.0, 5.0, 0.04, SwaptionType.Payer, 2);
            double receiver = HullWhite.JamshidianSwaptionPrice(model, 5.0, 5.0, 0.04, SwaptionType.Receiver, 2);
            Check.Close(payer - receiver, a * (s - 0.04), 1e-14, "payer - receiver = A (S - K)");
            (double[] times, double[] coupons) = HullWhite.CouponBondCashflows(5.0, 5.0, 0.04, 2);
            var terms = HullWhite.CouponBondTerms(model, 5.0, times, coupons);
            double xStar = HullWhite.CriticalState(terms);
            Check.Close(HullWhite.CouponBondValue(terms, xStar), 1.0, 1e-13, "coupon bond worth 1 at x*");
        });
        runner.Add("hull_white/jamshidian_within_four_standard_errors_of_monte_carlo", () =>
        {
            var model = new HullWhiteModel(TestCurves.Upward(), 0.05, 0.01);
            foreach ((double expiry, double tenor, double k, SwaptionType type, int ppy) in new[]
                     {
                         (5.0, 5.0, 0.04, SwaptionType.Payer, 2),
                         (5.0, 5.0, 0.04, SwaptionType.Receiver, 2),
                         (1.0, 5.0, 0.035, SwaptionType.Receiver, 1),
                         (2.0, 10.0, 0.05, SwaptionType.Payer, 1),
                     })
            {
                double closedForm = HullWhite.JamshidianSwaptionPrice(model, expiry, tenor, k, type, ppy);
                MonteCarloResult mc = HullWhite.MonteCarloSwaptionPrice(model, expiry, tenor, k, type, numPaths: 50_000, seed: 2024, paymentsPerYear: ppy);
                Check.Close(mc.Price, closedForm, 4 * mc.StandardError, $"{expiry}x{tenor} {type}");
            }
        });
        runner.Add("hull_white/monte_carlo_zero_volatility_and_reproducible", () =>
        {
            var flat = new HullWhiteModel(TestCurves.Flat(0.06), 0.1, 0.0);
            MonteCarloResult r = HullWhite.MonteCarloSwaptionPrice(flat, 2.0, 5.0, 0.05, SwaptionType.Payer, numPaths: 10, seed: 1);
            // Closed form A (S - K), see hw_swaption_zero_volatility in rates_cases.json.
            Check.Close(r.Price, 0.04400164494981923, 1e-14, "sigma 0");
            Check.Equal(r.StandardError, 0.0, "sigma 0 SE");
            var model = new HullWhiteModel(TestCurves.Upward(), 0.05, 0.01);
            Check.Equal(
                HullWhite.MonteCarloSwaptionPrice(model, 1.0, 2.0, 0.03, SwaptionType.Payer, numPaths: 500, seed: 8),
                HullWhite.MonteCarloSwaptionPrice(model, 1.0, 2.0, 0.03, SwaptionType.Payer, numPaths: 500, seed: 8), "same seed");
        });
        runner.Add("hull_white/invalid_inputs_throw", () =>
        {
            YieldCurve curve = TestCurves.Upward();
            Check.Throws<ArgumentOutOfRangeException>(() => new HullWhiteModel(curve, 0.0, 0.01), "a = 0");
            Check.Throws<ArgumentOutOfRangeException>(() => new HullWhiteModel(curve, 0.1, -0.01), "sigma < 0");
            Check.Throws<ArgumentNullException>(() => new HullWhiteModel(null!, 0.1, 0.01), "null curve");
            var model = new HullWhiteModel(curve, 0.1, 0.01);
            Check.Throws<ArgumentException>(() => HullWhite.ZeroCouponBondPrice(model, 3.0, 2.0), "maturity < t");
            Check.Throws<ArgumentException>(() => HullWhite.ZeroCouponBondOptionPrice(model, 3.0, 2.0, 0.9, OptionType.Call), "bond before expiry");
            Check.Throws<ArgumentOutOfRangeException>(() => HullWhite.JamshidianSwaptionPrice(model, 1.0, 5.0, 0.0, SwaptionType.Payer), "strike 0");
            Check.Throws<ArgumentOutOfRangeException>(() => HullWhite.MonteCarloSwaptionPrice(model, 1.0, 5.0, 0.03, SwaptionType.Payer, numPaths: 1, seed: 1), "1 path");
        });
    }
}
