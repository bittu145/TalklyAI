# TalklyAI — Developer & Team Guide

This guide explains how TalklyAI is structured today so new team members can understand the codebase, run it locally, and ship changes safely.

> For quick install and run commands, see the root **[README.md](../README.md)**.

---

## 1. High-Level Architecture

```mermaid
flowchart LR
    User["Browser (Company Admin / Super Admin)"] --> FE["Next.js 16 Frontend (:3000)"]
    FE -->|"REST + JWT (lib/api.ts)"| BE["FastAPI Backend (:8002 local / :8000 Docker)"]
    BE --> DB[("MongoDB (Motor async)")]
    BE --> Plivo["Plivo Telephony (SIP / WebSocket Audio)"]
    Plivo <-->|"Bidirectional audio"| Pipe["Voice Pipelines: OpenAI Realtime / Decoupled"]
    Pipe --> Sarvam["Sarvam STT & TTS (default)"]
    Pipe --> Bakbak["Bakbak TTS (opt-in)"]
    Pipe --> OAI["OpenAI Chat / Realtime / Post-call Analysis"]
    BE --> Bolna["Bolna (legacy outbound path)"]
    BE --> LK["LiveKit Agent (in-browser testing)"]
    BE --> WA["WhatsApp API & Gmail SMTP"]
    BE --> Pay["Cashfree / Razorpay Billing"]
```

---

## 2. Repository Map

```text
Talkly/
├── README.md                  # Quick start, run commands, tests, Docker
├── docker-compose.yml         # Local/EC2 multi-container stack (backend :8000, frontend :3000)
├── render.yaml                # Render deployment spec for backend Docker image
├── .env.example               # Root env template (NEXT_PUBLIC_API_URL for Docker build)
├── docs/
│   ├── PROJECT_GUIDE.md       # This developer guide
│   └── medisaarthi/           # Domain-specific docs
├── backend/
│   ├── server.py              # FastAPI entrypoint, CORS, lifespan, Bolna & core routes
│   ├── auth.py                # JWT auth, role normalization, tenant-isolation helpers
│   ├── mongodb.py             # Motor async MongoDB client & index creation
│   ├── create_admin.py        # Idempotent super-admin seed script
│   ├── livekit_agent.py       # Optional LiveKit voice worker (Silero VAD + OpenAI)
│   ├── process_audio.py       # Post-call audio/transcript analysis & weekly Excel helper
│   ├── report_service.py      # Excel report generation
│   ├── industry_templates.py  # Built-in industry prompt templates
│   ├── requirements.txt       # Runtime Python dependencies
│   ├── requirements-dev.txt   # Test dependencies (pytest, pytest-asyncio, httpx)
│   ├── .env.example           # Complete backend env variable reference
│   ├── Dockerfile             # python:3.10-slim + ffmpeg + uvicorn
│   ├── routes/                # Modular FastAPI routers
│   │   ├── auth_routes.py
│   │   ├── admin_routes.py
│   │   ├── access_requests.py
│   │   ├── agent_routes.py
│   │   ├── billing_routes.py
│   │   ├── campaign_routes.py
│   │   ├── collections_routes.py
│   │   ├── lead_routes.py
│   │   ├── livekit_routes.py
│   │   ├── plivo_routes.py
│   │   ├── plivo_decoupled.py
│   │   ├── telephony_routes.py
│   │   └── whatsapp_routes.py
│   ├── services/              # Reusable business & integration services
│   │   ├── bakbak_tts.py      # Bakbak TTS client (non-streaming mulaw 8kHz + Indic voices)
│   │   ├── sarvam_stt.py      # Sarvam speech-to-text
│   │   ├── sarvam_tts.py      # Sarvam text-to-speech (default voice engine)
│   │   ├── hindi_normalizer.py
│   │   ├── openai_chat.py     # OpenAI chat wrapper for decoupled turn generation
│   │   ├── prompt_builder_service.py # Auto-builds English/Hindi/Indic prompts
│   │   ├── language_service.py
│   │   ├── intelligence_service.py
│   │   ├── billing_service.py
│   │   ├── payment_provider.py # Cashfree integration
│   │   ├── razorpay_provider.py# Razorpay integration
│   │   ├── crm_service.py
│   │   ├── followup_service.py
│   │   ├── notification_service.py
│   │   ├── transfer_service.py
│   │   └── whatsapp_service.py
│   ├── telephony/             # Provider abstraction layer
│   │   ├── provider_base.py
│   │   ├── bolna_provider.py
│   │   └── plivo_provider.py
│   ├── tests/                 # pytest suite (tenant isolation, Excel export, TTS/VI)
│   ├── deploy/                # EC2 setup & nginx configs
│   └── legacy_sqlite/         # Dead pre-Mongo code (do not extend)
└── frontend/
    ├── package.json           # Next.js 16.3, React 19, Tailwind 4, Base UI, LiveKit
    ├── Dockerfile
    ├── lib/
    │   ├── api.ts             # Fetch wrapper; defaults API_BASE_URL to http://localhost:8002
    │   ├── auth/format/industry/intro/landing-content/lenis/submitDemo/utils
    ├── components/            # AuthProvider, RouteGuard, AppLayout, PromptDialogs, UI
    └── app/                   # Next.js App Router pages
        ├── (marketing)/, pricing/, contact/, privacy/, terms/, refund-policy/
        ├── login/, register/, request-access/
        ├── dashboard/, leads/, campaigns/, calls/, inbound-calls/
        ├── prompt/, agent/, voice-intelligence/, analytics/
        ├── billing/, team/, settings/
        └── admin/             # Super-admin views
```

