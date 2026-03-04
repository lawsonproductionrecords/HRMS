# 🏢 HRMS — Vercel + Supabase Deployment Guide

Full-stack HR Management System:
- **Frontend**: Next.js 14 (App Router) → Vercel
- **Backend**: FastAPI (Python) → Vercel Serverless Functions
- **Database**: Supabase (PostgreSQL + Auth + Storage)

---

## 📁 Repository Structure

```
hrms/                        ← GitHub repo root
├── vercel.json              ← Routes /api/* → Python, /* → Next.js
├── api/                     ← FastAPI backend (Vercel Python function)
│   ├── index.py             ← Vercel entrypoint (Mangum handler)
│   ├── app.py               ← FastAPI app factory
│   ├── requirements.txt     ← Python dependencies
│   ├── core/                ← Config, DB, Auth
│   ├── models/              ← SQLAlchemy ORM models
│   └── routers/             ← Route handlers (one per module)
├── frontend/                ← Next.js app
│   ├── next.config.js       ← Dev proxy + image config
│   ├── src/
│   │   ├── middleware.ts    ← Auth guard (redirects to /login)
│   │   ├── app/             ← App Router pages
│   │   └── lib/api.ts       ← Typed API client
└── supabase/
    ├── migrations/          ← Run in Supabase SQL editor
    └── seed/                ← Initial data
```

---

## 🚀 Deploy to Vercel via GitHub

### Step 1 — Push to GitHub
```bash
git init
git add .
git commit -m "Initial HRMS"
git remote add origin https://github.com/YOUR_USERNAME/hrms.git
git push -u origin main
```

### Step 2 — Supabase Setup
1. Create a project at [supabase.com](https://supabase.com)
2. Go to **SQL Editor** → run `supabase/migrations/001_initial_schema.sql`
3. Then run `supabase/seed/001_seed.sql`
4. Go to **Settings → API** → copy:
   - Project URL
   - `anon` public key
   - `service_role` key (use as `SUPABASE_KEY` in backend)
5. Go to **Settings → API → JWT Settings** → copy JWT Secret

### Step 3 — Vercel Setup
1. Go to [vercel.com](https://vercel.com) → **New Project** → Import your GitHub repo
2. Vercel auto-detects the `vercel.json` config
3. Set **Root Directory** to `.` (repo root)
4. Add these **Environment Variables** in Vercel dashboard:

| Variable | Value | Where |
|---|---|---|
| `SUPABASE_URL` | `https://xxx.supabase.co` | Backend + Frontend |
| `SUPABASE_KEY` | service_role key | Backend only |
| `SUPABASE_JWT_SECRET` | JWT secret from Supabase | Backend only |
| `DATABASE_URL` | Supabase pooler URL (port 6543) | Backend only |
| `NEXT_PUBLIC_SUPABASE_URL` | `https://xxx.supabase.co` | Frontend only |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | anon key | Frontend only |
| `RESEND_API_KEY` | From resend.com (optional) | Backend only |

5. Click **Deploy** ✅

### Step 4 — Link Users to Employees
After deploying, create a user in Supabase Auth (Dashboard → Auth → Users), then run:
```sql
UPDATE employees SET user_id = 'supabase-auth-uuid-here'
WHERE employee_number = 'EMP001';
```

---

## 💻 Local Development

### Backend
```bash
cd api
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your Supabase credentials
uvicorn api.app:create_app --factory --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
cp .env.local.example .env.local  # fill in credentials
npm run dev   # proxies /api/* → localhost:8000 automatically
```

---

## 🔐 How Auth Works

```
User → Supabase Login → JWT issued
     → Frontend stores JWT in cookie (via @supabase/ssr)
     → Next.js middleware checks JWT on every page load
     → API calls send JWT as Authorization: Bearer <token>
     → FastAPI verifies JWT signature using SUPABASE_JWT_SECRET
     → Employee record looked up by user_id (Supabase UID)
     → Role-based access enforced per endpoint
```

---

## 🧩 Modules & API Endpoints

| Module | Prefix | Key Endpoints |
|---|---|---|
| Employees | `/api/v1/employees` | CRUD, org chart, direct reports |
| Attendance | `/api/v1/attendance` | Checkin/out, monthly view, summary |
| Leave | `/api/v1/leaves` | Types, balance, apply, approve |
| Payroll | `/api/v1/payroll` | Generate slip, view slips, structures |
| Recruitment | `/api/v1/recruitment` | Jobs, applicants, interviews, offers |
| Performance | `/api/v1/performance` | Cycles, appraisals, goals, feedback |
| Expenses | `/api/v1/expenses` | Submit, approve, expense types |
| Training | `/api/v1/training` | Programs, events, enroll, results |

**API docs** (dev only): `http://localhost:8000/api/docs`

---

## ⚠️ Vercel Serverless Limits

| Limit | Free | Pro |
|---|---|---|
| Function timeout | 10s | 60s |
| Function size | 50MB | 250MB |
| Executions/month | 100k | Unlimited |

> Payroll batch processing (many employees) should be done in smaller batches to stay under the timeout. For bulk jobs, consider Supabase Edge Functions or a cron job via Vercel Cron.

---

## 🌍 Adding Your Custom Domain
1. Vercel Dashboard → Project → Settings → Domains
2. Add your domain (e.g. `hr.yourcompany.com`)
3. Add the CNAME record Vercel shows you to your DNS provider
4. Update `allow_origins` in `api/app.py` to include your domain
