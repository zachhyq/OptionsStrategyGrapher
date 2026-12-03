# Options Strategy Grapher

An interactive options strategy payoff visualizer built with **Python**, **Dash**, **Plotly**, and **Matplotlib**. Add any combination of calls, puts, and underlying positions to inspect the combined profit/loss curve at expiration.

![Screenshot of Plotly Dash dashboard](images/Added_CSS.png)

## Features

- **Multi-Page Dash Web App (`app.py`)**:
  - **Strategy Payoff (`/`)**: Dynamically add or remove contract legs (`call`, `put`, or `underlying`) or load a preset (straddle, strangle, vertical spreads, iron condor, butterfly, covered call). Shows P&L today, halfway to expiry, and at expiry, plus net premium, max profit/loss, breakevens, and aggregate Greeks. Legs persist for the browser session.
  - **Black–Scholes & Greeks (`/black-scholes`)**: Compute theoretical option prices and Greeks ($\Delta, \Gamma, \Theta, \nu, \rho$), and plot option value vs. expiration intrinsic value and Greek sensitivities across spot prices.
  - **Volatility Surface (`/vol-surface`)**: Fetch live option chains via `yfinance` (calls, puts, or out-of-the-money quotes from both), solve implied volatilities with an optional dividend yield, and render an interactive 3D volatility surface with raw quote overlays. Quotes without a bid/ask are skipped unless you allow last-trade prices. If Yahoo returns almost no bid/ask quotes (typically outside market hours), last-trade prices are used automatically with an on-page notice, and the Min Open Interest filter applies to volume if open interest is also missing.
- **Standalone Matplotlib Script (`main.py`)**:
  - Programmatically construct `OptionContract` and `OptionStrategy` instances and render static payoff charts.
- **Shared Strategy & Pricing Engine (`options/`)**:
  - `OptionContract` and `OptionStrategy` in `options/models.py`, vectorized Black–Scholes pricing and Greeks in `options/black_scholes.py`, strategy presets in `options/presets.py`, and implied volatility surface modeling in `options/vol_surface.py`.

## Project Structure

```text
OptionsStrategyGrapher/
├── app.py                 # Multi-page Dash entry point
├── assets/
│   └── style.css          # Dashboard styling (loaded automatically by Dash)
├── pages/
│   ├── _components.py     # Shared UI helpers
│   ├── strategy.py        # Strategy payoff builder page
│   ├── black_scholes.py   # Black-Scholes & Greeks calculator page
│   └── vol_surface.py     # 3D implied volatility surface page
├── options/
│   ├── __init__.py
│   ├── models.py          # OptionContract & OptionStrategy classes
│   ├── black_scholes.py   # Black-Scholes pricing & Greeks
│   ├── presets.py         # Ready-made strategies
│   └── vol_surface.py     # yfinance chain loader, IV solver & grid interpolation
├── tests/
│   ├── test_black_scholes.py
│   ├── test_models.py
│   └── test_vol_surface.py
├── main.py                # Standalone Matplotlib plotting script
├── images/                # Dashboard screenshots
├── pyproject.toml         # Project metadata and dependencies
├── requirements.txt       # Pip-compatible dependency list
└── readme.md
```

## Getting Started

### Using `uv` (recommended)

```bash
uv sync
uv run python app.py
```

### Using `pip`

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open the local URL printed by Dash (typically `http://127.0.0.1:8050/`) in your browser. Set `DASH_DEBUG=true` for debug mode and hot reload.

To run the static Matplotlib example instead:

```bash
python main.py
```

## Running Tests

The test suite verifies `OptionContract`/`OptionStrategy` payoff math, Black–Scholes reference prices, put–call parity, and finite-difference checks for all Greeks.

### Using `uv`

```bash
uv sync --extra dev
uv run pytest -v
```

### Using `pip`

```bash
pip install -e ".[dev]"
pytest -v
```