> **Note:** Local debug files (`backend/check_*.py`, `backend/scratch_*.py`, `backend/*.log`, `backend/transcripts/`, `*.env*`) are gitignored and should never be committed.

---

## 3. Backend API Routers & Entrypoints

All routers are mounted in `backend/server.py`:

| Router / Module | Mount Prefix | Purpose |
|---|---|---|
| `auth_router` | `/api/v1/auth` | Register, login, activation, `/me` |
| `billing_router` | `/api/v1/billing` | Wallet, transactions, usage, Cashfree/Razorpay orders & webhooks |
| `admin_router` | `/api/v1/admin` *(alias: `/api/v1/super-admin`)* | Platform stats, company CRUD, per-company drill-downs, global users |
| `campaign_router` | `/api/v1` | Campaign CRUD and aggregated stats |
| `lead_router` | `/api/v1` | Lead CRUD, CSV/Excel upload, bulk delete |
| `agent_router` | `/api/v1` | Agent config & per-language mappings |
| `telephony_router` | `/api/v1/telephony` | Telephony configuration & call routing |
| `collections_router` | `/api/v1/collections` | Debt/EMI collections workflows |
| `access_requests_router` | `/api/v1/access-requests` *(alias: `/api/v1/admin/access-requests`)* | Demo/signup requests & approval flow |
| `whatsapp_router` | *(root router paths)* | WhatsApp templates/messages/webhooks |
| `livekit_router` | *(root router paths)* | LiveKit room/token creation for browser voice tests |
| `plivo_router` | `/api/v1/plivo` | Live Plivo webhooks, WebSocket audio, Realtime & decoupled calling |

Core endpoints defined directly in `backend/server.py`:
- **Analytics & Timelines:** `GET /api/v1/analytics/dashboard`, `GET /api/v1/analytics/overall`, `GET /api/v1/customers/{customer_id}/timeline`
- **Prompts & Knowledge Base:** `GET/POST /api/v1/prompt`, `POST /api/v1/prompt/publish`, `POST /api/v1/prompt/auto-build`, `GET /api/v1/prompt/custom-templates`, `POST /api/v1/prompt/parse-knowledge-file`
- **Calls & Reports:** `GET/DELETE /api/v1/calls`, `GET /api/v1/calls/stats`, `GET /api/v1/calls/export`, `GET /api/v1/calls/{call_id}`, `POST /api/v1/calls/delete-bulk`, `GET /download/{report_type}`
- **Call Triggers (Outbound/Bulk):** `POST /api/v1/calls/trigger`, `POST /api/v1/calls/trigger-bulk`, `POST /api/v1/calls/trigger-campaigns`, `POST /webhooks/bolna`
- **Post-Call & Utilities:** `POST /api/v1/process-audio`, `GET /api/v1/voice-intelligence/history`, `POST /api/v1/calls/send-email`, `POST /api/v1/calls/{call_id}/sync-crm`, `POST /api/v1/calls/{call_id}/send-followup`, `GET /api/v1/industry-templates`, `POST /api/v1/settings/test-webhook`

