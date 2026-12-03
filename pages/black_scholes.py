import numpy as np
import plotly.graph_objs as go
from dash import Input, Output, callback, dcc, html, register_page

from options.black_scholes import black_scholes_greeks
from pages._components import (
    MUTED,
    TEMPLATE,
    add_spot_line,
    field,
    graph,
    message_figure,
    metric,
    number_input,
    workbench,
)

register_page(__name__, path="/black-scholes", name="Black-Scholes", order=1)

GREEK_OPTIONS = [
    {"label": "Delta Δ", "value": "delta"},
    {"label": "Gamma Γ", "value": "gamma"},
    {"label": "Theta per day", "value": "theta_daily"},
    {"label": "Vega per 1% vol", "value": "vega_pct"},
    {"label": "Rho per 1% rate", "value": "rho_pct"},
]


layout = workbench(
    inputs=[
        html.H2("Option"),
        html.Div(
            className="fields",
            children=[
                field(
                    "Type",
                    dcc.Dropdown(
                        id="bs-option-type",
                        options=[{"label": "Call", "value": "call"}, {"label": "Put", "value": "put"}],
                        value="call",
                        clearable=False,
                    ),
                    wide=True,
                ),
                field("Spot price", number_input("bs-spot", 100, min=0, step=1)),
                field("Strike price", number_input("bs-strike", 100, min=0, step=1)),
                field("Years to expiry", number_input("bs-maturity", 1.0, min=0, step=0.05)),
                field("Volatility σ (%)", number_input("bs-vol", 20.0, min=0, step=1.0)),
                field("Risk-free rate (%)", number_input("bs-rate", 5.0, step=0.25)),
                field("Dividend yield (%)", number_input("bs-div", 0.0, step=0.1)),
            ],
        ),
        html.H2("Chart range"),
        html.Div(
            className="fields",
            children=[
                field("Lowest price", number_input("bs-s-min", 50, min=0.01)),
                field("Highest price", number_input("bs-s-max", 150, min=0.01)),
            ],
        ),
    ],
    results=[
        html.H1("Black-Scholes pricing", className="title-row"),
        html.Div(
            className="figures",
            children=[metric("Option price", "bs-metric-price")],
        ),
        html.Div(
            className="figures small",
            children=[
                metric("Delta Δ", "bs-metric-delta"),
                metric("Gamma Γ", "bs-metric-gamma"),
                metric("Theta per day", "bs-metric-theta"),
                metric("Vega per 1%", "bs-metric-vega"),
                metric("Rho per 1%", "bs-metric-rho"),
            ],
        ),
        html.Section(
            className="section",
            children=[html.H2("Value across underlying prices"), html.Div(graph("bs-price-graph", 360), className="chart")],
        ),
        html.Section(
            className="section contracts",
            children=[
                html.Div(
                    className="section-head",
                    children=[
                        html.H2("Greek sensitivity"),
                        html.Div(
                            dcc.Dropdown(id="bs-greek-select", options=GREEK_OPTIONS, value="delta", clearable=False),
                            className="select-narrow",
                        ),
                    ],
                ),
                html.Div(graph("bs-greek-graph", 320), className="chart"),
            ],
        ),
    ],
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
    Input("bs-div", "value"),
)
def update_black_scholes(option_type, S, K, T, r_pct, sigma_pct, s_min, s_max, selected_greek, q_pct):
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
        empty = message_figure("Enter positive prices, with the lowest chart price below the highest.")
        return ("—",) * 6 + (empty, empty)

    r = r_pct / 100.0
    sigma = sigma_pct / 100.0
    q = (q_pct or 0.0) / 100.0

    spot_greeks = black_scholes_greeks(float(S), float(K), float(T), r, sigma, option_type, q)

    price_str = f"${spot_greeks['price']:.4f}"
    delta_str = f"{spot_greeks['delta']:.4f}"
    gamma_str = f"{spot_greeks['gamma']:.4f}"
    theta_str = f"{spot_greeks['theta'] / 365.0:.4f}"
    vega_str = f"{spot_greeks['vega'] / 100.0:.4f}"
    rho_str = f"{spot_greeks['rho'] / 100.0:.4f}"

    S_grid = np.linspace(float(s_min), float(s_max), 300)
    grid_greeks = black_scholes_greeks(S_grid, float(K), float(T), r, sigma, option_type, q)
    intrinsic = np.maximum(S_grid - K, 0.0) if option_type == "call" else np.maximum(K - S_grid, 0.0)

    price_fig = go.Figure()
    price_fig.add_trace(
        go.Scatter(x=S_grid, y=grid_greeks["price"], mode="lines", name="Black-Scholes value")
    )
    price_fig.add_trace(
        go.Scatter(
            x=S_grid,
            y=intrinsic,
            mode="lines",
            name="Intrinsic value at expiry",
            line=dict(color=MUTED, dash="dash"),
        )
    )
    add_spot_line(price_fig, S)
    price_fig.update_layout(
        xaxis_title="Underlying price",
        yaxis_title=f"{option_type.capitalize()} value",
        template=TEMPLATE,
        hovermode="x unified",
    )

    greek_series_map = {
        "delta": ("Delta Δ", grid_greeks["delta"]),
        "gamma": ("Gamma Γ", grid_greeks["gamma"]),
        "theta_daily": ("Theta per day", grid_greeks["theta"] / 365.0),
        "vega_pct": ("Vega per 1% vol", grid_greeks["vega"] / 100.0),
        "rho_pct": ("Rho per 1% rate", grid_greeks["rho"] / 100.0),
    }
    greek_label, greek_y = greek_series_map[selected_greek]

    greek_fig = go.Figure()
    greek_fig.add_trace(go.Scatter(x=S_grid, y=greek_y, mode="lines", name=greek_label))
    add_spot_line(greek_fig, S)
    greek_fig.update_layout(
        xaxis_title="Underlying price",
        yaxis_title=greek_label,
        template=TEMPLATE,
        hovermode="x unified",
    )

    return price_str, delta_str, gamma_str, theta_str, vega_str, rho_str, price_fig, greek_fig
