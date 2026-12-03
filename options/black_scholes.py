"""Black-Scholes pricing and Greeks calculations."""

import math
from typing import Literal, Union

import numpy as np
from scipy.special import ndtr

ArrayLike = Union[float, int, np.ndarray]
OptionType = Literal["call", "put"]


def _norm_cdf(x: ArrayLike) -> np.ndarray:
    """Standard normal cumulative distribution function (vectorized)."""
    return ndtr(np.asarray(x, dtype=float))


def _norm_pdf(x: ArrayLike) -> np.ndarray:
    """Standard normal probability density function (vectorized)."""
    x_arr = np.asarray(x, dtype=float)
    return np.exp(-0.5 * x_arr**2) / math.sqrt(2.0 * math.pi)


def _validate_option_type(option_type: str) -> str:
    opt = option_type.lower()
    if opt not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")
    return opt


def _format_output(arr: np.ndarray, is_scalar: bool) -> Union[float, np.ndarray]:
    return float(arr.item()) if is_scalar else arr


def black_scholes_price(
    S: ArrayLike,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: OptionType = "call",
    q: float = 0.0,
) -> Union[float, np.ndarray]:
    """
    Compute European option price using the Black-Scholes-Merton model.

    Parameters
    ----------
    S : float or np.ndarray
        Spot price(s) of the underlying asset.
    K : float
        Strike price.
    T : float
        Time to expiration in years.
    r : float
        Continuously compounded risk-free interest rate (e.g. 0.05 for 5%).
    sigma : float
        Annualized volatility (e.g. 0.20 for 20%).
    option_type : {'call', 'put'}
        Option contract type.
    q : float
        Continuously compounded dividend yield (e.g. 0.012 for 1.2%).
    """
    opt = _validate_option_type(option_type)
    is_scalar = np.isscalar(S)
    S_arr = np.asarray(S, dtype=float)

    if T <= 0.0:
        intrinsic = np.maximum(S_arr - K, 0.0) if opt == "call" else np.maximum(K - S_arr, 0.0)
        return _format_output(intrinsic, is_scalar)

    disc_S = S_arr * math.exp(-q * T)
    disc_K = K * math.exp(-r * T)

    if sigma <= 0.0:
        intrinsic = np.maximum(disc_S - disc_K, 0.0) if opt == "call" else np.maximum(disc_K - disc_S, 0.0)
        return _format_output(intrinsic, is_scalar)

    sqrt_T = math.sqrt(T)
    d1 = (np.log(S_arr / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * sqrt_T)
    d2 = d1 - sigma * sqrt_T

    if opt == "call":
        price = disc_S * _norm_cdf(d1) - disc_K * _norm_cdf(d2)
    else:
        price = disc_K * _norm_cdf(-d2) - disc_S * _norm_cdf(-d1)

    return _format_output(price, is_scalar)


def black_scholes_greeks(
    S: ArrayLike,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: OptionType = "call",
    q: float = 0.0,
) -> dict[str, Union[float, np.ndarray]]:
    """
    Compute Black-Scholes-Merton price and first/second-order Greeks.

    Returns a dictionary with keys:
    - 'price': Theoretical option price
    - 'delta': dV/dS
    - 'gamma': d^2V/dS^2
    - 'theta': dV/dt (annualized; divide by 365 for daily decay)
    - 'vega': dV/dsigma (per 1.00 volatility; divide by 100 for per 1% move)
    - 'rho': dV/dr (per 1.00 rate; divide by 100 for per 1% move)
    """
    opt = _validate_option_type(option_type)
    is_scalar = np.isscalar(S)
    S_arr = np.asarray(S, dtype=float)
    sign = 1.0 if opt == "call" else -1.0

    if T <= 0.0 or sigma <= 0.0:
        # Deterministic limit: the option is either worth its discounted intrinsic or nothing.
        t = max(T, 0.0)
        disc_S = S_arr * math.exp(-q * t)
        disc_K = K * math.exp(-r * t)
        itm = sign * (disc_S - disc_K) > 0
        zeros = np.zeros_like(S_arr, dtype=float)
        if t > 0:
            theta = np.where(itm, sign * (q * disc_S - r * disc_K), 0.0)
            rho = np.where(itm, sign * t * disc_K, 0.0)
        else:
            theta = rho = zeros
        values = {
            "price": np.asarray(black_scholes_price(S_arr, K, T, r, sigma, opt, q), dtype=float),
            "delta": np.where(itm, sign * math.exp(-q * t), 0.0),
            "gamma": zeros,
            "theta": theta,
            "vega": zeros,
            "rho": rho,
        }
        return {key: _format_output(val, is_scalar) for key, val in values.items()}

    sqrt_T = math.sqrt(T)
    d1 = (np.log(S_arr / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * sqrt_T)
    d2 = d1 - sigma * sqrt_T

    pdf_d1 = _norm_pdf(d1)
    div_disc = math.exp(-q * T)
    disc_S = S_arr * div_disc
    disc_K = K * math.exp(-r * T)
    cdf_d1 = _norm_cdf(sign * d1)
    cdf_d2 = _norm_cdf(sign * d2)

    values = {
        "price": sign * (disc_S * cdf_d1 - disc_K * cdf_d2),
        "delta": sign * div_disc * cdf_d1,
        "gamma": div_disc * pdf_d1 / (S_arr * sigma * sqrt_T),
        "theta": -(disc_S * pdf_d1 * sigma) / (2.0 * sqrt_T)
        + sign * (q * disc_S * cdf_d1 - r * disc_K * cdf_d2),
        "vega": disc_S * pdf_d1 * sqrt_T,
        "rho": sign * T * disc_K * cdf_d2,
    }
    return {key: _format_output(val, is_scalar) for key, val in values.items()}
