from tavily import TavilyClient
from src.state import TradingState
from src.config import settings

def researcher_node(state: TradingState) -> TradingState:
    print("--- RESEARCHING ---")
    tickers = state.get("target_tickers", [])
    
    tavily_key = settings.get_tavily_key()
    client = TavilyClient(api_key=tavily_key)
    
    reports = state.get("research_reports", {})
    for ticker in tickers:
        try:
            query = f"{ticker} stock news recent developments"
            response = client.search(query=query, search_depth="basic", max_results=3)
            
            summary = "\n".join([r['content'] for r in response.get('results', [])])
            if summary:
                reports[ticker] = summary
            else:
                 reports[ticker] = "No significant news found."
        except Exception as e:
             reports[ticker] = f"Error fetching research: {e}"
             
    return {"research_reports": reports}
