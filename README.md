# Placement Portal V1

A local-first campus recruitment portal for the institute placement cell, companies, and students.

## Technology

- **Frontend:** React, Vite, Bootstrap 5
- **API:** Flask and Flask-JWT-Extended
- **Database:** SQLite, created and initialized by the application
- **Cache and jobs:** Redis, Flask-Caching, Celery, and Celery Beat
- **Email:** SMTP (MailHog is suitable for local demonstrations)

The frontend uses React with Vite's built-in JSX transform and Bootstrap 5.

## Local setup

Use Python 3.12+, Node.js, and Redis. In one terminal, start Redis:

```bash
redis-server
```

In a second terminal, install and start the Flask API. Database tables and the initial institute admin are created automatically at startup. Startup does not erase existing data.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd backend
python app.py
```

For a local demonstration, the default admin login is `admin@portal.com` / `admin123`. Set `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `JWT_SECRET_KEY` before first startup to use different credentials. With `APP_ENV=production`, startup fails unless `JWT_SECRET_KEY`, `ADMIN_PASSWORD`, `DATABASE_URL`, `REDIS_URL`, `FRONTEND_ORIGIN`, `EXPORT_FOLDER`, `RESUME_FOLDER`, `SMTP_HOST`, and `MAIL_FROM` are configured. `FRONTEND_ORIGINS` can list additional comma-separated trusted origins. Use persistent private storage for uploads/exports, a managed database and Redis, HTTPS, secret storage, and an authenticated SMTP provider before release. Production SMTP uses STARTTLS by default; `SMTP_USERNAME` and `SMTP_PASSWORD` enable authentication.

For local email delivery, run MailHog on port 1025 (web inbox at port 8025). SMTP settings can be overridden with `SMTP_HOST`, `SMTP_PORT`, and `MAIL_FROM`.

Run Celery worker and scheduler in separate terminals from `backend/`:

```bash
celery -A app:celery worker --loglevel=info
celery -A app:celery beat --loglevel=info
```

Start the React frontend in another terminal:

```bash
cd frontend
npm ci
npm run dev
```

The frontend uses `http://127.0.0.1:5000` by default. Set `VITE_API_URL` if the API runs elsewhere. `FRONTEND_ORIGIN` can be set when serving the frontend from a different origin.

## Roles and workflows

- **Institute admin:** sign in to review company registrations and placement drives, search student/company records, deactivate accounts, and review applications and totals. Admin accounts are provisioned by the server; there is no admin registration page.
- **Company:** register and wait for institute approval, create and edit drives awaiting review, close approved drives, manage applicant decisions individually or in bulk, schedule interviews, and export drive applicants as CSV.
- **Student:** register with academic details, browse and search approved drives, save opportunities, apply when eligible, withdraw applications, respond to offers, upload a PDF or Word resume, and track application history and status.
- **Institute admin:** manage company and student access, approve drives, search placement records, review analytics, and send announcements to students and companies.
- **Account recovery:** request a one-time, expiring password reset link; completing a reset revokes the account's existing JWT sessions.

## Scheduled and async jobs

- Daily at **09:00 Asia/Kolkata**, Celery closes expired drives and emails students about eligible drives with deadlines in the next 24 hours.
- On the **first day of each month at 08:00 Asia/Kolkata**, Celery emails the admin an HTML report for the previous month, including drives scheduled on their explicit event dates, student applicants, and students selected.
- Students can request an asynchronous CSV of their application history. The dashboard polls for completion, then allows a protected download; the job also emails an alert when the file is ready.

## Data and API

The schema is defined in `backend/application/models.py`. Additive SQLite column updates run automatically for existing local databases. The `Notification`, `SavedDrive`, and `PasswordResetToken` tables are additive and created by the existing `db.create_all()` startup path. The API contract is documented in [`openapi.yaml`](openapi.yaml).

The backend creates the initial admin account but does not seed fake student, company, or drive records. Register demo student/company accounts through the portal. A company must be approved by the admin before it can create drives, and drives must be approved before students can apply.

## Frontend architecture and routes

The React frontend uses lazy-loaded React Router pages and role-protected routes. Existing login, registration, student, company, administrator, and landing workflows remain in place. `/dashboard` selects the correct dashboard after sign-in. Direct route navigation is supported by the frontend host's `index.html` fallback.

