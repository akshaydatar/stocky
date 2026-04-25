"use client";

import { useState, useEffect } from "react";
import { LineChart, Line, Tooltip, ResponsiveContainer } from "recharts";
import { TrendingUp, Activity, CheckCircle, XCircle, DollarSign, Play } from "lucide-react";
import { useStore } from "@/store/useStore";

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

export default function Dashboard() {
  const { activeTab, setActiveTab } = useStore();
  const [budget, setBudget] = useState<number>(100);
  const [portfolio, setPortfolio] = useState({ equity: "...", buyingPower: "..." });

  useEffect(() => {
    // In production, fetch from GET http://localhost:8000/portfolio using Supabase JWT
    // Mocking response for visual render here
    setTimeout(() => setPortfolio({ equity: "$24,159.24", buyingPower: "$8,400.00" }), 500);
  }, []);
  
  const triggerAgent = async () => {
    alert(`Triggering LangGraph premarket loop with Budget Limit: $${budget}`);
  };

  const handleAction = async (action: "ACK" | "NACK") => {
    alert(`${action} triggered! Pinging FastAPI Backend securely...`);
  };

  return (
    <div className="min-h-screen bg-background text-foreground p-6 md:p-12">
      {/* Header */}
      <header className="flex justify-between items-center mb-12 border-b border-border pb-4">
        <div className="flex items-center gap-2">
          <Activity className="text-rhgreen w-6 h-6" />
          <h1 className="text-2xl font-bold tracking-tight">Stocky Brain</h1>
        </div>
        <div className="text-muted tracking-wide text-sm font-semibold flex gap-8">
          <button 
            onClick={() => setActiveTab("premarket")}
            className={`transition-colors pb-1 ${activeTab === 'premarket' ? 'text-rhgreen border-b-2 border-rhgreen' : 'hover:text-foreground'}`}
          >
            Pre-Market 
          </button>
          <button 
            onClick={() => setActiveTab("postmarket")}
            className={`transition-colors pb-1 ${activeTab === 'postmarket' ? 'text-rhgreen border-b-2 border-rhgreen' : 'hover:text-foreground'}`}
          >
            Post-Market
          </button>
        </div>
      </header>

      {/* Main Layout */}
      <main className="grid grid-cols-1 lg:grid-cols-3 gap-12">
        
        {/* Chart Area */}
        <section className="lg:col-span-2 flex flex-col">
          {/* Portfolio Live View */}
          <div className="flex justify-between items-end mb-8">
            <div>
              <p className="text-muted text-sm font-semibold tracking-wider mb-1 uppercase">Total Equity</p>
              <h2 className="text-6xl font-bold tracking-tighter">{portfolio.equity}</h2>
              <p className="text-rhgreen text-sm font-semibold flex items-center mt-3">
                <TrendingUp className="w-5 h-5 mr-1" /> +$314.24 (1.82%) Today
              </p>
            </div>
            <div className="text-right">
              <p className="text-muted text-xs font-semibold uppercase mb-1">Buying Power</p>
              <p className="text-xl font-bold">{portfolio.buyingPower}</p>
            </div>
          </div>
          
          <div className="h-80 w-full mb-8">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={mockLineData}>
                <Line type="monotone" dataKey="price" stroke="#00C805" strokeWidth={3} dot={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#141414', border: 'none', borderRadius: '12px', color: '#fff', padding: '12px' }}
                  itemStyle={{ color: '#00C805', fontWeight: 'bold' }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          
          {/* Analysis Block */}
          <div className="bg-card rounded-2xl p-8 border border-border mt-12 shadow-sm">
             <h3 className="text-2xl font-bold mb-3 tracking-tight">AI Rationale</h3>
             <p className="text-muted text-md leading-loose">
               Based on intra-day 15-Min VWAP momentum and aggressively bullish Gap analysis, the agent recommends allocating today's strict budget into large-cap tech. Breakout momentum is supported by positive news cycles.
             </p>
          </div>
        </section>

        {/* Action Panel */}
        <aside className="h-full">
          <div className="bg-card rounded-3xl p-8 border border-border shadow-2xl h-full flex flex-col">
            
            {/* Engine Controls */}
            <div className="mb-10 pb-8 border-b border-border">
              <h3 className="text-lg font-bold mb-4">Start Trading Engine</h3>
              <div className="flex items-center gap-3 bg-background border border-border p-3 rounded-xl mb-4 focus-within:border-rhgreen transition-colors">
                <DollarSign className="text-muted w-5 h-5" />
                <input 
                  type="number"
                  value={budget}
                  onChange={(e) => setBudget(Number(e.target.value))}
                  className="bg-transparent text-foreground font-bold outline-none w-full appearance-none"
                  placeholder="Set Daily Budget"
                />
              </div>
              <button 
                onClick={triggerAgent}
                className="w-full flex justify-center items-center gap-2 bg-foreground text-background font-bold py-3 px-4 rounded-xl hover:scale-[1.02] active:scale-95 transition-transform"
              >
                <Play className="w-5 h-5 fill-current" /> Initialize Day
              </button>
            </div>

            <h3 className="text-xl font-bold mb-6 border-b border-border pb-4">Proposed Inbox</h3>
            
            <div className="space-y-6 mb-8 flex-grow">
              <div className="flex justify-between items-center group cursor-pointer">
                <div>
                  <span className="block font-semibold text-foreground text-lg">Buy AAPL</span>
                  <span className="text-xs text-muted">Cost: $95.00</span>
                </div>
                <span className="text-black text-xs font-bold bg-rhgreen px-3 py-1.5 rounded-full shadow-[0_0_10px_rgba(0,200,5,0.4)] transition-all group-hover:scale-105">95% Match</span>
              </div>
              <div className="flex justify-between items-center">
                <div>
                  <span className="block font-semibold text-foreground text-lg">Hold TSLA</span>
                  <span className="text-xs text-muted">-</span>
                </div>
                <span className="text-muted text-xs font-bold bg-muted/10 px-3 py-1.5 rounded-full border border-border">Neutral</span>
              </div>
            </div>

            <div className="flex flex-col gap-4 mt-auto">
              <button 
                onClick={() => handleAction("ACK")}
                className="w-full flex items-center justify-center gap-2 bg-rhgreen hover:bg-rhgreen-hover text-black font-bold rounded-full p-4 transition-transform hover:scale-[1.02] active:scale-95 text-lg"
              >
                <CheckCircle className="w-6 h-6" /> Execute Trades (ACK)
              </button>
              <button 
                onClick={() => handleAction("NACK")}
                className="w-full flex items-center justify-center gap-2 border border-border hover:bg-border text-foreground font-semibold rounded-full p-4 transition-transform hover:scale-[1.02] active:scale-95 text-lg"
              >
                <XCircle className="w-6 h-6" /> Reject Proposal
              </button>
            </div>
          </div>
        </aside>

      </main>
    </div>
  );
}
