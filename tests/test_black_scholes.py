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


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("S", [80.0, 98.0, 130.0])
def test_zero_vol_greeks_match_finite_differences(option_type, S):
    K, T, r, q = 100.0, 1.0, 0.05, 0.01
    greeks = black_scholes_greeks(S, K, T, r, 0.0, option_type, q)
    price = lambda s=S, t=T, rate=r: black_scholes_price(s, K, t, rate, 0.0, option_type, q)
    h = 1e-6
    assert greeks["delta"] == pytest.approx((price(s=S + h) - price(s=S - h)) / (2 * h), abs=1e-6)
    assert greeks["theta"] == pytest.approx(-(price(t=T + h) - price(t=T - h)) / (2 * h), abs=1e-6)
    assert greeks["rho"] == pytest.approx((price(rate=r + h) - price(rate=r - h)) / (2 * h), abs=1e-6)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_dividend_yield_greeks_match_finite_differences(option_type):
    base = dict(S=105.0, K=100.0, T=0.75, r=0.04, sigma=0.25)
    q, h = 0.03, 1e-5
    greeks = black_scholes_greeks(**base, option_type=option_type, q=q)

    def slope(name):
        up = black_scholes_price(**{**base, name: base[name] + h}, option_type=option_type, q=q)
        down = black_scholes_price(**{**base, name: base[name] - h}, option_type=option_type, q=q)
        return (up - down) / (2 * h)

    assert greeks["delta"] == pytest.approx(slope("S"), rel=1e-5)
    assert greeks["theta"] == pytest.approx(-slope("T"), rel=1e-5)
    assert greeks["vega"] == pytest.approx(slope("sigma"), rel=1e-5)
    assert greeks["rho"] == pytest.approx(slope("r"), rel=1e-5)


def test_put_call_parity_with_dividend_yield():
    S, K, T, r, sigma, q = 100.0, 95.0, 1.5, 0.05, 0.25, 0.02
    call = black_scholes_price(S, K, T, r, sigma, "call", q)
    put = black_scholes_price(S, K, T, r, sigma, "put", q)
    assert call - put == pytest.approx(S * math.exp(-q * T) - K * math.exp(-r * T), abs=1e-9)
