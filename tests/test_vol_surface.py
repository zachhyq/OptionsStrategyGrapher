from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from options.black_scholes import black_scholes_price
from options import vol_surface
from options.vol_surface import build_vol_surface_grid, compute_implied_volatility


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("true_vol", [0.12, 0.25, 0.60])
def test_compute_implied_volatility_recovers_sigma(option_type, true_vol):
    S, K, T, r = 100.0, 105.0, 0.5, 0.04
    price = black_scholes_price(S, K, T, r, true_vol, option_type)
    iv = compute_implied_volatility(price, S, K, T, r, option_type)
    assert iv == pytest.approx(true_vol, abs=1e-5)


def test_compute_implied_volatility_deep_itm_fallback():
    # Deep ITM call has very small vega, exercising the Brent fallback
    S, K, T, r, true_vol = 150.0, 80.0, 0.25, 0.04, 0.30
    price = black_scholes_price(S, K, T, r, true_vol, "call")
    iv = compute_implied_volatility(price, S, K, T, r, "call")
    assert iv == pytest.approx(true_vol, abs=1e-4)


def test_compute_implied_volatility_no_arbitrage_bounds():
    # Price below intrinsic returns None
    assert compute_implied_volatility(5.0, 110.0, 100.0, 0.5, 0.04, "call") is None
    # Call price >= S returns None
    assert compute_implied_volatility(110.0, 110.0, 100.0, 0.5, 0.04, "call") is None
    # Put price below discounted intrinsic returns None
    assert compute_implied_volatility(5.0, 90.0, 100.0, 0.5, 0.04, "put") is None


def test_build_vol_surface_grid_shape_and_validation():
    strikes = np.array([90.0, 100.0, 110.0, 90.0, 100.0, 110.0])
    maturities = np.array([0.25, 0.25, 0.25, 1.0, 1.0, 1.0])
    ivs = np.array([0.24, 0.20, 0.22, 0.26, 0.22, 0.24])

    K_grid, T_grid, IV_grid = build_vol_surface_grid(strikes, maturities, ivs, grid_size=20)
    assert K_grid.shape == (20, 20)
    assert T_grid.shape == (20, 20)
    assert IV_grid.shape == (20, 20)
    assert np.isfinite(IV_grid).all()

    with pytest.raises(ValueError):
        build_vol_surface_grid(np.array([100.0, 100.0]), np.array([0.25, 0.5]), np.array([0.2, 0.25]))


def test_build_vol_surface_grid_smoothing_reduces_noise():
    strikes = np.array([90.0, 100.0, 110.0, 90.0, 100.0, 110.0])
    maturities = np.array([0.25, 0.25, 0.25, 1.0, 1.0, 1.0])
    noisy_ivs = np.array([0.24, 0.35, 0.22, 0.26, 0.15, 0.24])

    _, _, iv_exact = build_vol_surface_grid(strikes, maturities, noisy_ivs, grid_size=20, smoothing=0.0)
    _, _, iv_smooth = build_vol_surface_grid(strikes, maturities, noisy_ivs, grid_size=20, smoothing=0.5)

    assert np.std(iv_smooth) < np.std(iv_exact)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_implied_volatility_with_dividend_yield(option_type):
    price = black_scholes_price(100.0, 105.0, 0.5, 0.04, 0.25, option_type, 0.03)
    iv = compute_implied_volatility(price, 100.0, 105.0, 0.5, 0.04, option_type, q=0.03)
    assert iv == pytest.approx(0.25, abs=1e-5)


@pytest.fixture
def fake_ticker(monkeypatch):
    """A yfinance stand-in with one stale (no bid/ask) quote at strike 110."""
    quotes = pd.DataFrame(
        {
            "strike": [90.0, 100.0, 110.0],
            "bid": [11.0, 4.0, 0.0],
            "ask": [12.0, 5.0, 0.0],
            "lastPrice": [11.4, 4.4, 1.5],
            "openInterest": [50, 50, 50],
            "impliedVolatility": [0.2, 0.2, 0.2],
        }
    )
    ticker = SimpleNamespace(
        options=("2999-01-01",),
        fast_info={"lastPrice": 100.0},
        option_chain=lambda expiry: SimpleNamespace(calls=quotes, puts=quotes),
    )
    monkeypatch.setattr(vol_surface.yf, "Ticker", lambda symbol: ticker)


def test_last_price_fallback_is_opt_in(fake_ticker):
    _, df = vol_surface.get_option_chain_data("X", "call")
    assert df["strike"].tolist() == [90.0, 100.0]
    assert set(df["price_source"]) == {"mid"}

    _, df = vol_surface.get_option_chain_data("X", "call", allow_last_price=True)
    assert df["price_source"].tolist() == ["mid", "mid", "last"]
    assert df["mid_price"].iloc[-1] == pytest.approx(1.5)


def test_otm_mode_takes_puts_below_spot_and_calls_above(fake_ticker):
    _, df = vol_surface.get_option_chain_data("X", "otm", allow_last_price=True)
    assert list(zip(df["option_type"], df["strike"])) == [("call", 100.0), ("call", 110.0), ("put", 90.0)]


def test_falls_back_to_last_price_and_volume_without_live_data(monkeypatch):
    quotes = pd.DataFrame(
        {
            "strike": [90.0, 100.0, 110.0],
            "bid": [0.0, 0.0, 0.0],
            "ask": [0.0, 0.0, 0.0],
            "lastPrice": [11.4, 4.4, 1.5],
            "openInterest": [0, 0, 0],
            "volume": [50.0, np.nan, 20.0],
            "impliedVolatility": [0.0, 0.0, 0.0],
        }
    )
    # a far-from-spot quote that still carries a bid/ask and open interest
    stray = pd.DataFrame(
        {"strike": [10.0], "bid": [89.0], "ask": [91.0], "lastPrice": [90.0],
         "openInterest": [500], "volume": [0.0], "impliedVolatility": [0.0]}
    )
    quotes = pd.concat([stray, quotes], ignore_index=True)
    ticker = SimpleNamespace(
        options=("2999-01-01",),
        fast_info={"lastPrice": 100.0},
        option_chain=lambda expiry: SimpleNamespace(calls=quotes, puts=quotes),
    )
    monkeypatch.setattr(vol_surface.yf, "Ticker", lambda symbol: ticker)

    _, df = vol_surface.get_option_chain_data("X", "call")
    assert df["strike"].tolist() == [90.0, 110.0]
    assert set(df["price_source"]) == {"last"}

    _, df = vol_surface.get_option_chain_data("X", "call", min_open_interest=0)
    assert df["strike"].tolist() == [90.0, 110.0]
