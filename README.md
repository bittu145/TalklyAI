# TalklyAI

Multi-tenant AI voice-calling platform for outbound calling campaigns, inbound call handling, post-call transcript analysis, lead management, WhatsApp follow-ups, and usage billing.

Built with a **FastAPI + MongoDB** backend and a **Next.js 16 (React 19, TypeScript, Tailwind CSS 4)** frontend.

For the full architecture walkthrough, API map, voice pipelines, and database collections, see **[docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md)**.

---

## Quick Start (Local Development)

### Prerequisites
- **Python 3.10+**
- **Node.js 20+** and **npm** (or pnpm)
- **MongoDB** (Atlas URI or local instance)
- **FFmpeg** (required by `pydub` for audio processing)
- *(Optional for live phone calls)* **ngrok** to expose your local backend webhook URL (`BASE_URL`) to Plivo/Bolna

### 1. Clone the repository

```bash
git clone https://github.com/bittu145/TalklyAI.git
cd TalklyAI
```

### 2. Configure Environment Variables

Copy the example env files and fill in your credentials (**never commit `.env` or `.env.local`**):

```bash
# Backend env
cp backend/.env.example backend/.env.local
```

On Windows PowerShell:
```powershell
Copy-Item backend\.env.example backend\.env.local
```

Minimum variables needed to boot locally:
- `MONGODB_URI` & `MONGODB_DB` (e.g. `talkly`)
- `JWT_SECRET_KEY` (use a strong random string in every deployed environment)
- `OPENAI_API_KEY` (call analysis, prompt builder, Realtime/decoupled reasoning)
- `SUPER_ADMIN_EMAIL`, `SUPER_ADMIN_PASSWORD`, `SUPER_ADMIN_NAME` (for seeding your admin user)

See [docs/PROJECT_GUIDE.md#environment-variables](docs/PROJECT_GUIDE.md#environment-variables) for telephony, TTS/STT, LiveKit, WhatsApp, SMTP, and payment keys.

### 3. Run the Backend (port `8002`)

```bash
cd backend
python -m venv .venv

# Activate virtual environment:
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8002 --reload
```

Or simply run:
```bash
python server.py
```

> **Why port `8002`?** `frontend/lib/api.ts` defaults to `http://localhost:8002`, and `server.py`'s `__main__` block and auto-ngrok helper both target port `8002`. To use a different port, set `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.

Backend API docs (Swagger UI): **http://localhost:8002/docs**

### 4. Create the First Super Admin (one-time, idempotent)

With `MONGODB_URI`, `SUPER_ADMIN_EMAIL`, `SUPER_ADMIN_PASSWORD`, and `SUPER_ADMIN_NAME` set in `backend/.env.local`:

```bash
cd backend
python create_admin.py
```

### 5. Run the Frontend (port `3000`)

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

App URL: **http://localhost:3000**

*(Optional)* If your backend is not on `http://localhost:8002`, create `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8002
```

### 6. Optional: Run the LiveKit Voice Agent (in-browser playground)

If testing browser voice calls with LiveKit (`LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` configured):

```bash
cd backend
python livekit_agent.py dev
```

---

## Run with Docker Compose

1. Copy the root env example and set your public backend URL:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set `NEXT_PUBLIC_API_URL` (Next.js bakes this into the bundle at **build time**).
2. Make sure `backend/.env.local` exists with your backend secrets.
3. Build and start:
   ```bash
   docker compose up --build
   ```
   - Backend: **http://localhost:8000**
   - Frontend: **http://localhost:3000**

---

## Run Tests

Backend tests live in `backend/tests/` (`pytest` with `pytest-asyncio`):

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

Frontend production build check:

```bash
cd frontend
npm run build
```

---

## Key Features

- **Multi-Tenant Platform:** Role-based isolation between platform `super_admin` and tenant `company_admin` accounts (`backend/auth.py`).
- **Live AI Voice Pipelines:**
  - **Plivo + OpenAI Realtime** (`backend/routes/plivo_routes.py`)
  - **Plivo Decoupled Pipeline** (`backend/routes/plivo_decoupled.py`) with **Sarvam STT/TTS** (default) and **Bakbak TTS** (opt-in) + **OpenAI** turn reasoning across English, Hindi/Hinglish, and Indic regional scripts
  - **Legacy Bolna path** (`/api/v1/calls/trigger*` in `backend/server.py`)
  - **LiveKit in-browser testing** (`backend/routes/livekit_routes.py`, `backend/livekit_agent.py`)
- **Campaigns & Leads:** CSV/Excel upload, bulk calling, industry templates, and auto-built multilingual prompts.
- **Analytics & Exports:** Post-call transcript analysis, call stats, customer timelines, and executive multi-sheet Excel exports.
- **WhatsApp, Email & Billing:** WhatsApp messaging, SMTP follow-ups, wallet + subscription plans, Cashfree and Razorpay integrations.

---

## Documentation

- **[docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md)** — Architecture diagram, folder map, API routers, voice pipelines, MongoDB collections, auth/multi-tenancy, deployment, and troubleshooting.
- `docs/architecture/technical_document.md` — Earlier architecture notes (some telephony sections predate the Plivo/Sarvam/Bakbak migration; prefer `docs/PROJECT_GUIDE.md` for current setup).
- `render.yaml` — Render deployment configuration for the backend Docker service.
- `backend/.env.example` & `.env.example` — Full environment variable templates.
