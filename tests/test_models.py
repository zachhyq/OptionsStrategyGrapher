import numpy as np
import pytest

from options import OptionContract, OptionStrategy
from options.presets import PRESETS, build_preset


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


def test_invalid_contract_inputs_are_rejected():
    with pytest.raises(ValueError):
        OptionContract("cal", "long", strike=100.0, premium=1.0)
    with pytest.raises(ValueError):
        OptionContract("call", "buy", strike=100.0, premium=1.0)


def test_value_converges_to_payoff_at_expiry():
    S = np.array([0.0, 80.0, 100.0, 120.0])
    strategy = OptionStrategy(
        [OptionContract("call", "long", 100.0, 5.0), OptionContract("put", "short", 90.0, 2.0, 2)]
    )
    np.testing.assert_allclose(strategy.value(S, 0.0, 0.05, 0.2), strategy.total_payoff(S))
    np.testing.assert_allclose(strategy.value(S, 1e-10, 0.05, 0.2), strategy.total_payoff(S), atol=1e-3)


def test_bull_call_spread_metrics():
    strategy = OptionStrategy(
        [OptionContract("call", "long", 95.0, 6.0), OptionContract("call", "short", 105.0, 2.0)]
    )
    assert strategy.net_premium() == pytest.approx(4.0)
    assert strategy.max_profit() == pytest.approx(6.0)
    assert strategy.max_loss() == pytest.approx(-4.0)
    assert strategy.breakevens() == pytest.approx([99.0])


def test_unlimited_profit_and_loss():
    long_straddle = OptionStrategy(
        [OptionContract("call", "long", 100.0, 5.0), OptionContract("put", "long", 100.0, 4.0)]
    )
    assert long_straddle.max_profit() == float("inf")
    assert long_straddle.max_loss() == pytest.approx(-9.0)
    assert long_straddle.breakevens() == pytest.approx([91.0, 109.0])

    short_call = OptionStrategy([OptionContract("call", "short", 100.0, 5.0)])
    assert short_call.max_loss() == float("-inf")
    assert short_call.breakevens() == pytest.approx([105.0])


@pytest.mark.parametrize("name", list(PRESETS))
def test_presets_build_valid_strategies(name):
    legs = build_preset(name, spot=100.0, T=30 / 365, r=0.045, sigma=0.2)
    strategy = OptionStrategy([OptionContract(**leg) for leg in legs])
    assert strategy.breakevens()
    assert np.isfinite(strategy.max_loss())


def test_strategy_greeks_include_underlying():
    covered = OptionStrategy(
        [OptionContract("underlying", "long", 100.0, 0.0), OptionContract("call", "short", 105.0, 2.0)]
    )
    greeks = covered.greeks(100.0, 0.25, 0.04, 0.2)
    assert 0.0 < greeks["delta"] < 1.0
    assert greeks["gamma"] < 0.0
