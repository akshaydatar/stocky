from google import genai
from src.state import TradingState
from src.config import settings

def refiner_node(state: TradingState) -> TradingState:
    print("--- 3-DAY STRATEGY REFINEMENT ---")
    
    client = genai.Client(api_key=settings.get_google_key())
    
    eod = state.get("eod_review", "No EOD review available.")
    
    prompt = f"""
    You are the Chief Investment Officer. 
    Review the most recent End of Day performance note:
    
    {eod}
    
    Provide exactly 3 bullet points of strategic refinement for the Deliberator agent to use going forward over the next 3 days.
    Focus on risk management, position sizing, and asset allocation. 
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents=prompt,
        )
        return {"refinement_suggestions": response.text.strip()}
    except Exception as e:
        print(f"Refiner Error: {e}")
        return {"refinement_suggestions": "Failed to generate refinement suggestions."}
