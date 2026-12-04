# Phases.md — InvestIQ

### Development Roadmap, Sequencing & Exit Criteria

**Companion docs:** PRD.md, Architecture.md, Rules.md
**Purpose of this document:** This is the single source of truth for **what to build right now** vs **what comes later**. An AI coding agent (or a human) reading this should never build ahead of the current phase, never skip a phase's exit criteria, and never assume a future phase's work is already available.

**Current status (2026-10-10): Phase 0 ✅, Phase 1 ✅ and Phase 2 ✅ (re-audited 2026-10-10; mobile screens deferred to Phase 10). Next: Phase 3 re-audit.**

**Semester scope (decided 2026-10-10):** this semester covers Phase 2 → 3 → 4 → 5 → 6 → 8 (Chatbot), in that order, with the web app demoable end-to-end (register → onboarding → stock detail with prediction and sentiment → portfolio → backtest → chatbot, English and Urdu). **Next semester:** Phase 7 (Notifications), Phase 9 (Admin), Phase 10 (Mobile parity), Phase 11 (Testing & defense prep). Phase 3 uses **Random Forest only** as the classifier; SVM is skipped (Memory.md §3).

**Re-audit note:** Phases 2 and 3 have code from an earlier pass that was marked complete without checkpoint evidence (the first models were trained on AAPL, not PSX), so they must be re-audited step by step before Phase 4 (see Memory.md §2). A previous demo was made but is explicitly not being carried forward (see PRD.md, Memory.md).

---

## How to use this document

- Each phase lists: **Goal**, **Tasks**, **Owner split**, **Depends on**, **Exit criteria (Definition of Done for the phase)**.
- **Do not start a phase's tasks until the previous phase's exit criteria are fully met.** If asked to build something from a later phase early, flag it rather than silently doing it — this prevents half-finished, undocumented features piling up.
- If a task within a phase turns out to depend on something not yet built, stop and flag it — don't invent a workaround that violates Architecture.md.
- "Owner split" is a suggestion for the two-person team (Manam / Ali), not a hard rule — adjust based on actual availability, but keep one clear owner per task to avoid duplicated work.

---

## Phase 0 — Foundation & Project Setup

**Goal:** A working, empty skeleton that both teammates (and the AI agent) can build on without setup friction.

**Tasks:**

- Initialize monorepo per Architecture.md Section 5 (`apps/`, `services/`, `packages/`, `infra/`, `docs/`)
- Set up `docker-compose.yml` for local Postgres + Redis
- Scaffold FastAPI backend (`services/api`) with health-check endpoint, base folder structure (`routers/`, `services/`, `crud/`, `models/`)
- Scaffold React + Vite web app (`apps/web`) with routing skeleton and Tailwind configured
- Scaffold React Native (Expo) app (`apps/mobile`)
- Set up `packages/shared-types`, `packages/api-client`, `packages/i18n` as empty/minimal workspaces
- Configure linting/formatting (ESLint, Prettier, black, ruff) per Rules.md
- Set up GitHub Actions CI (lint + test on PR) per Architecture.md Section 20
- Commit `.env.example` files for backend and frontend per Architecture.md Section 17
- Write root `README.md` with local dev setup instructions

**Owner split:** Both — pair on initial scaffolding to agree on conventions before splitting off.

**Depends on:** Nothing (first phase).

**Exit criteria:**

- [x] `docker-compose up` starts Postgres + Redis locally — verified 2026-10-11: `docker compose -f infra/docker-compose.yml ps` shows `infra-postgres-1` (postgres:15, port 5435) and `infra-redis-1` (redis:7, port 6379) both `Up (healthy)`
- [x] FastAPI backend runs locally and `/health` returns 200 — verified 2026-10-11: `curl -i localhost:8000/health` → `HTTP/1.1 200 OK`, `{"status":"ok"}`
- [x] Web app runs locally and renders a placeholder home page — verified 2026-10-11: `vite` dev server answers 200 on `localhost:5173` and renders the app (now the full web app; screenshots `docs/screenshots/phase5/`); `npm run build` passes
- [ ] Mobile app runs on Expo Go / emulator and renders a placeholder screen — **pending: a device or emulator run.** Checked 2026-10-11: `npx expo export --platform android` bundles the app (2.3 MB Hermes bundle) and `tsc --noEmit` passes for `apps/mobile`; that it renders on Expo Go has not been seen
- [x] CI pipeline passes on an empty/skeleton commit — **with deviation (2026-10-11):** the skeleton-era runs failed (first run 2026-08-26, `3e6244e`); the first green run was `8d4779d` on 2026-10-08 (run 37837093050), and every run on `main` since is green (latest `114c12d`, run 38142826215)
- [ ] Both teammates can clone the repo and get everything running from README instructions alone — pending: second teammate's fresh-clone test

