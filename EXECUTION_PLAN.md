# Stocky: Execution Plan — Live App

This plan takes the project from its current state (scaffolded code, all mocked) to a deployed,
functioning live app. Tasks are grouped into **Waves** (sequential dependency gates) and **Tracks**
(parallel work within a wave). Spawn one Claude agent per Track label — all tracks within the same
Wave can run simultaneously.

---

## Git Sync Policy (Applies to Every Agent and Every Task)

All agents MUST follow this protocol after completing their work:

1. **Commit all changes** using a descriptive commit message with the track label (e.g. `feat(track-b): wire LangGraph into FastAPI endpoints`)
2. **Push to remote** `origin main`: `git push origin main`
3. **Verify the push succeeded** by checking `git status` and `git log --oneline -3`
4. Agents must NOT leave work in an uncommitted or unpushed state.

Remote repository: **https://github.com/akshaydatar/stocky.git** (branch: `main`)

Do NOT force-push. Do NOT amend published commits. If there are merge conflicts with remote,
pull first (`git pull --rebase origin main`), resolve, then push.

---

## How to Read This

- **Wave**: Must complete before the next Wave begins
- **Track**: Independent stream of work; assign one agent per track
- **[HUMAN]**: Requires manual action — credentials, accounts, clicking buttons
- **[AGENT]**: Can be fully delegated to a Claude agent with file access
- **Depends on**: Lists specific tasks that must be done first

---

## Wave 1 — Human Setup (Sequential, ~1 hour)

> No code can run until these are done. Complete all of these yourself before spawning any agents.

### [HUMAN] H1 — Create Supabase Project
- Go to supabase.com, create a new project named `stocky`
- Note: `Project URL`, `anon key`, `service_role key`, `JWT secret`
- Enable email auth in Authentication → Providers → Email

### [HUMAN] H2 — Obtain External API Keys
- **Alpaca**: Sign up at alpaca.markets → Paper Trading → copy `API Key ID` and `Secret Key`
- **Gemini**: Go to aistudio.google.com → Get API key → copy key
- **Tavily**: Go to tavily.com → sign up → copy API key

### [HUMAN] H3 — Populate Environment Files
Create two files with real values (these are gitignored — do NOT commit them):

**`/stocky/.env`** (Python backend):
```
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
SUPABASE_JWT_SECRET=your-jwt-secret-from-supabase-dashboard
GEMINI_API_KEY=AIza...
ALPACA_API_KEY=PK...
ALPACA_SECRET_KEY=...
TAVILY_API_KEY=tvly-...
```

