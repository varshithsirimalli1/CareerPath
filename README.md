# CareerPath AI

**Your Engineering Journey. Your Career. Your Roadmap.**

CareerPath AI is a full-stack, AI-powered career mentor built specifically for B.Tech engineering students (from Complete Beginner first-year entrants to fourth-year placement/GATE aspirants). It combines a framework-free vanilla HTML/CSS/JS frontend, a FastAPI serverless backend, Neon PostgreSQL persistence, and structured Google Gemini AI guidance.

---

## Architecture Overview

```text
┌───────────────────────────┐        HTTPS + HttpOnly Cookie + CSRF       ┌───────────────────────────────┐
│   Vercel Project 1        │ ──────────────────────────────────────────▶ │   Vercel Project 2            │
│   frontend/               │                                             │   backend/                    │
│   HTML5 + CSS3 + ES6+ JS  │ ◀────────────────────────────────────────── │   FastAPI + SQLAlchemy 2.x    │
│   Lucide Icons + Chart.js │                JSON Responses               │   PyJWT + bcrypt + Alembic    │
└───────────────────────────┘                                             └───────────────┬───────────────┘
                                                                                          │
                                                                    ┌─────────────────────┴─────────────────────┐
                                                                    ▼                                           ▼
                                                          ┌───────────────────┐                       ┌───────────────────┐
                                                          │  Neon PostgreSQL  │                       │ Google Gemini API │
                                                          │  (Pooled + Direct)│                       │ (google-genai SDK)│
                                                          └───────────────────┘                       └───────────────────┘
```

### Key Design Decisions
- **Zero-Build Vanilla Frontend (`frontend/`)**: Plain HTML5, CSS3, and ES6+ JavaScript modules with centralized API configuration (`frontend/config.js`), Lucide Icons, and Chart.js.
- **Serverless FastAPI Backend (`backend/`)**: Designed for Vercel Python runtime (`backend/api/index.py` + `backend/vercel.json`) with `NullPool` on serverless invocations, strict Pydantic v2 validation, sliding-window rate limiting on AI/auth routes, and request size limits.
- **Security**: Passwords hashed with `bcrypt` (`rounds=12`). Authentication uses `HttpOnly`, `SameSite` JWT cookies paired with stateless CSRF token validation (`X-CSRF-Token`) so sensitive JWTs are never stored in `localStorage`.
- **Database (`Neon PostgreSQL`)**: SQLite is explicitly rejected by `app/config.py`. All users, profiles, career paths, versioned roadmaps, milestone progress, saved projects, and chat history persist in Neon PostgreSQL via SQLAlchemy 2.x + Psycopg 3 + Alembic.
- **Structured Gemini AI (`backend/app/services/gemini_service.py`)**: All Gemini calls happen strictly on the backend using `google-genai` with JSON schema output, safe JSON extraction, Pydantic validation, and automatic retry on malformed output.

---

## Project Structure

```text
CareerGuide/
├── .gitignore
├── README.md
├── backend/
│   ├── .env.example
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/001_initial_schema.py
│   ├── api/
│   │   └── index.py               # Vercel serverless entrypoint
│   ├── app/
│   │   ├── config.py              # Env loading & Neon URL normalization
│   │   ├── database.py            # SQLAlchemy 2.x engine & session factory
│   │   ├── main.py                # FastAPI app, CORS, security middleware
│   │   ├── models.py              # 7 PostgreSQL tables
│   │   ├── rate_limit.py          # Sliding-window rate limiter
│   │   ├── schemas.py             # Pydantic v2 API & Gemini JSON schemas
│   │   ├── security.py            # bcrypt, JWT, HttpOnly cookies, CSRF
│   │   ├── seed_careers.py        # 5 categories, 28 career paths
│   │   ├── routers/
│   │   │   ├── ai.py
│   │   │   ├── auth.py
│   │   │   ├── careers.py
│   │   │   ├── profile.py
│   │   │   ├── progress.py
│   │   │   ├── projects.py
│   │   │   ├── roadmaps.py
│   │   │   └── system.py
│   │   └── services/
│   │       └── gemini_service.py  # Dedicated Gemini integration
│   ├── main.py                    # Local Uvicorn entrypoint
│   ├── requirements.txt
│   ├── vercel.json
│   └── tests/
│       ├── conftest.py
│       ├── test_ai_and_roadmaps.py
│       ├── test_auth.py
│       ├── test_profile_and_careers.py
│       └── test_progress_and_projects.py
└── frontend/
    ├── config.js                  # Centralized backend API URL config
    ├── vercel.json
    ├── css/
    │   ├── tokens.css
    │   ├── landing.css
    │   └── app.css
    ├── js/
    │   ├── api.js                 # Centralized Fetch client + CSRF handling
    │   ├── ui.js                  # Workspace sidebar shell & toast helpers
    │   ├── landing.js
    │   ├── auth.js
    │   ├── onboarding.js
    │   ├── careers.js
    │   ├── generate.js
    │   ├── dashboard.js
    │   ├── roadmap.js
    │   ├── projects.js
    │   ├── progress.js
    │   ├── settings.js
    │   ├── compare.js
    │   └── assistant.js
    ├── index.html                 # Page 1: Landing Page
    ├── auth.html                  # Page 2: Authentication
    ├── onboarding.html            # Page 3: Multi-step Student Onboarding
    ├── careers.html               # Page 4: Career Explorer
    ├── generate.html              # Page 5: AI Roadmap Generation
    ├── dashboard.html             # Page 6: Personalized Dashboard
    ├── roadmap.html               # Page 7: Detailed Roadmap + AI Modifier
    ├── projects.html              # Page 8: Project Explorer
    ├── progress.html              # Page 9: Progress Tracker
    ├── settings.html              # Page 10: Profile & Settings
    ├── compare.html               # AI Career Comparison
    └── assistant.html             # AI Career Doubt Assistant
```