Interactive OpenAPI docs are available at **`http://localhost:8002/docs`** when running locally.

---

## 4. Voice & Telephony Pipelines

TalklyAI supports multiple voice execution paths depending on company settings:

1. **Plivo Decoupled Pipeline** (`routes/plivo_decoupled.py`):
   - **STT:** Sarvam STT (`services/sarvam_stt.py`)
   - **LLM turn reasoning:** OpenAI chat (`DECOUPLED_CHAT_MODEL`, defaults to `gpt-4o-mini`)
   - **TTS:**
     - **Sarvam TTS** (`services/sarvam_tts.py`) — default voice engine
     - **Bakbak TTS** (`services/bakbak_tts.py`) — opt-in (`voice_engine="bakbak"`), returns Plivo-compatible 8kHz mulaw bytes directly without transcoding, supports multilingual/Indic script auto-detection
   - **Greeting pre-warming:** `prewarm_decoupled_greeting()` prepares the opening greeting audio ahead of pickup to reduce dead air.
2. **Plivo + OpenAI Realtime** (`routes/plivo_routes.py`):
   - Streams audio over WebSocket between Plivo and OpenAI Realtime for listening/reasoning.
3. **Bolna (Legacy)** (`server.py` `/api/v1/calls/trigger*`, `telephony/bolna_provider.py`):
   - Triggers outbound calls through Bolna using `BOLNA_API_KEY` and `BOLNA_AGENT_ID`.
4. **LiveKit Browser Playground** (`routes/livekit_routes.py`, `livekit_agent.py`):
   - Lets admins test prompts directly in the browser using Silero VAD + OpenAI streaming.

> **Multilingual / Indic Support:** `prompt_builder_service.py` and `frontend/components/prompt/PromptDialogs.tsx` support Indian English, Hindi/Hinglish, Pure Hindi, Gujarati, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Punjabi, Assamese, and Odia.

---

## 5. Authentication & Multi-Tenancy

- **Stateless JWT (`HS256`)** via `PyJWT`, 7-day expiry. Always set a strong `JWT_SECRET_KEY` in every deployed environment.
- **Canonical roles:** `super_admin` (platform level, `company_id: None`) and `company_admin` (scoped to one tenant).
- **Database re-check:** `get_current_user()` reloads `role`, `company_id`, and `is_active` from MongoDB on every request so stale tokens cannot escalate privileges or switch tenants.
- **Isolation helpers** (`backend/auth.py`):
  - `require_company_access` — blocks super-admins from tenant-only routes and requires a `company_id`
  - `tenant_filter()` — injects `company_id` into queries for non-super-admins
  - `enforce_no_foreign_company()` — rejects mismatched `company_id` payloads with `403`
  - `stamp_company()` — overwrites client-supplied `company_id` with the caller's own
  - `assert_owned()` — returns `404` on cross-tenant access to avoid leaking resource existence

Always run `pytest` in `backend/` after touching auth, routes, or Mongo queries — `tests/test_tenant_isolation.py` verifies tenant boundaries.

---

## 6. Key MongoDB Collections

| Collection | Purpose |
|---|---|
| `users` | Auth records (`user_id`, `email`, `password_hash`, `role`, `company_id`, `is_active`) |
| `companies` | Tenant profile, `status`, `voice_engine`, `bolna_agent_id`, prompt fields |
| `calls` | Call records, transcripts, analysis, timestamps, `company_id` |
| `leads` | Prospect records (`name`, `phone`, `campaign_id`, custom fields) |
| `campaigns` | Outbound campaign definitions (stats aggregated from `leads`/`calls`) |
| `prompts` | Draft & published system prompts and welcome messages per company |
| `language_mappings` | Per-company language → agent ID mappings |
| `phone_numbers` | Assigned/inbound telephony numbers per company |
| `wallets` / `transactions` / `usage_records` | Pay-per-minute wallet balance, payment ledger, per-call billing |
| `company_subscriptions` / `subscription_plans` | Subscription plan records |
| `access_requests` / `activation_tokens` | Self-serve demo/access requests and invite activation |
| `livekit_sessions` | Prompt & greeting config bound to LiveKit test rooms |

