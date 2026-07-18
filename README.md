# Stocky

A stateful, multi-agent stock trading assistant powered by **LangGraph** and **Gemini** (`gemini-2.5-flash`).

## Architecture Overview
The system uses a graph-based workflow to simulate a professional trading desk:
1.  **Portfolio Reviewer Node**: Pulls current Alpaca account equity/cash/positions before planning.
2.  **Screener Node**: Ranks the S&P 500 universe by momentum-weighted volume to pick target tickers.
3.  **Researcher Node**: Ingests recent news per ticker via Tavily.
4.  **Quant Node**: Evaluates short-term intraday momentum for target stocks via Alpaca bar data.
5.  **Deliberator Node**: Reviews research + quant metrics via Gemini and proposes trades within budget.
6.  **Reporter Node**: Generates a markdown pre-market briefing from the proposed trades.
7.  **HITL Gate**: Pauses for human ACK/NACK approval before execution (`interrupt_before=["execution"]`).
8.  **Execution Node**: Submits approved trades as Alpaca paper orders.

A separate End-of-Day graph reviews execution results via Gemini, and a 3-day Refiner graph
turns that review into strategic instructions fed back into the next day's Deliberator prompt.

## Setup
1.  **Environment Variables**:
    ```bash
    cp .env.example .env
    # Add your keys for Gemini, Alpaca, Tavily, and Supabase
    ```
2.  **Install Dependencies**:
    ```bash
    poetry install
    ```
3.  **Database**:
    Run the migrations in `migrations/` against your Supabase PostgreSQL database.
4.  **Tests**:
    ```bash
    poetry run pytest
    ```
    All external services (Alpaca, Tavily, Gemini, Supabase) are mocked, so the suite runs
    with no real credentials or network access.

## Automation
A GitHub Actions workflow is configured in `.github/workflows/cron.yml` to trigger the
pre-market, end-of-day, and 3-day refiner runs on a schedule (see that file for the exact
cron expressions), plus a manual `workflow_dispatch` trigger for ad-hoc runs.

## Safety & HITL
The system strictly executes **Paper Trading** with simulated funds. Any trade proposal must be approved via the terminal or web interface before execution.
