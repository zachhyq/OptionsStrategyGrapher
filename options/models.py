import numpy as np


class OptionContract:
    """Represents a single option contract or underlying position."""

    def __init__(
        self,
        option_type: str,
        position: str,
        strike: float,
        premium: float,
        quantity: float = 1,
        rate: float = 0.0,
        maturity: float = 1.0,
    ):
        """
        option_type: 'call', 'put', or 'underlying'
        position: 'long' or 'short'
        strike: strike price K (or entry price for underlying)
        premium: option premium paid/received
        quantity: number of contracts
        rate: risk-free rate (for parity calculations)
        maturity: time to expiry (for parity or discounting)
        """
        self.option_type = option_type
        self.position = position
        self.strike = strike
        self.premium = premium
        self.quantity = quantity
        self.rate = rate
        self.maturity = maturity

    def payoff(self, S: np.ndarray) -> np.ndarray:
        """
        Compute payoff array for this contract over underlying prices S.
        """
        if self.option_type == "call":
            intrinsic = np.maximum(S - self.strike, 0)
        elif self.option_type == "put":
            intrinsic = np.maximum(self.strike - S, 0)
        else:  # underlying
            intrinsic = S - self.strike

        intrinsic = intrinsic - self.premium

        if self.position == "short":
            intrinsic *= -1

        intrinsic *= self.quantity
        return intrinsic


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

    def parity_value(self, S: np.ndarray):
        """
        (Optional) Compute put-call parity-based value of strategy.
        """
        # TODO: implement strategy-level parity logic if desired.
        pass
