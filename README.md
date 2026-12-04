# InvestIQ

**AI-Based Portfolio Management System for PSX Investors**

InvestIQ is an AI-powered investment advisory platform — web and mobile — built exclusively for retail investors on the **Pakistan Stock Exchange (PSX)**. It combines LSTM/BiLSTM price prediction, FinBERT financial sentiment analysis, and a bilingual (English/Urdu) LLM chatbot to turn raw, technical market data into personalized, plain-language investment guidance.

> **Advisory only.** InvestIQ never executes trades or holds user funds. All recommendations are executed by the user through their own licensed PSX broker. Predictions are probabilistic and never guaranteed.

**Final Year Project** — BSCS, Department of Computer Science, National University of Modern Languages (NUML), Islamabad.

---

## 🚀 Features

- **Risk Profiling** — guided onboarding classifies users as Conservative, Moderate, or Aggressive
- **AI Price Prediction** — an LSTM next-day forecast with a calibrated confidence score, supported by a Random Forest buy/sell/hold signal
- **Sentiment Analysis** — FinBERT-powered financial news sentiment (VADER fallback)
- **Personalized Portfolios** — risk-based allocations with fully transparent brokerage fee, Capital Gains Tax, and Withholding Tax breakdowns
- **Backtesting** — simulate portfolio performance against 3+ years of historical PSX data
- **Autonomous Agent** — background monitoring with real-time buy/sell/roll push notifications
- **Bilingual LLM Chatbot** — conversational advisor in English and Urdu, grounded in the user's real portfolio data
- **Admin Panel** — user management, system health monitoring, model retraining

## 🧱 Tech Stack

| Layer           | Technology                                                       |
| --------------- | ---------------------------------------------------------------- |
| Web             | React.js, Vite, Tailwind CSS                                     |
| Mobile          | React Native (Expo)                                              |
| Backend         | Python, FastAPI                                                  |
| AI/ML           | PyTorch, Scikit-learn, HuggingFace Transformers (FinBERT)        |
| LLM             | Groq (free tier) with Gemini as backup; Claude API adapter ready |
| Database        | PostgreSQL, Redis                                                |
| Background Jobs | Celery                                                           |
| Notifications   | Firebase Cloud Messaging                                         |
| Data Sources    | Yahoo Finance API, PSX Data API                                  |

## 📁 Project Structure

```
investiq/
├── apps/
│   ├── web/          # React web app
│   └── mobile/        # React Native (Expo) app
├── services/
│   ├── api/            # FastAPI backend
│   ├── ml-engine/        # LSTM/SVM/Random Forest prediction pipeline
│   ├── sentiment-engine/  # FinBERT + VADER sentiment pipeline
│   └── chatbot-service/    # LLM orchestration layer
├── packages/
│   ├── shared-types/        # Shared TypeScript types
│   ├── api-client/            # Typed API client
│   ├── i18n/                    # English/Urdu translations
│   └── design-tokens/             # Shared design tokens
├── infra/                            # Docker, deployment configs
└── docs/                                # Project documentation (see below)
```

## 📄 Documentation

Full project documentation lives in [`/docs`](./docs):

| Doc               | Purpose                                                       |
| ----------------- | ------------------------------------------------------------- |
| `PRD.md`          | Product requirements — full functional & non-functional spec  |
| `Architecture.md` | System architecture, tech stack, database schema, API design  |
| `Rules.md`        | Coding standards and conventions                              |
| `Phases.md`       | Development roadmap with phase dependencies and exit criteria |
| `Design.md`       | UI/UX design system                                           |
| `Memory.md`       | Living project state, decisions log, open questions           |
| `Workflow.md`     | Step-by-step execution playbook                               |

## 🛠️ Local Setup

Monorepo: npm workspaces for the frontends and `packages/*`, Python for the backend.

**Prerequisites:** Docker Desktop, Python 3.13, Node.js 24 (npm 11), and Git. For mobile, also install the Expo Go app on an Android phone, or an Android emulator.

Run each block from the repo root unless it says otherwise.

### 1. Infrastructure (Postgres + Redis)

