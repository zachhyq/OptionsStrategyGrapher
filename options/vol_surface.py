"""Implied volatility surface modeling and data utilities."""

import datetime as dt
import math
from typing import Literal

import numpy as np
import pandas as pd
import yfinance as yf
from scipy import interpolate, optimize

from options.black_scholes import black_scholes_greeks, black_scholes_price

OptionType = Literal["call", "put"]


def _get_spot_price(ticker_obj: yf.Ticker, ticker: str) -> float:
    """Retrieve the latest spot price for a yfinance Ticker."""
    fast_info = getattr(ticker_obj, "fast_info", None)
    if fast_info is not None:
        last_price = fast_info.get("lastPrice") or fast_info.get("regularMarketPrice")
        if last_price is not None and last_price > 0:
            return float(last_price)

    hist = ticker_obj.history(period="5d")
    if hist.empty:
        raise ValueError(f"Could not retrieve spot price for ticker {ticker!r}")
    return float(hist["Close"].dropna().iloc[-1])


def get_option_chain_data(
    ticker: str,
    option_type: OptionType = "call",
    max_expiries: int = 8,
    min_open_interest: int = 10,
    moneyness_bounds: tuple[float, float] = (0.6, 1.4),
) -> tuple[float, pd.DataFrame]:
    """
    Fetch spot price and filtered option chain data from yfinance.

    Returns `(S, df)` where `df` has columns:
    `['strike', 'expiry', 'T', 'mid_price', 'yf_iv']`.
    """
    opt = option_type.lower()
    if opt not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")

    ticker_obj = yf.Ticker(ticker)
    expirations = ticker_obj.options
    if not expirations:
        raise ValueError(f"No option expirations found for ticker {ticker!r}")

    S = _get_spot_price(ticker_obj, ticker)
    today = dt.date.today()
    min_strike, max_strike = S * moneyness_bounds[0], S * moneyness_bounds[1]

    frames: list[pd.DataFrame] = []
    for expiry in expirations[:max_expiries]:
        T = (dt.date.fromisoformat(expiry) - today).days / 365.0
        if T <= 0:
            continue

        chain = ticker_obj.option_chain(expiry)
        df = chain.calls if opt == "call" else chain.puts
        if df.empty:
            continue

        df = df.copy()
        df["openInterest"] = df["openInterest"].fillna(0)
        mask = (
            (df["bid"] > 0)
            & (df["ask"] > df["bid"])
            & (df["openInterest"] >= min_open_interest)
            & (df["strike"] >= min_strike)
            & (df["strike"] <= max_strike)
        )
        filtered = df.loc[mask, ["strike", "bid", "ask", "impliedVolatility"]].copy()
        if filtered.empty:
            continue

        filtered["expiry"] = expiry
        filtered["T"] = T
        filtered["mid_price"] = 0.5 * (filtered["bid"] + filtered["ask"])
        filtered = filtered.rename(columns={"impliedVolatility": "yf_iv"})
        frames.append(filtered[["strike", "expiry", "T", "mid_price", "yf_iv"]])

    if not frames:
        empty = pd.DataFrame(columns=["strike", "expiry", "T", "mid_price", "yf_iv"])
        return S, empty

    return S, pd.concat(frames, ignore_index=True)


