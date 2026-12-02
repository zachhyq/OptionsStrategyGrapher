from dash import html, register_page

register_page(__name__, path="/vol-surface", name="Volatility Surface", order=2)

layout = html.Div()
