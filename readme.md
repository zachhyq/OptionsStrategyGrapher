# Options Strategy Grapher

An interactive options strategy payoff visualizer built with **Python**, **Dash**, **Plotly**, and **Matplotlib**. Add any combination of calls, puts, and underlying positions to inspect the combined profit/loss curve at expiration.

![Screenshot of Plotly Dash dashboard](images/Added_CSS.png)

## Features

- **Multi-Page Dash Web App (`app.py`)**:
  - **Strategy Payoff (`/`)**: Dynamically add or remove contract legs (`call`, `put`, or `underlying`), configure `long`/`short`, strike, premium, and quantity, and adjust the underlying price grid (`S_min`, `S_max`, `S_points`).
  - **Black–Scholes & Greeks (`/black-scholes`)**: Compute theoretical option prices and Greeks ($\Delta, \Gamma, \Theta, \nu, \rho$), and plot option value vs. expiration intrinsic value and Greek sensitivities across spot prices.
  - **Volatility Surface (`/vol-surface`)**: Placeholder page for 3D implied volatility surface visualization.
- **Standalone Matplotlib Script (`main.py`)**:
  - Programmatically construct `OptionContract` and `OptionStrategy` instances and render static payoff charts.
- **Shared Strategy & Pricing Engine (`options/`)**:
  - `OptionContract` and `OptionStrategy` in `options/models.py`, plus vectorized Black–Scholes pricing and Greeks in `options/black_scholes.py`.

## Project Structure

```text
OptionsStrategyGrapher/
├── app.py                 # Multi-page Dash entry point
├── pages/
│   ├── strategy.py        # Strategy payoff builder page
│   ├── black_scholes.py   # Black-Scholes & Greeks calculator page
│   └── vol_surface.py     # Volatility surface page (WIP)
├── options/
│   ├── __init__.py
│   ├── models.py          # OptionContract & OptionStrategy classes
│   ├── black_scholes.py   # Black-Scholes pricing & Greeks
│   └── vol_surface.py     # Volatility surface utilities (WIP)
├── tests/
│   ├── test_black_scholes.py
│   └── test_models.py
├── strategyDashboard.py   # Original single-page Dash dashboard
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

Then open the local URL printed by Dash (typically `http://127.0.0.1:8050/`) in your browser.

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
