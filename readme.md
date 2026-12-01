# Options Strategy Grapher

An interactive options strategy payoff visualizer built with **Python**, **Dash**, **Plotly**, and **Matplotlib**. Add any combination of calls, puts, and underlying positions to inspect the combined profit/loss curve at expiration.

![Screenshot of Plotly Dash dashboard](images/Added_CSS.png)

## Features

- **Interactive Dash Web App (`experimentDash.py`)**:
  - Dynamically add or remove contract legs (`call`, `put`, or `underlying`).
  - Configure `long`/`short` position, strike price, premium, and quantity per leg.
  - Adjust the underlying price range (`S_min`, `S_max`) and grid resolution (`S_points`) on the fly.
- **Standalone Matplotlib Script (`main.py`)**:
  - Programmatically construct `OptionContract` and `OptionStrategy` instances and render static payoff charts.
- **Shared Strategy Engine (`options/models.py`)**:
  - Clean `OptionContract` and `OptionStrategy` classes backed by NumPy array operations.

## Project Structure

```text
OptionsStrategyGrapher/
├── options/
│   ├── __init__.py
│   └── models.py          # OptionContract & OptionStrategy classes
├── experimentDash.py      # Interactive Dash + Plotly dashboard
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
uv run python experimentDash.py
```

### Using `pip`

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python experimentDash.py
```

Then open the local URL printed by Dash (typically `http://127.0.0.1:8050/`) in your browser.

To run the static Matplotlib example instead:

```bash
python main.py
```
