"use client";

import { useState, useEffect, useRef } from "react";
import ReactMarkdown from "react-markdown";
import { LineChart, Line, Tooltip, ResponsiveContainer } from "recharts";
import {
  TrendingUp, Activity, CheckCircle, XCircle, DollarSign, Play,
  Loader2, X, ChevronDown, ChevronUp, Trash2, BookmarkCheck,
} from "lucide-react";
import { useStore } from "@/store/useStore";
import { getAccessToken } from "@/lib/auth";
import {
  fetchPortfolio, triggerPremarket, triggerExecute, fetchStatus,
  triggerEod, triggerRefiner, triggerSellAll, applyInstructions,
} from "@/lib/api";

const mockLineData = [
  { time: "9:30", price: 145 },
  { time: "10:00", price: 148 },
  { time: "11:00", price: 146 },
  { time: "12:00", price: 152 },
  { time: "13:00", price: 155 },
  { time: "14:00", price: 154 },
  { time: "15:00", price: 159 },
  { time: "16:00", price: 160 },
];

/** Renders AI markdown output with readable dark-theme styling. */
function Md({ content }: { content: string }) {
  return (
    <div className="space-y-2">
      <ReactMarkdown
        components={{
          h1: ({ children }) => (
            <h1 className="text-2xl font-bold mt-2 mb-3" style={{ color: "var(--foreground)" }}>{children}</h1>
          ),
          h2: ({ children }) => (
            <h2 className="text-xl font-semibold mt-4 mb-2" style={{ color: "var(--foreground)" }}>{children}</h2>
          ),
          h3: ({ children }) => (
            <h3 className="text-base font-semibold mt-4 mb-1" style={{ color: "var(--foreground)" }}>{children}</h3>
          ),
          p: ({ children }) => (
            <p className="text-sm leading-relaxed mb-2" style={{ color: "var(--foreground)", opacity: 0.85 }}>{children}</p>
          ),
          strong: ({ children }) => (
            <strong className="font-semibold" style={{ color: "var(--foreground)" }}>{children}</strong>
          ),
          em: ({ children }) => <em className="italic opacity-80">{children}</em>,
          ul: ({ children }) => <ul className="list-disc pl-5 mb-2 space-y-1">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal pl-5 mb-2 space-y-1">{children}</ol>,
          li: ({ children }) => (
            <li className="text-sm leading-relaxed" style={{ color: "var(--foreground)", opacity: 0.85 }}>{children}</li>
          ),
          code: ({ children }) => (
            <code className="px-1.5 py-0.5 rounded text-xs font-mono text-rhgreen bg-black/30">{children}</code>
          ),
          blockquote: ({ children }) => (
            <blockquote className="border-l-2 border-rhgreen pl-3 italic opacity-70 mb-2">{children}</blockquote>
          ),
          hr: () => <hr className="border-border my-3" />,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}

export default function Dashboard() {
  const {
    activeTab, setActiveTab,
    proposedTrades, setProposedTrades,
    dailySummary, setDailySummary,
    threadId, setThreadId,
    executionStatus, setExecutionStatus,
    eodReview, setEodReview,
    refinementSuggestions, setRefinementSuggestions,
    portfolioReport, setPortfolioReport,
  } = useStore();

  const [budget, setBudget] = useState<number>(100);
  const [portfolio, setPortfolio] = useState({ equity: "...", buyingPower: "..." });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showRefinement, setShowRefinement] = useState(false);
  const [applyStatus, setApplyStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    (async () => {
      const token = await getAccessToken();
      if (!token) return;
      try {
        const data = await fetchPortfolio(token);
        setPortfolio({
          equity: `$${Number(data.equity).toLocaleString("en-US", { minimumFractionDigits: 2 })}`,
          buyingPower: `$${Number(data.buying_power).toLocaleString("en-US", { minimumFractionDigits: 2 })}`,
        });
      } catch {
        setPortfolio({ equity: "$--", buyingPower: "$--" });
      }
    })();
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, []);

  const startPolling = (token: string, tid: string) => {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      try {
        const state = await fetchStatus(token, tid);
        if (state.portfolio_report) setPortfolioReport(state.portfolio_report);
        if (state.execution_status && Object.keys(state.execution_status).length > 0) {
          setExecutionStatus(state.execution_status);
          if (pollRef.current) clearInterval(pollRef.current);
        }
      } catch { /* swallow */ }
    }, 5000);
  };

  const triggerAgent = async () => {
    setLoading(true);
    setError(null);
    try {
      const token = await getAccessToken();
      if (!token) throw new Error("Not authenticated. Please log in.");
      const tid = Date.now().toString();
      const result = await triggerPremarket(token, { thread_id: tid, budget });
      setThreadId(tid);
      setProposedTrades(result.proposed_trades ?? []);
      setDailySummary(result.daily_summary ?? "");
      setPortfolioReport(result.portfolio_report ?? "");
      startPolling(token, tid);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "An unknown error occurred.");
    } finally {
      setLoading(false);
    }
  };

  const handleAction = async (action: "ACK" | "NACK") => {
    if (!threadId) return;
    setLoading(true);
    setError(null);
    try {
      const token = await getAccessToken();
      if (!token) throw new Error("Not authenticated.");
      const result = await triggerExecute(token, { thread_id: threadId, action });
      setExecutionStatus(result.execution_status ?? {});
      if (pollRef.current) clearInterval(pollRef.current);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "An unknown error occurred.");
    } finally {
      setLoading(false);
    }
  };

  const handleSellAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const token = await getAccessToken();
      if (!token) throw new Error("Not authenticated.");
      const result = await triggerSellAll(token);
      const soldMsg = result.sold.map(s => `${s.symbol} × ${s.qty}`).join(", ") || "none";
      const errMsg = result.errors.length ? ` | Errors: ${result.errors.map(e => e.symbol).join(", ")}` : "";
      alert(`Sold: ${soldMsg}${errMsg}`);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Sell all failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleApplyInstructions = async () => {
    if (!threadId) return;
    setApplyStatus("loading");
    try {
      const token = await getAccessToken();
      if (!token) throw new Error("Not authenticated.");
      await applyInstructions(token, threadId);
      setApplyStatus("success");
    } catch {
      setApplyStatus("error");
    }
  };

  return (
    <div className="min-h-screen bg-background text-foreground p-6 md:p-10">
      {/* Header */}
      <header className="flex justify-between items-center mb-8 border-b border-border pb-4">
        <div className="flex items-center gap-2">
          <Activity className="text-rhgreen w-6 h-6" />
          <h1 className="text-2xl font-bold tracking-tight">Stocky Brain</h1>
        </div>
        <div className="text-muted tracking-wide text-sm font-semibold flex gap-8">
          <button
            onClick={() => setActiveTab("premarket")}
            className={`transition-colors pb-1 ${activeTab === "premarket" ? "text-rhgreen border-b-2 border-rhgreen" : "hover:text-foreground"}`}
          >
            Pre-Market
          </button>
          <button
            onClick={() => setActiveTab("postmarket")}
            className={`transition-colors pb-1 ${activeTab === "postmarket" ? "text-rhgreen border-b-2 border-rhgreen" : "hover:text-foreground"}`}
          >
            Post-Market
          </button>
        </div>
      </header>

      {/* Error Banner */}
      {error && (
        <div className="flex items-center justify-between bg-red-900/30 border border-red-700 text-red-300 rounded-xl px-4 py-3 mb-6 text-sm">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="ml-4 hover:text-red-100"><X className="w-4 h-4" /></button>
        </div>
      )}

      {activeTab === "premarket" && (
        <>
          {/* ── Initialize Day — full-width top strip ── */}
          <div className="bg-card border border-border rounded-2xl px-8 py-6 mb-8 flex items-center gap-6 shadow-sm">
            <div className="flex-1">
              <h2 className="text-lg font-bold mb-0.5">Initialize Day</h2>
              <p className="text-muted text-xs">The AI screens the S&amp;P 500 and selects today&apos;s best opportunities automatically.</p>
            </div>
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2 bg-background border border-border px-4 py-2.5 rounded-xl focus-within:border-rhgreen transition-colors">
                <DollarSign className="text-muted w-4 h-4 shrink-0" />
                <input
                  type="number"
                  value={budget}
                  onChange={(e) => setBudget(Number(e.target.value))}
                  className="bg-transparent text-foreground font-bold outline-none w-28 appearance-none text-sm"
                  placeholder="Daily Budget"
                />
              </div>
              <button
                onClick={triggerAgent}
                disabled={loading}
                className="flex items-center gap-2 bg-foreground text-background font-bold py-2.5 px-6 rounded-xl hover:scale-[1.02] active:scale-95 transition-transform disabled:opacity-50 disabled:cursor-not-allowed disabled:scale-100 text-sm whitespace-nowrap"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-current" />}
                {loading ? "Running…" : "Initialize Day"}
              </button>
            </div>
          </div>

          {/* ── Two-column layout ── */}
          <main className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Left: chart + reports */}
            <section className="lg:col-span-2 flex flex-col gap-6">
              {/* Equity stats */}
              <div className="flex justify-between items-end">
                <div>
                  <p className="text-muted text-sm font-semibold tracking-wider mb-1 uppercase">Total Equity</p>
                  <h2 className="text-6xl font-bold tracking-tighter">{portfolio.equity}</h2>
                  <p className="text-rhgreen text-sm font-semibold flex items-center mt-3">
                    <TrendingUp className="w-5 h-5 mr-1" /> Paper Trading Account
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-muted text-xs font-semibold uppercase mb-1">Buying Power</p>
                  <p className="text-xl font-bold">{portfolio.buyingPower}</p>
                </div>
              </div>

              {/* Chart */}
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={mockLineData}>
                    <Line type="monotone" dataKey="price" stroke="#00C805" strokeWidth={3} dot={false} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#141414", border: "none", borderRadius: "12px", color: "#fff", padding: "12px" }}
                      itemStyle={{ color: "#00C805", fontWeight: "bold" }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              {/* Portfolio Report */}
              <div className="bg-card rounded-2xl p-7 border border-border shadow-sm">
                <h3 className="text-lg font-bold mb-4 tracking-tight">Portfolio Report</h3>
                {portfolioReport ? (
                  <Md content={portfolioReport} />
                ) : (
                  <p className="text-muted text-sm">Portfolio status will appear here after initializing the day.</p>
                )}
              </div>

              {/* AI Rationale */}
              <div className="bg-card rounded-2xl p-7 border border-border shadow-sm">
                <h3 className="text-lg font-bold mb-4 tracking-tight">AI Rationale</h3>
                {dailySummary ? (
                  <Md content={dailySummary} />
                ) : (
                  <p className="text-muted text-sm">Run Initialize Day to see the AI&apos;s pre-market briefing.</p>
                )}
              </div>
            </section>

            {/* Right: proposed inbox + actions */}
            <aside>
              <div className="bg-card rounded-3xl p-7 border border-border shadow-2xl flex flex-col" style={{ minHeight: "600px" }}>
                <h3 className="text-xl font-bold mb-5 border-b border-border pb-4">Proposed Inbox</h3>

                <div className="space-y-5 flex-grow overflow-y-auto mb-6">
                  {proposedTrades.length === 0 ? (
                    <p className="text-muted text-sm text-center py-6">No proposals yet. Initialize the day to begin.</p>
                  ) : (
                    proposedTrades.map((trade, i) => (
                      <div key={i} className="flex justify-between items-center group cursor-pointer">
                        <div>
                          <span className="block font-semibold text-foreground text-base">
                            {trade.action.charAt(0) + trade.action.slice(1).toLowerCase()} {trade.ticker}
                          </span>
                          <span className="text-xs text-muted">
                            {trade.quantity > 0 ? `${trade.quantity} shares` : ""}
                            {trade.estimated_cost > 0 ? `${trade.quantity > 0 ? " · " : ""}$${trade.estimated_cost.toFixed(2)}` : ""}
                          </span>
                        </div>
                        {trade.action === "HOLD" ? (
                          <span className="text-muted text-xs font-bold bg-muted/10 px-3 py-1.5 rounded-full border border-border">
                            Neutral
                          </span>
                        ) : (
                          <span className="text-black text-xs font-bold bg-rhgreen px-3 py-1.5 rounded-full shadow-[0_0_10px_rgba(0,200,5,0.4)] transition-all group-hover:scale-105">
                            {trade.confidence != null ? `${Math.round(trade.confidence * 100)}%` : "—"}
                          </span>
                        )}
                      </div>
                    ))
                  )}
                </div>

                <div className="flex flex-col gap-3 mt-auto">
                  <button
                    onClick={() => handleAction("ACK")}
                    disabled={loading || !threadId}
                    className="w-full flex items-center justify-center gap-2 bg-rhgreen hover:bg-rhgreen-hover text-black font-bold rounded-full p-4 transition-transform hover:scale-[1.02] active:scale-95 text-base disabled:opacity-40 disabled:cursor-not-allowed disabled:scale-100"
                  >
                    <CheckCircle className="w-5 h-5" /> Execute Trades (ACK)
                  </button>
                  <button
                    onClick={() => handleAction("NACK")}
                    disabled={loading || !threadId}
                    className="w-full flex items-center justify-center gap-2 border border-border hover:bg-border text-foreground font-semibold rounded-full p-4 transition-transform hover:scale-[1.02] active:scale-95 text-base disabled:opacity-40 disabled:cursor-not-allowed disabled:scale-100"
                  >
                    <XCircle className="w-5 h-5" /> Reject Proposal
                  </button>
                </div>
              </div>
            </aside>
          </main>
        </>
      )}

      {activeTab === "postmarket" && (
        <main className="flex flex-col gap-8 max-w-4xl mx-auto">

          {/* Sell All */}
          <div className="bg-card rounded-2xl p-8 border border-border shadow-sm">
            <h3 className="text-xl font-bold mb-2 tracking-tight">Liquidate Positions</h3>
            <p className="text-muted text-sm mb-4">Submit market SELL orders for all open Alpaca positions.</p>
            <button
              disabled={loading}
              onClick={handleSellAll}
              className="flex items-center gap-2 bg-red-900/40 border border-red-700 text-red-300 hover:bg-red-900/60 font-bold py-2.5 px-5 rounded-xl transition-colors disabled:opacity-40 disabled:cursor-not-allowed text-sm"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
              Sell All Positions
            </button>
          </div>

          {/* EOD Review */}
          <div className="bg-card rounded-2xl p-8 border border-border shadow-sm">
            <h3 className="text-2xl font-bold mb-4 tracking-tight">End-of-Day Review</h3>
            <button
              disabled={loading || !threadId}
              onClick={async () => {
                setLoading(true);
                setError(null);
                try {
                  const token = await getAccessToken();
                  if (!token) throw new Error("Not authenticated.");
                  const result = await triggerEod(token, threadId);
                  setEodReview(result.eod_review ?? "");
                } catch (e: unknown) {
                  setError(e instanceof Error ? e.message : "EOD review failed.");
                } finally {
                  setLoading(false);
                }
              }}
              className="flex items-center gap-2 bg-foreground text-background font-bold py-2.5 px-5 rounded-xl hover:scale-[1.02] active:scale-95 transition-transform disabled:opacity-40 disabled:cursor-not-allowed disabled:scale-100 text-sm"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <TrendingUp className="w-4 h-4" />}
              Run EOD Review
            </button>
            <div className="mt-6">
              {eodReview ? <Md content={eodReview} /> : (
                <p className="text-muted text-sm">Run the EOD review after market close to see today&apos;s performance.</p>
              )}
            </div>
          </div>

          {/* Trade History */}
          <div className="bg-card rounded-2xl p-8 border border-border shadow-sm">
            <h3 className="text-xl font-bold mb-4 tracking-tight">Trade History</h3>
            {Object.keys(executionStatus).length === 0 ? (
              <p className="text-muted text-sm text-center py-4">No trades executed yet.</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-muted uppercase text-xs tracking-wider border-b border-border pb-2">
                    <th className="text-left py-2">Symbol</th>
                    <th className="text-left py-2">Action</th>
                    <th className="text-left py-2">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(executionStatus).map(([symbol, status]) => (
                    <tr key={symbol} className="border-b border-border/50">
                      <td className="py-3 font-semibold">{symbol === "__rejected__" ? "—" : symbol}</td>
                      <td className="py-3">
                        {symbol === "__rejected__"
                          ? <span className="text-red-400 font-semibold">Rejected</span>
                          : <span className="text-rhgreen font-semibold">Executed</span>}
                      </td>
                      <td className="py-3 text-muted">{status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {/* Refinement (collapsible) */}
          <div className="bg-card rounded-2xl border border-border shadow-sm overflow-hidden">
            <button
              onClick={() => setShowRefinement(r => !r)}
              className="w-full flex items-center justify-between p-8 cursor-pointer hover:bg-border/20 transition-colors"
            >
              <h3 className="text-xl font-bold tracking-tight">Agent Improvement Notes</h3>
              {showRefinement ? <ChevronUp className="w-5 h-5 text-muted" /> : <ChevronDown className="w-5 h-5 text-muted" />}
            </button>
            {showRefinement && (
              <div className="px-8 pb-8">
                <button
                  disabled={loading || !threadId}
                  onClick={async () => {
                    setLoading(true);
                    setError(null);
                    setApplyStatus("idle");
                    try {
                      const token = await getAccessToken();
                      if (!token) throw new Error("Not authenticated.");
                      const result = await triggerRefiner(token, threadId);
                      setRefinementSuggestions(result.refinement_suggestions ?? "");
                    } catch (e: unknown) {
                      setError(e instanceof Error ? e.message : "Refinement failed.");
                    } finally {
                      setLoading(false);
                    }
                  }}
                  className="flex items-center gap-2 bg-foreground text-background font-bold py-2.5 px-5 rounded-xl hover:scale-[1.02] active:scale-95 transition-transform disabled:opacity-40 disabled:cursor-not-allowed disabled:scale-100 text-sm mb-4"
                >
                  {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Activity className="w-4 h-4" />}
                  Run 3-Day Refinement
                </button>

                {refinementSuggestions ? (
                  <>
                    <Md content={refinementSuggestions} />
                    <div className="mt-4 flex items-center gap-3">
                      <button
                        disabled={applyStatus === "loading" || !threadId}
                        onClick={handleApplyInstructions}
                        className="flex items-center gap-2 bg-rhgreen/10 border border-rhgreen/40 text-rhgreen hover:bg-rhgreen/20 font-bold py-2.5 px-5 rounded-xl transition-colors disabled:opacity-40 disabled:cursor-not-allowed text-sm"
                      >
                        {applyStatus === "loading" ? <Loader2 className="w-4 h-4 animate-spin" /> : <BookmarkCheck className="w-4 h-4" />}
                        Apply to Agent
                      </button>
                      {applyStatus === "success" && (
                        <span className="text-rhgreen text-sm font-semibold">✓ Saved — active from next Initialize Day</span>
                      )}
                      {applyStatus === "error" && (
                        <span className="text-red-400 text-sm">Failed to save. Try again.</span>
                      )}
                    </div>
                  </>
                ) : (
                  <p className="text-muted text-sm">Run every 3 days to get AI suggestions for improving the trading strategy.</p>
                )}
              </div>
            )}
          </div>

        </main>
      )}
    </div>
  );
}
