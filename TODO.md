# Stocky: Multi-Agent Trading Assistant

Stateful, multi-agent stock market research and paper-trading assistant using LangGraph and Gemini.

## Project Structure
- `src/`: Core logic and LangGraph nodes.
- `migrations/`: Supabase/Postgres schema and migrations.
- `dashboard/`: Web frontend for HITL interactions and reporting.

## Tech Stack
- **Backend Framework**: LangGraph (Python)
- **Frontend Framework**: Next.js (React), Tailwind CSS, Zustand
- **AI Model**: Gemini 1.5 Pro
- **Database**: Supabase (PostgreSQL) + LangGraph Postgres Checkpointer
- **Automation**: Cron triggers (Pre-market, EOD, Refinement)

## Phase 1: Scaffolding & Setup
- [x] Initialize project structure and dependencies.
- [ ] Configure Supabase schema for state persistence.
- [ ] Set up environment variables and basic configuration.

## Phase 2: Agentic Workflow (LangGraph Backend)
- [ ] Implement Pre-Market Flow (Researcher, Quant, Deliberator, Reporter).
- [ ] Configure state machine with `interrupt_before` for HITL ACK/NACK approval.
- [ ] Implement Execution Flow (Alpaca Paper Trade API).
- [ ] Implement End-of-Day Reviewer Node (P&L and execution summary).
- [ ] Implement Refiner Node (3-day cycle tune-ups).

## Phase 3: Dashboard UI Frontend
- [ ] Initialize Next.js dashboard project with Tailwind & Zustand.
- [ ] Create Pre-Market trigger interface and reports view.
- [ ] Create HITL ACK/NACK approval UI.
- [ ] Create End-of-Day and Refinement Review UI.
- [ ] Connect dashboard to Python LangGraph API.

## Phase 4: Automation & Finalization
- [ ] Configure Cron triggers (15 mins pre-market, EOD, 3-day).
- [ ] Complete E2E integration testing.
