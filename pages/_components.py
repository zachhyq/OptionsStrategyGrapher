"""UI helpers shared by the Dash pages (the leading underscore keeps Dash from registering this)."""

import plotly.graph_objs as go
import plotly.io as pio
from dash import dcc, html

INK = "#17191c"
MUTED = "#60666e"
RULE = "#e3e5e8"
ACCENT = "#2347c5"
ACCENT_LIGHT = "#8c9fe0"
PROFIT = "#0f7b53"
LOSS = "#bd3a2f"
PROFIT_FILL = "rgba(15, 123, 83, 0.10)"
LOSS_FILL = "rgba(189, 58, 47, 0.10)"

GRAPH_CONFIG = {"displaylogo": False, "responsive": True}

_axis = dict(
    gridcolor="#eef0f2",
    linecolor=RULE,
    zeroline=False,
    ticks="",
    automargin=True,
    title=dict(font=dict(color=MUTED, size=12), standoff=12),
    tickfont=dict(color=MUTED, size=12),
)
pio.templates["grapher"] = go.layout.Template(
    layout=dict(
        font=dict(family="IBM Plex Sans, system-ui, sans-serif", color=INK, size=13),
        paper_bgcolor="white",
        plot_bgcolor="white",
        colorway=[ACCENT, MUTED],
        margin=dict(l=8, r=8, t=40, b=8),
        legend=dict(orientation="h", x=0, y=1.02, xanchor="left", yanchor="bottom"),
        hoverlabel=dict(bgcolor="white", bordercolor=RULE, font=dict(color=INK)),
        xaxis=_axis,
        yaxis=_axis,
    )
)
TEMPLATE = "grapher"


def message_figure(text: str = "") -> go.Figure:
    """An empty chart carrying a short explanation in the middle."""
    fig = go.Figure()
    fig.update_layout(template=TEMPLATE, xaxis_visible=False, yaxis_visible=False)
    if text:
        fig.add_annotation(
            text=text, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False, font=dict(color=MUTED)
        )
    return fig


def add_spot_line(fig: go.Figure, spot) -> None:
    fig.add_vline(
        x=spot,
        line=dict(color=MUTED, width=1, dash="dot"),
        annotation=dict(text=f"Spot {spot:g}", font=dict(color=MUTED, size=12)),
    )


def field(label: str, component, wide: bool = False) -> html.Div:
    return html.Div(
        [html.Label(label, className="label"), component],
        className="field wide" if wide else "field",
    )


def number_input(input_id: str, value, **kwargs) -> dcc.Input:
    return dcc.Input(id=input_id, type="number", value=value, className="input", **kwargs)


def metric(title: str, value_id: str, tone: str = "") -> html.Div:
    return html.Div(
        [
            html.Div(title, className="figure-label"),
            html.Div("—", id=value_id, className=f"figure-value {tone}".strip()),
        ]
    )


def graph(graph_id: str, height: int, **kwargs) -> dcc.Graph:
    return dcc.Graph(id=graph_id, config=GRAPH_CONFIG, style={"height": f"{height}px"}, **kwargs)


def workbench(inputs: list, results: list) -> html.Div:
    """Page frame: inputs in a side rail, results beside it."""
    return html.Div(
        [html.Aside(inputs, className="rail"), html.Main(results, className="main")],
        className="workbench",
    )
