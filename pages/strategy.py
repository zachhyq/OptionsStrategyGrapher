import numpy as np
import plotly.graph_objs as go
from dash import ALL, Input, Output, State, callback, ctx, dcc, html, register_page
from dash.exceptions import PreventUpdate

from options import OptionContract, OptionStrategy
from options.presets import PRESETS, build_preset
from pages._components import (
    ACCENT,
    ACCENT_LIGHT,
    INK,
    LOSS_FILL,
    PROFIT_FILL,
    TEMPLATE,
    add_spot_line,
    field,
    graph,
    message_figure,
    metric,
    number_input,
    workbench,
)

register_page(__name__, path="/", name="Strategy payoff", order=0)

LEG_FIELDS = ("option_type", "position", "strike", "premium", "quantity")
DEFAULT_LEG = {"option_type": "call", "position": "long", "strike": 100, "premium": 5, "quantity": 1}
SESSION = {"persistence": True, "persistence_type": "session"}


def contract_row(index: int, leg: dict) -> html.Div:
    def dropdown(name, choices):
        options = [{"label": c.capitalize(), "value": c} for c in choices]
        return html.Div(
            dcc.Dropdown(options, leg[name], id={"type": name, "index": index}, clearable=False)
        )

    def number(name):
        return html.Div(
            dcc.Input(
                id={"type": name, "index": index},
                type="number",
                value=leg[name],
                placeholder=name.capitalize(),
                className="input",
            )
        )

    return html.Div(
        [
            dropdown("option_type", ["call", "put", "underlying"]),
            dropdown("position", ["long", "short"]),
            number("strike"),
            number("premium"),
            number("quantity"),
            html.Button(
                "Remove",
                id={"type": "remove-contract", "index": index},
                n_clicks=0,
                className="text-button",
            ),
        ],
        className="leg-row",
        id={"type": "contract-row", "index": index},
    )


layout = workbench(
    inputs=[
        html.H2("Model"),
        html.Div(
            className="fields",
            children=[
                field("Spot price", number_input("st-spot", 100, **SESSION)),
                field("Days to expiry", number_input("st-days", 30, min=0, **SESSION)),
                field("Volatility σ (%)", number_input("st-vol", 20, min=0, **SESSION)),
                field("Risk-free rate (%)", number_input("st-rate", 4.5, step=0.25, **SESSION)),
                field("Dividend yield (%)", number_input("st-div", 0, step=0.1, **SESSION)),
            ],
        ),
        html.H2("Chart range"),
        html.Div(
            className="fields",
            children=[
                field("Lowest price", number_input("S_min", 50, **SESSION)),
                field("Highest price", number_input("S_max", 150, **SESSION)),
                field("Data points", number_input("S_points", 500, **SESSION)),
            ],
        ),
    ],
    results=[
        dcc.Store(id="strategy-ready", data=False),
        html.H1("Strategy payoff", className="title-row"),
        html.Div(
            className="figures",
            children=[
                metric("Net premium", "st-metric-premium"),
                metric("Max profit", "st-metric-profit", "profit"),
                metric("Max loss", "st-metric-loss", "loss"),
                metric("Breakevens", "st-metric-breakevens"),
            ],
        ),
        html.Div(
            className="figures small",
            children=[
                metric("Delta Δ", "st-metric-delta"),
                metric("Gamma Γ", "st-metric-gamma"),
                metric("Theta per day", "st-metric-theta"),
                metric("Vega per 1%", "st-metric-vega"),
                metric("Rho per 1%", "st-metric-rho"),
            ],
        ),
        html.Div(graph("payoff-graph", 420), className="chart"),
        html.Section(
            className="section contracts",
            children=[
                html.Div(
                    className="section-head",
                    children=[
                        html.H2("Contracts"),
                        html.Button("Hide", id="toggle-contracts-button", n_clicks=0, className="text-button"),
                    ],
                ),
                html.Div(
                    id="collapsible-content",
                    style={"display": "block"},
                    children=[
                        html.Div(
                            className="preset-row",
                            children=[
                                html.Div(
                                    dcc.Dropdown(
                                        id="st-preset",
                                        options=[{"label": v[0], "value": k} for k, v in PRESETS.items()],
                                        placeholder="Choose a preset",
                                    )
                                ),
                                html.Button("Load preset", id="st-load-preset", n_clicks=0, className="button"),
                            ],
                        ),
                        html.Div(
                            className="leg-row leg-header",
                            children=[
                                html.Div(name)
                                for name in ("Type", "Position", "Strike or entry", "Premium", "Quantity", "")
                            ],
                        ),
                        html.Div(id="contracts-container", children=[]),
                        html.Button("Add contract", id="add-contract", n_clicks=0, className="button primary add-row"),
                    ],
                ),
            ],
        ),
    ],
)


