"""Minimal example: build a strategy in code and plot its payoff with Matplotlib."""

import matplotlib.pyplot as plt
import numpy as np

from options import OptionContract, OptionStrategy


def plot_strategy(S, payoff):
    """Plot a strategy's profit/loss at expiration over the price grid S."""
    plt.figure(figsize=(10, 6))
    plt.plot(S, payoff, label="Strategy Payoff", linewidth=2)
    plt.axhline(0, color="gray", linewidth=1)
    plt.title("Options Strategy Payoff")
    plt.xlabel("Underlying Price (S)")
    plt.ylabel("Profit / Loss")
    plt.grid(True)
    plt.legend()
    plt.show()


def main():
    S = np.linspace(50, 150, 500)
    strategy = OptionStrategy(
        [
            OptionContract("call", "long", 95, premium=6.25),
            OptionContract("call", "short", 105, premium=1.75),
            OptionContract("put", "short", 105, premium=7.75, quantity=2),
            OptionContract("underlying", "short", 98, premium=0, quantity=2),
        ]
    )
    plot_strategy(S, strategy.total_payoff(S))


if __name__ == "__main__":
    main()
