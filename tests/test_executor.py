from unittest.mock import MagicMock, patch

from src.nodes.executor import executor_node


@patch("src.nodes.executor.TradingClient")
def test_executor_skips_hold_actions(mock_client_cls):
    result = executor_node(
        {"proposed_trades": [{"ticker": "AAPL", "action": "HOLD", "quantity": 0}]}
    )

    assert result["execution_status"]["AAPL"] == "SKIPPED - HOLD"
    mock_client_cls.return_value.submit_order.assert_not_called()


@patch("src.nodes.executor.TradingClient")
def test_executor_submits_buy_order_and_records_success(mock_client_cls):
    mock_order = MagicMock()
    mock_order.id = "order-123"
    mock_client_cls.return_value.submit_order.return_value = mock_order

    result = executor_node(
        {"proposed_trades": [{"ticker": "AAPL", "action": "BUY", "quantity": 5}]}
    )

    assert result["execution_status"]["AAPL"] == "SUCCESS: Order ID order-123"
    mock_client_cls.return_value.submit_order.assert_called_once()


@patch("src.nodes.executor.TradingClient")
def test_executor_defaults_to_qty_one_when_missing_or_zero(mock_client_cls):
    mock_order = MagicMock()
    mock_order.id = "order-456"
    mock_client_cls.return_value.submit_order.return_value = mock_order

    executor_node({"proposed_trades": [{"ticker": "AAPL", "action": "SELL", "quantity": 0}]})

    _, kwargs = mock_client_cls.return_value.submit_order.call_args
    assert kwargs["order_data"].qty == 1


@patch("src.nodes.executor.TradingClient")
def test_executor_records_failure_status_on_exception(mock_client_cls):
    mock_client_cls.return_value.submit_order.side_effect = RuntimeError("insufficient funds")

    result = executor_node(
        {"proposed_trades": [{"ticker": "AAPL", "action": "BUY", "quantity": 5}]}
    )

    assert result["execution_status"]["AAPL"] == "FAILED: insufficient funds"
