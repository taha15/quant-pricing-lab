using System;
using System.Collections.Generic;

namespace QuantPricing.Tests;

/// <summary>Thrown by <see cref="Check"/> when an assertion fails.</summary>
internal sealed class AssertionFailedException : Exception
{
    public AssertionFailedException(string message) : base(message)
    {
    }
}

/// <summary>
/// Minimal test runner (ADR-019): a list of named test bodies. A test passes if its body
/// returns, fails if it throws. <see cref="Run"/> prints one PASS/FAIL line per test and a
/// summary, and returns the process exit code (0 all passed, 1 otherwise).
/// </summary>
internal sealed class TestRunner
{
    private readonly List<(string Name, Action Body)> _tests = new();

    public void Add(string name, Action body) => _tests.Add((name, body));

    public int Run()
    {
        int failed = 0;
        foreach ((string name, Action body) in _tests)
        {
            try
            {
                body();
                Console.WriteLine($"PASS {name}");
            }
            catch (Exception exception)
            {
                failed++;
                Console.WriteLine($"FAIL {name}");
                Console.WriteLine($"     {exception.GetType().Name}: {exception.Message}");
            }
        }
        Console.WriteLine();
        Console.WriteLine($"{_tests.Count - failed} passed, {failed} failed, {_tests.Count} total");
        return failed == 0 ? 0 : 1;
    }
}

/// <summary>Assertions used by the tests. Each one throws <see cref="AssertionFailedException"/> on failure.</summary>
internal static class Check
{
    /// <summary>|actual - expected| &lt;= tolerance.</summary>
    public static void Close(double actual, double expected, double tolerance, string context = "")
    {
        if (!(Math.Abs(actual - expected) <= tolerance))
        {
            throw new AssertionFailedException(
                $"{context} expected {expected:R} +/- {tolerance:R}, got {actual:R} (diff {actual - expected:R})".Trim());
        }
    }

    /// <summary>|actual - expected| &lt;= tolerance * |expected|.</summary>
    public static void RelativeClose(double actual, double expected, double relativeTolerance, string context = "")
        => Close(actual, expected, relativeTolerance * Math.Abs(expected), context);

    public static void True(bool condition, string message)
    {
        if (!condition)
        {
            throw new AssertionFailedException(message);
        }
    }

    public static void Equal<T>(T actual, T expected, string context = "")
    {
        if (!EqualityComparer<T>.Default.Equals(actual, expected))
        {
            throw new AssertionFailedException($"{context} expected {expected}, got {actual}".Trim());
        }
    }

    /// <summary>The action must throw <typeparamref name="TException"/> or a subclass of it.</summary>
    public static void Throws<TException>(Action action, string context = "") where TException : Exception
    {
        try
        {
            action();
        }
        catch (TException)
        {
            return;
        }
        catch (Exception other)
        {
            throw new AssertionFailedException(
                $"{context} expected {typeof(TException).Name}, got {other.GetType().Name}: {other.Message}".Trim());
        }
        throw new AssertionFailedException($"{context} expected {typeof(TException).Name}, nothing was thrown".Trim());
    }
}