def _legs_from_values(*columns) -> list[dict]:
    return [dict(zip(LEG_FIELDS, values)) for values in zip(*columns)]


def _leg_states(dependency):
    return [dependency({"type": name, "index": ALL}, "value") for name in LEG_FIELDS]


@callback(
    Output("contracts-container", "children"),
    Output("strategy-store", "data"),
    Output("strategy-ready", "data"),
    Input("add-contract", "n_clicks"),
    Input({"type": "remove-contract", "index": ALL}, "n_clicks"),
    Input("st-load-preset", "n_clicks"),
    State({"type": "remove-contract", "index": ALL}, "id"),
    *_leg_states(State),
    State("strategy-store", "data"),
    State("st-preset", "value"),
    State("st-spot", "value"),
    State("st-days", "value"),
    State("st-vol", "value"),
    State("st-rate", "value"),
    State("st-div", "value"),
    State("strategy-ready", "data"),
)
def update_contracts(
    _add, _remove, _load, row_ids, types, positions, strikes, premiums, quantities,
    saved, preset, spot, days, vol, rate, div, ready,
):
    """Restore, add, remove or replace contract rows, keeping the session store in step."""
    indices = [row_id["index"] for row_id in row_ids]
    legs = _legs_from_values(types, positions, strikes, premiums, quantities)
    next_index = max(indices, default=-1) + 1
    trigger = ctx.triggered_id
    clicked = bool(ctx.triggered and ctx.triggered[0]["value"])

    # On page load Dash may report the buttons as triggers, so rely on the ready flag instead.
    if not ready:  # rebuild rows from the session store
        legs = saved or []
        indices = list(range(len(legs)))
    elif not clicked:  # fired only because buttons were (re)created
        raise PreventUpdate
    elif trigger == "add-contract":
        legs.append(dict(DEFAULT_LEG))
        indices.append(next_index)
    elif trigger == "st-load-preset":
        if not preset or spot is None or spot <= 0:
            raise PreventUpdate
        legs = build_preset(
            preset,
            spot,
            T=max(days or 0, 0) / 365.0,
            r=(rate or 0) / 100.0,
            sigma=max(vol or 0, 0) / 100.0,
            q=(div or 0) / 100.0,
        )
        indices = list(range(next_index, next_index + len(legs)))  # fresh ids reset the inputs
    else:
        position = indices.index(trigger["index"])
        del indices[position], legs[position]

    return [contract_row(i, leg) for i, leg in zip(indices, legs)], legs, True


@callback(
    Output("strategy-store", "data", allow_duplicate=True),
    *_leg_states(Input),
    State("strategy-ready", "data"),
    prevent_initial_call=True,
)
def save_leg_edits(types, positions, strikes, premiums, quantities, ready):
    if not ready:  # rows not restored yet; don't overwrite the saved strategy
        raise PreventUpdate
    return _legs_from_values(types, positions, strikes, premiums, quantities)


def _build_strategy(legs: list[dict]) -> OptionStrategy:
    """Build a strategy from the legs that are completely and sensibly filled in."""
    return OptionStrategy(
        [
            OptionContract(**leg)
            for leg in legs
            if all(leg[name] is not None for name in LEG_FIELDS)
            and (leg["option_type"] == "underlying" or leg["strike"] > 0)
        ]
    )


def _format_pnl(value: float) -> str:
    if np.isinf(value):
        return "Unlimited"
    return f"-${abs(value):,.2f}" if value < -0.005 else f"${abs(value):,.2f}"