**`/stocky/dashboard/.env.local`** (Next.js frontend):
```
NEXT_PUBLIC_SUPABASE_URL=https://xxxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Verify `.gitignore` covers `.env` and `.env.local` before proceeding.

---

## Wave 2 — Core Infrastructure (Parallel, ~2–3 hours)

> Spawn Tracks A, B, and C simultaneously after Wave 1 is complete.
> Each agent must commit and push their work to `origin main` when done.

---

### Track A — Database Setup [AGENT]

**Goal**: Create the LangGraph checkpointer migration and document the full migration process.

**Agent prompt**:
> You are working on the Stocky project at `/Users/akd/projects/stocky`.
> The remote repository is https://github.com/akshaydatar/stocky.git (branch: main).
> Before starting work, run `git pull --rebase origin main` to get latest changes.
>
> Read `migrations/001_initial_schema.sql` and `migrations/002_auth_rls.sql`.
> Read `src/config.py` to understand how env vars are loaded.
> Your tasks:
>
> 1. Create `migrations/003_langgraph_checkpointer.sql` — SQL to create the four tables
>    that LangGraph's PostgresSaver requires: `checkpoints`, `checkpoint_blobs`,
>    `checkpoint_writes`, `checkpoint_migrations`.
>    Read the actual installed source at
>    `.venv/lib/python3.9/site-packages/langgraph/checkpoint/postgres/` to get the
>    exact schema — do not guess.
>    Add RLS policies mirroring `002_auth_rls.sql` so users can only access their own
>    checkpoints (thread_id pattern: `{user_id}_%`).
>
> 2. Create `migrations/README.md` documenting:
>    - The order to run all migrations (001 → 002 → 003)
>    - How to run them via the Supabase dashboard SQL editor
>    - How to verify each migration succeeded
>
> 3. Verify `.gitignore` in the project root covers `.env` and `.env.local`.
>    If not, add them.
>
> When done, commit all new and modified files and push to origin main:
>   git add migrations/003_langgraph_checkpointer.sql migrations/README.md .gitignore
>   git commit -m "feat(track-a): add LangGraph checkpointer migration and migration docs"
>   git push origin main

**Deliverables** (must be pushed to GitHub):
- `migrations/003_langgraph_checkpointer.sql`
- `migrations/README.md`
- `.gitignore` (verified/updated)

---

### Track B — Backend: Wire LangGraph into FastAPI [AGENT]

**Goal**: Make the FastAPI endpoints actually invoke LangGraph graphs, fix JWT verification,
add CORS, and add a state-polling endpoint.

**Agent prompt**:
> You are working on the Stocky project at `/Users/akd/projects/stocky`.
> The remote repository is https://github.com/akshaydatar/stocky.git (branch: main).
> Before starting work, run `git pull --rebase origin main` to get latest changes.
>
> Read ALL files in `src/` including `api.py`, `main.py`, `state.py`, `config.py`,
> and all files in `src/nodes/`. Read `pyproject.toml` for available dependencies.
> Read `.venv/lib/python3.9/site-packages/langgraph/checkpoint/postgres/` to understand
> the actual PostgresSaver async API — do not assume, read the source.
>
> The current `api.py` endpoints are STUBS — they return hardcoded responses and never
> actually invoke LangGraph. The JWT verification also skips signature validation.
>
> Fix these issues:
>
> 1. **Wire `/trigger/premarket`**: Instantiate `AsyncPostgresSaver` using
>    `SUPABASE_URL` connection string, compile the premarket graph with it,
>    and call `graph.ainvoke()` with initial TradingState populated from the payload.
>    The thread_id must be `{user_id}_{payload.thread_id}` to satisfy RLS.
>    Return the reporter's `daily_summary` and `proposed_trades` from state.
>
> 2. **Wire `/trigger/execute`**: Load the existing checkpoint for the thread_id,
>    resume the graph past the `interrupt_before=["execution"]` gate by calling
>    `graph.ainvoke(None, config)` if action is ACK, or update state and end
>    if action is NACK. Return execution_status.
>
> 3. **Wire `/trigger/eod`**: Invoke the EOD graph, return `eod_review`.
>
> 4. **Wire `/trigger/refiner`**: Invoke the refiner graph, return `refinement_suggestions`.
>
> 5. **Add `GET /status/{thread_id}`**: Returns the latest checkpoint state for a
>    thread (proposed_trades, daily_summary, execution_status, eod_review) so the
>    frontend can poll for progress without re-invoking the graph.
>
> 6. **Fix JWT verification**: Replace `verify_signature: False` with proper
>    verification using `settings.SUPABASE_JWT_SECRET` and algorithm `HS256`.
>    Add `SUPABASE_JWT_SECRET` to `src/config.py`.
>
> 7. **Add CORS middleware**: Allow `http://localhost:3000` and an env-var
>    `ALLOWED_ORIGINS` (comma-separated list). Add `ALLOWED_ORIGINS` to `src/config.py`.
>
> Keep all endpoints async. Use `asyncpg` connection string format.
>
> When done, commit all modified files and push to origin main:
>   git add src/api.py src/config.py
>   git commit -m "feat(track-b): wire LangGraph into FastAPI, fix JWT, add CORS and status endpoint"
>   git push origin main

**Deliverables** (must be pushed to GitHub):
- `src/api.py` (fully wired)
- `src/config.py` (updated with new settings)

---

### Track C — Frontend: API Client Layer [AGENT]

