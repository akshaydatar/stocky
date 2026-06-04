import json
from google import genai
from src.state import TradingState
from src.config import settings


def deliberator_node(state: TradingState) -> TradingState:
    print("--- DELIBERATING ---")

    client = genai.Client(api_key=settings.get_google_key())

    budget = state.get("daily_budget", 0.0)
    agent_instructions = state.get("agent_instructions")

    strategic_context = ""
    if agent_instructions:
        strategic_context = f"""Strategic Context from previous sessions:
{agent_instructions}

"""

    prompt = f"""{strategic_context}You are an expert DAY TRADER AI.
Your objective is exclusively INTRA-DAY. You buy after market open and sell all positions before market close.
You have a strict daily MAXIMUM BUDGET of ${budget}. Do not propose total trades combining to exceed this amount.

Review the following research and quantitative momentum metrics for our target tickers:

Research Reports:
{json.dumps(state.get('research_reports', {}), indent=2)}

Quantitative Metrics:
{json.dumps(state.get('quant_metrics', {}), indent=2)}

Based on this data, propose EXACTLY ONE day-trade action (BUY, SELL, or HOLD) per ticker.
Your output MUST be a valid JSON array of objects.
Each object must strictly contain the following keys:
  "ticker" (string),
  "action" (string: BUY | SELL | HOLD),
  "rationale" (string),
  "confidence" (number between 0 and 1.0),
  "estimated_cost" (number: total dollar cost for this trade),
  "quantity" (integer: number of shares; use 0 for HOLD).

For BUY actions, allocate budget across tickers by conviction. Set quantity = estimated_cost / approximate_share_price
(use price data from quant_metrics if available, otherwise estimate).
The sum of all "estimated_cost" for BUY actions must be <= {budget}.
Do NOT output markdown blocks, do not wrap in ```json, output ONLY raw JSON string.
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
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
