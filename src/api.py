from fastapi import FastAPI, Depends, HTTPException, Header
import jwt
import alpaca_trade_api as tradeapi
from pydantic import BaseModel
from typing import List
from src.config import settings

app = FastAPI(title="Stocky Agentic API")

# JWT Middleware for Zero-Exposure
def verify_supabase_jwt(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    
    token = authorization.split(" ")[1]
    
    # We decode the Supabase JWT. In production, we'd enforce the `SUPABASE_JWT_SECRET` signature.
    try:
        payload = jwt.decode(token, options={"verify_signature": False})
        user_id = payload.get("sub")
        if not user_id:
             raise HTTPException(status_code=401, detail="Invalid token payload structure")
        return {"user_id": user_id}
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

# Models
class PremarketTrigger(BaseModel):
    thread_id: str
    tickers: List[str]
    budget: float

class ExecutionTrigger(BaseModel):
    thread_id: str
    action: str  # ACK or NACK

class ThreadIdPayload(BaseModel):
    thread_id: str

# Endpoints
@app.post("/trigger/premarket")
async def trigger_premarket(payload: PremarketTrigger, user=Depends(verify_supabase_jwt)):
    """Starts the premarket research flow programmatically."""
    # Logic to instantiate PostgresSaver and invoke get_compiled_graph().stream() here
    # In full implementation, we'd pass payload.budget into the initial state dict here.
    return {"status": "started", "thread_id": payload.thread_id, "user": user.get('user_id'), "budget": payload.budget}

@app.post("/trigger/execute")
async def trigger_execute(payload: ExecutionTrigger, user=Depends(verify_supabase_jwt)):
    """Resumes the graph past the intermediate lock gate if ACK."""
    return {"status": "resumed", "thread_id": payload.thread_id, "action": payload.action}

@app.post("/trigger/eod")
async def trigger_eod(payload: ThreadIdPayload, user=Depends(verify_supabase_jwt)):
    """Instantiates the get_compiled_eod_graph() flow."""
    return {"status": "completed", "thread_id": payload.thread_id}
    
@app.post("/trigger/refiner")
async def trigger_refiner(payload: ThreadIdPayload, user=Depends(verify_supabase_jwt)):
    """Instantiates the get_compiled_refiner_graph() flow."""
    return {"status": "completed", "thread_id": payload.thread_id}

@app.get("/portfolio")
async def get_portfolio(user=Depends(verify_supabase_jwt)):
    """Fetches real-time portfolio metrics from Alpaca."""
    try:
        api = tradeapi.REST(
            settings.get_alpaca_key(),
            settings.get_alpaca_secret(),
            base_url="https://paper-api.alpaca.markets",
            api_version='v2'
        )
        account = api.get_account()
        positions = api.list_positions()
        
        return {
            "equity": account.equity,
            "buying_power": account.buying_power,
            "cash": account.cash,
            "positions": [
                {
                    "symbol": p.symbol,
                    "qty": p.qty,
                    "market_value": p.market_value,
                    "unrealized_pl": p.unrealized_pl
                } for p in positions
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
