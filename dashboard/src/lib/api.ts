const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export interface Trade {
  ticker: string;
  action: "BUY" | "SELL" | "HOLD";
  quantity: number;
  estimated_cost: number;
  confidence: number;
  rationale: string;
}

export interface Position {
  symbol: string;
  qty: string;
  market_value: string;
  unrealized_pl: string;
}

export interface WorkflowState {
  proposed_trades: Trade[];
  daily_summary: string;
  execution_status: Record<string, string>;
  eod_review: string | null;
  portfolio_report: string | null;
}

export interface Portfolio {
  equity: string;
  buying_power: string;
  cash: string;
  positions: Position[];
}

async function apiFetch<T>(token: string, path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(options.headers ?? {}),
    },
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`API error ${res.status} on ${path}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export async function triggerPremarket(
  token: string,
  params: { thread_id: string; budget: number }
): Promise<{ status: string; daily_summary: string; proposed_trades: Trade[]; portfolio_report: string | null }> {
  return apiFetch(token, "/trigger/premarket", {
    method: "POST",
    body: JSON.stringify(params),
  });
}

export async function triggerExecute(
  token: string,
  params: { thread_id: string; action: "ACK" | "NACK" }
): Promise<{ status: string; execution_status: Record<string, string> }> {
  return apiFetch(token, "/trigger/execute", {
    method: "POST",
    body: JSON.stringify(params),
  });
}

export async function triggerEod(
  token: string,
  thread_id: string
): Promise<{ eod_review: string }> {
  return apiFetch(token, "/trigger/eod", {
    method: "POST",
    body: JSON.stringify({ thread_id }),
  });
}

export async function triggerRefiner(
  token: string,
  thread_id: string
): Promise<{ refinement_suggestions: string }> {
  return apiFetch(token, "/trigger/refiner", {
    method: "POST",
    body: JSON.stringify({ thread_id }),
  });
}

export async function triggerSellAll(
  token: string
): Promise<{ sold: Array<{ symbol: string; qty: string; order_id: string }>; errors: Array<{ symbol: string; error: string }> }> {
  return apiFetch(token, "/trigger/sell-all", { method: "POST" });
}

export async function applyInstructions(
  token: string,
  thread_id: string
): Promise<{ applied: boolean; instructions: string }> {
  return apiFetch(token, "/apply-instructions", {
    method: "POST",
    body: JSON.stringify({ thread_id }),
  });
}

export async function fetchPortfolio(token: string): Promise<Portfolio> {
  return apiFetch(token, "/portfolio");
}

export async function fetchStatus(token: string, thread_id: string): Promise<WorkflowState> {
  return apiFetch(token, `/status/${thread_id}`);
}
