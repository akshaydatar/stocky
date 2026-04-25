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
            # We fetch short-term Minute bars for the last active period to gauge immediate intra-day momentum
            bars = api.get_bars(ticker, tradeapi.TimeFrame.Minute, limit=30).df
            if not bars.empty:
                last_close = float(bars['close'].iloc[-1])
                vwap_short = float(bars['vwap'].mean()) # Naive short-term VWAP proxy
                momentum = "Bullish" if last_close > vwap_short else "Bearish"
                
                metrics[ticker] = {
                    "last_close": last_close,
                    "vwap_proxy": vwap_short,
                    "momentum": momentum
                }
            else:
                 metrics[ticker] = {"error": "No short-term data found"}
        except Exception as e:
            metrics[ticker] = {"error": str(e)}
            
    return {"quant_metrics": metrics}
