import { create } from 'zustand'

interface DashboardState {
  activeTab: "premarket" | "postmarket";
  setActiveTab: (tab: "premarket" | "postmarket") => void;
  proposedTrades: any[];
  setProposedTrades: (trades: any[]) => void;
}

export const useStore = create<DashboardState>((set) => ({
  activeTab: "premarket",
  setActiveTab: (tab) => set({ activeTab: tab }),
  proposedTrades: [],
  setProposedTrades: (trades) => set({ proposedTrades: trades }),
}))
