# Stocky

A stateful, multi-agent stock trading assistant powered by **LangGraph** and **Gemini 1.5 Pro**.

## Architecture Overview
The system uses a graph-based workflow to simulate a professional trading desk:
1.  **Researcher Node**: Ingests daily financial news and technical indicators via Gemini.
2.  **Quant Node**: Evaluates quantitative data for target stocks.
3.  **Deliberator Node**: Achieves consensus between AI personas and proposes trades.
4.  **HITL Gate**: Pauses for human approval before execution.
5.  **Execution Node**: Performs paper trading and logs transactions to Supabase.

## Setup
1.  **Environment Variables**:
    ```bash
    cp .env.example .env
    # Add your keys for Gemini and Supabase
    ```
2.  **Install Dependencies**:
    ```bash
    poetry install
    ```
3.  **Database**:
    Run the migrations in `migrations/` against your Supabase PostgreSQL database.

## Automation
A GitHub Actions workflow is configured in `.github/workflows/daily-run.yml` to trigger the assistant daily.

## Safety & HITL
The system strictly executes **Paper Trading** with simulated funds. Any trade proposal must be approved via the terminal or web interface before execution.
