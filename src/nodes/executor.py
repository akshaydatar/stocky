from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce
from src.state import TradingState
from src.config import settings

def executor_node(state: TradingState) -> TradingState:
    print("--- EXECUTING APPROVED TRADES ---")
    
    trades = state.get("proposed_trades", [])
    statuses = {}
    
    trading_client = TradingClient(
        settings.get_alpaca_key(),
        settings.get_alpaca_secret(),
        paper=True
    )
    
    for trade in trades:
        ticker = trade.get('ticker')
        action = trade.get('action')
        
        if action == "HOLD":
            statuses[ticker] = "SKIPPED - HOLD"
            continue
            
        try:
            side = OrderSide.BUY if action == 'BUY' else OrderSide.SELL
            qty = int(trade.get("quantity", 1)) or 1
            order_data = MarketOrderRequest(
                symbol=ticker,
                qty=qty,
                side=side,
                time_in_force=TimeInForce.DAY
            )
            response = trading_client.submit_order(order_data=order_data)
            statuses[ticker] = f"SUCCESS: Order ID {response.id}"
            print(f"Executed {side.value.upper()} order for {ticker}.")
        except Exception as e:
            statuses[ticker] = f"FAILED: {e}"
            print(f"Execution Error for {ticker}: {e}")
            
    return {"execution_status": statuses}
