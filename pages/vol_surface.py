import numpy as np
import pandas as pd
import plotly.graph_objs as go
from dash import Input, Output, State, callback, dcc, html, register_page

from options.vol_surface import build_vol_surface_grid, get_iv_points
from pages._components import (
    ACCENT,
    INK,
    LOSS,
    TEMPLATE,
    field,
    graph,
    message_figure,
    metric,
    number_input,
    workbench,
)

register_page(__name__, path="/vol-surface", name="Volatility surface", order=2)

SURFACE_SCALE = [[0.0, "#dbe5fb"], [0.5, ACCENT], [1.0, "#0e1a4a"]]
EMPTY_MESSAGE = "Choose a ticker and load the surface."

layout = workbench(
    inputs=[
        html.H2("Market data"),
        html.Div(
            className="fields",
            children=[
                field(
                    "Ticker",
                    dcc.Input(id="vs-ticker", type="text", value="SPY", placeholder="e.g. SPY", className="input"),
                ),
                field(
                    "Option type",
                    dcc.Dropdown(
                        id="vs-option-type",
                        options=[
                            {"label": "Call", "value": "call"},
                            {"label": "Put", "value": "put"},
                            {"label": "OTM (both)", "value": "otm"},
                        ],
                        value="call",
                        clearable=False,
                    ),
                ),
                field("Risk-free rate (%)", number_input("vs-rate", 4.5, step=0.25)),
                field("Dividend yield (%)", number_input("vs-div", 0.0, step=0.1)),
                field("Max expiries", number_input("vs-max-expiries", 8, min=2, max=20, step=1)),
                field("Min open interest", number_input("vs-min-oi", 10, min=0, step=10)),
            ],
        ),
        dcc.Checklist(
            id="vs-allow-last",
            options=[{"label": "Use last-trade price if there is no bid or ask", "value": "allow"}],
            value=[],
            className="checks",
        ),
        html.Button("Load surface", id="vs-load-btn", n_clicks=0, className="button primary block"),
        html.Div(id="vs-status", className="status", role="status"),
        html.H2("Display"),
        html.Label("Surface smoothing", className="label"),
        html.Div(
            dcc.Slider(
                id="vs-smoothing",
                min=0.0,
                max=0.5,
                step=0.02,
                value=0.05,
                marks={0: "0", 0.1: "0.1", 0.25: "0.25", 0.5: "0.5"},
                tooltip={"placement": "bottom", "always_visible": False},
            ),
            className="slider",
        ),
        dcc.Checklist(
            id="vs-show-points",
            options=[{"label": "Show market quotes", "value": "show"}],
            value=["show"],
            className="checks",
        ),
    ],
    results=[
        dcc.Store(id="vs-data-store"),
        html.H1("Implied volatility surface", className="title-row"),
        html.Div(
            className="figures",
            children=[
                metric("Spot price", "vs-metric-spot"),
                metric("Contracts used", "vs-metric-count"),
                metric("IV range", "vs-metric-range"),
            ],
        ),
        html.Div(dcc.Loading(graph("vs-surface-graph", 620), type="dot", color=ACCENT), className="chart"),
    ],
)


@callback(
    Output("vs-data-store", "data"),
    Output("vs-status", "children"),
    Input("vs-load-btn", "n_clicks"),
    State("vs-ticker", "value"),
    State("vs-option-type", "value"),
    State("vs-rate", "value"),
    State("vs-max-expiries", "value"),
    State("vs-min-oi", "value"),
    State("vs-div", "value"),
    State("vs-allow-last", "value"),
)
def load_vol_data(n_clicks, ticker, option_type, r_pct, max_expiries, min_oi, q_pct, allow_last):
    if not ticker or not str(ticker).strip():
        return None, "Enter a valid ticker symbol."

    ticker_clean = str(ticker).strip().upper()
    r = (r_pct if r_pct is not None else 4.5) / 100.0
    max_exp = int(max_expiries) if max_expiries is not None else 8
    oi = int(min_oi) if min_oi is not None else 10
    opt = option_type or "call"

    try:
        spot, df = get_iv_points(
            ticker=ticker_clean,
            r=r,
            option_type=opt,
            max_expiries=max_exp,
            min_open_interest=oi,
            q=(q_pct or 0.0) / 100.0,
            allow_last_price="allow" in (allow_last or []),
        )
    except Exception as exc:
        return None, f"Error loading {ticker_clean}: {exc}"

    payload = {
        "ticker": ticker_clean,
        "option_type": opt,
        "spot": spot,
        "rows": df[["strike", "T", "iv", "price_source"]].to_dict("records"),
    }
    notice = ""
    last_share = (df["price_source"] == "last").mean()
    if last_share > 0.5:
        notice = f"Limited live bid/ask: {last_share:.0%} of quotes use last-trade prices, which may be stale."
    return payload, notice


@callback(
    Output("vs-metric-spot", "children"),
    Output("vs-metric-count", "children"),
    Output("vs-metric-range", "children"),
    Output("vs-surface-graph", "figure"),
    Input("vs-data-store", "data"),
    Input("vs-smoothing", "value"),
    Input("vs-show-points", "value"),
)
def render_vol_surface(data, smoothing, show_points):
    empty_fig = message_figure(EMPTY_MESSAGE)
    if not data or not data.get("rows"):
        return "—", "—", "—", empty_fig

    raw_df = pd.DataFrame(data["rows"])
    smooth_val = float(smoothing) if smoothing is not None else 0.05

    try:
        K_grid, T_grid, IV_grid = build_vol_surface_grid(
            raw_df["strike"].to_numpy(),
            raw_df["T"].to_numpy(),
            raw_df["iv"].to_numpy(),
            grid_size=60,
            smoothing=smooth_val,
        )
    except ValueError as exc:
        return "—", "—", "—", message_figure(f"Cannot build surface: {exc}")

    spot = data["spot"]
    ticker_clean = data["ticker"]
    option_type = data["option_type"]

    iv_min = raw_df["iv"].min() * 100.0
    iv_max = raw_df["iv"].max() * 100.0

    fig = go.Figure()
    fig.add_trace(
        go.Surface(
            x=K_grid,
            y=T_grid,
            z=IV_grid * 100.0,
            colorscale=SURFACE_SCALE,
            colorbar=dict(title="IV (%)", thickness=10, len=0.6, outlinewidth=0),
            opacity=0.9,
            name="Interpolated surface",
        )
    )

    if show_points and "show" in show_points:
        for source, label, color in (("mid", "Bid/ask mid quotes", INK), ("last", "Last-trade quotes", LOSS)):
            points = raw_df[raw_df["price_source"] == source]
            if points.empty:
                continue
            fig.add_trace(
                go.Scatter3d(
                    x=points["strike"],
                    y=points["T"],
                    z=points["iv"] * 100.0,
                    mode="markers",
                    marker=dict(size=3, color=color, opacity=0.6),
                    name=label,
                )
            )

    fig.update_layout(
        title=dict(
            text=f"{ticker_clean} {'OTM' if option_type == 'otm' else option_type} options",
            font=dict(size=13),
            x=0,
        ),
        scene=dict(
            xaxis_title="Strike",
            yaxis_title="Years to expiry",
            zaxis_title="Implied volatility (%)",
        ),
        margin=dict(l=0, r=0, b=0, t=40),
        template=TEMPLATE,
        legend=dict(orientation="h", x=0, y=0, yanchor="bottom"),
    )

    return (
        f"${spot:.2f}",
        f"{len(raw_df)}",
        f"{iv_min:.1f}% – {iv_max:.1f}%",
        fig,
    )
