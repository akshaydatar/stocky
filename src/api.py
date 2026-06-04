import datetime
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce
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

    try:
        supabase = settings._get_supabase_client()
        response = supabase.auth.get_user(token)
        user_id = str(response.user.id)
        return {"user_id": user_id}
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")


# ---------------------------------------------------------------------------
# Request Models
# ---------------------------------------------------------------------------

class PremarketTrigger(BaseModel):
    thread_id: str
    budget: float  # tickers removed — screener handles universe selection

class ExecutionTrigger(BaseModel):
    thread_id: str
    action: str  # ACK or NACK

class ThreadIdPayload(BaseModel):
    thread_id: str

class ApplyInstructionsPayload(BaseModel):
    thread_id: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/trigger/premarket")
async def trigger_premarket(payload: PremarketTrigger, user=Depends(verify_supabase_jwt)):
    """Runs portfolio_reviewer → screener → research pipeline, returns summary."""
    user_id = user["user_id"]
    full_thread_id = f"{user_id}_{payload.thread_id}"
    config = {"configurable": {"thread_id": full_thread_id}}

    # Load any persisted agent instructions for this user
    agent_instructions: Optional[str] = None
    try:
        supabase = settings._get_supabase_client()
        result = (
            supabase.table("agent_instructions")
            .select("instructions")
            .eq("user_id", user_id)
            .execute()
        )
        if result.data:
            agent_instructions = result.data[0]["instructions"]
    except Exception:
        pass  # non-critical — proceed without strategic context

    initial_state: TradingState = {
        "target_tickers": [],  # populated by screener node
        "daily_budget": payload.budget,
        "research_reports": {},
        "quant_metrics": {},
        "proposed_trades": [],
        "daily_summary": "",
        "execution_status": {},
        "eod_review": None,
        "refinement_suggestions": None,
        "portfolio_report": None,
        "agent_instructions": agent_instructions,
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
        "portfolio_report": result.get("portfolio_report", None),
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


@app.post("/trigger/sell-all")
async def trigger_sell_all(user=Depends(verify_supabase_jwt)):
    """Submits a market SELL order for every open Alpaca position."""
    try:
        trading_client = TradingClient(
            settings.get_alpaca_key(),
            settings.get_alpaca_secret(),
            paper=True,
        )
        positions = trading_client.get_all_positions()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch positions: {str(e)}")

    sold = []
    errors = []

    for p in positions:
        try:
            order = trading_client.submit_order(
                MarketOrderRequest(
                    symbol=p.symbol,
                    qty=float(p.qty),
                    side=OrderSide.SELL,
                    time_in_force=TimeInForce.DAY,
                )
            )
            sold.append({"symbol": p.symbol, "qty": p.qty, "order_id": str(order.id)})
        except Exception as e:
            errors.append({"symbol": p.symbol, "error": str(e)})

    return {"sold": sold, "errors": errors}


@app.post("/apply-instructions")
async def apply_instructions(payload: ApplyInstructionsPayload, user=Depends(verify_supabase_jwt)):
    """Persists the current thread's refinement_suggestions as agent_instructions for future runs."""
    user_id = user["user_id"]
    full_thread_id = f"{user_id}_{payload.thread_id}"
    config = {"configurable": {"thread_id": full_thread_id}}
    conn_string = _make_conn_string(settings.DATABASE_URL)

    try:
        async with AsyncPostgresSaver.from_conn_string(conn_string) as checkpointer:
            await checkpointer.setup()
            checkpoint_tuple = await checkpointer.aget_tuple(config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if checkpoint_tuple is None:
        raise HTTPException(status_code=404, detail=f"Thread '{payload.thread_id}' not found")

    channel_values = checkpoint_tuple.checkpoint.get("channel_values", {})
    instructions = channel_values.get("refinement_suggestions", "")

    if not instructions:
        raise HTTPException(status_code=400, detail="No refinement suggestions found for this thread")

    try:
        supabase = settings._get_supabase_client()
        supabase.table("agent_instructions").upsert(
            {
                "user_id": user_id,
                "instructions": instructions,
                "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            },
            on_conflict="user_id",
        ).execute()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save instructions: {str(e)}")

    return {"applied": True, "instructions": instructions}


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
        "portfolio_report": channel_values.get("portfolio_report", None),
    }


@app.get("/portfolio")
async def get_portfolio(user=Depends(verify_supabase_jwt)):
    """Fetches real-time portfolio metrics from Alpaca."""
    try:
        trading_client = TradingClient(
            settings.get_alpaca_key(),
            settings.get_alpaca_secret(),
            paper=True,
        )
        account = trading_client.get_account()
        positions = trading_client.get_all_positions()

        return {
            "equity": account.equity,
            "buying_power": account.buying_power,
            "cash": account.cash,
            "positions": [
                {
                    "symbol": p.symbol,
                    "qty": p.qty,
                    "market_value": p.market_value,
                    "unrealized_pl": p.unrealized_pl,
                }
                for p in positions
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
