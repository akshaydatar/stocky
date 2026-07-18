from unittest.mock import MagicMock, patch

import pandas as pd

from src.nodes.screener import screener_node, _FALLBACK_TICKERS, _TOP_N
from src.utils.sp500 import SP500_TICKERS


def _bars_df_for(prices):
    """Build a 2-level (symbol, timestamp) frame like Alpaca's multi-symbol bars.df.

    `prices` maps ticker -> (prev_close, curr_close, prev_vol, curr_vol). Tickers must
    be real S&P 500 constituents: screener_node only scores symbols it finds while
    iterating real SP500_TICKERS batches, so made-up symbols are silently never scored.
    """
    frames = []
    for symbol, (prev_close, curr_close, prev_vol, curr_vol) in prices.items():
        idx = pd.MultiIndex.from_product(
            [[symbol], pd.date_range("2024-01-01", periods=2, freq="D")],
            names=["symbol", "timestamp"],
        )
        frames.append(
            pd.DataFrame(
                {"close": [prev_close, curr_close], "volume": [prev_vol, curr_vol]},
                index=idx,
            )
        )
    return pd.concat(frames)


@patch("src.nodes.screener.StockHistoricalDataClient")
def test_screener_ranks_by_momentum_weighted_volume(mock_client_cls):
    df = _bars_df_for(
        {
            "AAPL": (100, 110, 1000, 1000),  # +10% momentum, flat volume
            "MSFT": (100, 101, 1000, 1000),  # +1% momentum, flat volume
        }
    )
    mock_bars = MagicMock()
    mock_bars.df = df
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = screener_node({})

    assert result["target_tickers"][0] == "AAPL"
    assert "MSFT" in result["target_tickers"]


@patch("src.nodes.screener.StockHistoricalDataClient")
def test_screener_limits_to_top_n(mock_client_cls):
    candidates = SP500_TICKERS[: _TOP_N + 10]
    prices = {sym: (100, 100 + i, 1000, 1000) for i, sym in enumerate(candidates, start=1)}
    df = _bars_df_for(prices)
    mock_bars = MagicMock()
    mock_bars.df = df
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = screener_node({})

    assert len(result["target_tickers"]) == _TOP_N
    # Highest momentum (largest curr_close, i.e. last candidate) should rank first.
    assert result["target_tickers"][0] == candidates[-1]


@patch("src.nodes.screener.StockHistoricalDataClient")
def test_screener_falls_back_when_no_data_returned(mock_client_cls):
    mock_bars = MagicMock()
    mock_bars.df = pd.DataFrame()
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = screener_node({})

    assert result["target_tickers"] == _FALLBACK_TICKERS


@patch("src.nodes.screener.StockHistoricalDataClient")
def test_screener_falls_back_when_batch_request_raises(mock_client_cls):
    mock_client_cls.return_value.get_stock_bars.side_effect = RuntimeError("Alpaca is down")

    result = screener_node({})

    assert result["target_tickers"] == _FALLBACK_TICKERS


@patch("src.nodes.screener.StockHistoricalDataClient")
def test_screener_skips_symbol_with_zero_prev_close(mock_client_cls):
    zero_prev, real_move = SP500_TICKERS[0], SP500_TICKERS[1]
    df = _bars_df_for(
        {
            zero_prev: (0, 10, 1000, 1000),
            real_move: (100, 105, 1000, 1000),
        }
    )
    mock_bars = MagicMock()
    mock_bars.df = df
    mock_client_cls.return_value.get_stock_bars.return_value = mock_bars

    result = screener_node({})

    assert zero_prev not in result["target_tickers"]
    assert real_move in result["target_tickers"]
