from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
import jwt
import alpaca_trade_api as tradeapi
from pydantic import BaseModel
from typing import List, Optional, Any, Dict
from src.config import settings
from src.main import get_compiled_graph, get_compiled_eod_graph, get_compiled_refiner_graph
from src.state import TradingState
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

app = FastAPI(title="Stocky Agentic API")

# ---------------------------------------------------------------------------
# CORS Middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_conn_string(url: str) -> str:
    """Convert postgres:// to postgresql:// as required by psycopg3."""
    if url and url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


# ---------------------------------------------------------------------------
# JWT Middleware
# ---------------------------------------------------------------------------

def verify_supabase_jwt(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

    token = authorization.split(" ")[1]

    secret = settings.SUPABASE_JWT_SECRET
    if not secret:
        raise HTTPException(status_code=500, detail="Server JWT secret is not configured")

    try:
        payload = jwt.decode(
            token, secret, algorithms=["HS256"],
            options={"require": ["sub", "exp"]}
        )
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload structure")
        return {"user_id": user_id}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}")


# ---------------------------------------------------------------------------
# Request Models
# ---------------------------------------------------------------------------

class PremarketTrigger(BaseModel):
    thread_id: str
    tickers: List[str]
    budget: float

class ExecutionTrigger(BaseModel):
    thread_id: str
    action: str  # ACK or NACK

class ThreadIdPayload(BaseModel):
    thread_id: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/trigger/premarket")
async def trigger_premarket(payload: PremarketTrigger, user=Depends(verify_supabase_jwt)):
    """Starts the premarket research flow and returns the pre-execution summary."""
    full_thread_id = f"{user['user_id']}_{payload.thread_id}"
    config = {"configurable": {"thread_id": full_thread_id}}

    initial_state: TradingState = {
        "target_tickers": payload.tickers,
        "daily_budget": payload.budget,
        "research_reports": {},
        "quant_metrics": {},
        "proposed_trades": [],
        "daily_summary": "",
        "execution_status": {},
        "eod_review": None,
        "refinement_suggestions": None,
    }

    conn_string = _make_conn_string(settings.DATABASE_URL)

    try:
        async with AsyncPostgresSaver.from_conn_string(conn_string) as checkpointer:
            await checkpointer.setup()
            graph = get_compiled_graph(checkpointer=checkpointer)
            result = await graph.ainvoke(initial_state, config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "thread_id": payload.thread_id,
        "daily_summary": result.get("daily_summary", ""),
        "proposed_trades": result.get("proposed_trades", []),
    }


@app.post("/trigger/execute")
async def trigger_execute(payload: ExecutionTrigger, user=Depends(verify_supabase_jwt)):
    """Resumes the graph past the interrupt gate (ACK) or marks it rejected (NACK)."""
    full_thread_id = f"{user['user_id']}_{payload.thread_id}"
    config = {"configurable": {"thread_id": full_thread_id}}

    action = payload.action.upper()
    if action not in ("ACK", "NACK"):
        raise HTTPException(status_code=400, detail="action must be ACK or NACK")

    conn_string = _make_conn_string(settings.DATABASE_URL)

    try:
        async with AsyncPostgresSaver.from_conn_string(conn_string) as checkpointer:
            await checkpointer.setup()
            graph = get_compiled_graph(checkpointer=checkpointer)

            if action == "ACK":
                result = await graph.ainvoke(None, config)
                execution_status = result.get("execution_status", {})
            else:
                # NACK: stamp rejection into the checkpoint without running executor
                await graph.aupdate_state(
                    config,
                    {"execution_status": {"__rejected__": "User rejected proposed trades via NACK"}},
                )
                checkpoint_tuple = await checkpointer.aget_tuple(config)
                if checkpoint_tuple is not None:
                    execution_status = checkpoint_tuple.checkpoint.get(
                        "channel_values", {}
                    ).get("execution_status", {})
                else:
                    execution_status = {"__rejected__": "User rejected proposed trades via NACK"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "thread_id": payload.thread_id,
        "action": action,
        "execution_status": execution_status,
    }


@app.post("/trigger/eod")
async def trigger_eod(payload: ThreadIdPayload, user=Depends(verify_supabase_jwt)):
    """Instantiates the EOD review graph and returns the end-of-day analysis."""
    full_thread_id = f"{user['user_id']}_{payload.thread_id}"
    config = {"configurable": {"thread_id": full_thread_id}}
    conn_string = _make_conn_string(settings.DATABASE_URL)

    try:
        async with AsyncPostgresSaver.from_conn_string(conn_string) as checkpointer:
            await checkpointer.setup()
            checkpoint_tuple = await checkpointer.aget_tuple(config)
            prior_state: TradingState = {}
            if checkpoint_tuple is not None:
                prior_state = dict(checkpoint_tuple.checkpoint.get("channel_values", {}))
            eod_graph = get_compiled_eod_graph(checkpointer=checkpointer)
            result = await eod_graph.ainvoke(prior_state or {}, config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "thread_id": payload.thread_id,
        "eod_review": result.get("eod_review", ""),
    }


@app.post("/trigger/refiner")
async def trigger_refiner(payload: ThreadIdPayload, user=Depends(verify_supabase_jwt)):
    """Instantiates the 3-day strategy refiner graph."""
    full_thread_id = f"{user['user_id']}_{payload.thread_id}"
    config = {"configurable": {"thread_id": full_thread_id}}
    conn_string = _make_conn_string(settings.DATABASE_URL)

    try:
        async with AsyncPostgresSaver.from_conn_string(conn_string) as checkpointer:
            await checkpointer.setup()
            checkpoint_tuple = await checkpointer.aget_tuple(config)
            prior_state: TradingState = {}
            if checkpoint_tuple is not None:
                prior_state = dict(checkpoint_tuple.checkpoint.get("channel_values", {}))
            refiner_graph = get_compiled_refiner_graph(checkpointer=checkpointer)
            result = await refiner_graph.ainvoke(prior_state or {}, config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "thread_id": payload.thread_id,
        "refinement_suggestions": result.get("refinement_suggestions", ""),
    }


@app.get("/status/{thread_id}")
async def get_status(thread_id: str, user=Depends(verify_supabase_jwt)):
    """Returns the latest persisted workflow state for a thread."""
    full_thread_id = f"{user['user_id']}_{thread_id}"
    config = {"configurable": {"thread_id": full_thread_id}}
    conn_string = _make_conn_string(settings.DATABASE_URL)

    try:
        async with AsyncPostgresSaver.from_conn_string(conn_string) as checkpointer:
            await checkpointer.setup()
            checkpoint_tuple = await checkpointer.aget_tuple(config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if checkpoint_tuple is None:
        raise HTTPException(status_code=404, detail=f"No state found for thread_id '{thread_id}'")

    channel_values = checkpoint_tuple.checkpoint.get("channel_values", {})

    return {
        "thread_id": thread_id,
        "proposed_trades": channel_values.get("proposed_trades", []),
        "daily_summary": channel_values.get("daily_summary", ""),
        "execution_status": channel_values.get("execution_status", {}),
        "eod_review": channel_values.get("eod_review", None),
    }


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