def compute_implied_volatility(
    market_price: float,
    S: float,
    K: float,
    T: float,
    r: float,
    option_type: OptionType = "call",
    tol: float = 1e-6,
    max_iter: int = 100,
) -> float | None:
    """
    Solve for implied volatility sigma such that:
        black_scholes_price(S, K, T, r, sigma, option_type) == market_price

    Uses Newton-Raphson with Vega and falls back to Brent's method if needed.
    Returns `None` if the price violates no-arbitrage bounds or no root exists.
    """
    opt = option_type.lower()
    if opt not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")

    if T <= 0 or S <= 0 or K <= 0:
        return None

    disc_K = K * math.exp(-r * T)
    if opt == "call":
        lower_bound = max(S - disc_K, 0.0)
        upper_bound = S
    else:
        lower_bound = max(disc_K - S, 0.0)
        upper_bound = disc_K

    if market_price <= lower_bound or market_price >= upper_bound:
        return None

    # 1. Newton-Raphson
    sigma = 0.25
    for _ in range(max_iter):
        greeks = black_scholes_greeks(S, K, T, r, sigma, opt)
        diff = greeks["price"] - market_price
        if abs(diff) < tol:
            return float(sigma)

        vega = greeks["vega"]
        if vega < 1e-8:
            break

        next_sigma = sigma - diff / vega
        if not (1e-4 < next_sigma < 5.0):
            break
        sigma = next_sigma

    # 2. Brent's method fallback
    try:
        iv = optimize.brentq(
            lambda s: black_scholes_price(S, K, T, r, s, opt) - market_price,
            1e-4,
            5.0,
            xtol=tol,
            maxiter=max_iter,
        )
        return float(iv)
    except ValueError:
        return None


def build_vol_surface_grid(
    strikes: np.ndarray,
    maturities: np.ndarray,
    ivs: np.ndarray,
    grid_size: int = 40,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Interpolate scattered (strike, T, iv) market points onto a regular 2D grid
    for Plotly's `go.Surface(x=K_grid, y=T_grid, z=IV_grid)`.
    """
    strikes_arr = np.asarray(strikes, dtype=float)
    maturities_arr = np.asarray(maturities, dtype=float)
    ivs_arr = np.asarray(ivs, dtype=float)

    valid = np.isfinite(strikes_arr) & np.isfinite(maturities_arr) & np.isfinite(ivs_arr)
    strikes_arr = strikes_arr[valid]
    maturities_arr = maturities_arr[valid]
    ivs_arr = ivs_arr[valid]

    if len(ivs_arr) < 4 or len(np.unique(strikes_arr)) < 2 or len(np.unique(maturities_arr)) < 2:
        raise ValueError("Need at least 4 valid points across >=2 strikes and >=2 maturities")

    k_lin = np.linspace(strikes_arr.min(), strikes_arr.max(), grid_size)
    t_lin = np.linspace(maturities_arr.min(), maturities_arr.max(), grid_size)
    K_grid, T_grid = np.meshgrid(k_lin, t_lin)

    IV_grid = interpolate.griddata(
        (strikes_arr, maturities_arr),
        ivs_arr,
        (K_grid, T_grid),
        method="linear",
    )
    return K_grid, T_grid, IV_grid


def get_volatility_surface(
    ticker: str,
    r: float = 0.045,
    option_type: OptionType = "call",
    max_expiries: int = 8,
    min_open_interest: int = 10,
) -> dict:
    """
    End-to-end helper for the Dash page:
    1. Fetch option chain data for `ticker`.
    2. Compute implied volatility for each quote.
    3. Filter out failed/outlier IVs.
    4. Interpolate onto a 2D surface grid.
    """
    S, df = get_option_chain_data(
        ticker,
        option_type=option_type,
        max_expiries=max_expiries,
        min_open_interest=min_open_interest,
    )
    if df.empty:
        raise ValueError(f"No liquid {option_type} options found for {ticker!r}")

    df = df.copy()
    df["iv"] = [
        compute_implied_volatility(row.mid_price, S, row.strike, row.T, r, option_type)
        for row in df.itertuples(index=False)
    ]
    df = df.dropna(subset=["iv"])
    df = df[(df["iv"] >= 0.01) & (df["iv"] <= 3.0)].reset_index(drop=True)

    K_grid, T_grid, IV_grid = build_vol_surface_grid(
        df["strike"].to_numpy(),
        df["T"].to_numpy(),
        df["iv"].to_numpy(),
    )
    return {
        "spot": S,
        "K_grid": K_grid,
        "T_grid": T_grid,
        "IV_grid": IV_grid,
        "raw_df": df,
    }
