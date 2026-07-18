# Stocky: Roadmap

## Phase 1: Scaffolding, Setup & Security
- [x] Initialize project structure and dependencies.
- [x] Configure Supabase project and database schema.
- [x] Implement Supabase Auth and configure PostgreSQL Row Level Security (RLS).
- [x] Set up secure environment variables (local `.env`, see `.env.example`).
- [ ] Wire up real Supabase Vault key retrieval — `Settings._fetch_from_vault()` in
      `src/config.py` is currently a stub that always raises `NotImplementedError`;
      it's a deliberate fail-fast fallback for when a key is missing from `.env`,
      not a working Vault integration.

## Phase 2: Agentic Workflow (LangGraph Backend)
- [x] Implement Pre-Market Flow (Portfolio Reviewer, Screener, Researcher, Quant, Deliberator, Reporter).
- [x] Configure state machine with `interrupt_before` for HITL ACK/NACK approval.
- [x] Implement API endpoint JWT token validation for safe triggers.
- [x] Implement Execution Flow (Alpaca Paper Trade API).
- [x] Implement End-of-Day Reviewer Node (P&L and execution summary).
- [x] Implement Refiner Node (3-day cycle tune-ups).

## Phase 3: Dashboard UI Frontend
- [x] Initialize Next.js dashboard project with Tailwind & Zustand.
- [x] Integrate Supabase Auth for client-side login and session management.
- [x] Protect all dashboard routes using Next.js Middleware.
- [x] Create Pre-Market trigger interface and reports view.
- [x] Create HITL ACK/NACK approval UI.
- [x] Create End-of-Day and Refinement Review UI.
- [x] Connect authenticated dashboard to Python LangGraph API.

## Phase 4: Automation & Finalization
- [x] Configure Cron triggers (pre-market, EOD, 3-day) — see `.github/workflows/cron.yml`.
- [x] Automated test suite (`poetry run pytest`) covering every node, `config.py`,
      and every API endpoint, with all external services (Alpaca, Tavily, Gemini,
      Supabase) mocked — runs with no real credentials or network access.
- [ ] Live end-to-end test: a real deployed dashboard + API + Postgres checkpointer
      driving one full pre-market → HITL approval → execution → EOD cycle. The
      automated suite above is unit/integration-level and mocks every external
      service, so it doesn't cover real network, auth, or checkpoint-persistence
      behavior end-to-end.
