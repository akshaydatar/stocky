from google import genai
from src.state import TradingState
from src.config import settings

def eod_reviewer_node(state: TradingState) -> TradingState:
    print("--- END OF DAY REVIEW ---")
    
    # Ideally, we would fetch today's actual filled orders natively via the Alpaca API here.
    # For Phase 2, we simulate reasoning over the previously captured execution state.
    status = state.get("execution_status", {})
    proposed = state.get("proposed_trades", [])
    
    client = genai.Client(api_key=settings.get_google_key())
    
    prompt = f"""
    You are an expert post-market analyst.
    Review the proposed pre-market trades and their actual execution statuses at the end of the day:
    
    Proposed Trades: {proposed}
    Execution Status: {status}
    
    Please write a brief 2-paragraph end-of-day review. Summarize what we successfully executed, 
    what we skipped, and give a brief look at our new risk exposure. Output in markdown.
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return {"eod_review": response.text.strip()}
    except Exception as e:
        print(f"EOD Reviewer Error: {e}")
        return {"eod_review": "Failed to generate EOD review due to an error."}
