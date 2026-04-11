# Stocky: Multi-Agent Trading Assistant

Stateful, multi-agent stock market research and paper-trading assistant using LangGraph and Gemini.

## Project Structure
- `src/`: Core logic and LangGraph nodes.
- `migrations/`: Supabase/Postgres schema and migrations.
- `.github/workflows/`: Daily automation via GitHub Actions.

## Tech Stack
- **Framework**: LangGraph (Python)
- **AI Model**: Gemini 1.5 Pro
- **Database**: Supabase (PostgreSQL) + LangGraph Postgres Checkpointer
- **Automation**: GitHub Actions (Cron)

## Phase 1: Scaffolding & Setup
- [x] Initialize project structure and dependencies.
- [ ] Configure Supabase schema for state persistence.
- [ ] Set up environment variables and basic configuration.

## Phase 2: Agentic Workflow (LangGraph)
- [ ] Implement Researcher Node (Financial news & technical indicators).
- [ ] Implement Quant Node (Quantitative data evaluation).
- [ ] Implement Deliberator Node (Consensus & trade proposal).
- [ ] Configure state machine with `interrupt_before` for HITL approval.

## Phase 3: Tools & Integration
- [ ] Integrate stock data APIs (Hard timeouts enforced).
- [ ] Implement Paper Trading execution node.
- [ ] Set up Daily Summary & P&L report generation.

## Phase 4: Automation & HITL
- [ ] Configure GitHub Actions Cron workflow.
- [ ] Implement Terminal/CLI based HITL approval interface.
- [ ] Set up notifications (Email/Webhook).
