import pytest
from dash._callback_context import context_value
from dash._utils import AttributeDict
from dash.exceptions import PreventUpdate

import app  # noqa: F401  (creates the Dash app, which registers the pages)
from pages.strategy import update_contracts

SAVED = [{"option_type": "put", "position": "short", "strike": 95, "premium": 2.5, "quantity": 3}]
LOAD_TRIGGERS = [
    {"prop_id": "st-load-preset.n_clicks", "value": 0},
    {"prop_id": "add-contract.n_clicks", "value": 0},
]


def call_update_contracts(triggered, saved, ready):
    """Call the callback as Dash would for a page with no contract rows yet."""
    token = context_value.set(AttributeDict(triggered_inputs=triggered))
    try:
        return update_contracts(
            0, [], 0, [], [], [], [], [], [], saved, None, 100, 30, 20, 4.5, 0, ready
        )
    finally:
        context_value.reset(token)


@pytest.mark.parametrize("triggered", [[], LOAD_TRIGGERS])
def test_page_load_restores_saved_contracts(triggered):
    rows, legs, ready = call_update_contracts(triggered, SAVED, ready=False)
    assert len(rows) == 1
    assert legs == SAVED
    assert ready is True


def test_unclicked_buttons_are_ignored_after_restore():
    with pytest.raises(PreventUpdate):
        call_update_contracts(LOAD_TRIGGERS, SAVED, ready=True)


def test_add_contract_appends_a_row():
    clicked = [{"prop_id": "add-contract.n_clicks", "value": 1}]
    rows, legs, _ = call_update_contracts(clicked, [], ready=True)
    assert len(rows) == len(legs) == 1
