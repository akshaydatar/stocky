from unittest.mock import MagicMock, patch

from src.nodes.portfolio_reviewer import portfolio_reviewer_node


def _mock_account(equity=10000, cash=5000, buying_power=15000):
    account = MagicMock()
    account.equity = equity
    account.cash = cash
    account.buying_power = buying_power
    return account


def _mock_position(symbol, qty, market_value, unrealized_pl):
    position = MagicMock()
    position.symbol = symbol
    position.qty = qty
    position.market_value = market_value
    position.unrealized_pl = unrealized_pl
    return position


@patch("src.nodes.portfolio_reviewer.TradingClient")
def test_portfolio_reviewer_formats_account_summary(mock_client_cls):
    mock_client_cls.return_value.get_account.return_value = _mock_account(
        equity=10000.5, cash=5000.25, buying_power=15000.75
    )
    mock_client_cls.return_value.get_all_positions.return_value = []

    result = portfolio_reviewer_node({})

    report = result["portfolio_report"]
    assert "**Equity:** $10,000.50" in report
    assert "**Cash:** $5,000.25" in report
    assert "**Buying Power:** $15,000.75" in report
    assert "No open positions" in report


@patch("src.nodes.portfolio_reviewer.TradingClient")
def test_portfolio_reviewer_formats_positive_and_negative_pnl(mock_client_cls):
    mock_client_cls.return_value.get_account.return_value = _mock_account()
    mock_client_cls.return_value.get_all_positions.return_value = [
        _mock_position("AAPL", qty=10, market_value=1500, unrealized_pl=50.5),
        _mock_position("TSLA", qty=5, market_value=900, unrealized_pl=-25.25),
    ]

    result = portfolio_reviewer_node({})

    report = result["portfolio_report"]
    assert "AAPL" in report and "+$50.50" in report
    assert "TSLA" in report and "-$25.25" in report
