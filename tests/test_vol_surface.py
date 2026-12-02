import numpy as np
import pytest

from options.black_scholes import black_scholes_price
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