---

## 7. Frontend Notes

- **Stack:** Next.js 16 App Router, React 19, TypeScript, Tailwind CSS 4, Base UI (`@base-ui/react`), Lucide icons, Recharts, LiveKit React components.
- **API client:** `frontend/lib/api.ts` reads `NEXT_PUBLIC_API_URL` and falls back to `http://localhost:8002`.
- **Auth & Routing:** `AuthProvider` hydrates the logged-in user from `GET /api/v1/auth/me` using the token in `localStorage`; `RouteGuard` protects authenticated routes. Super-admins can impersonate a company context via `sa_company_context`.
- **No external state library:** Uses React state + Context.

---

## 8. Environment Variables

Copy `backend/.env.example` → `backend/.env.local` and fill in the groups you need:

| Group | Variables |
|---|---|
| **Database** | `MONGODB_URI`, `MONGODB_DB` |
| **Auth** | `JWT_SECRET_KEY`, `ALLOW_SELF_REGISTER`, `SUPER_ADMIN_EMAIL`, `SUPER_ADMIN_PASSWORD`, `SUPER_ADMIN_NAME` |
| **Plivo Telephony** | `PLIVO_AUTH_ID`, `PLIVO_AUTH_TOKEN`, `PLIVO_PHONE_NUMBER`, `TALKLY_SHARED_NUMBER`, `TALKLY_SHARED_LABEL`, `BASE_URL` |
| **Voice AI (STT/TTS/LLM)** | `OPENAI_API_KEY`, `OPENAI_ANALYSIS_MODEL`, `DECOUPLED_CHAT_MODEL`, `SARVAM_API_KEY`, `BAKBAK_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` |
| **Bolna (legacy)** | `BOLNA_API_KEY`, `BOLNA_AGENT_ID`, `BOLNA_AGENT_ID_HINDI`, `STRICT_BOLNA_AGENT` |
| **LiveKit** | `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` |
| **Email & WhatsApp** | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN` |
| **Payments** | `CASHFREE_APP_ID`, `CASHFREE_SECRET_KEY`, `CASHFREE_ENVIRONMENT`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` |
| **Misc** | `NEXT_PUBLIC_FRONTEND_URL`, `UNATTRIBUTED_INBOUND_COMPANY_ID` |

---

## 9. Deployment

- **Render (backend):** `render.yaml` builds `backend/Dockerfile` in Singapore region (`PORT` env var respected by `CMD`). Configure all secrets in the Render dashboard.
- **Docker Compose (EC2 / self-hosted):** Root `.env` supplies `NEXT_PUBLIC_API_URL` (baked into Next.js at **build time** — rebuild the frontend image if it changes). `backend/.env.local` supplies runtime backend secrets. Sample nginx config lives in `backend/deploy/`.

---

## 10. Common Troubleshooting

| Issue | Fix |
|---|---|
| Frontend gets network errors calling API | Make sure backend runs on **port `8002`** (`uvicorn server:app --port 8002 --reload` or `python server.py`), or set `NEXT_PUBLIC_API_URL` in `frontend/.env.local`. |
| `Plivo Error (403): Calls to this destination region are barred` | Enable the destination country (e.g. India) under **Plivo Console → Voice → Geo Permissions**. Calling domestic Indian numbers with `+91` requires an India data-region account with approved KYC. |
| `pydub` / audio warnings or errors | Install **FFmpeg** and ensure it is on your system `PATH`. |
| Webhooks never arrive during local dev | Set `BASE_URL` in `backend/.env.local` to a public HTTPS URL (e.g. an ngrok domain forwarding to port `8002`). |
| `Cashfree` payments silently mock success in dev | Expected when `CASHFREE_APP_ID` / `CASHFREE_SECRET_KEY` are unset. Always configure them in production. |
| `git push` asks for credentials or rejects | Verify you are authenticated as the right GitHub account or using a Personal Access Token with `repo` scope. |
