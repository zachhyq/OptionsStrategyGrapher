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
ChainType = Literal["call", "put", "otm"]

# Below this share of quotes carrying a field, the feed is treated as not reporting it
MIN_FIELD_COVERAGE = 0.10

CHAIN_COLUMNS = ["strike", "expiry", "T", "mid_price", "yf_iv", "option_type", "price_source"]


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


def _has_two_sided_quote(quotes: pd.DataFrame) -> pd.Series:
    """True for rows with a usable bid/ask."""
    return (quotes["bid"] > 0) & (quotes["ask"] > quotes["bid"])


def _filter_quotes(
    quotes: pd.DataFrame,
    min_open_interest: int,
    strike_bounds: tuple[float, float],
    allow_last_price: bool,
    liquidity_column: str = "openInterest",
) -> pd.DataFrame:
    """Price each quote (bid/ask mid, optionally last trade) and apply liquidity filters."""
    df = quotes.copy()
    two_sided = _has_two_sided_quote(df)
    fallback = df["lastPrice"] if allow_last_price else np.nan
    df["mid_price"] = np.where(two_sided, 0.5 * (df["bid"] + df["ask"]), fallback)
    df["price_source"] = np.where(two_sided, "mid", "last")
    mask = (
        (df["mid_price"] > 0)
        & (df[liquidity_column].fillna(0) >= min_open_interest)
        & df["strike"].between(*strike_bounds)
    )
    return df.loc[mask].rename(columns={"impliedVolatility": "yf_iv"})


def get_option_chain_data(
    ticker: str,
    option_type: ChainType = "call",
    max_expiries: int = 8,
    min_open_interest: int = 10,
    moneyness_bounds: tuple[float, float] = (0.6, 1.4),
    allow_last_price: bool = False,
) -> tuple[float, pd.DataFrame]:
    """
    Fetch spot price and filtered option chain data from yfinance.

    `option_type='otm'` combines out-of-the-money puts (K < S) and calls (K >= S).
    Quotes without a valid bid/ask are dropped unless `allow_last_price` is True,
    because a last-trade price may be stale relative to the current spot.

    Outside market hours Yahoo can drop bid/ask and open interest from nearly every
    quote. If fewer than `MIN_FIELD_COVERAGE` of the quotes within the strike bounds
    have a bid/ask, last-trade prices are used regardless of `allow_last_price`. If
    that few have open interest, `min_open_interest` is applied to traded volume
    instead (requiring at least 1 contract).

    Returns `(S, df)` where `df` has the columns in `CHAIN_COLUMNS`.
    """
    opt = option_type.lower()
    if opt not in ("call", "put", "otm"):
        raise ValueError(f"option_type must be 'call', 'put' or 'otm', got {option_type!r}")

    ticker_obj = yf.Ticker(ticker)
    expirations = ticker_obj.options
    if not expirations:
        raise ValueError(f"No option expirations found for ticker {ticker!r}")

    S = _get_spot_price(ticker_obj, ticker)
    today = dt.date.today()
    strike_bounds = (S * moneyness_bounds[0], S * moneyness_bounds[1])

    fetched: list[tuple[str, float, str, pd.DataFrame]] = []
    for expiry in expirations[:max_expiries]:
        T = (dt.date.fromisoformat(expiry) - today).days / 365.0
        if T <= 0:
            continue

        chain = ticker_obj.option_chain(expiry)
        for side, quotes in (("call", chain.calls), ("put", chain.puts)):
            if opt in (side, "otm") and not quotes.empty:
                fetched.append((expiry, T, side, quotes))

    liquidity_column = "openInterest"
    if fetched:
        nearby = pd.concat([quotes for *_, quotes in fetched], ignore_index=True)
        nearby = nearby[nearby["strike"].between(*strike_bounds)]
        if not _has_two_sided_quote(nearby).mean() >= MIN_FIELD_COVERAGE:
            allow_last_price = True
        if not (nearby["openInterest"] > 0).mean() >= MIN_FIELD_COVERAGE:
            liquidity_column = "volume"
            min_open_interest = max(min_open_interest, 1)

    frames: list[pd.DataFrame] = []
    for expiry, T, side, quotes in fetched:
        filtered = _filter_quotes(quotes, min_open_interest, strike_bounds, allow_last_price, liquidity_column)
        if opt == "otm":
            is_otm = filtered["strike"] >= S if side == "call" else filtered["strike"] < S
            filtered = filtered.loc[is_otm]
        if filtered.empty:
            continue

        filtered = filtered.assign(expiry=expiry, T=T, option_type=side)
        frames.append(filtered[CHAIN_COLUMNS])

    if not frames:
        return S, pd.DataFrame(columns=CHAIN_COLUMNS)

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
    q: float = 0.0,
) -> float | None:
    """
    Solve for implied volatility sigma such that:
        black_scholes_price(S, K, T, r, sigma, option_type, q) == market_price

    Uses Newton-Raphson with Vega and falls back to Brent's method if needed.
    Returns `None` if the price violates no-arbitrage bounds or no root exists.
    """
    opt = option_type.lower()
    if opt not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")

    if T <= 0 or S <= 0 or K <= 0:
        return None

    disc_S = S * math.exp(-q * T)
    disc_K = K * math.exp(-r * T)
    if opt == "call":
        lower_bound = max(disc_S - disc_K, 0.0)
        upper_bound = disc_S
    else:
        lower_bound = max(disc_K - disc_S, 0.0)
        upper_bound = disc_K

    if market_price <= lower_bound or market_price >= upper_bound:
        return None

    # 1. Newton-Raphson
    sigma = 0.25
    for _ in range(max_iter):
        greeks = black_scholes_greeks(S, K, T, r, sigma, opt, q)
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
            lambda s: black_scholes_price(S, K, T, r, s, opt, q) - market_price,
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
    grid_size: int = 60,
    smoothing: float = 0.05,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Interpolate scattered (strike, T, iv) market points onto a regular 2D grid
    using a normalized Thin-Plate Spline RBF interpolator for Plotly's `go.Surface`.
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

    k_min, k_max = strikes_arr.min(), strikes_arr.max()
    t_min, t_max = maturities_arr.min(), maturities_arr.max()

    k_norm = (strikes_arr - k_min) / (k_max - k_min)
    t_norm = (maturities_arr - t_min) / (t_max - t_min)

    k_lin = np.linspace(k_min, k_max, grid_size)
    t_lin = np.linspace(t_min, t_max, grid_size)
    K_grid, T_grid = np.meshgrid(k_lin, t_lin)

    k_grid_norm = (K_grid - k_min) / (k_max - k_min)
    t_grid_norm = (T_grid - t_min) / (t_max - t_min)

    rbf = interpolate.RBFInterpolator(
        np.column_stack([k_norm, t_norm]),
        ivs_arr,
        kernel="thin_plate_spline",
        smoothing=max(0.0, float(smoothing)),
    )
    grid_points = np.column_stack([k_grid_norm.ravel(), t_grid_norm.ravel()])
    IV_grid = rbf(grid_points).reshape(K_grid.shape)
    IV_grid = np.clip(IV_grid, 0.0, None)
    return K_grid, T_grid, IV_grid