**Goal**: Build a typed API client and auth utility for the dashboard. Do NOT modify
existing files — only create new ones.

**Agent prompt**:
> You are working on the Stocky project at `/Users/akd/projects/stocky/dashboard`.
> The remote repository is https://github.com/akshaydatar/stocky.git (branch: main).
> Before starting work, run `git pull --rebase origin main` from the project root
> (`/Users/akd/projects/stocky`) to get latest changes.
>
> Read `src/app/page.tsx`, `src/utils/supabase/`, `src/store/useStore.ts`, `package.json`.
> Read `AGENTS.md` and `CLAUDE.md` at the dashboard root for version constraints.
> Check `node_modules/next/dist/docs/` for relevant API guidance if needed.
>
> Create `src/lib/api.ts` — a typed API client with these exported async functions:
>
> ```typescript
> // All functions accept a supabaseAccessToken: string
> // Base URL from process.env.NEXT_PUBLIC_API_BASE_URL
>
> triggerPremarket(token, params: { thread_id, tickers, budget })
>   → Promise<{ status, daily_summary, proposed_trades: Trade[] }>
>
> triggerExecute(token, params: { thread_id, action: "ACK" | "NACK" })
>   → Promise<{ status, execution_status: Record<string, string> }>
>
> triggerEod(token, thread_id)
>   → Promise<{ eod_review: string }>
>
> triggerRefiner(token, thread_id)
>   → Promise<{ refinement_suggestions: string }>
>
> fetchPortfolio(token)
>   → Promise<{ equity, buying_power, cash, positions: Position[] }>
>
> fetchStatus(token, thread_id)
>   → Promise<WorkflowState>
> ```
>
> Export interfaces: `Trade`, `Position`, `WorkflowState` (see plan for field shapes).
>
> Create `src/lib/auth.ts`:
>   `getAccessToken(): Promise<string | null>` — calls supabase.auth.getSession(),
>   returns session?.access_token ?? null. Import supabase from `../utils/supabase/client`.
>
> When done, commit the new files and push to origin main:
>   git add src/lib/api.ts src/lib/auth.ts
>   git commit -m "feat(track-c): add typed API client and auth token helper"
>   git push origin main
> (Run git commands from `/Users/akd/projects/stocky`, not the dashboard subfolder)

**Deliverables** (must be pushed to GitHub):
- `dashboard/src/lib/api.ts`
- `dashboard/src/lib/auth.ts`

---

## Wave 3 — Feature Completion (Parallel, ~3–4 hours)

> Spawn Tracks D, E, and F simultaneously after Wave 2 Tracks B and C are complete.
> Each agent must pull latest before starting, and push when done.

---

### Track D — Frontend: Wire Dashboard to Real API [AGENT]

**Goal**: Replace all mocked/alert calls with real API calls. Add ticker input,
workflow status polling, and loading states.

**Depends on**: Track C deliverables pushed to GitHub

