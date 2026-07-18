from unittest.mock import MagicMock, patch

import pandas as pd

from src.nodes.quant import quant_node


def _single_index_df(closes, vwaps):
    index = pd.date_range("2024-01-01", periods=len(closes), freq="min")
    return pd.DataFrame({"close": closes, "vwap": vwaps}, index=index)


def _multi_index_df(ticker, closes, vwaps):
    index = pd.MultiIndex.from_product(
        [[ticker], pd.date_range("2024-01-01", periods=len(closes), freq="min")],
        names=["symbol", "timestamp"],
    )
    return pd.DataFrame({"close": closes, "vwap": vwaps}, index=index)


@patch("src.nodes.quant.StockHistoricalDataClient")
def test_quant_marks_bullish_when_close_above_vwap(mock_client_cls):
    df = _single_index_df(closes=[10, 11, 12], vwaps=[9, 9, 9])
    mock_bars = MagicMock()
    mock_bars.df = df
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = quant_node({"target_tickers": ["AAPL"], "quant_metrics": {}})

    assert result["quant_metrics"]["AAPL"]["momentum"] == "Bullish"
    assert result["quant_metrics"]["AAPL"]["last_close"] == 12.0


@patch("src.nodes.quant.StockHistoricalDataClient")
def test_quant_marks_bearish_when_close_below_vwap(mock_client_cls):
    df = _single_index_df(closes=[10, 9, 8], vwaps=[12, 12, 12])
    mock_bars = MagicMock()
    mock_bars.df = df
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = quant_node({"target_tickers": ["TSLA"], "quant_metrics": {}})

    assert result["quant_metrics"]["TSLA"]["momentum"] == "Bearish"


@patch("src.nodes.quant.StockHistoricalDataClient")
def test_quant_handles_multi_index_bars(mock_client_cls):
    df = _multi_index_df("AAPL", closes=[10, 11, 15], vwaps=[9, 9, 9])
    mock_bars = MagicMock()
    mock_bars.df = df
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = quant_node({"target_tickers": ["AAPL"], "quant_metrics": {}})

    assert result["quant_metrics"]["AAPL"]["last_close"] == 15.0
    assert result["quant_metrics"]["AAPL"]["momentum"] == "Bullish"


@patch("src.nodes.quant.StockHistoricalDataClient")
def test_quant_records_error_when_no_bar_data(mock_client_cls):
    mock_bars = MagicMock()
    mock_bars.df = pd.DataFrame()
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = quant_node({"target_tickers": ["ZZZZ"], "quant_metrics": {}})

    assert result["quant_metrics"]["ZZZZ"] == {"error": "No short-term bar data found"}


@patch("src.nodes.quant.StockHistoricalDataClient")
def test_quant_records_error_on_client_exception(mock_client_cls):
    mock_client_cls.return_value.get_stock_bars.side_effect = RuntimeError("rate limited")

    result = quant_node({"target_tickers": ["AAPL"], "quant_metrics": {}})

    assert result["quant_metrics"]["AAPL"] == {"error": "rate limited"}


@patch("src.nodes.quant.StockHistoricalDataClient")
def test_quant_falls_back_to_last_close_without_vwap_column(mock_client_cls):
    index = pd.date_range("2024-01-01", periods=2, freq="min")
    df = pd.DataFrame({"close": [10, 20]}, index=index)
    mock_bars = MagicMock()
    mock_bars.df = df
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = quant_node({"target_tickers": ["NFLX"], "quant_metrics": {}})

    # vwap_proxy falls back to last_close when no vwap column -> never "Bullish" by definition
    assert result["quant_metrics"]["NFLX"]["vwap_proxy"] == 20.0
    assert result["quant_metrics"]["NFLX"]["momentum"] == "Bearish"
