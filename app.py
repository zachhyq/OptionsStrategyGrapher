from dash import Dash, dcc, html, page_container, page_registry

external_stylesheets = [
    "https://cdnjs.cloudflare.com/ajax/libs/tailwindcss/2.2.19/tailwind.min.css"
]

app = Dash(__name__, use_pages=True, external_stylesheets=external_stylesheets)
app.title = "Options Strategy Dashboard"

app.layout = html.Div(
    className="bg-gray-50 min-h-screen",
    children=[
        dcc.Store(id="strategy-store", storage_type="session"),
        html.Nav(
            className="bg-white shadow-sm border-b border-gray-200",
            children=[
                html.Div(
                    className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between",
                    children=[
                        html.Span(
                            "Options Strategy Grapher",
                            className="text-xl font-bold text-gray-800",
                        ),
                        html.Div(
                            className="flex space-x-6",
                            children=[
                                dcc.Link(
                                    page["name"],
                                    href=page["relative_path"],
                                    className="text-sm font-medium text-gray-600 hover:text-green-600 transition duration-150",
                                )
                                for page in page_registry.values()
                            ],
                        ),
                    ],
                )
            ],
        ),
        html.Div(
            className="p-8",
            style={"maxWidth": "1200px", "margin": "0 auto"},
            children=[page_container],
        ),
    ],
)

if __name__ == "__main__":
    app.run(debug=True)
