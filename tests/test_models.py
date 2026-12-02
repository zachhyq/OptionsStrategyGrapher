import numpy as np
import pytest

from options import OptionContract, OptionStrategy


def test_single_leg_payoffs():
    S = np.array([90.0, 100.0, 110.0])

    long_call = OptionContract("call", "long", strike=100.0, premium=5.0)
    np.testing.assert_allclose(long_call.payoff(S), [-5.0, -5.0, 5.0])

    short_put = OptionContract("put", "short", strike=100.0, premium=4.0, quantity=2)
    np.testing.assert_allclose(short_put.payoff(S), [-12.0, 8.0, 8.0])

    long_stock = OptionContract("underlying", "long", strike=100.0, premium=0.0)
    np.testing.assert_allclose(long_stock.payoff(S), [-10.0, 0.0, 10.0])


def test_bull_call_spread_payoff():
    S = np.array([90.0, 95.0, 100.0, 105.0, 110.0])
    strategy = OptionStrategy(
        [
            OptionContract("call", "long", strike=95.0, premium=6.0),
            OptionContract("call", "short", strike=105.0, premium=2.0),
        ]
    )
    # Net debit = 4.0; max profit = (105 - 95) - 4 = 6.0
    np.testing.assert_allclose(strategy.total_payoff(S), [-4.0, -4.0, 1.0, 6.0, 6.0])
