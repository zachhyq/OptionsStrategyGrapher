import math

import numpy as np
import pytest

from options.black_scholes import black_scholes_greeks, black_scholes_price


def test_known_reference_prices():
    # Classic benchmark: S=100, K=100, T=1, r=5%, sigma=20%
    call_price = black_scholes_price(100.0, 100.0, 1.0, 0.05, 0.20, "call")
    put_price = black_scholes_price(100.0, 100.0, 1.0, 0.05, 0.20, "put")

    assert call_price == pytest.approx(10.45058357, rel=1e-6)
    assert put_price == pytest.approx(5.57352602, rel=1e-6)


@pytest.mark.parametrize(
    "S,K,T,r,sigma",
    [
        (100.0, 100.0, 1.0, 0.05, 0.20),
        (120.0, 95.0, 0.5, 0.03, 0.35),
        (80.0, 110.0, 2.0, 0.01, 0.15),
    ],
)
def test_put_call_parity(S, K, T, r, sigma):
    call_price = black_scholes_price(S, K, T, r, sigma, "call")
    put_price = black_scholes_price(S, K, T, r, sigma, "put")
    rhs = S - K * math.exp(-r * T)
    assert call_price - put_price == pytest.approx(rhs, abs=1e-9)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_greeks_match_finite_differences(option_type):
    S, K, T, r, sigma = 105.0, 100.0, 0.75, 0.04, 0.25
    greeks = black_scholes_greeks(S, K, T, r, sigma, option_type)

    h_S = 1e-4
    fd_delta = (
        black_scholes_price(S + h_S, K, T, r, sigma, option_type)
        - black_scholes_price(S - h_S, K, T, r, sigma, option_type)
    ) / (2.0 * h_S)

    h_gamma = 1e-2
    fd_gamma = (
        black_scholes_price(S + h_gamma, K, T, r, sigma, option_type)
        - 2.0 * black_scholes_price(S, K, T, r, sigma, option_type)
        + black_scholes_price(S - h_gamma, K, T, r, sigma, option_type)
    ) / (h_gamma**2)

    h_T = 1e-5
    # Theta is dV/dt = -dV/dT
    fd_theta = -(
        black_scholes_price(S, K, T + h_T, r, sigma, option_type)
        - black_scholes_price(S, K, T - h_T, r, sigma, option_type)
    ) / (2.0 * h_T)

    h_vol = 1e-5
    fd_vega = (
        black_scholes_price(S, K, T, r, sigma + h_vol, option_type)
        - black_scholes_price(S, K, T, r, sigma - h_vol, option_type)
    ) / (2.0 * h_vol)

    h_r = 1e-5
    fd_rho = (
        black_scholes_price(S, K, T, r + h_r, sigma, option_type)
        - black_scholes_price(S, K, T, r - h_r, sigma, option_type)
    ) / (2.0 * h_r)

    assert greeks["delta"] == pytest.approx(fd_delta, rel=1e-5)
    assert greeks["gamma"] == pytest.approx(fd_gamma, rel=1e-4)
    assert greeks["theta"] == pytest.approx(fd_theta, rel=1e-5)
    assert greeks["vega"] == pytest.approx(fd_vega, rel=1e-5)
    assert greeks["rho"] == pytest.approx(fd_rho, rel=1e-5)


def test_call_put_greek_identities():
    S, K, T, r, sigma = 100.0, 105.0, 0.5, 0.05, 0.30
    c = black_scholes_greeks(S, K, T, r, sigma, "call")
    p = black_scholes_greeks(S, K, T, r, sigma, "put")

    assert c["delta"] - p["delta"] == pytest.approx(1.0, abs=1e-9)
    assert c["gamma"] == pytest.approx(p["gamma"], abs=1e-9)
    assert c["vega"] == pytest.approx(p["vega"], abs=1e-9)


def test_vectorized_matches_scalar():
    S_arr = np.array([80.0, 100.0, 120.0])
    prices = black_scholes_price(S_arr, 100.0, 1.0, 0.05, 0.20, "call")
    assert isinstance(prices, np.ndarray)
    for i, s in enumerate(S_arr):
        assert prices[i] == pytest.approx(black_scholes_price(float(s), 100.0, 1.0, 0.05, 0.20, "call"))


def test_edge_cases_and_validation():
    assert black_scholes_price(110.0, 100.0, 0.0, 0.05, 0.20, "call") == pytest.approx(10.0)
    assert black_scholes_price(110.0, 100.0, 0.0, 0.05, 0.20, "put") == pytest.approx(0.0)
    assert black_scholes_price(100.0, 100.0, 1.0, 0.05, 0.0, "call") == pytest.approx(
        100.0 - 100.0 * math.exp(-0.05)
    )

    with pytest.raises(ValueError):
        black_scholes_price(100.0, 100.0, 1.0, 0.05, 0.20, "straddle")