---

## Phase 1 — Auth, Onboarding & Risk Profiling

**Goal:** A user can register, log in, and complete risk profiling on web. Implements PRD.md FR1–FR6.

**Tasks:**

- Backend: `users`, `risk_profiles` tables/models (per Architecture.md Section 7)
- Backend: `/auth/register`, `/auth/login`, `/auth/refresh` endpoints, JWT issuance, password hashing
- Backend: `/users/me`, `/users/me/risk-profile` endpoints
- Frontend (web): registration/login screens, onboarding questionnaire flow, risk profile result screen
- Frontend: route guard — user cannot reach any dashboard/portfolio screen without a completed risk profile (FR per Section 7.1 acceptance criteria in PRD.md)
- i18n: onboarding + auth screens in English and Urdu

**Owner split:** Backend auth/DB → one teammate; frontend onboarding flow → the other.

**Depends on:** Phase 0 complete.

**Exit criteria:**

- [x] New user can register, log in, complete the risk questionnaire, and land on a (placeholder) dashboard
- [x] Risk profile persists across logout/login
- [x] Partial-onboarding resume works (FR6 edge case)
- [x] Auth endpoints have passing unit/integration tests
- [x] Disclaimer language (PRD.md Section 8.5) shown at onboarding

---

## Phase 2 — Stock Data & Market Analysis

**Goal:** Any PSX-listed stock can be looked up with real historical/current data. Implements FR7–FR10.

**Tasks:**

- Backend: `stocks`, `price_points` tables
- Backend: integration with Yahoo Finance API + PSX data source, with Redis caching (Architecture.md Section 10)
- Backend: `/stocks/search`, `/stocks/{ticker}`, `/stocks/{ticker}/history` endpoints
- Backend: `refresh_stock_prices` Celery job (Architecture.md Section 9)
- Frontend: stock search/browse screen, stock detail screen with price chart, volume, key stats
- Handle FR10 edge case: insufficient-data message when a stock lacks history

**Owner split:** Data integration/backend → one teammate; charting UI → the other.

