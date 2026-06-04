import datetime
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from src.utils.sp500 import SP500_TICKERS
from src.config import settings
from src.state import TradingState

_FALLBACK_TICKERS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META",
    "TSLA", "GOOGL", "V", "JPM", "UNH",
    "XOM", "HD", "PG", "MA", "AVGO",
]

_BATCH_SIZE = 100
_TOP_N = 15


def screener_node(state: TradingState) -> TradingState:
    print("--- SCREENING S&P500 ---")

    client = StockHistoricalDataClient(
        api_key=settings.get_alpaca_key(),
        secret_key=settings.get_alpaca_secret(),
    )

    end = datetime.datetime.now(datetime.timezone.utc)
    start = end - datetime.timedelta(days=7)  # ensures 2+ trading days

    scores: dict[str, float] = {}

    for i in range(0, len(SP500_TICKERS), _BATCH_SIZE):
        batch = SP500_TICKERS[i : i + _BATCH_SIZE]
        try:
            request = StockBarsRequest(
                symbol_or_symbols=batch,
                timeframe=TimeFrame.Day,
                start=start,
                end=end,
            )
            bars = client.get_stock_bars(request)

            if bars.df.empty:
                continue

            available = set(bars.df.index.get_level_values(0))

            for symbol in batch:
                if symbol not in available:
                    continue
                try:
                    sym_data = bars.df.loc[symbol].tail(2)
                    if len(sym_data) < 2:
                        continue

                    prev_close = float(sym_data.iloc[-2]["close"])
                    curr_close = float(sym_data.iloc[-1]["close"])
                    curr_volume = float(sym_data.iloc[-1]["volume"])
                    prev_volume = float(sym_data.iloc[-2]["volume"])

                    if prev_close <= 0:
                        continue

                    momentum = (curr_close - prev_close) / prev_close * 100
                    rel_volume = curr_volume / prev_volume if prev_volume > 0 else 1.0

                    # Weight momentum by relative volume; floor rel_volume so low-volume
                    # stocks aren't over-penalised during thin premarket data.
                    scores[symbol] = momentum * max(rel_volume, 0.5)

                except (KeyError, IndexError, TypeError, ZeroDivisionError):
                    continue

        except Exception as e:
            print(f"Screener batch error (batch {i // _BATCH_SIZE}): {e}")
            continue

    if not scores:
        print("Screener: no data returned — using fallback tickers")
        top_tickers = _FALLBACK_TICKERS
    else:
        top_tickers = sorted(scores, key=lambda s: scores[s], reverse=True)[:_TOP_N]

    print(f"Top {_TOP_N} screened tickers: {top_tickers}")
    return {"target_tickers": top_tickers}
