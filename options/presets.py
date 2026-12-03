"""Ready-made strategies built around a reference spot price."""

from .black_scholes import black_scholes_price

# name -> (label, legs); each leg is (option_type, position, strike as a multiple of spot, quantity)
PRESETS: dict[str, tuple[str, list[tuple[str, str, float, int]]]] = {
    "long_straddle": ("Long Straddle", [("call", "long", 1.00, 1), ("put", "long", 1.00, 1)]),
    "long_strangle": ("Long Strangle", [("put", "long", 0.95, 1), ("call", "long", 1.05, 1)]),
    "bull_call_spread": ("Bull Call Spread", [("call", "long", 0.95, 1), ("call", "short", 1.05, 1)]),
    "bear_put_spread": ("Bear Put Spread", [("put", "long", 1.05, 1), ("put", "short", 0.95, 1)]),
    "iron_condor": (
        "Iron Condor",
        [
            ("put", "long", 0.90, 1),
            ("put", "short", 0.95, 1),
            ("call", "short", 1.05, 1),
            ("call", "long", 1.10, 1),
        ],
    ),
    "call_butterfly": (
        "Long Call Butterfly",
        [("call", "long", 0.95, 1), ("call", "short", 1.00, 2), ("call", "long", 1.05, 1)],
    ),
    "covered_call": ("Covered Call", [("underlying", "long", 1.00, 1), ("call", "short", 1.05, 1)]),
}


def build_preset(
    name: str, spot: float, T: float, r: float, sigma: float, q: float = 0.0
) -> list[dict]:
    """
    Return the legs of a preset as dicts of `OptionContract` arguments.
    Option premiums are set to their Black-Scholes value; the underlying is entered at spot.
    """
    legs = []
    for option_type, position, moneyness, quantity in PRESETS[name][1]:
        strike = round(spot * moneyness, 2)
        premium = 0.0
        if option_type != "underlying":
            premium = round(black_scholes_price(float(spot), strike, T, r, sigma, option_type, q), 2)
        legs.append(
            {
                "option_type": option_type,
                "position": position,
                "strike": strike,
                "premium": premium,
                "quantity": quantity,
            }
        )
    return legs
