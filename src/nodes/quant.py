from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from src.state import TradingState
from src.config import settings

def quant_node(state: TradingState) -> TradingState:
    print("--- QUANTITATIVE ANALYSIS ---")
    tickers = state.get("target_tickers", [])
    metrics = state.get("quant_metrics", {})

    client = StockHistoricalDataClient(
        api_key=settings.get_alpaca_key(),
        secret_key=settings.get_alpaca_secret(),
    )

    for ticker in tickers:
        try:
            # Fetch last 30 minute bars to gauge intra-day momentum
            request = StockBarsRequest(
                symbol_or_symbols=ticker,
                timeframe=TimeFrame.Minute,
                limit=30,
            )
            bars = client.get_stock_bars(request).df

            if not bars.empty:
                # Multi-symbol responses have a 2-level index; drop the symbol level
                if isinstance(bars.index, type(bars.index)) and hasattr(bars.index, "levels"):
                    bars = bars.xs(ticker, level=0) if ticker in bars.index.get_level_values(0) else bars

                last_close = float(bars["close"].iloc[-1])
                vwap_proxy = float(bars["vwap"].mean()) if "vwap" in bars.columns else last_close
                momentum = "Bullish" if last_close > vwap_proxy else "Bearish"

                metrics[ticker] = {
                    "last_close": last_close,
                    "vwap_proxy": vwap_proxy,
                    "momentum": momentum,
                }
            else:
                metrics[ticker] = {"error": "No short-term bar data found"}
        except Exception as e:
            metrics[ticker] = {"error": str(e)}

    return {"quant_metrics": metrics}