**Agent prompt**:
> You are working on the Stocky project at `/Users/akd/projects/stocky/dashboard`.
> The remote repository is https://github.com/akshaydatar/stocky.git (branch: main).
> Before starting work, run `git pull --rebase origin main` from `/Users/akd/projects/stocky`.
>
> Read `src/app/page.tsx`, `src/store/useStore.ts`, `src/lib/api.ts`, `src/lib/auth.ts`.
> Read `AGENTS.md` for Next.js version constraints.
>
> Replace all mocked behavior in `page.tsx` with real API calls:
>
> 1. **Portfolio fetch**: In `useEffect`, call `getAccessToken()` then `fetchPortfolio(token)`.
>    Show loading state ("...") while fetching. Display real equity and buying_power values.
>
> 2. **Ticker input**: Add a text input above the budget input for comma-separated tickers
>    (e.g. `AAPL, TSLA, NVDA`). Parse into a string array on submit.
>
> 3. **Initialize Day button**: Generate `thread_id = Date.now().toString()`. Call
>    `triggerPremarket(token, { thread_id, tickers, budget })`. Show `Loader2` spinner
>    while in flight. On success, store `proposed_trades`, `daily_summary`, and `thread_id`
>    in the Zustand store. Render real trade proposals in "Proposed Inbox".
>
> 4. **ACK/NACK buttons**: Call `triggerExecute(token, { thread_id, action })`.
>    Disable both buttons while in flight. Show confirmation message on success.
>    Read `threadId` from Zustand store.
>
> 5. **AI Rationale block**: Display `dailySummary` from store. Show placeholder if empty.
>
> 6. **Status polling**: After `triggerPremarket`, poll `fetchStatus(token, thread_id)`
>    every 5 seconds until `execution_status` has values or user clicks NACK. Stop poll on unmount.
>
> 7. **Update Zustand store** (`useStore.ts`): Add fields and setters for:
>    `proposedTrades: Trade[]`, `dailySummary: string`, `threadId: string`,
>    `executionStatus: Record<string, string>`.
>
> Keep the existing Robinhood dark theme styling intact.
>
> When done, commit and push to origin main:
>   git add src/app/page.tsx src/store/useStore.ts
>   (from `/Users/akd/projects/stocky`)
>   git commit -m "feat(track-d): wire dashboard to real API, add ticker input and polling"
>   git push origin main

**Deliverables** (must be pushed to GitHub):
- `dashboard/src/app/page.tsx`
- `dashboard/src/store/useStore.ts`

---

### Track E — Frontend: Post-Market & Refinement UI [AGENT]

**Goal**: Build out the Post-Market tab with EOD review, trade history, and refinement section.

**Depends on**: Track C deliverables pushed to GitHub

**Agent prompt**:
> You are working on the Stocky project at `/Users/akd/projects/stocky/dashboard`.
> The remote repository is https://github.com/akshaydatar/stocky.git (branch: main).
> Before starting work, run `git pull --rebase origin main` from `/Users/akd/projects/stocky`.
>
> Read `src/app/page.tsx`, `src/store/useStore.ts`, `src/lib/api.ts`, `src/lib/auth.ts`.
> Read `AGENTS.md` for Next.js version constraints.
>
> The Post-Market tab (`activeTab === 'postmarket'`) currently renders nothing. Build it:
>
> 1. **EOD Review section**:
>    - "Run End-of-Day Review" button → calls `triggerEod(token, threadId)`.
>      Disable if no `threadId` in store. Show spinner while running.
>    - Display `eodReview` text in a styled card labeled "Performance Review".
>
> 2. **Trade History table**: Symbol | Action | Qty | Status columns.
>    Populated from `executionStatus` in Zustand store.
>    Show "No trades executed yet" if empty.
>
> 3. **Refinement section** (collapsible at the bottom):
>    - "Run 3-Day Refinement" button → calls `triggerRefiner(token, threadId)`.
>    - Display result in a card labeled "Agent Improvement Notes".
>    - Add `refinementSuggestions: string` and its setter to the Zustand store
>      if Track D has not already added it.
>
> 4. If `triggerRefiner` is not yet in `src/lib/api.ts`, add it:
>    `triggerRefiner(token, thread_id) → Promise<{ refinement_suggestions: string }>`
>
> Match the existing dark theme. Use the same card/border styles as Pre-Market.
>
> When done, commit and push to origin main:
>   git add src/app/page.tsx src/store/useStore.ts src/lib/api.ts
>   (from `/Users/akd/projects/stocky`)
>   git commit -m "feat(track-e): build post-market tab with EOD review and refinement UI"
>   git push origin main

**Deliverables** (must be pushed to GitHub):
- `dashboard/src/app/page.tsx` (Post-Market section added)
- `dashboard/src/store/useStore.ts` (refinementSuggestions if needed)
- `dashboard/src/lib/api.ts` (triggerRefiner if needed)

---

### Track F — Deployment Config [AGENT]

**Goal**: Create all deployment configuration files. Do not actually deploy.

