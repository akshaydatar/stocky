# ADR 0001: Web Dashboard Frontend

**Status**: Proposed
**Date**: 2026-04-23

## Context
Originally, the V1 iteration of Stocky was scoped to rely merely on a terminal or IDE interface for the Human-In-The-Loop approval (ACK/NACK pattern), avoiding any web dashboard UI. Following further product clarification, the requirement was expanded to include a nice, easy-to-use dashboard to trigger processes, review pre-market reports, approve paper trades, and review end-of-day analytics and 3-day agent refinements. 

## Decision
We will establish a modern web application frontend alongside the LangGraph Python backend to serve as the dashboard.
- **Frontend Framework**: Next.js
- **Styling**: Tailwind CSS (adhering to our "Modern Minimalist" design aesthetic)
- **State Management**: Zustand
- **Communication Protocol**: The LangGraph engine will expose an API (likely via FastAPI or a Next.js API route wrap) for the frontend to query state, trigger workflows, and push HITL approvals.

## Consequences
- **Increased Scope**: Adds a significant Phase 3 to the project focusing entirely on web frontend components.
- **Improved UX**: The system will be vastly easier to navigate and monitor, offering better visibility into the AI's "thought process".
- **API Boundary**: We must design clear API routes between the Python backend and the Javascript frontend to manage the `interrupt_before` HITL pause and resume.
