import alpaca_trade_api as tradeapi
from src.state import TradingState
from src.config import settings

def quant_node(state: TradingState) -> TradingState:
    print("--- QUANTITATIVE ANALYSIS ---")
    tickers = state.get("target_tickers", [])
    metrics = state.get("quant_metrics", {})
    
    api = tradeapi.REST(
        settings.get_alpaca_key(),
        settings.get_alpaca_secret(),
        base_url="https://paper-api.alpaca.markets",
        api_version='v2'
    )
    
    for ticker in tickers:
        try:
            # We fetch 10 days of bar data to compute a 10-day SMA
            bars = api.get_bars(ticker, tradeapi.TimeFrame.Day, limit=10).df
            if not bars.empty:
                last_close = float(bars['close'].iloc[-1])
                sma_10 = float(bars['close'].mean())
                metrics[ticker] = {
                    "last_close": last_close,
                    "sma_10": sma_10,
                    "trend": "Bullish" if last_close > sma_10 else "Bearish"
                }
            else:
                 metrics[ticker] = {"error": "No data found"}
        except Exception as e:
            metrics[ticker] = {"error": str(e)}
            
    return {"quant_metrics": metrics}