**Agent prompt**:
> You are working on the Stocky project at `/Users/akd/projects/stocky`.
> The remote repository is https://github.com/akshaydatar/stocky.git (branch: main).
> Before starting work, run `git pull --rebase origin main`.
>
> Read `pyproject.toml`, `src/api.py`, `src/config.py`, `dashboard/package.json`,
> `dashboard/next.config.ts`.
>
> Create the following files:
>
> 1. **`Dockerfile`** (project root) for the FastAPI backend:
>    - Base: `python:3.11-slim`
>    - Install Poetry, copy pyproject.toml, install deps `--without dev`
>    - Copy `src/` to `/app/src/`
>    - Expose 8000
>    - CMD: `uvicorn src.api:app --host 0.0.0.0 --port 8000`
>
> 2. **`railway.toml`** (project root):
>    - Build: Dockerfile
>    - Health check: GET /docs
>
> 3. **`.github/workflows/cron.yml`** — scheduled triggers (GitHub Actions):
>    - `premarket`: 9:15 AM ET Mon–Fri (`15 14 * * 1-5` UTC)
>      POST to `$API_BASE_URL/trigger/premarket` with `Authorization: Bearer $SERVICE_JWT`
>      body: `{"thread_id":"$DEFAULT_THREAD_ID","tickers":$DEFAULT_TICKERS,"budget":$DEFAULT_BUDGET}`
>    - `eod`: 4:05 PM ET Mon–Fri (`5 21 * * 1-5` UTC)
>      POST to `$API_BASE_URL/trigger/eod`
>    - `refiner`: every 3 days 6:00 AM ET (`0 11 */3 * *` UTC)
>      POST to `$API_BASE_URL/trigger/refiner`
>    - All use GitHub Secrets: `API_BASE_URL`, `SERVICE_JWT`, `DEFAULT_TICKERS`,
>      `DEFAULT_BUDGET`, `DEFAULT_THREAD_ID`. Use `curl` for the HTTP calls.
>
> 4. **`DEPLOY.md`**:
>    - Section 1: Deploy backend to Railway (set env vars list)
>    - Section 2: Deploy frontend to Vercel (`vercel --prod` from `dashboard/`, env vars list)
>    - Section 3: Configure GitHub secrets for cron
>    - Section 4: Run migrations in Supabase SQL editor
>    - Section 5: Smoke test checklist
>
> When done, commit and push to origin main:
>   git add Dockerfile railway.toml .github/workflows/cron.yml DEPLOY.md
>   git commit -m "feat(track-f): add Dockerfile, Railway config, GitHub Actions cron, and deploy guide"
>   git push origin main

**Deliverables** (must be pushed to GitHub):
- `Dockerfile`
- `railway.toml`
- `.github/workflows/cron.yml`
- `DEPLOY.md`

---

## Wave 4 — Integration & Deployment (Human-assisted)

> Run after all Wave 3 tracks are pushed to GitHub.

### [HUMAN] H4 — Apply Database Migrations
- Pull latest: `git pull origin main`
- Open Supabase → SQL Editor
- Run in order: `001_initial_schema.sql`, `002_auth_rls.sql`, `003_langgraph_checkpointer.sql`
- Verify tables exist: `trade_logs`, `portfolio`, `checkpoints`, `checkpoint_blobs`

### [HUMAN] H5 — Deploy Backend to Railway
- Follow `DEPLOY.md` Section 1
- Connect Railway to GitHub repo `akshaydatar/stocky`
- Set all env vars from Wave 1 H3
- Note the deployed URL (e.g. `https://stocky-api.railway.app`)

### [HUMAN] H6 — Deploy Frontend to Vercel
- Update `NEXT_PUBLIC_API_BASE_URL` in Vercel dashboard to the Railway URL
- Follow `DEPLOY.md` Section 2
- Note the Vercel URL (e.g. `https://stocky.vercel.app`)

### [HUMAN] H7 — Configure Production CORS
- Add the Vercel URL to `ALLOWED_ORIGINS` env var on Railway

### [HUMAN] H8 — Configure GitHub Secrets for Cron
- Follow `DEPLOY.md` Section 3
- Add all required secrets to GitHub repo settings

