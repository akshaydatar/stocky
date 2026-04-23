# Stocky: Multi-Agent Trading Assistant

Stateful, multi-agent stock market research and paper-trading assistant using LangGraph and Gemini.

## Project Structure
- `src/`: Core logic and LangGraph nodes.
- `migrations/`: Supabase/Postgres schema, Auth, and RLS definitions.
- `dashboard/`: Web frontend for HITL interactions and reporting.

## Tech Stack
- **Backend Framework**: LangGraph (Python)
- **Frontend Framework**: Next.js (React), Tailwind CSS, Zustand
- **Authentication**: Supabase Auth (JWT)
- **Database**: Supabase (PostgreSQL) + Row Level Security (RLS)
- **AI Model**: Gemini 1.5 Pro
- **Automation**: Cron triggers (Pre-market, EOD, Refinement)

## Phase 1: Scaffolding, Setup & Security
- [x] Initialize project structure and dependencies.
- [x] Configure Supabase project and database schema.
- [x] Implement Supabase Auth and configure PostgreSQL Row Level Security (RLS).
- [x] Set up secure environment variables and API key vaulting abstraction.

## Phase 2: Agentic Workflow (LangGraph Backend)
- [x] Implement Pre-Market Flow (Researcher, Quant, Deliberator, Reporter).
- [x] Configure state machine with `interrupt_before` for HITL ACK/NACK approval.
- [x] Implement API endpoint JWT token validation for safe triggers.
- [x] Implement Execution Flow (Alpaca Paper Trade API).
- [x] Implement End-of-Day Reviewer Node (P&L and execution summary).
- [x] Implement Refiner Node (3-day cycle tune-ups).

## Phase 3: Dashboard UI Frontend
- [ ] Initialize Next.js dashboard project with Tailwind & Zustand.
- [ ] Integrate Supabase Auth for client-side login and session management.
- [ ] Protect all dashboard routes using Next.js Middleware.
- [ ] Create Pre-Market trigger interface and reports view.
- [ ] Create HITL ACK/NACK approval UI.
- [ ] Create End-of-Day and Refinement Review UI.
- [ ] Connect authenticated dashboard to Python LangGraph API.

## Phase 4: Automation & Finalization
- [ ] Configure Cron triggers (15 mins pre-market, EOD, 3-day).
- [ ] Complete E2E integration testing.
