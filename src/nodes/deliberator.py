import json
from google import genai
from google.genai import types
from src.state import TradingState
from src.config import settings

def deliberator_node(state: TradingState) -> TradingState:
    print("--- DELIBERATING ---")
    
    client = genai.Client(api_key=settings.get_google_key())
    
    prompt = f"""
    You are an expert quantitative trader and financial deliberator.
    Review the following research and quantitative metrics for our target tickers:
    
    Research Reports:
    {json.dumps(state.get('research_reports', {}), indent=2)}
    
    Quantitative Metrics:
    {json.dumps(state.get('quant_metrics', {}), indent=2)}
    
    Based on this data, propose EXACTLY ONE paper trade (BUY, SELL, or HOLD) per ticker.
    Your output MUST be a valid JSON array of objects. 
    Each object must strictly contain the following keys:
    "ticker" (string), "action" (string), "rationale" (string), "confidence" (number between 0 and 1.0).
    
    Do NOT output markdown blocks, do not wrap in ```json, output ONLY raw JSON string.
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-1.5-pro',
            contents=prompt,
        )
        
        text = response.text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
        proposed = json.loads(text)
        return {"proposed_trades": proposed}
    except Exception as e:
        print(f"Deliberator Error: {e}")
        return {"proposed_trades": []}
