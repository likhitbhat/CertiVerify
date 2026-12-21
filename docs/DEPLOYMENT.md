# CertiVerify Production Deployment & Operations Guide

## 1. Environment Configuration
1. Copy `.env.example` to `.env` (never commit `.env`).
2. Set `ENVIRONMENT=production` and `DEBUG=false`.
3. Generate a strong cryptographic `SECRET_KEY` (>= 32 characters):
   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
4. Set `CORS_ORIGINS` to the exact HTTPS origin(s) serving the frontend (e.g., `https://verify.yourdomain.edu`). Wildcard `*` is rejected in production.
5. Set `COOKIE_SECURE=true` when serving over HTTPS.

## 2. Database Setup (PostgreSQL Recommended)
1. Provision a dedicated least-privilege PostgreSQL role (never use the `postgres` superuser in application runtime):
   ```sql
   CREATE ROLE certiverify_app WITH LOGIN PASSWORD 'STRONG_PASSWORD';
   CREATE DATABASE certiverify OWNER certiverify_app;
   REVOKE ALL ON SCHEMA public FROM PUBLIC;
   GRANT USAGE, CREATE ON SCHEMA public TO certiverify_app;
   ```
2. Run database migrations before starting the API:
   ```bash
   cd backend
   alembic upgrade head
   ```
3. Optional Row-Level Security (PostgreSQL):
   Because CertiVerify enforces tenant/user ownership (`verified_by_user_id`, `uploaded_by_user_id`, and `UserRole`) in the FastAPI dependency and service layer, SQLite works locally without RLS. In multi-tenant PostgreSQL deployments, you may additionally enable RLS on `uploaded_documents` and `verification_results` scoped to a session variable (`SET LOCAL app.current_user_id = ...`).

## 3. OCR Dependency (Tesseract OCR)
- Vector PDFs and QR codes work out of the box using PyMuPDF and OpenCV.
- For raster image certificates (`PNG`, `JPG`, `JPEG`) and scanned PDFs, install Tesseract OCR:
  - **Linux / Docker**: `apt-get install -y tesseract-ocr` (`TESSERACT_CMD=/usr/bin/tesseract`)
  - **Windows**: Install Tesseract OCR to `C:\Program Files\Tesseract-OCR\tesseract.exe` or set `TESSERACT_CMD` in `.env`.

## 4. Reverse Proxy & TLS
Terminate HTTPS in Nginx, Caddy, or a cloud load balancer in front of `frontend:3000` (which proxies `/api/*` to `backend:8000` via `BACKEND_INTERNAL_URL` so `HttpOnly` auth cookies stay same-origin). Do not expose uvicorn or SQLite directly to the public internet.

## 5. Backup & Recovery
- **PostgreSQL**: Schedule encrypted daily `pg_dump -Fc certiverify > backup_$(date +%F).dump` snapshots plus WAL archiving; verify restores regularly with `pg_restore`.
- **Uploaded Documents**: Back up the `uploads/` volume alongside database snapshots.
- **SQLite (dev only)**: Stop writes or use `sqlite3 certiverify.db ".backup 'certiverify_backup.db'"`.

## 6. Cloud Split Deployment: Render (Backend + PostgreSQL) & Vercel (Frontend)
1. **Backend on Render (Blueprint via `render.yaml`)**:
   - Create a Blueprint from `https://github.com/likhitbhat/CertiVerify` (uses `render.yaml`).
   - Provision `certiverify-db` (PostgreSQL) and `certiverify-api` (Docker web service using `backend/Dockerfile`).
   - Set `FRONTEND_BASE_URL` and `CORS_ORIGINS` to your production Vercel URL (`https://your-app.vercel.app`).
   - Wait until `https://<your-service>.onrender.com/health` returns `{"status":"online","database":"connected"}`.
   - **Initial Admin / Demo Seed (Render Free Tier without Shell):** In Render → `certiverify-api` → **Environment**, either:
     - Set `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` (recommended for real production) to create your admin login on startup, **or**
     - Set `AUTO_SEED_DEMO_DATA=true` temporarily to load starter institutions/certificates/demo accounts, then remove it or set `false` after first boot.
2. **Frontend on Vercel (`frontend/` root directory)**:
   - Set `BACKEND_INTERNAL_URL` to your Render service URL (`https://certiverify-api.onrender.com`) so Next.js proxies `/api/*` same-origin over HTTPS (preserving `HttpOnly` auth cookies).
   - Set `NEXT_PUBLIC_SITE_URL` to your production Vercel URL (`https://your-app.vercel.app`).
   - Trigger a production redeploy after updating `BACKEND_INTERNAL_URL` so `next.config.js` rewrites bake in the Render URL.