```bash
cd infra
docker compose up -d --wait
docker ps        # both containers should show "(healthy)"
```

Postgres is exposed on host port **5435**, so it won't clash with a local Postgres install. Redis is on **6379**.

### 2. Backend API

```bash
cd services/api
python -m venv venv
# Windows:      .\venv\Scripts\activate
# Mac/Linux:    source venv/bin/activate
pip install -r requirements.txt
```

Create `services/api/.env` from the example. Then set `JWT_SECRET` and `JWT_REFRESH_SECRET` to two **different** long random strings (at least 32 characters). Outside `ENVIRONMENT=development` the API refuses to start with placeholder or short secrets; in development it starts but logs a loud warning.

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # run twice, paste one into each secret
```

Apply the migrations, which also seed the PSX company list, then start the API:

```bash
alembic upgrade head
uvicorn main:app --reload
```

- Health check: `http://127.0.0.1:8000/health` → `{"status":"ok"}`
- Interactive API docs: `http://127.0.0.1:8000/docs`

### 3. Background jobs (Celery)

Run these in two more terminals from `services/api`, with the venv active. On Windows the worker needs `--pool=solo`.

```bash
celery -A core.celery_app worker --pool=solo --loglevel=info
celery -A core.celery_app beat --loglevel=info
```

Beat runs on Asia/Karachi time. It schedules:

