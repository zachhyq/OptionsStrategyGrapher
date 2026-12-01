# ============================================================
# 1. Imports
# ============================================================

import numpy as np
import matplotlib.pyplot as plt

from options import OptionContract, OptionStrategy


# ============================================================
# 4. Graphing / Plotting
# ============================================================

def plot_strategy(S, payoff, parity=None):
    """
    Basic plotting function.

    S: price grid
    payoff: total payoff array
    parity: optional array for parity comparison
    """
    plt.figure(figsize=(10, 6))

    # Plot payoff line
    plt.plot(S, payoff, label="Strategy Payoff", linewidth=2)

    # Optional parity line
    if parity is not None:
        plt.plot(S, parity, label="Parity Value", linestyle='--')

    # Add labels and styling
    plt.title("Options Strategy Payoff / Parity Graph")
    plt.xlabel("Underlying Price (S)")
    plt.ylabel("Profit / Loss")
    plt.grid(True)
    plt.legend()
    plt.show()


# ============================================================
# 5. Main Program Flow
# ============================================================

def main():
    # Step 1: Create the underlying price grid
    # TODO: adjust range as needed
    S = np.linspace(50, 150, 500)

    # Step 2: Define contracts
    # TODO: modify these with real values or load dynamically
    c1 = OptionContract("call", "long", 95, premium=6.25)
    c2 = OptionContract("call", "short", 105, premium=1.75)
    c3 = OptionContract("put", "short", 105, premium=7.75, quantity=2)
    c4 = OptionContract("underlying", "short", 98, premium=0, quantity=2)


    # Step 3: Build strategy
    strategy = OptionStrategy([c1, c2, c3, c4])

    # Step 4: Compute payoffs
    payoff = strategy.total_payoff(S)

    # Optional: compute parity comparison line
    # parity = strategy.parity_value(S)
    parity = None

    # Step 5: Plot
    plot_strategy(S, payoff, parity)


# ============================================================
# 6. Entry Point
# ============================================================

if __name__ == "__main__":
    main()