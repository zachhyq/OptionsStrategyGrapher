from dash import html, register_page

register_page(__name__, path="/black-scholes", name="Black-Scholes", order=1)

layout = html.Div()
