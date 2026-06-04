import { create } from 'zustand'
import type { Trade } from '@/lib/api'

interface DashboardState {
  activeTab: "premarket" | "postmarket";
  setActiveTab: (tab: "premarket" | "postmarket") => void;
  proposedTrades: Trade[];
  setProposedTrades: (trades: Trade[]) => void;
  dailySummary: string;
  setDailySummary: (summary: string) => void;
  threadId: string;
  setThreadId: (id: string) => void;
  executionStatus: Record<string, string>;
  setExecutionStatus: (status: Record<string, string>) => void;
  eodReview: string;
  setEodReview: (review: string) => void;
  refinementSuggestions: string;
  setRefinementSuggestions: (suggestions: string) => void;
  portfolioReport: string;
  setPortfolioReport: (report: string) => void;
}

export const useStore = create<DashboardState>((set) => ({
  activeTab: "premarket",
  setActiveTab: (tab) => set({ activeTab: tab }),
  proposedTrades: [],
  setProposedTrades: (trades) => set({ proposedTrades: trades }),
  dailySummary: "",
  setDailySummary: (summary) => set({ dailySummary: summary }),
  threadId: "",
  setThreadId: (id) => set({ threadId: id }),
  executionStatus: {},
  setExecutionStatus: (status) => set({ executionStatus: status }),
  eodReview: "",
  setEodReview: (review) => set({ eodReview: review }),
  refinementSuggestions: "",
  setRefinementSuggestions: (suggestions) => set({ refinementSuggestions: suggestions }),
  portfolioReport: "",
  setPortfolioReport: (report) => set({ portfolioReport: report }),
}))