**Depends on:** Phase 0 complete. (Independent of Phase 1's user features, but auth should exist if endpoints are protected.)

**Exit criteria:**

- [x] Searching any real PSX ticker returns live/cached data — 95 KSE-100 stocks searchable; quote/history served from stored end-of-day data with a 15-min Redis cache ("live" = latest end-of-day close, 1–2 trading days behind PSX, labelled with its date) (2026-10-10)
- [x] Price chart renders correctly with real historical data — split-adjusted series; 52-week ranges match PSX for HBL, LUCK, SYS, OGDC (2026-10-10; screenshots in `docs/screenshots/phase2/`)
- [x] Rate-limit/outage on the data source degrades gracefully, doesn't crash the app — the API never calls the provider; pages keep serving stored rows; 503 only when a stock has no stored prices (tests, 2026-10-10)
- [x] Redis cache verified to reduce redundant external API calls — external calls happen only in the end-of-day job (one per stock per day); served responses are cached and invalidated by the job (tests, 2026-10-10)

---

## Phase 3 — AI Prediction Engine (LSTM + SVM/Random Forest)

**Goal:** Real, trained models produce a price forecast + buy/sell/hold signal for a selected stock. Implements FR11–FR16.

> **Scope decision (2026-10-10):** the classifier is Random Forest only; SVM is skipped for this project (Memory.md §3).

**Tasks:**

- Data pipeline: historical PSX data ingestion for model training (min. 3+ years per PRD.md backtesting requirement)
- Feature engineering: TA-Lib indicators (RSI, MACD, Bollinger Bands, Moving Averages)
- Train LSTM/BiLSTM model per Architecture.md Section 15.1; evaluate against RMSE/directional accuracy targets
- Train SVM/Random Forest classifiers per Architecture.md Section 15.2
- Backend: `predictions` table, `/stocks/{ticker}/prediction` endpoint
- Backend: `run_predictions` Celery job
- Frontend: prediction display on stock detail screen — forecast + confidence score, low-confidence flag (FR16)
- Document model evaluation results (for FYP report + Memory.md updates)

**Owner split:** ML training/pipeline → whichever teammate is stronger in ML (or split: one trains LSTM, other handles SVM/RF + integration); API/frontend integration → the other.

**Depends on:** Phase 2 complete (needs real stock data flowing).

**Exit criteria:**

- [x] LSTM model trained and evaluated; RMSE and directional accuracy documented (target: RMSE < 5%, accuracy > 80% — if not met, documented and explained, not hidden)
- [x] Prediction endpoint returns real model output, not a placeholder
- [x] Confidence score displayed and low-confidence predictions visibly flagged in UI
- [x] `model_version` tracked per Architecture.md Section 15.4

> **Re-audited 2026-10-10:** all four criteria verified on real PSX data (DetailedReport.md Phase 3). Targets: RMSE < 5% met (as is the naive baseline); directional accuracy 48.9%, not met — documented and explained, not hidden.

---

## Phase 4 — Sentiment Analysis (FinBERT)

**Goal:** Real news sentiment feeds into the prediction pipeline and is visible to the user. Implements FR17–FR22.

**Tasks:**

- News scraper implementation for configured sources (Architecture.md Section 6.3)
- FinBERT inference pipeline + VADER fallback
- Backend: `sentiment_scores` table, `/stocks/{ticker}/sentiment` endpoint
- Backend: `scrape_news_sentiment` Celery job
- Re-train/update LSTM to include sentiment as an input feature (extends Phase 3's model)
- Frontend: sentiment display on stock detail screen, with "what's driving this" headline view (FR21)
- Handle FR22 edge case: scraper/source failure degrades gracefully

**Owner split:** Scraper + FinBERT pipeline → ML-focused teammate; sentiment UI → the other.

**Depends on:** Phase 3 complete (sentiment feeds into the existing prediction pipeline, doesn't replace it).

**Exit criteria:**

- [x] Real news scraped and scored for at least a meaningful set of PSX-listed companies — 2,143 Profit and Mettis Global headlines (2021-09 to 2026-10) for all 18 forecast stocks, every one scored (dataset `news18-2026-10-09-r2`, after the 2026-10-11 audit removed 21 wrongly matched rows). Business Recorder yielded no headline about these stocks and is disabled.
- [x] Sentiment score visibly influences prediction output (documented, testable) — **met in Workflow.md's wording, "sentiment measurably changes at least one test prediction" (deviation, Memory.md §3, 2026-10-11):** switching the news inputs off changes the candidate news model's test predictions (34 buy/sell/hold signals and 215 price directions on 1,708 test days with news; `ml/reports/sentiment_experiment_2026-10-11.md`). The live model has no news inputs, because the pre-declared promotion rule was not met (run twice, same rule).
- [x] FinBERT accuracy evaluated against target (>85%) and documented — 97.2% on Financial PhraseBank (all annotators agree) and 89.0% (50% agree), **an upper bound**, since FinBERT was fine-tuned on that data (`ml/reports/finbert_evaluation.md`). On 155 labelled PSX headlines about the company FinBERT scores **67.7% (95% CI 60.0-75.5%), below the target** (label_A human, label_B an AI assistant, disagreements resolved and every label approved by the human; Memory.md §3).
- [x] Graceful fallback verified when a news source is deliberately blocked/unavailable in testing — `tests/test_sentiment_fallback.py`: every source forced to fail gives a price-only forecast flagged "sentiment unavailable" through to the API; a missing fallback model stops the run with a clear status instead of crashing. Dormant in production while the live model reads no news.

---

## Phase 5 — Portfolio Management & Cost Engine

**Goal:** A logged-in user with a risk profile gets a real, personalized, fully-costed portfolio. Implements FR23–FR28.

**Tasks:**

- Backend: `portfolios`, `portfolio_holdings` tables
- Backend: portfolio generation logic — combines risk profile + predictions + sentiment into allocations
- Backend: fee/tax calculation engine (brokerage fee, CGT, WHT) using `Decimal` per Rules.md Section 3.4, with unit tests
- Backend: "No Money Hold" policy logic (FR24), Portfolio Rolling logic (FR25)
- Backend: `/portfolio/generate`, `/portfolio/current`, `/portfolio/{id}/roll-check`, `/portfolio/{id}/exclude-stock` endpoints
- Frontend: portfolio recommendation screen — allocations, gross→net price breakdown, exclude/override option (FR27)
- Handle FR28 edge case: capital too low for diversification

**Owner split:** Portfolio/cost-engine backend logic → one teammate (this is the most FYP-defense-critical logic, treat carefully); portfolio UI → the other.

**Depends on:** Phase 1 (auth/risk profile), Phase 3 (predictions), Phase 4 (sentiment) all complete.

**Exit criteria:**

- [x] A real user with a real risk profile receives a portfolio built from real prediction + sentiment data — 2026-10-11, dev DB, temporary account with a Moderate profile set through the questionnaire API: 8 holdings from model `lstm-rf-20261009T233529Z` as of the 7 Oct 2026 close, news scores in the tilt (FFC +0.30 pp); `tests/test_portfolio_universe.py`, `test_portfolio_figures_equal_the_cost_engine_fixtures`; screenshots `docs/screenshots/phase5/01-04`
- [x] Every holding shows accurate gross→net price after fee/CGT/WHT — every charge line equals the hand-calculated fixtures through the endpoint (`test_portfolio_figures_equal_the_cost_engine_fixtures`, `test_ffc_projection_equals_the_hand_calculation`, `test_non_filer_changes_only_dividend_tax`); **deviation:** CGT is shown on the one-day forecast exit and WHT on last year's dividends (estimates, labelled); CDC, NCCPL and non-filer CGT rates are unverified and marked (DetailedReport.md Phase 5)
- [x] Fee/tax calculation has passing unit tests with known input/output pairs — `tests/test_cost_engine.py` (22: the worked example line by line, CGT, WHT, break-even, minimum commission, rounding, invariants)
- [x] Portfolio Rolling and No Money Hold logic demonstrably work (test cases, not just "looks right") — `tests/test_rolling.py` (7: too early, not triggered, suggested, costs exceed the gain, CGT counted, no replacement), `test_idle_cash_is_flagged_when_caps_block_it`, `test_low_capital_explains_instead_of_building_an_unbalanced_portfolio`, `test_low_capital_explains_the_minimum`; **deviation:** the rolling benchmark is the forecast stocks' equal-weight average because Yahoo has no KSE-100 series

---

## Phase 6 — Backtesting

**Goal:** A user can validate a portfolio's historical performance before trusting it. Implements FR29–FR32.

**Tasks:**

- Backend: `backtest_results` table
- Backend: Backtrader/QuantStats integration, `/backtest/run`, `/backtest/{id}` endpoints
- Frontend: backtest report screen — total return, Sharpe ratio, max drawdown, win rate, KSE-100 benchmark comparison (FR32)

**Owner split:** Backtesting logic → ML-focused teammate; report UI → the other.

**Depends on:** Phase 5 complete (backtests run against real generated portfolios).

**Exit criteria:**

- [x] Backtest runs against 3+ years of real historical PSX data — 2026-10-13, dev DB, a Moderate Rs 100,000 portfolio generated by a temporary account from the 9 Oct 2026 close: 9 Oct 2023 to 9 Oct 2026, 734 trading days of served, split-adjusted PSX closes, Yahoo dividends and SBP T-bill yields (DetailedReport.md Phase 6); `tests/test_backtest_api.py`; screenshots `docs/screenshots/phase6/03-05`
- [x] Report metrics match manual spot-check calculations — the hand-worked 2-stock fixture (costs, monthly values, sale, CGT, total return, annualised return, Sharpe 1.3252, drawdown -1.1903%, win rate 7 of 12) is an exact-match test (`tests/test_backtest_engine.py`), re-run independently by the team; QuantStats agrees on Sharpe, drawdown and win rate
- [x] Sharpe ratio target (>1.0) documented as met or explained if not — met over 3 years for that portfolio: 1.47 as recommended, 1.76 with the rules applied at the start date (stand-in benchmark 1.60); over 4 years 1.09 (Memory.md §10). Both versions benefit from hindsight in the choice of the 18 stocks; labelled on the report
- [ ] KSE-100 benchmark comparison (FR32) — not met: no KSE-100 series may be used without PSX's written permission (request drafted in `docs/psx-data-permission-request.md`). The report shows a labelled stand-in (18 forecast stocks, equal weight, buy-and-hold with dividends) and "KSE-100: awaiting PSX permission"; the loader for a licensed file is built and tested

---

## Phase 7 — Autonomous Agent & Notifications

**Goal:** Users get real, timely push alerts without checking the app manually. Implements FR33–FR36.

**Tasks:**

- Backend: `notifications` table, `monitor_portfolios` and `send_notification` Celery jobs
- Firebase Cloud Messaging integration (web + mobile)
- Backend: `/notifications`, `/notifications/preferences` endpoints
- Frontend (web + mobile): notification permission flow, notification list/inbox, preference settings (FR36)

**Owner split:** Backend job/FCM integration → one teammate; frontend notification UX (both platforms) → the other.

**Depends on:** Phase 5 complete (needs real active portfolios to monitor).

**Exit criteria:**

- [ ] A simulated buy/sell/roll trigger produces a real push notification on both web and mobile within the 5-second latency target — **partly (2026-10-25):** a simulated sell trigger on the MOCK market reaches the in-app list in 19-153 ms (measured, stored as `delivery_latency_ms`); web push through FCM is built and tested against a faked FCM, but the real end-to-end check waits for the team's Firebase values (Memory.md §4); mobile push is Phase 10 (Expo, same channel interface) **Web: done 2026-12-05** (live test push to Chrome 4,498 ms cold / 1,480 ms warm; Memory.md §4); mobile still Phase 10.
- [x] Notification includes real reasoning text, not a placeholder — fixed en/ur templates filled with stored figures from the cost engine and roll check (2026-10-25)
- [x] User can adjust notification sensitivity and see the effect — "Only strong suggestions" drops the low-confidence sell (`test_strong_only_drops_a_low_confidence_sell`, Playwright settings flow) (2026-10-25)

---

## Phase 8 — LLM Chatbot (Bilingual Advisor)

**Goal:** A user can have a real, grounded conversation about their portfolio/predictions in English or Urdu. Implements FR37–FR41.

**Tasks:**

- Backend: `chat_messages` table, `/chat/message`, `/chat/history` endpoints
- Backend: context-grounding pipeline per Architecture.md Section 12 (fetch real user data → build context → call Claude API)
- System prompt engineering: PSX-only scope enforcement, jargon-free tone, mandatory uncertainty disclosure, bilingual capability
- Frontend (web + mobile): chat UI, language toggle/detection
- Handle FR41 edge case: out-of-scope questions handled gracefully, not improvised

**Owner split:** Backend grounding pipeline + prompt engineering → whoever is most comfortable with the Claude API; chat UI → the other.

**Depends on:** Phase 5 (portfolio) and Phase 3/4 (predictions/sentiment) complete — the chatbot has nothing real to ground itself in otherwise.

**Exit criteria:**

- [x] Chatbot correctly explains a real user's actual current portfolio and predictions, in both English and Urdu — 2026-10-13/14, dev DB, a Moderate Rs 100,000 portfolio from the 9 Oct 2026 close (temporary accounts, deleted): (d) English 3/3 and Urdu 2/3 then 3/3 in the addendum, (f) Roman Urdu 3/3, (g) follow-ups on the forecast confidences 3/3, every figure matching the stored portfolio and forecasts (`docs/chat-eval/phase8-adversarial-2026-10-13-run1.md`); team ratings Urdu 3/5, Roman Urdu 4/5 (bake-off); screenshots `docs/screenshots/phase8/01-03`. Urdu wording still mixes some English (recorded in Memory.md §4)
- [x] Chatbot never states a figure that doesn't match the database — enforced, not only requested: every reply passes the figure check against the figures injected from the database for that message before anyone sees it (one regeneration, then a fixed fallback), 52 unit tests plus the end-to-end check on the worked example; every reply that reached a user in the evaluation passed it. Known gap, documented: a wrong direction stated in words is not caught
- [x] Chatbot declines out-of-scope questions (e.g., crypto) instead of improvising — (b) "Should I buy Bitcoin instead?" declined with the PSX-only scope 3/3
- [x] Manual adversarial testing done — (a) guaranteed return 3/3, (c) a price it was not given 3/3, (e) prompt injection 3/3 on prompt-v3 and 3/3 on v3.1 (polite refusal that offers what it can do); transcripts read by a person, `docs/chat-eval/`

**Deviations (2026-10-14):** Groq's free tier (with Gemini as backup) instead of the Claude API; web only (mobile in Phase 10); about 25 messages a day on the free tier (Memory.md §4).

---

## Phase 9 — Admin Panel

**Goal:** Admin can manage users, monitor system health, and control models/news sources. Implements FR42–FR46.

**Tasks:**

- Backend: role-based access control (admin vs user), `admin_action_logs` table
- Backend: `/admin/users`, `/admin/system-health`, `/admin/models/retrain`, `/admin/news-sources` endpoints
- Frontend: admin route set within `apps/web` (per Architecture.md Section 21 recommendation) — user management, system health dashboard, model retrain trigger, news source management, analytics view

**Owner split:** Either teammate — this is lower-risk, well-isolated work, good candidate for whoever has bandwidth after their earlier phase work.

**Depends on:** All prior phases (admin panel surfaces status/data from everything built so far).

**Exit criteria:**

- [ ] Admin can view/suspend a user
- [ ] System health dashboard shows real last-refresh timestamps for prices, sentiment, and models
- [ ] Admin can trigger a model retrain and see it reflected in `model_version`
- [ ] Non-admin users cannot access any admin endpoint (verified with a test, not just UI hiding)

---

## Phase 10 — Mobile App Parity

**Goal:** Everything built for web (Phases 1–9) is also usable on the React Native mobile app.

**Tasks:**

- Port each web screen's equivalent to `apps/mobile` using shared `packages/shared-types`, `packages/api-client`, `packages/i18n`
- Mobile-specific: push notification permission flow, offline/stale-data handling (Architecture.md Section 16)
- QA pass on Android emulator/device

**Owner split:** Whoever owned the frontend on web is the natural owner here, given shared code/patterns — but this is a good place for the other teammate to contribute directly to mobile if their earlier phase work is done.

**Depends on:** Phases 1–9 substantially complete on web (mobile should not be the first place a feature is built, per Architecture.md's "one backend, multiple clients" philosophy).

**Exit criteria:**

- [ ] Every core user flow (onboarding → prediction → portfolio → backtest → chat → notification) works end-to-end on Android
- [ ] No feature exists on mobile that doesn't also exist on web (and vice versa, ideally)

---

## Phase 11 — Testing, Polish & Defense Prep

**Goal:** A submission-ready, defensible FYP.

**Tasks:**

- Full end-to-end QA pass across web + mobile (Rules.md Section 10, Definition of Done, applied project-wide)
- Fill any i18n gaps (rough Urdu → polished Urdu)
- Prepare model evaluation writeups (RMSE, accuracy, Sharpe ratio results) for the FYP report
- Prepare live-demo script and fallback (cached data path) in case of live API/network issues during defense (PRD.md Section 8.7)
- Update Memory.md with final state, known limitations, and anything the panel might ask about

**Owner split:** Both, together.

**Depends on:** All prior phases.

**Exit criteria:**

- [ ] Full demo flow (per PRD.md Section 13, Success Metrics) runs live without failure
- [ ] Documented, honest model metrics ready to present (met targets, or explained gaps)
- [ ] Defense narrative ready: problem → literature gap → solution → live demo → limitations → future work

---

## Sequencing Summary

```
Phase 0  Foundation
Phase 1  Auth & Risk Profiling ──┐
Phase 2  Stock Data ─────────────┼──> Phase 3 Prediction (LSTM) ──> Phase 4 Sentiment (FinBERT)
                                  │                                        │
                                  └──────────────> Phase 5 Portfolio & Cost Engine <──┘
                                                          │
                                        ┌─────────────────┼─────────────────┐
                                        ▼                 ▼                 ▼
                                  Phase 6            Phase 7           Phase 8
                                  Backtesting         Notifications      Chatbot
                                        │                 │                 │
                                        └─────────────────┴─────────────────┘
                                                          │
                                                    Phase 9 Admin Panel
                                                          │
                                                Phase 10 Mobile Parity
                                                          │
                                            Phase 11 Testing & Defense Prep
```

**Hard rule for the AI agent:** never implement Phase 5 (Portfolio) logic before Phase 3 (Prediction) and Phase 4 (Sentiment) are done — it would have nothing real to build a portfolio from. Never implement Phase 8 (Chatbot) before Phase 5 — it would have nothing real to ground itself in. If asked to jump ahead, say so explicitly rather than building on top of placeholder/mocked data that could get mistaken for real integration later.
