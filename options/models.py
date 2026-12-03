import numpy as np

from .black_scholes import black_scholes_greeks, black_scholes_price

OPTION_TYPES = ("call", "put", "underlying")
POSITIONS = ("long", "short")
GREEK_NAMES = ("delta", "gamma", "theta", "vega", "rho")


class OptionContract:
    """Represents a single option contract or underlying position."""

    def __init__(
        self,
        option_type: str,
        position: str,
        strike: float,
        premium: float,
        quantity: float = 1,
    ):
        """
        option_type: 'call', 'put', or 'underlying'
        position: 'long' or 'short'
        strike: strike price K (or entry price for underlying)
        premium: option premium paid/received
        quantity: number of contracts
        """
        if option_type not in OPTION_TYPES:
            raise ValueError(f"option_type must be one of {OPTION_TYPES}, got {option_type!r}")
        if position not in POSITIONS:
            raise ValueError(f"position must be one of {POSITIONS}, got {position!r}")

        self.option_type = option_type
        self.position = position
        self.strike = strike
        self.premium = premium
        self.quantity = quantity

    @property
    def signed_quantity(self) -> float:
        """Quantity, negated for short positions."""
        return self.quantity if self.position == "long" else -self.quantity

    def payoff(self, S: np.ndarray) -> np.ndarray:
        """
        Compute profit/loss at expiration over underlying prices S.
        """
        if self.option_type == "call":
            intrinsic = np.maximum(S - self.strike, 0)
        elif self.option_type == "put":
            intrinsic = np.maximum(self.strike - S, 0)
        else:  # underlying
            intrinsic = S - self.strike

        return self.signed_quantity * (intrinsic - self.premium)

    def value(self, S: np.ndarray, T: float, r: float, sigma: float, q: float = 0.0) -> np.ndarray:
        """
        Theoretical profit/loss with T years left to expiry (Black-Scholes mark minus premium).
        """
        if self.option_type == "underlying" or T <= 0:
            return self.payoff(S)
        spots = np.maximum(np.asarray(S, dtype=float), 1e-12)  # log(S/K) needs S > 0
        mark = black_scholes_price(spots, self.strike, T, r, sigma, self.option_type, q)
        return self.signed_quantity * (mark - self.premium)

    def greeks(self, S: float, T: float, r: float, sigma: float, q: float = 0.0) -> dict[str, float]:
        """Position Greeks at spot S, in the units of `black_scholes_greeks`."""
        if self.option_type == "underlying":
            unit = dict.fromkeys(GREEK_NAMES, 0.0) | {"delta": 1.0}
        else:
            unit = black_scholes_greeks(float(S), self.strike, T, r, sigma, self.option_type, q)
        return {name: self.signed_quantity * unit[name] for name in GREEK_NAMES}


class OptionStrategy:
    """Combines multiple OptionContract legs into a single strategy."""

    def __init__(self, contracts: list[OptionContract]):
        self.contracts = contracts

    def total_payoff(self, S: np.ndarray) -> np.ndarray:
        """Sum payoffs of all contracts to get the strategy payoff."""
        total = np.zeros_like(S, dtype=float)
        for c in self.contracts:
            total += c.payoff(S)
        return total

    def value(self, S: np.ndarray, T: float, r: float, sigma: float, q: float = 0.0) -> np.ndarray:
        """Theoretical strategy profit/loss with T years left to expiry."""
        total = np.zeros_like(S, dtype=float)
        for c in self.contracts:
            total += c.value(S, T, r, sigma, q)
        return total

    def greeks(self, S: float, T: float, r: float, sigma: float, q: float = 0.0) -> dict[str, float]:
        """Sum of position Greeks across all legs."""
        legs = [c.greeks(S, T, r, sigma, q) for c in self.contracts]
        return {name: float(sum(leg[name] for leg in legs)) for name in GREEK_NAMES}

    def net_premium(self) -> float:
        """Net option premium: positive is a debit paid, negative a credit received."""
        return float(
            sum(c.signed_quantity * c.premium for c in self.contracts if c.option_type != "underlying")
        )

    def _expiry_profile(self) -> tuple[np.ndarray, np.ndarray, float]:
        """
        The expiration payoff is piecewise linear on S >= 0 with kinks only at option strikes.
        Returns `(knots, payoff_at_knots, slope_beyond_last_knot)`, which describes it exactly.
        """
        strikes = [c.strike for c in self.contracts if c.option_type != "underlying" and c.strike > 0]
        knots = np.unique(np.array([0.0, *strikes], dtype=float))
        slope = float(sum(c.signed_quantity for c in self.contracts if c.option_type != "put"))
        return knots, self.total_payoff(knots), slope

    def max_profit(self) -> float:
        """Maximum profit at expiration (`inf` if unlimited)."""
        _, values, slope = self._expiry_profile()
        return float("inf") if slope > 0 else float(values.max())

    def max_loss(self) -> float:
        """Worst profit/loss at expiration, negative for a loss (`-inf` if unlimited)."""
        _, values, slope = self._expiry_profile()
        return float("-inf") if slope < 0 else float(values.min())

    def breakevens(self, tol: float = 1e-9) -> list[float]:
        """
        Underlying prices where the expiration payoff is zero. For a flat zero segment,
        only its end points are reported.
        """
        if not self.contracts:
            return []
        knots, values, slope = self._expiry_profile()
        values = np.where(np.abs(values) < tol, 0.0, values)

        points = []
        for i, (k, v) in enumerate(zip(knots, values)):
            if v == 0.0:
                left_flat = i > 0 and values[i - 1] == 0.0
                right_flat = values[i + 1] == 0.0 if i + 1 < len(knots) else slope == 0
                if not (left_flat and right_flat):
                    points.append(k)
            if i + 1 < len(knots) and v * values[i + 1] < 0:
                points.append(k - v * (knots[i + 1] - k) / (values[i + 1] - v))

        if slope != 0 and values[-1] * slope < 0:
            points.append(knots[-1] - values[-1] / slope)

        return sorted(float(p) for p in points if p > 0)