---

## Wave 5 — Validation [AGENT]

> Spawn after Wave 4 is complete.

### Track G — E2E Smoke Test Script [AGENT]

**Agent prompt**:
> You are working on the Stocky project at `/Users/akd/projects/stocky`.
> The remote repository is https://github.com/akshaydatar/stocky.git (branch: main).
> Before starting work, run `git pull --rebase origin main`.
>
> Read `src/api.py`, `src/state.py`, `src/main.py`, and all `src/nodes/` files.
> Read `pyproject.toml` for available dependencies.
>
> Create `tests/smoke_test.py` — a Python script that:
> 1. Loads env vars from `.env` using python-dotenv
> 2. Signs in to Supabase with `TEST_EMAIL` / `TEST_PASSWORD` env vars
> 3. Gets the Supabase access token
> 4. Calls `POST /trigger/premarket` with tickers=["AAPL"], budget=100.0, thread_id="smoke_001"
> 5. Asserts response has `proposed_trades` list
> 6. Calls `GET /status/smoke_001` and asserts state is populated
> 7. Calls `POST /trigger/execute` with action="NACK" (skips real trade execution)
> 8. Calls `POST /trigger/eod` and asserts `eod_review` is not empty
> 9. Prints PASS/FAIL for each step with response details
>
> Create `tests/README.md` explaining how to run the smoke test locally.
>
> When done, commit and push to origin main:
>   git add tests/smoke_test.py tests/README.md
>   git commit -m "feat(track-g): add E2E smoke test script"
>   git push origin main

**Deliverables** (must be pushed to GitHub):
- `tests/smoke_test.py`
- `tests/README.md`

---

## Dependency Graph

```
Wave 1: H1 → H2 → H3
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
Wave 2: Track A    Track B    Track C
        (DB)      (Backend)  (API Client)
          │           │           │
          │           │     ┌─────┴──────┐
          │           │     ▼            ▼
Wave 3:  H4        Track F  Track D   Track E
                  (Deploy)  (Wire UI) (Post-Mkt)
                      │         │        │
                      └────┬────┘        │
                           ▼             ▼
Wave 4:              H5 → H6 → H7 → H8
                                │
                                ▼
Wave 5:                     Track G (E2E Tests)
```

---

## Agent Spawn Reference

| Wave | Track | Parallel With | Git Commit Prefix | Est. Time |
|------|-------|---------------|-------------------|-----------|
| 2 | A — DB Migrations | B, C | `feat(track-a):` | 45 min |
| 2 | B — Backend Wiring | A, C | `feat(track-b):` | 90 min |
| 2 | C — API Client | A, B | `feat(track-c):` | 45 min |
| 3 | D — Dashboard Wiring | E, F | `feat(track-d):` | 90 min |
| 3 | E — Post-Market UI | D, F | `feat(track-e):` | 60 min |
| 3 | F — Deploy Config | D, E | `feat(track-f):` | 60 min |
| 5 | G — E2E Tests | — | `feat(track-g):` | 45 min |

**Max parallelism**: 3 agents in Wave 2, 3 agents in Wave 3 = up to 6 agents running across waves 2–3.

---

## Known Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| LangGraph PostgresSaver async API differs from training data | High | Agent B reads actual installed source in `.venv` before writing code |
| Supabase may use RS256 (not HS256) for JWTs | High | Agent B checks Supabase JWT settings; falls back to verifying with service_role key |
| HITL interrupt/resume with Postgres checkpointer is complex | High | Smoke test uses `action=NACK` first (safe path) before testing ACK |
| Parallel agents editing the same file (e.g. page.tsx, useStore.ts) | Medium | Tracks D and E both edit `page.tsx` — coordinate by having D finish and push before E pulls |
| Next.js version differences | Medium | All frontend agents must read `AGENTS.md` and `node_modules/next/dist/docs/` first |
| Merge conflicts on simultaneous pushes | Low | Agents pull with `--rebase` before pushing; conflicts surface early |