---

## Database Setup (Neon PostgreSQL)

1. Create a free project at [Neon](https://neon.tech).
2. Copy both connection strings from the Neon dashboard:
   - **Pooled connection string** (`ep-...-pooler...`) → set as `DATABASE_URL`
   - **Direct connection string** (`ep-...` without `-pooler`) → set as `DIRECT_DATABASE_URL` (recommended for Alembic migrations)
3. Run Alembic migrations from `backend/`:
   ```bash
   cd backend
   alembic upgrade head
   ```
   This creates all 7 tables: `users`, `student_profiles`, `career_paths`, `roadmaps`, `roadmap_progress`, `saved_projects`, and `chat_history`.

---

## Local Development Setup

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
Edit `backend/.env`:
- `DATABASE_URL`: your Neon pooled PostgreSQL URI (`postgresql://...?sslmode=require`)
- `DIRECT_DATABASE_URL`: your Neon direct PostgreSQL URI
- `GEMINI_API_KEY`: your Google AI Studio Gemini API key
- `JWT_SECRET_KEY`: a strong random string (at least 16+ characters, e.g. `python -c "import secrets; print(secrets.token_urlsafe(48))"`)
- `FRONTEND_ORIGIN=http://localhost:3000`
- `ENVIRONMENT=development`

Run migrations and start the local dev server:
```bash
alembic upgrade head
uvicorn main:app --reload --port 8000
```

### 2. Frontend
Serve `frontend/` on `http://localhost:3000` (using Python or Node):
```bash
cd frontend
python -m http.server 3000
```
`frontend/config.js` automatically resolves `http://localhost:8000` when running on `localhost` or `127.0.0.1`.

---

## REST API Endpoints

### System
- `GET /` — Service metadata
- `GET /health` — Live Neon PostgreSQL connectivity & Gemini configuration status

### Authentication
- `POST /api/auth/register` — Register user, set HttpOnly JWT cookie, return CSRF token
- `POST /api/auth/login` — Authenticate user, set HttpOnly JWT cookie, return CSRF token
- `POST /api/auth/logout` — Clear session cookie
- `GET /api/auth/me` — Verify active session and hydrate CSRF token
- `DELETE /api/auth/account` — Permanently delete user and all cascading records

### Student Profile & Careers
- `GET /api/profile` — Fetch student onboarding profile
- `POST /api/profile` — Create/update student onboarding profile
- `PUT /api/profile` — Update student profile
- `GET /api/careers` — List active career paths (supports `?category=` and `?search=`)
- `GET /api/careers/{career_id}` — Fetch single career path details

### Gemini AI Guidance
- `POST /api/ai/generate-roadmap` — Generate structured roadmap via Gemini and store in Neon
- `POST /api/ai/modify-roadmap` — Create a revised roadmap version while preserving prior versions
- `POST /api/ai/compare-careers` — Compare two career options personalized to student profile
- `POST /api/ai/chat` — Conversational career mentor using profile + active roadmap context
- `GET /api/ai/chat/history` — Retrieve persisted mentor chat messages
- `DELETE /api/ai/chat/history` — Clear mentor conversation history

### Roadmaps, Progress & Projects
- `GET /api/roadmaps` — List all saved roadmap versions for the user
- `GET /api/roadmaps/{roadmap_id}` — Fetch specific roadmap
- `POST /api/roadmaps/{roadmap_id}/activate` — Switch active roadmap version
- `DELETE /api/roadmaps/{roadmap_id}` — Delete a roadmap version
- `GET /api/progress` — Real calculated progress metrics, semester/skill breakdown, recent activity
- `POST /api/progress/complete` — Mark milestone complete/incomplete
- `PUT /api/progress/update` — Update milestone status
- `GET /api/projects` — List user's saved projects
- `POST /api/projects/save` — Save a project blueprint
- `PUT /api/projects/{project_id}/complete` — Mark saved project completed/in-progress
- `DELETE /api/projects/{project_id}` — Remove saved project

---

## Running Automated Backend Tests

Automated tests use `pytest` with mocked Gemini responses:
```bash
cd backend
python -m pytest -v
```
To run tests against a dedicated PostgreSQL test database instead of the ephemeral in-memory fixture, set `TEST_DATABASE_URL` before running `pytest`.

---

## Frontend Testing Checklist

Verify manually in a browser against the running backend:
- [ ] **Landing Page (`/`)**: Hero text, CTA links, expandable career categories, FAQ accordion, and responsive mobile layout.
- [ ] **Registration & Login (`/auth.html`)**: Password validation rules, duplicate email error handling, redirect to `/onboarding.html` for new users and `/dashboard.html` for onboarded users.
- [ ] **Student Onboarding (`/onboarding.html`)**: All 4 steps, Back/Next navigation retaining inputs, required validation on branch/year/goal/interests, saves to PostgreSQL and redirects to `/generate.html`.
- [ ] **Career Explorer (`/careers.html`)**: Search filter, category tabs across all 5 categories (28 careers), detail modal, and `Select Career` flow.
- [ ] **AI Roadmap Generation (`/generate.html`)**: Real loading status, error recovery if Gemini fails, redirects to `/roadmap.html` upon completion.
- [ ] **Dashboard (`/dashboard.html`)**: Accurate KPIs, Chart.js semester progress bar chart, recommended next milestone, priority skills, and recent activity.
- [ ] **Detailed Roadmap (`/roadmap.html`)**: Expandable semester accordions, interactive milestone checkboxes persisting across page reloads, version switcher, and `Modify with AI` modal creating `v2` while preserving `v1`.
- [ ] **Project Explorer (`/projects.html`)**: Search, difficulty/tech filters, detail modal with implementation steps, `Save Project`, and `Mark Completed`.
- [ ] **Progress Tracker (`/progress.html`)**: Live recalculation after toggling milestones or completing projects.
- [ ] **Compare Careers (`/compare.html`) & AI Mentor (`/assistant.html`)**: Personalized side-by-side comparison and persistent mentor chat history.
- [ ] **Profile & Settings (`/settings.html`)**: Profile updates, roadmap version management, and account deletion.

---

## Deploying to Vercel (Two Independent Projects)

### Project 2: Backend (`backend/`)
1. Push this repository to GitHub.
2. In Vercel, click **Add New → Project** and import your repository.
3. Set **Root Directory** to `backend`.
4. Add Environment Variables in Vercel Project Settings:
   - `DATABASE_URL` = your Neon **pooled** PostgreSQL URL
   - `DIRECT_DATABASE_URL` = your Neon **direct** PostgreSQL URL
   - `GEMINI_API_KEY` = your Google Gemini API key
   - `GEMINI_MODEL` = `gemini-3.5-flash-lite`
   - `JWT_SECRET_KEY` = a strong random secret (32+ chars)
   - `FRONTEND_ORIGIN` = `https://your-frontend-project.vercel.app`
   - `ENVIRONMENT` = `production`
5. Deploy! Note the deployed backend URL (e.g. `https://careerpath-ai-api.vercel.app`) and verify `/health` returns `"status": "healthy"`.
6. Run `alembic upgrade head` once from your terminal with `DATABASE_URL`/`DIRECT_DATABASE_URL` set so Neon tables exist before first traffic.

### Project 1: Frontend (`frontend/`)
1. Update `PRODUCTION_API_BASE_URL` in `frontend/config.js` to your deployed Backend Vercel URL (e.g. `https://careerpath-ai-api.vercel.app`), commit, and push.
2. In Vercel, click **Add New → Project** and import the same repository.
3. Set **Root Directory** to `frontend`.
4. Framework Preset: **Other** (static HTML/CSS/JS, no build command needed).
5. Deploy! Ensure `FRONTEND_ORIGIN` on the backend project matches this exact frontend `https://...vercel.app` URL (no trailing slash).

---

## GitHub Push Instructions

```bash
git init
git add .
git status   # Confirm no .env or local credential files are staged
git commit -m "Build CareerPath AI full-stack application"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```
