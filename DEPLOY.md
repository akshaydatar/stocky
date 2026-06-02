# Stocky Deployment Guide

---

## Section 1: Deploy Backend to Railway

**Prerequisites**: Railway account at railway.app, GitHub repo connected.

1. Go to [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo**
2. Select `akshaydatar/stocky`
3. Railway auto-detects the `Dockerfile` at the root — confirm and deploy
4. Once deployed, go to the service → **Settings** → **Variables** and add:

| Variable | Value |
|----------|-------|
| `SUPABASE_URL` | Your Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | From Supabase → Settings → API |
| `SUPABASE_JWT_SECRET` | From Supabase → Settings → API → JWT Settings |
| `DATABASE_URL` | `postgresql://postgres:{password}@db.{ref}.supabase.co:5432/postgres` |
| `GOOGLE_API_KEY` | Gemini API key from aistudio.google.com |
| `TAVILY_API_KEY` | From tavily.com dashboard |
| `ALPACA_API_KEY` | From alpaca.markets → Paper Trading |
| `ALPACA_SECRET_KEY` | From alpaca.markets → Paper Trading |
| `ALLOWED_ORIGINS` | Your Vercel URL (add after Step 2, e.g. `https://stocky.vercel.app`) |

5. Note your Railway URL (e.g. `https://stocky-api.up.railway.app`) — you'll need it for Step 2.

---

## Section 2: Deploy Frontend to Vercel

**Prerequisites**: Vercel account, Vercel CLI.

```bash
npm i -g vercel
cd /Users/akd/projects/stocky/dashboard
vercel --prod
```

During setup, Vercel will ask to link to a project — create a new one named `stocky`.

Then go to Vercel → Project → **Settings** → **Environment Variables** and add:

| Variable | Value |
|----------|-------|
| `NEXT_PUBLIC_SUPABASE_URL` | Your Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | From Supabase → Settings → API → anon public |
| `NEXT_PUBLIC_API_BASE_URL` | Your Railway URL from Section 1 |

Trigger a redeploy after setting env vars: Vercel → Deployments → **Redeploy**.

Note your Vercel URL (e.g. `https://stocky.vercel.app`).

---

## Section 3: Configure CORS

After both services are deployed:

1. Railway → Stocky service → **Variables**
2. Update `ALLOWED_ORIGINS` to include your Vercel URL:
   - Single origin: `https://stocky.vercel.app`
   - Multiple: `https://stocky.vercel.app,http://localhost:3000`
3. Railway will auto-redeploy on variable change.

---

## Section 4: Configure GitHub Secrets for Cron Jobs

1. GitHub → `akshaydatar/stocky` → **Settings** → **Secrets and variables** → **Actions**
2. Add these repository secrets:

| Secret | Value |
|--------|-------|
| `API_BASE_URL` | Your Railway URL (e.g. `https://stocky-api.up.railway.app`) |
| `SERVICE_JWT` | Supabase `service_role` key — acts as a bypass token for cron calls |
| `DEFAULT_THREAD_ID` | A fixed thread ID for automated runs, e.g. `daily_auto` |
| `DEFAULT_TICKERS` | JSON array string, e.g. `["AAPL","TSLA","NVDA","MSFT"]` |
| `DEFAULT_BUDGET` | Budget in dollars, e.g. `500` |

> **Note**: The `service_role` key has `BYPASSRLS` — keep it strictly in GitHub Secrets, never in client-side code.

To run a trigger manually: GitHub → Actions → **Stocky Scheduled Triggers** → **Run workflow** → pick `premarket`, `eod`, or `refiner`.

---

## Section 5: Run Database Migrations

See `migrations/README.md` for full instructions. Short version:

1. Supabase → **SQL Editor** → New query
2. Run `migrations/001_initial_schema.sql`
3. Run `migrations/002_auth_rls.sql`
4. Run `migrations/003_langgraph_checkpointer.sql`
5. Verify with: `SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';`

---

## Section 6: Smoke Test Checklist

- [ ] Visit Vercel URL → login page loads correctly
- [ ] Sign up or sign in with email/password
- [ ] Dashboard loads → portfolio equity/buying power fetched from Alpaca (may show $0 on fresh paper account)
- [ ] Enter tickers (e.g. `AAPL, TSLA`), set budget, click **Initialize Day** → spinner shows → AI proposals appear in inbox
- [ ] AI Rationale block populates with Gemini's daily summary
- [ ] Click **Reject Proposal (NACK)** → confirmed without executing trades
- [ ] Switch to **Post-Market** tab → click **Run End-of-Day Review** → review text appears
- [ ] Supabase → **Table Editor** → `trade_logs` — rows appear for any ACK'd trades
- [ ] Supabase → **Table Editor** → `checkpoints` — rows exist scoped to your user ID
