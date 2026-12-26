from app.risk.position_sizing import position_size
from app.risk.risk_reward import risk_reward
from app.risk.stop_loss import calculate_stop
from app.risk.targets import calculate_targets


def test_position_size_is_affordable_and_whole_shares():
    quantity = position_size(100000, 100, 98, 0.5)
    assert quantity == 250


def test_buy_prices_and_risk_reward():
    stop = calculate_stop(100, 2, "BUY", 1.5)
    targets = calculate_targets(100, 2, "BUY")
    assert stop == 97
    assert targets[1] == 105
    assert risk_reward(100, 97, 105) == 1.67
