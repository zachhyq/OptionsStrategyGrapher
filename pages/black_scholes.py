import numpy as np
import plotly.graph_objs as go
from dash import Input, Output, callback, dcc, html, register_page

from options.black_scholes import black_scholes_greeks

register_page(__name__, path="/black-scholes", name="Black-Scholes", order=1)

INPUT_CLASS = "mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2 text-sm"
LABEL_CLASS = "block text-sm font-medium text-gray-600"

GREEK_OPTIONS = [
    {"label": "Delta (Δ)", "value": "delta"},
    {"label": "Gamma (Γ)", "value": "gamma"},
    {"label": "Theta (Θ / day)", "value": "theta_daily"},
    {"label": "Vega (ν / 1% vol)", "value": "vega_pct"},
    {"label": "Rho (ρ / 1% rate)", "value": "rho_pct"},
]


def _metric_card(title: str, value_id: str) -> html.Div:
    return html.Div(
        className="bg-white p-4 rounded-xl shadow border border-gray-100 text-center",
        children=[
            html.Div(title, className="text-xs font-semibold uppercase tracking-wide text-gray-500"),
            html.Div("—", id=value_id, className="text-2xl font-bold text-gray-800 mt-1"),
        ],
    )


layout = html.Div(
    children=[
        html.H1(
            "Black-Scholes Pricing & Greeks",
            className="text-4xl font-bold text-center text-gray-800 mb-8",
        ),
        # Parameters Card
        html.Div(
            className="bg-white p-6 rounded-xl shadow-lg mb-8",
            children=[
                html.H3("Option Parameters", className="text-xl font-semibold text-gray-700 mb-4"),
                html.Div(
                    className="grid grid-cols-2 md:grid-cols-4 gap-4",
                    children=[
                        html.Div(
                            [
                                html.Label("Option Type", className=LABEL_CLASS),
                                dcc.Dropdown(
                                    id="bs-option-type",
                                    options=[
                                        {"label": "Call", "value": "call"},
                                        {"label": "Put", "value": "put"},
                                    ],
                                    value="call",
                                    clearable=False,
                                    className="mt-1 text-sm",
                                ),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Spot Price (S)", className=LABEL_CLASS),
                                dcc.Input(
                                    id="bs-spot",
                                    type="number",
                                    value=100,
                                    min=0.01,
                                    step=1,
                                    className=INPUT_CLASS,
                                ),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Strike Price (K)", className=LABEL_CLASS),
                                dcc.Input(
                                    id="bs-strike",
                                    type="number",
                                    value=100,
                                    min=0.01,
                                    step=1,
                                    className=INPUT_CLASS,
                                ),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Time to Expiry (Years, T)", className=LABEL_CLASS),
                                dcc.Input(
                                    id="bs-maturity",
                                    type="number",
                                    value=1.0,
                                    min=0,
                                    step=0.05,
                                    className=INPUT_CLASS,
                                ),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Risk-Free Rate (%)", className=LABEL_CLASS),
                                dcc.Input(
                                    id="bs-rate",
                                    type="number",
                                    value=5.0,
                                    step=0.25,
                                    className=INPUT_CLASS,
                                ),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Volatility σ (%)", className=LABEL_CLASS),
                                dcc.Input(
                                    id="bs-vol",
                                    type="number",
                                    value=20.0,
                                    min=0,
                                    step=1.0,
                                    className=INPUT_CLASS,
                                ),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Chart Min S", className=LABEL_CLASS),
                                dcc.Input(
                                    id="bs-s-min",
                                    type="number",
                                    value=50,
                                    min=0.01,
                                    className=INPUT_CLASS,
                                ),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Chart Max S", className=LABEL_CLASS),
                                dcc.Input(
                                    id="bs-s-max",
                                    type="number",
                                    value=150,
                                    min=0.01,
                                    className=INPUT_CLASS,
                                ),
                            ]
                        ),
                    ],
                ),
            ],
        ),
        # Metric Cards
        html.Div(
            className="grid grid-cols-2 md:grid-cols-6 gap-4 mb-8",
            children=[
                _metric_card("Price", "bs-metric-price"),
                _metric_card("Delta (Δ)", "bs-metric-delta"),
                _metric_card("Gamma (Γ)", "bs-metric-gamma"),
                _metric_card("Theta / Day", "bs-metric-theta"),
                _metric_card("Vega / 1%", "bs-metric-vega"),
                _metric_card("Rho / 1%", "bs-metric-rho"),
            ],
        ),
        # Price Curve Graph
        html.Div(
            className="bg-white p-6 rounded-xl shadow-lg mb-8",
            children=[dcc.Graph(id="bs-price-graph")],
        ),
        # Greeks Curve Graph
        html.Div(
            className="bg-white p-6 rounded-xl shadow-lg",
            children=[
                html.Div(
                    className="flex flex-col md:flex-row md:items-center md:justify-between mb-4",
                    children=[
                        html.H3("Greek Sensitivity", className="text-xl font-semibold text-gray-700"),
                        html.Div(
                            className="w-full md:w-64 mt-2 md:mt-0",
                            children=[
                                dcc.Dropdown(
                                    id="bs-greek-select",
                                    options=GREEK_OPTIONS,
                                    value="delta",
                                    clearable=False,
                                    className="text-sm",
                                )
                            ],
                        ),
                    ],
                ),
                dcc.Graph(id="bs-greek-graph"),
            ],
        ),
    ]
)


