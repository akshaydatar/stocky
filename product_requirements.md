# Product Requirements Document (PRD): Multi-Agent Trading Assistant

## 1. Project Overview
The objective is to build a stateful, multi-agent stock market research and paper-trading assistant. The system will autonomously research target stocks, evaluate quantitative data, deliberate on a trading decision, and propose paper trades.

Crucially, the system features a Human-In-The-Loop (HITL) approval mechanism before executing any trades, comprehensive end-of-day portfolio reviews, and a self-reflective refinement process to adapt the agentic behavior over time. All of this will be exposed via a user-friendly web dashboard.

## 2. Core Objectives
- **Autonomous Research**: Agents must ingest daily financial news and basic technical indicators.
- **Multi-Agent Deliberation**: Decisions must be made via consensus/review between distinct AI personas (Researcher, Quant, Deliberator).
- **Safe Execution**: The system must STRICTLY use paper trading (simulated funds).
- **End-of-Day Review**: Provide a structured review of daily trading activity, gains/losses, and post-market analysis.
- **Continuous Refinement**: The system must self-evaluate every 3 days, reviewing daily reports and suggesting programming/logic changes for the core nodes.
- **Dashboard UI**: Provide an easy-to-use web dashboard to navigate reports, hit the manual trigger, approve trades (ACK/NACK), and view refinements.

## 3. Features & Constraints
- **F01 - Agentic Workflow**: Must be built using LangGraph for Python to manage state and node routing.
- **F02 - AI Brain**: Must utilize `gemini-1.5-pro` for high-context reasoning.
- **F03 - Persistence**: State must be backed by a PostgreSQL database (Supabase) using LangGraph's native Postgres checkpointer.
- **F04 - Pre-Market Trigger**: Triggered ~15 minutes before market open (manually via dashboard initially, automated later).
- **F05 - HITL Gate**: The workflow must utilize `interrupt_before` to pause prior to the execution node, waiting for the user to ACK/NACK the proposed trades.
- **F06 - End-of-Day Routine**: Dedicated workflow/step to fetch daily performance metrics and summarize execution results.
- **F07 - Periodic Refinement**: A specialized workflow executed every 3 days to analyze past trades and suggest improvements to the prompt logic of other agents.

## 4. Out of Scope (For V1)
- Real money trading.
- High-frequency trading (HFT) or tick-level analysis.
