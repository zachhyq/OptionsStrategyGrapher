from dash import ALL, Dash, Input, Output, State, dcc, html, page_container, page_registry

app = Dash(__name__, use_pages=True)
app.title = "Options Strategy Grapher"

app.layout = html.Div(
    children=[
        dcc.Location(id="url"),
        dcc.Store(id="strategy-store", storage_type="session"),
        html.Header(
            className="header",
            children=[
                html.Div("Options Strategy Grapher", className="brand"),
                html.Nav(
                    className="nav",
                    children=[
                        dcc.Link(
                            page["name"],
                            href=page["relative_path"],
                            id={"type": "nav-link", "path": page["relative_path"]},
                        )
                        for page in page_registry.values()
                    ],
                ),
            ],
        ),
        page_container,
    ],
)

# Mark the current page in the navigation.
app.clientside_callback(
    """
    function(pathname, ids) {
        setTimeout(() => document.querySelectorAll(".nav a").forEach((a) => {
            if (a.getAttribute("href") === pathname) a.setAttribute("aria-current", "page");
            else a.removeAttribute("aria-current");
        }), 0);
        return window.dash_clientside.no_update;
    }
    """,
    Output("url", "hash"),
    Input("url", "pathname"),
    State({"type": "nav-link", "path": ALL}, "id"),
)

if __name__ == "__main__":
    app.run()  # set DASH_DEBUG=true for debug mode and hot reload
