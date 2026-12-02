import json

import numpy as np
import plotly.graph_objs as go
from dash import ALL, Input, Output, State, callback, callback_context, dcc, html, register_page

from options import OptionContract, OptionStrategy

register_page(__name__, path="/", name="Strategy Payoff", order=0)


def plot_strategy_plotly(S, payoff, parity=None):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=S, y=payoff, mode="lines", name="Strategy Payoff"))
    if parity is not None:
        fig.add_trace(
            go.Scatter(x=S, y=parity, mode="lines", name="Parity", line=dict(dash="dash"))
        )
    fig.update_layout(
        title="Options Strategy Payoff / Parity",
        xaxis_title="Underlying Price (S)",
        yaxis_title="Profit / Loss",
        template="plotly_white",
    )
    return fig


layout = html.Div(
    children=[
        html.H1(
            "Interactive Options Strategy Dashboard",
            className="text-4xl font-bold text-center text-gray-800 mb-8",
        ),
        # Graph Settings Container
        html.Div(
            className="bg-white p-6 rounded-xl shadow-lg mb-8",
            children=[
                html.H3("Chart Range", className="text-xl font-semibold text-gray-700 mb-4"),
                html.Div(
                    [
                        html.Div(
                            [
                                html.Label(
                                    "Min Underlying Price (S)",
                                    className="block text-sm font-medium text-gray-600",
                                ),
                                dcc.Input(
                                    id="S_min",
                                    type="number",
                                    value=50,
                                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2",
                                ),
                            ],
                            className="w-1/3",
                        ),
                        html.Div(
                            [
                                html.Label(
                                    "Max Underlying Price (S)",
                                    className="block text-sm font-medium text-gray-600",
                                ),
                                dcc.Input(
                                    id="S_max",
                                    type="number",
                                    value=150,
                                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2",
                                ),
                            ],
                            className="w-1/3",
                        ),
                        html.Div(
                            [
                                html.Label(
                                    "Data Points",
                                    className="block text-sm font-medium text-gray-600",
                                ),
                                dcc.Input(
                                    id="S_points",
                                    type="number",
                                    value=500,
                                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2",
                                ),
                            ],
                            className="w-1/3",
                        ),
                    ],
                    className="flex space-x-6",
                ),
            ],
        ),
        # Contracts Container
        html.Div(
            className="bg-white p-6 rounded-xl shadow-lg mb-8",
            children=[
                html.Div(
                    [
                        html.H3("Contracts", className="text-xl font-semibold text-gray-700 mb-4"),
                        html.Button(
                            "▼",
                            id="toggle-contracts-button",
                            n_clicks=0,
                            className="text-xl font-bold p-1 hover:text-green-600 transition duration-150",
                        ),
                    ],
                    className="flex justify-between items-center mb-4 border-b pb-3",
                ),
                html.Div(
                    id="collapsible-content",
                    style={"display": "block"},
                    children=[
                        html.Div(id="contracts-container", children=[]),
                        html.Button(
                            "➕ Add Contract",
                            id="add-contract",
                            n_clicks=0,
                            className="mt-4 px-4 py-2 bg-green-500 text-white font-medium rounded-lg hover:bg-green-600 transition duration-150",
                        ),
                    ],
                ),
            ],
        ),
        html.Hr(className="my-8 border-gray-300"),
        html.Div(
            className="bg-white p-6 rounded-xl shadow-lg",
            children=[dcc.Graph(id="payoff-graph")],
        ),
    ]
)


