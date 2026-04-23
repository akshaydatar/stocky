import alpaca_trade_api as tradeapi
from src.state import TradingState
from src.config import settings

def executor_node(state: TradingState) -> TradingState:
    print("--- EXECUTING APPROVED TRADES ---")
    
    trades = state.get("proposed_trades", [])
    statuses = {}
    
    api = tradeapi.REST(
        settings.get_alpaca_key(),
        settings.get_alpaca_secret(),
        base_url="https://paper-api.alpaca.markets",
        api_version='v2'
    )
    
    for trade in trades:
        ticker = trade.get('ticker')
        action = trade.get('action')
        
        if action == "HOLD":
            statuses[ticker] = "SKIPPED - HOLD"
            continue
            
        try:
            # Simplified V1 paper trade submission (1 unit)
            side = 'buy' if action == 'BUY' else 'sell'
            response = api.submit_order(
                symbol=ticker,
                qty=1,
                side=side,
                type='market',
                time_in_force='day'
            )
            statuses[ticker] = f"SUCCESS: Order ID {response.id}"
            print(f"Executed {side.upper()} order for {ticker}.")
        except Exception as e:
            statuses[ticker] = f"FAILED: {e}"
            print(f"Execution Error for {ticker}: {e}")
            
    return {"execution_status": statuses}
