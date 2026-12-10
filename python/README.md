# Python package: `quant_pricing`

Reference implementation of the lab. The C# port (Phase 5) mirrors this API.

## Planned package layout

```
python/
├── quant_pricing/
│   ├── __init__.py          # Package docstring and version (Phase 1)
│   ├── black_scholes.py     # Phase 2: European call/put prices
│   ├── greeks.py            # Phase 2: analytical Greeks
│   ├── implied_vol.py       # Phase 2: implied volatility solver
│   ├── monte_carlo.py       # Phase 3: European MC with antithetic variates
│   └── rates/
│       ├── curve.py         # Phase 4: yield curve
│       ├── swaption_black.py# Phase 4: Black swaption
│       └── hull_white.py    # Phase 4: Hull-White 1F
└── tests/                   # Phase 2+: pytest unit tests and shared JSON case runner
```

## Design rules

- Type hints and docstrings on every public function, and each docstring states the formula used.
- Pure functions with explicit inputs, and no hidden global state.
- Explicit random seed for anything stochastic.
- Dependencies kept minimal (planned: `numpy`, `scipy`, `pytest`).

## Running the tests

> _To be completed in Phase 2._ Planned workflow: create a virtual environment, install the package in editable mode, run `pytest`.