| Route | Access | Page |
|---|---|---|
| `/` | Public | Landing page |
| `/login`, `/register` | Public | Authentication |
| `/dashboard` | Signed in | Role-selected dashboard |
| `/student` | Student | Student dashboard |
| `/student/jobs`, `/student/jobs/:driveId` | Student | Drive listings and details |
| `/student/applications` | Student | Application tracking |
| `/student/profile`, `/student/resume`, `/student/reports` | Student | Profile, resume, and report pages |
| `/company` | Company | Recruiter overview |
| `/company/profile`, `/company/drives`, `/company/drives/new` | Company | Company management and drive listings/creation |
| `/company/drives/:driveId/applicants` | Company | Drive applicant review and status workflow |
| `/admin` | Administrator | Placement overview |
| `/admin/companies`, `/admin/students`, `/admin/drives`, `/admin/applications` | Administrator | Company management, user management, drive approvals, and application tracking |
| `/ats` | Public | Resume and job description analysis |
| `/analytics` | Public | Aggregate placement analytics |
| `/analytics/student`, `/analytics/company`, `/analytics/admin` | Matching role | Role-specific analytics |
| `/notifications` | Signed in | User-scoped placement updates and report notices |
| `/settings` | Signed in | Theme and signed-in account preferences |

The source is organized by application routes, layouts, reusable UI and chart components, feature modules, hooks, API services, and shared utilities:

```text
frontend/src/
  app/                 route composition
  layouts/             shared portal shell and navigation
  routes/              role guards and dashboard selection
  components/ui/        shared form, status, loading, and metric components
  components/charts/    reusable Chart.js visualizations
  features/             auth, landing, student, company, admin, analytics
  pages/                ATS and public analytics pages
  services/             feature API calls
  shared/               Axios client and API helpers
  hooks/                session-adjacent UI hooks, theme, network, PWA update
  utils/                date, eligibility, and display helpers
```

The frontend uses React, React DOM, React Router, Axios, Bootstrap CSS, Chart.js, and `react-chartjs-2`. Bootstrap CSS is bundled locally; set `VITE_API_URL` in the frontend environment when the Flask API is not at `http://127.0.0.1:5000`, for example:

```bash
# frontend/.env.local
VITE_API_URL=http://127.0.0.1:5000
```

Run the lightweight frontend policy and eligibility tests with `npm test`. Run the isolated backend API and logic tests from the repository root with `python3 -m pytest backend/tests -q`. Install the Playwright browsers once with `npx playwright install chromium firefox webkit`, then run browser workflows with `npm run test:e2e -- --workers=1` (Chromium, Firefox, and WebKit). The serialized run avoids distorting the synthetic interaction timing check through browser-worker contention. The suite also checks all 34 public/authenticated routes at five viewport widths, with screenshots in `output/responsive/`. A production frontend build uses `npm run build` after `npm ci`.

The optional `@live` browser workflow uses an actual Flask API, an isolated Redis instance, a Celery worker, and MailHog. Start those services with temporary databases and storage, point `VITE_API_URL` at the API, and run `LIVE_API_E2E=1 npm run test:e2e -- --project=chromium --grep @live --workers=1` from `frontend/`. It exercises company registration and approval, drive creation/edit/approval, student registration/profile/resume upload, save/apply/duplicate protection, shortlist/interview/offer, notifications, async CSV export/download, and captured SMTP delivery.

## ATS screener and analytics

- `POST /api/ats/score` accepts JSON `resume`, `job_description`, and optional `preferences`, and returns a transparent exact keyword overlap score with matched, missing, and total keywords.
- `GET /notifications` returns at most 100 notices for the signed-in account with an unread count. `POST /notifications/<id>/read` marks one owned notice read; `POST /notifications/read-all` marks the current user's notices read. Users cannot read or modify another account's notices.
- Admin directory `GET /admin/companies`, `/admin/students`, `/admin/drives`, and `/admin/applications` accept `page` (default 1), `per_page` (default 25, maximum 100), and `q` (maximum 100 characters). Paginated requests return `{items, total, page, per_page, pages}`. Requests without pagination/search parameters keep the legacy array response for backward compatibility. Search and pagination are applied in SQL before serialization.
- `POST /api/ats/analyze` accepts multipart `resume` (PDF or DOCX), `job_description`, and optional `preferences`. It extracts text in memory, then reports detected contact fields, skills, education and experience sections, section completeness, missing terms, and recommendations. Resume uploads for the existing profile workflow still accept PDF, DOC, or DOCX.
- Image-only/scanned PDF pages are read with local Tesseract OCR when installed. OCR is limited to 10 scanned pages per file, with a 15-second timeout per page. Install Tesseract and English language data on the API host (`brew install tesseract` on macOS, or `sudo apt install tesseract-ocr tesseract-ocr-eng` on Debian/Ubuntu). Pillow and pypdfium2 render pages in memory. If Tesseract is unavailable, text-based PDF and DOCX analysis still works; scanned pages return a clear error. OCR text and uploaded bytes are not written to disk or logs.
- The file analysis compatibility estimate is **70% job keyword overlap + 30% presence of contact, skills, education, and experience sections**. Section parsing and the built-in skill dictionary use heuristics; they can miss valid content. This is an editing aid and does not predict recruitment outcomes. The ATS endpoints return `Cache-Control: private, no-store` and do not persist or log submitted resume text.
- `GET /api/public/stats` returns counts, six-month application and selection trends, status totals, top approved company names, and drive preference terms. The response includes aggregate counts and public company names, not student/account identifiers. The status totals include only V1 application statuses; the unique placement count counts distinct students currently marked selected.
- Public statistics are calculated from V1's `Student`, `Company`, `Drive`, and `Application` models. Drives are counted when approved, closed, or expired; average CTC is derived from those drive rows and shown in LPA. “In-demand skills” are comma/semicolon/newline-separated drive preference terms, not an NLP skills taxonomy.
- Authenticated `GET /analytics/student`, `/analytics/company`, and `/analytics/admin` endpoints return role-scoped figures and accept optional ISO date parameters `start=YYYY-MM-DD` and `end=YYYY-MM-DD`. Student and company application metrics use application submission dates. Admin salary and placement metrics use selected applications updated in the range, while eligibility uses current active students and current approved drives. Salary summaries are in LPA.