@callback(
    Output("contracts-container", "children"),
    Input("add-contract", "n_clicks"),
    Input({"type": "remove-contract", "index": ALL}, "n_clicks"),
    State("contracts-container", "children"),
)
def update_contracts(add_clicks, remove_clicks, children):
    if children is None:
        children = []

    ctx = callback_context
    if not ctx.triggered:
        return children

    triggered_id = ctx.triggered[0]["prop_id"].split(".")[0]

    if triggered_id == "add-contract":
        existing_indices = [c["props"]["id"]["index"] for c in children]
        new_index = max(existing_indices, default=-1) + 1

        input_class = "border border-gray-300 rounded-md shadow-sm p-2 w-full text-sm"
        dropdown_class = "border border-gray-300 rounded-md shadow-sm text-sm"

        new_row = html.Div(
            [
                html.Div(
                    [
                        dcc.Dropdown(
                            ["call", "put", "underlying"],
                            "call",
                            id={"type": "option_type", "index": new_index},
                            className=dropdown_class,
                        )
                    ],
                    className="w-1/6",
                ),
                html.Div(
                    [
                        dcc.Dropdown(
                            ["long", "short"],
                            "long",
                            id={"type": "position", "index": new_index},
                            className=dropdown_class,
                        )
                    ],
                    className="w-1/6",
                ),
                html.Div(
                    [
                        dcc.Input(
                            id={"type": "strike", "index": new_index},
                            type="number",
                            value=100,
                            placeholder="Strike",
                            className=input_class,
                        )
                    ],
                    className="w-1/6",
                ),
                html.Div(
                    [
                        dcc.Input(
                            id={"type": "premium", "index": new_index},
                            type="number",
                            value=5,
                            placeholder="Premium",
                            className=input_class,
                        )
                    ],
                    className="w-1/6",
                ),
                html.Div(
                    [
                        dcc.Input(
                            id={"type": "quantity", "index": new_index},
                            type="number",
                            value=1,
                            placeholder="Quantity",
                            className=input_class,
                        )
                    ],
                    className="w-1/6",
                ),
                html.Div(
                    [
                        html.Button(
                            "➖ Remove",
                            id={"type": "remove-contract", "index": new_index},
                            n_clicks=0,
                            className="px-3 py-1 bg-red-500 text-white font-medium rounded-lg hover:bg-red-600 transition duration-150 w-full",
                        )
                    ],
                    className="w-1/6 flex items-center justify-center",
                ),
            ],
            className="flex space-x-3 mb-3 items-center",
            id={"type": "contract-row", "index": new_index},
        )
        children.append(new_row)
    else:
        remove_index = json.loads(triggered_id)["index"]
        children = [c for c in children if c["props"]["id"]["index"] != remove_index]

    return children


@callback(
    Output("payoff-graph", "figure"),
    Input({"type": "option_type", "index": ALL}, "value"),
    Input({"type": "position", "index": ALL}, "value"),
    Input({"type": "strike", "index": ALL}, "value"),
    Input({"type": "premium", "index": ALL}, "value"),
    Input({"type": "quantity", "index": ALL}, "value"),
    Input("S_min", "value"),
    Input("S_max", "value"),
    Input("S_points", "value"),
)
def update_graph(option_types, positions, strikes, premiums, quantities, S_min, S_max, S_points):
    if S_min is None or S_max is None or S_points is None or S_min >= S_max or S_points < 2:
        return go.Figure().update_layout(
            title="Enter a valid price range (S_min < S_max, Data Points >= 2)",
            template="plotly_white",
        )

    S = np.linspace(S_min, S_max, int(S_points))
    contracts = [
        OptionContract(t, p, k, pr, q)
        for t, p, k, pr, q in zip(option_types, positions, strikes, premiums, quantities)
        if t is not None and p is not None and k is not None and pr is not None and q is not None
    ]
    strategy = OptionStrategy(contracts)
    payoff = strategy.total_payoff(S)
    return plot_strategy_plotly(S, payoff)


@callback(
    Output("collapsible-content", "style"),
    Output("toggle-contracts-button", "children"),
    Input("toggle-contracts-button", "n_clicks"),
    State("collapsible-content", "style"),
)
def toggle_contracts_visibility(n_clicks, style):
    if n_clicks is None or n_clicks == 0:
        return {"display": "block"}, "▼"
    if style and style.get("display") == "block":
        return {"display": "none"}, "▶"
    return {"display": "block"}, "▼"