def plot_strategy_plotly(S, curves, spot=None):
    """curves: list of (name, values, line style) tuples; the first is the payoff at expiry."""
    fig = go.Figure()
    if curves:
        expiry = curves[0][1]
        for values, fill in ((np.maximum(expiry, 0), PROFIT_FILL), (np.minimum(expiry, 0), LOSS_FILL)):
            fig.add_trace(
                go.Scatter(
                    x=S, y=values, mode="lines", line=dict(width=0), fill="tozeroy",
                    fillcolor=fill, hoverinfo="skip", showlegend=False,
                )
            )
    for name, values, line in curves:
        fig.add_trace(go.Scatter(x=S, y=values, mode="lines", name=name, line=line))
    fig.add_hline(y=0, line_color="#9aa0a8", line_width=1)
    if spot is not None and S[0] <= spot <= S[-1]:
        add_spot_line(fig, spot)
    fig.update_layout(
        xaxis_title="Underlying price",
        yaxis_title="Profit or loss",
        template=TEMPLATE,
        showlegend=True,
        hovermode="x unified",
    )
    return fig


@callback(
    Output("payoff-graph", "figure"),
    Output("st-metric-premium", "children"),
    Output("st-metric-profit", "children"),
    Output("st-metric-loss", "children"),
    Output("st-metric-breakevens", "children"),
    Output("st-metric-delta", "children"),
    Output("st-metric-gamma", "children"),
    Output("st-metric-theta", "children"),
    Output("st-metric-vega", "children"),
    Output("st-metric-rho", "children"),
    *_leg_states(Input),
    Input("S_min", "value"),
    Input("S_max", "value"),
    Input("S_points", "value"),
    Input("st-spot", "value"),
    Input("st-days", "value"),
    Input("st-vol", "value"),
    Input("st-rate", "value"),
    Input("st-div", "value"),
)
def update_graph(
    types, positions, strikes, premiums, quantities,
    S_min, S_max, S_points, spot, days, vol, rate, div,
):
    blank = ("—",) * 9
    if S_min is None or S_max is None or S_points is None or S_min < 0 or S_min >= S_max or S_points < 2:
        message = "Set a lowest price of 0 or more, below the highest price, with at least 2 data points."
        return (message_figure(message), *blank)

    S = np.linspace(S_min, S_max, int(S_points))
    strategy = _build_strategy(_legs_from_values(types, positions, strikes, premiums, quantities))

    if not strategy.contracts:
        return (message_figure("Add a contract to see its payoff."), *blank)

    curves = [("At expiry", strategy.total_payoff(S), dict(color=INK, width=2.5))]

    breakevens = strategy.breakevens()
    premium = strategy.net_premium()
    summary = (
        f"{_format_pnl(abs(premium))} {'credit' if premium < 0 else 'debit'}",
        _format_pnl(strategy.max_profit()),
        _format_pnl(strategy.max_loss()),
        ", ".join(f"{b:,.2f}" for b in breakevens) or "None",
    )

    greek_values = ("—",) * 5
    model_ok = days is not None and days > 0 and vol is not None and vol > 0
    if model_ok:
        T, sigma = days / 365.0, vol / 100.0
        r, q = (rate or 0) / 100.0, (div or 0) / 100.0
        curves += [
            (f"Today, {days:g} days left", strategy.value(S, T, r, sigma, q), dict(color=ACCENT, width=2)),
            (f"Halfway, {days / 2:g} days left", strategy.value(S, T / 2, r, sigma, q), dict(color=ACCENT_LIGHT, width=2, dash="dash")),
        ]
        if spot is not None and spot > 0:
            g = strategy.greeks(spot, T, r, sigma, q)
            greek_values = tuple(
                f"{value:.4f}"
                for value in (g["delta"], g["gamma"], g["theta"] / 365.0, g["vega"] / 100.0, g["rho"] / 100.0)
            )

    return (plot_strategy_plotly(S, curves, spot), *summary, *greek_values)


@callback(
    Output("collapsible-content", "style"),
    Output("toggle-contracts-button", "children"),
    Input("toggle-contracts-button", "n_clicks"),
    State("collapsible-content", "style"),
)
def toggle_contracts_visibility(n_clicks, style):
    if n_clicks is None or n_clicks == 0:
        return {"display": "block"}, "Hide"
    if style and style.get("display") == "block":
        return {"display": "none"}, "Show"
    return {"display": "block"}, "Hide"