def get_iv_points(
    ticker: str,
    r: float = 0.045,
    option_type: ChainType = "call",
    max_expiries: int = 8,
    min_open_interest: int = 10,
    q: float = 0.0,
    allow_last_price: bool = False,
) -> tuple[float, pd.DataFrame]:
    """
    Fetch option quotes for `ticker` and solve an implied volatility for each.

    Returns `(S, df)` with failed and outlier IVs removed and an added `iv` column.
    """
    S, df = get_option_chain_data(
        ticker,
        option_type=option_type,
        max_expiries=max_expiries,
        min_open_interest=min_open_interest,
        allow_last_price=allow_last_price,
    )
    hint = "" if allow_last_price else " You can also try including last-trade prices."
    if df.empty:
        raise ValueError(f"No liquid {option_type} options found for {ticker!r}. Try lowering Min Open Interest.{hint}")

    df = df.copy()
    df["iv"] = [
        compute_implied_volatility(row.mid_price, S, row.strike, row.T, r, row.option_type, q=q)
        for row in df.itertuples(index=False)
    ]
    df = df.dropna(subset=["iv"])
    df = df[(df["iv"] >= 0.01) & (df["iv"] <= 3.0)].reset_index(drop=True)

    if len(df) < 4:
        raise ValueError(
            f"Only {len(df)} valid IV points found for {ticker!r} (need at least 4 across >=2 expiries). "
            f"Try lowering Min Open Interest or increasing Max Expiries.{hint}"
        )
    return S, df


def get_volatility_surface(
    ticker: str,
    r: float = 0.045,
    option_type: ChainType = "call",
    max_expiries: int = 8,
    min_open_interest: int = 10,
    grid_size: int = 60,
    smoothing: float = 0.05,
    q: float = 0.0,
    allow_last_price: bool = False,
) -> dict:
    """Fetch IV points for `ticker` and interpolate them onto a 2D surface grid."""
    S, df = get_iv_points(
        ticker,
        r=r,
        option_type=option_type,
        max_expiries=max_expiries,
        min_open_interest=min_open_interest,
        q=q,
        allow_last_price=allow_last_price,
    )
    K_grid, T_grid, IV_grid = build_vol_surface_grid(
        df["strike"].to_numpy(),
        df["T"].to_numpy(),
        df["iv"].to_numpy(),
        grid_size=grid_size,
        smoothing=smoothing,
    )
    return {
        "spot": S,
        "K_grid": K_grid,
        "T_grid": T_grid,
        "IV_grid": IV_grid,
        "raw_df": df,
    }