| Job                | When                                                                             |
| ------------------ | -------------------------------------------------------------------------------- |
| Price refresh      | 18:00 Mon-Fri (last month); full 5-year resync Sundays at 06:00                  |
| Dividend refresh   | 18:15 Mon-Fri (dividend events and their adjustment decision)                    |
| News and sentiment | Every 3 hours (Profit and Mettis Global; then FinBERT scoring)                   |
| Predictions        | 18:30 Mon-Fri                                                                    |
| Monitoring agent   | Right after the predictions finish; fallback 19:30 Mon-Fri (Phase 7)             |
| Quiet-hour pushes  | Every 5 minutes (pushes held back by a user's quiet hours)                       |
| Model retraining   | Saturdays at 22:00 (a candidate with its full report; never goes live by itself) |

### 4. ML models (first run only)

Model artifacts are not in git. Rebuild them from the committed dataset (`services/api/ml/data/psx18-2026-10-07/`, 18 KSE-100 stocks); this reproduces model `lstm-rf-20261009T233529Z`'s data, split, seeds and results under a new timestamped version:

```bash
cd services/api
alembic upgrade head
python -m ml.train --dataset psx18-2026-10-07   # ~11 min on CPU; prints the candidate's version
python -m ml.promote <model_version>            # makes that candidate the live model
python -c "from worker.tasks import run_predictions; print(run_predictions.run())"
```

Training never changes the live model: `ml.train` and the weekly job write a candidate (artifacts plus `report.md`) to `ml/candidates/` (gitignored). `ml.promote` refuses a candidate without a complete evaluation report; on success it copies the candidate to `ml/artifacts/<model_version>/`, points `ml/artifacts/latest.json` at it, copies the report to `ml/reports/evaluation_<model_version>.md` (commit it) and logs the promotion in `ml/artifacts/promotions.jsonl`. To build a newer dataset from the prices in your database first (needs the price and dividend jobs to have run), use `python -m ml.dataset` (it writes to `ml/candidates/data/`) and pass the folder name it prints to `--dataset`. Tests never train the real model: they load the frozen MOCK model in `tests/fixtures/model/` (rebuild it with `python -m tests.fixtures.build_model_fixture` if the pipeline changes).

### 5. News sentiment (first run only)

The live job collects only the last 7 days. To fill the history the sentiment model trains on (Profit and Mettis Global back to 2021-09-15), run the backfill once. It fetches politely (one request every 3 s per site, robots.txt respected), takes a few hours, and resumes where it stopped if interrupted. Then score the headlines (FinBERT downloads on first use, about 440 MB):

```bash
cd services/api
python -m services.news_ingestion backfill
python -c "from core.database import SessionLocal; from services.sentiment_service import score_pending; print(score_pending(SessionLocal()))"
python -m ml.sentiment_eval          # FinBERT accuracy: ml/reports/finbert_evaluation.md
python -m ml.news_dataset            # versioned news dataset in ml/candidates/data/
python -m ml.sentiment_experiment psx18-2026-10-07 <news dataset>   # with vs without sentiment
```

Only the headline, source, link and publish time are stored, never the article text. The committed news dataset (`ml/data/news18-*`) keeps the link, time and score but not the headline.

### 6. Web app

```bash
npm install                        # from the repo root: installs every workspace
cd apps/web
cp .env.example .env               # optional: VITE_API_URL, defaults to http://127.0.0.1:8000
npm run dev
```

Open `http://localhost:5173`, register, and complete the risk questionnaire.

### 7. Chat assistant (Phase 8)

Set the provider in `services/api/.env` (see `.env.example`): `LLM_PROVIDER=groq`, `LLM_MODEL=openai/gpt-oss-120b`, `GROQ_API_KEY=...`, and as the backup `LLM_BACKUP_PROVIDER=gemini`, `LLM_BACKUP_MODEL=gemini-3.5-flash`, `GEMINI_API_KEY=...`. Without a key the API still starts, logs "Chat disabled" and the chat screen says the assistant is unavailable. Tests never call a real model.

**Free-tier capacity (measured 2026-10-14):** one chat message costs about 6,300 tokens in English and 7,000 in Urdu, so Groq's free 200,000 tokens a day is about **25 messages a day for the whole app**, plus about **20 Gemini requests a day** as backup. Only test accounts are used on the free tiers (their providers may keep or review prompts).

- **Do not run the evaluation scripts (`python -m services.chat_eval`) on a demo day**: one full adversarial run uses most of a day's Groq tokens.
- For real users the path is a paid key, or the Claude adapter (`LLM_PROVIDER=claude`, `LLM_MODEL`, `CLAUDE_API_KEY`); switching is a `.env` change.

### 7b. Notifications (Phase 7)

The monitoring agent runs after the evening forecasts and writes suggestions to each opted-in user's notification list (the bell). It is advisory only and never trades. Every type starts off; a user turns them on from the bell or `/notifications/settings`.

To see it without waiting for the schedule, for one account that has a portfolio and has switched suggestions on:

```bash
python -m services.notification_agent run-now --user <email>
```

It uses the same rules, daily cap and dedupe as the schedule, inserts nothing invented, and refuses to run on stale data: the newest forecasts must be made today (Pakistan time) from a close at most 2 trading days old. On a non-trading evening, run the price refresh and the predictions first. A portfolio generated from today's forecasts has nothing to suggest yet (no signal has changed since, and a roll needs 20 trading days); the reason for every run is in the `agent_runs` table.

**Browser push (optional).** Without Firebase the list works on its own. To turn push on:

1. `services/api/.env`: `FIREBASE_SERVICE_ACCOUNT_FILE=<absolute path to the service account JSON>`. Keep the file **outside the repository** (a path inside it is refused) and never commit it.
2. `apps/web/.env`: `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_MESSAGING_SENDER_ID`, `VITE_FIREBASE_APP_ID`, `VITE_FIREBASE_VAPID_KEY` (see `apps/web/.env.example` for the Firebase console screen each comes from).
3. Restart the API, the Celery worker and the web dev server; then on `/notifications/settings` switch on "Show notifications from this browser".

### 8. Mobile app

```bash
cd apps/mobile
npx expo start
```

Scan the QR code with Expo Go, or press `a` to open an Android emulator.

On a phone or emulator, `127.0.0.1` points at the device itself, not your PC. So the API base URL must use your PC's LAN IP; on the Android emulator, use `10.0.2.2`.

### Code quality (same checks as CI)

From the repo root:

```bash
npm run lint                       # ESLint + Prettier rules across apps/* and packages/*
npm run format                     # rewrites files with Prettier
npm test -w @investiq/web          # web unit tests (Node's built-in test runner, no extra install)
npm run check -w @investiq/i18n    # en.json / ur.json parity: missing keys, empty values, {{placeholders}}
npx tsc -b apps/web                # web type-check
```

The Urdu font is Nastaleeq: Jameel Noori Nastaleeq if it is installed on the computer (never shipped), otherwise Noto Nastaliq Urdu, which the web build bundles from `@fontsource/noto-nastaliq-urdu`. Noto Naskh Arabic (`apps/web/public/fonts/`) is the fallback. Nothing extra needs installing and the app works offline.

From `services/api`, with the venv active:

```bash
ruff check .
black --check .
python -m pytest
```

Tests never touch the dev database: `pytest` creates and migrates a separate `<db>_test` database (e.g. `investiq_test`, or `TEST_DATABASE_URL`) and rolls every test back afterwards.

### End-to-end tests (Playwright, local only)

Browser smoke tests of the Phase 1 flow (register → onboarding with resume → dashboard → logout → login), an Urdu right-to-left run, the Phase 6 backtest flow (generate a portfolio → 3-year backtest report → a custom mix refused for not totalling 100%), and the Phase 8 chat flow (starter question, grounded reply with its source tag, the busy countdown, Roman Urdu, clear history, Urdu right to left) against a MOCK model, so no real provider is called. They are not part of CI yet.

One-time setup, from the repo root:

```bash
npm install                                      # installs @playwright/test
npm exec -w @investiq/web -- playwright install chromium   # Chromium only
```

Each run:

1. Start Postgres and Redis (`docker compose -f infra/docker-compose.yml up -d`).
2. Make sure the backend venv exists in `services/api/venv` with `requirements.txt` installed (step 2 above).
3. From the repo root: `npm run e2e`

`npm run e2e` starts its **own** API on port 8001 (pointed at the `<db>_test` database; it refuses any database not named `*_test`) and serves its own production build of the web app on port 5174 (built into `apps/web/e2e-build/`), so it never touches your dev servers or the dev database. Ports 8001 and 5174 must be free. For the backtest test the API seeds a MOCK market into the test database (six invented `MOCKE2E…` stocks with synthetic prices, dividends and forecasts, and the MOCK model in `services/api/tests/fixtures/model_e2e`; `services/api/tests/e2e_market.py`), never PSX data. Every account the tests create (`e2e_…@example.com`) is deleted before and after the run, and the MOCK market after it; the last lines of output report how many users are left in the test database and how many MOCK stocks were removed.

On failure, screenshots and traces are saved to `apps/web/e2e-results/` and an HTML report to `apps/web/e2e-report/` (both git-ignored). Open a trace with `npx playwright show-trace <path-to-trace.zip>`.

## 👥 Team

| Name                | Role         |
| ------------------- | ------------ |
| Abdul Mannan Bhatti | Developer    |
| Muhammad Ali Khaliq | Co-developer |
| Mr. Zain-ul-Abideen | Supervisor   |

## ⚠️ Disclaimer

InvestIQ is an academic Final Year Project and is **not a licensed financial advisory service**. All predictions and recommendations are probabilistic in nature and should not be treated as guaranteed financial advice. Always consult a licensed broker before making investment decisions.

## 📜 License

TBD

---

Steps to run this project completly:
Terminal 1 — Docker + Backend
Ek ek line alag alag run karo:

---

powershell

cd "C:\Users\Abdul Mannan\Desktop\Invest_IQ\infra"

---

powershell

docker-compose up -d

---

powershell

cd "C:\Users\Abdul Mannan\Desktop\Invest_IQ\services\api"

---

powershell

.\venv\Scripts\activate

---

powershell

alembic upgrade head

---

powershell

uvicorn main:app --reload

---

---

---

Terminal 2 — Frontend (naya PowerShell window kholo)

powershell

cd "C:\Users\Abdul Mannan\Desktop\Invest_IQ\apps\web"

---

powershell

npx vite --force

---

⚠️ Important: Multiple commands ek saath paste mat karo — har line alag alag Enter karo. Space wale paths hamesha "quotes" mein likhna zaroori hai PowerShell mein.

for n8n

n8n start