## Security and privacy notes

The existing JWT session behavior and server-side role checks remain in use. Profile resume uploads are size-limited and checked against file signatures/containers before saving with a generated filename. File ATS analysis is processed in memory with PDF page and DOCX archive size limits. API responses use private, no-store cache headers; the PWA does not cache API calls, JSON responses, or user data. Standard MIME-sniffing, frame, referrer, and permissions policy headers are set by Flask. Production still requires a secure HTTPS deployment, an appropriately strong `JWT_SECRET_KEY`, and reviewed infrastructure-level controls; this repository change alone is not a production security certification.

## Progressive web app

The frontend includes `frontend/public/manifest.webmanifest`, 192px and 512px icons, a production service worker, and an offline fallback document. It caches the application shell, same-origin build assets, and static styles/fonts; API calls, JSON responses, authenticated responses, and tokens are excluded. Service worker updates wait until the user chooses **Reload to update**, avoiding an automatic reload during an active session. The shell is available offline, but server-backed data and submissions require a connection; offline submissions are never presented as successful. Configure the hosting server to use an `index.html` fallback for frontend routes.

## Verification and known limits

Backend tests use an isolated in-memory SQLite database and do not start the application against its local database. Final verification on 2026-11-26: 36 backend tests passed and the optional Tesseract OCR test skipped; all 6 frontend tests passed; the serialized Playwright suite passed 17 tests with 13 expected skips, including cross-browser role/public workflows and the Chromium route matrix. The opt-in live-service browser workflow also passed against isolated Flask, Redis/Celery, and MailHog services, including company profile edits, announcements, role analytics, and drive closure. The Vite production build completed; `openapi.yaml` parsed as valid YAML with 44 paths; and npm audit reported zero vulnerabilities. Axe reported zero WCAG A/AA violations across 34 routes in the checked light/dark themes. A synthetic theme-toggle Event Timing sample previously measured 88ms; the latest run produced no entry above Chromium's reporting threshold, and neither result is field INP. The final two Lighthouse runs scored 98 Performance and 100 Accessibility, Best Practices, and SEO, with LCP 2.288–2.290s and CLS 0.0098. Celery Beat tasks are registered for 09:00 daily and 08:00 on the first day monthly in `Asia/Kolkata`; transient SMTP retry behavior is tested with simulated connection failures. Vite emits non-fatal React Router `use client` directive warnings during bundling, and the local Python test environment uses the deprecated PyPDF2 fallback because pypdf has not yet been installed there. Student, company, administrator, notification, and settings pages use protected route components while reusing the existing V1 workflows and API endpoints. Notifications are generated from real placement events and admin announcements; settings currently cover the locally stored theme and signed-in account summary. Admin directory routes support bounded SQL pagination and search while preserving their legacy array responses for older clients. OCR requires Tesseract on the API host and the test skips when it is unavailable. Production configuration fails closed on missing environment settings, constrains CORS to configured origins, and enables SMTP STARTTLS by default. Manual assistive-technology review, field INP, broader live negative-path coverage, actual wall-clock Beat dispatch, and deployment validation remain; see [`TEST_REPORT.md`](TEST_REPORT.md) for details.