@callback(
    Output("bs-metric-price", "children"),
    Output("bs-metric-delta", "children"),
    Output("bs-metric-gamma", "children"),
    Output("bs-metric-theta", "children"),
    Output("bs-metric-vega", "children"),
    Output("bs-metric-rho", "children"),
    Output("bs-price-graph", "figure"),
    Output("bs-greek-graph", "figure"),
    Input("bs-option-type", "value"),
    Input("bs-spot", "value"),
    Input("bs-strike", "value"),
    Input("bs-maturity", "value"),
    Input("bs-rate", "value"),
    Input("bs-vol", "value"),
    Input("bs-s-min", "value"),
    Input("bs-s-max", "value"),
    Input("bs-greek-select", "value"),
)
def update_black_scholes(option_type, S, K, T, r_pct, sigma_pct, s_min, s_max, selected_greek):
    invalid = (
        any(v is None for v in (option_type, S, K, T, r_pct, sigma_pct, s_min, s_max))
        or S <= 0
        or K <= 0
        or T < 0
        or sigma_pct < 0
        or s_min <= 0
        or s_min >= s_max
    )
    if invalid:
        empty = go.Figure().update_layout(
            title="Enter valid positive option parameters (S_min < S_max)",
            template="plotly_white",
        )
        return ("—",) * 6 + (empty, empty)

    r = r_pct / 100.0
    sigma = sigma_pct / 100.0

    spot_greeks = black_scholes_greeks(float(S), float(K), float(T), r, sigma, option_type)

    price_str = f"${spot_greeks['price']:.4f}"
    delta_str = f"{spot_greeks['delta']:.4f}"
    gamma_str = f"{spot_greeks['gamma']:.4f}"
    theta_str = f"{spot_greeks['theta'] / 365.0:.4f}"
    vega_str = f"{spot_greeks['vega'] / 100.0:.4f}"
    rho_str = f"{spot_greeks['rho'] / 100.0:.4f}"

    S_grid = np.linspace(float(s_min), float(s_max), 300)
    grid_greeks = black_scholes_greeks(S_grid, float(K), float(T), r, sigma, option_type)
    intrinsic = np.maximum(S_grid - K, 0.0) if option_type == "call" else np.maximum(K - S_grid, 0.0)

    price_fig = go.Figure()
    price_fig.add_trace(
        go.Scatter(x=S_grid, y=grid_greeks["price"], mode="lines", name="Black-Scholes Value")
    )
    price_fig.add_trace(
        go.Scatter(
            x=S_grid,
            y=intrinsic,
            mode="lines",
            name="Expiration Intrinsic",
            line=dict(dash="dash"),
        )
    )
    price_fig.add_vline(x=S, line_dash="dot", line_color="gray", annotation_text=f"Spot={S}")
    price_fig.update_layout(
        title=f"{option_type.capitalize()} Option Value vs. Underlying Price",
        xaxis_title="Underlying Price (S)",
        yaxis_title="Option Value",
        template="plotly_white",
    )

    greek_series_map = {
        "delta": ("Delta (Δ)", grid_greeks["delta"]),
        "gamma": ("Gamma (Γ)", grid_greeks["gamma"]),
        "theta_daily": ("Theta (Θ / day)", grid_greeks["theta"] / 365.0),
        "vega_pct": ("Vega (ν / 1% vol)", grid_greeks["vega"] / 100.0),
        "rho_pct": ("Rho (ρ / 1% rate)", grid_greeks["rho"] / 100.0),
    }
    greek_label, greek_y = greek_series_map[selected_greek]

    greek_fig = go.Figure()
    greek_fig.add_trace(go.Scatter(x=S_grid, y=greek_y, mode="lines", name=greek_label))
    greek_fig.add_vline(x=S, line_dash="dot", line_color="gray", annotation_text=f"Spot={S}")
    greek_fig.update_layout(
        title=f"{greek_label} vs. Underlying Price",
        xaxis_title="Underlying Price (S)",
        yaxis_title=greek_label,
        template="plotly_white",
    )

    return price_str, delta_str, gamma_str, theta_str, vega_str, rho_str, price_fig, greek_fig
