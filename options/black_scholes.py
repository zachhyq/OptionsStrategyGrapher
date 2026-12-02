"""Black-Scholes pricing and Greeks calculations."""

import math
from typing import Literal, Union

import numpy as np

ArrayLike = Union[float, int, np.ndarray]
OptionType = Literal["call", "put"]


def _norm_cdf(x: ArrayLike) -> np.ndarray:
    """Standard normal cumulative distribution function (vectorized)."""
    x_arr = np.asarray(x, dtype=float)
    erf_vec = np.vectorize(math.erf, otypes=[float])
    return 0.5 * (1.0 + erf_vec(x_arr / math.sqrt(2.0)))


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
) -> Union[float, np.ndarray]:
    """
    Compute European option price using the Black-Scholes model.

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
    """
    opt = _validate_option_type(option_type)
    is_scalar = np.isscalar(S)
    S_arr = np.asarray(S, dtype=float)

    if T <= 0.0:
        intrinsic = np.maximum(S_arr - K, 0.0) if opt == "call" else np.maximum(K - S_arr, 0.0)
        return _format_output(intrinsic, is_scalar)

    if sigma <= 0.0:
        disc_K = K * math.exp(-r * T)
        intrinsic = np.maximum(S_arr - disc_K, 0.0) if opt == "call" else np.maximum(disc_K - S_arr, 0.0)
        return _format_output(intrinsic, is_scalar)

    sqrt_T = math.sqrt(T)
    d1 = (np.log(S_arr / K) + (r + 0.5 * sigma**2) * T) / (sigma * sqrt_T)
    d2 = d1 - sigma * sqrt_T
    disc_K = K * math.exp(-r * T)

    if opt == "call":
        price = S_arr * _norm_cdf(d1) - disc_K * _norm_cdf(d2)
    else:
        price = disc_K * _norm_cdf(-d2) - S_arr * _norm_cdf(-d1)

    return _format_output(price, is_scalar)


def black_scholes_greeks(
    S: ArrayLike,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: OptionType = "call",
) -> dict[str, Union[float, np.ndarray]]:
    """
    Compute Black-Scholes price and first/second-order Greeks.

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

    if T <= 0.0 or sigma <= 0.0:
        price = black_scholes_price(S_arr, K, T, r, sigma, opt)
        zeros = np.zeros_like(S_arr, dtype=float)
        if opt == "call":
            delta = np.where(S_arr > K, 1.0, 0.0)
        else:
            delta = np.where(S_arr < K, -1.0, 0.0)
        return {
            "price": _format_output(np.asarray(price, dtype=float), is_scalar),
            "delta": _format_output(delta, is_scalar),
            "gamma": _format_output(zeros, is_scalar),
            "theta": _format_output(zeros, is_scalar),
            "vega": _format_output(zeros, is_scalar),
            "rho": _format_output(zeros, is_scalar),
        }

    sqrt_T = math.sqrt(T)
    d1 = (np.log(S_arr / K) + (r + 0.5 * sigma**2) * T) / (sigma * sqrt_T)
    d2 = d1 - sigma * sqrt_T

    pdf_d1 = _norm_pdf(d1)
    disc_K = K * math.exp(-r * T)

    gamma = pdf_d1 / (S_arr * sigma * sqrt_T)
    vega = S_arr * pdf_d1 * sqrt_T

    if opt == "call":
        cdf_d1 = _norm_cdf(d1)
        cdf_d2 = _norm_cdf(d2)
        price = S_arr * cdf_d1 - disc_K * cdf_d2
        delta = cdf_d1
        theta = -(S_arr * pdf_d1 * sigma) / (2.0 * sqrt_T) - r * disc_K * cdf_d2
        rho = K * T * math.exp(-r * T) * cdf_d2
    else:
        cdf_neg_d1 = _norm_cdf(-d1)
        cdf_neg_d2 = _norm_cdf(-d2)
        price = disc_K * cdf_neg_d2 - S_arr * cdf_neg_d1
        delta = cdf_neg_d1 * -1.0  # equals N(d1) - 1
        theta = -(S_arr * pdf_d1 * sigma) / (2.0 * sqrt_T) + r * disc_K * cdf_neg_d2
        rho = -K * T * math.exp(-r * T) * cdf_neg_d2

    return {
        "price": _format_output(price, is_scalar),
        "delta": _format_output(delta, is_scalar),
        "gamma": _format_output(gamma, is_scalar),
        "theta": _format_output(theta, is_scalar),
        "vega": _format_output(vega, is_scalar),
        "rho": _format_output(rho, is_scalar),
    }
