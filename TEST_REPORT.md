# Placement Portal engineering and QA report

**Audit date:** 2026-11-27  
**Branch:** `codex/placement-portal-hardening`  
**Verdict:** **Not production-ready.** Core workflows have regression coverage across Chromium, Firefox, and WebKit. The public/student/company/admin route matrix passes six-width overflow checks, visible keyboard-focus checks, and automated WCAG A/AA audits in light and dark themes; the sweep found no page or console errors. Two repeat Lighthouse runs scored 98/100/100/100 in the standard categories and measured LCP 2.288–2.290s, CLS 0.0098, and TBT 0ms. A prior synthetic Chromium Event Timing sample measured 88ms; the latest fast interaction emitted no entry above the browser reporting threshold, so there is no fresh numeric sample and neither value is field INP. A full real-service browser workflow now passes against isolated Flask, Redis/Celery, SQLite, and MailHog. Production startup checks and secure SMTP defaults have automated tests. A focused manual keyboard and VoiceOver review covers the public landing/authentication/registration flows and representative signed-in student, company, and admin workflows. Field INP, full negative-path coverage, and deployment verification remain outstanding. An earlier pre-optimization run had an unattributed main-thread stall and scored Performance 71.

## Summary

The repository is a React/Vite frontend with a Flask/JWT/SQLAlchemy API, SQLite data, Redis cache and Celery jobs, and SMTP email. The roles are `student`, `company` (recruiter), and `admin` (placement office). Admin accounts are provisioned by the backend; students and companies register through the portal.

Added protected password recovery, saved drives, student application withdrawal and offer responses, recruiter draft edits and drive closing, recruiter bulk shortlist/reject and applicant CSV export, and admin broadcast announcements. Added workflow/API regression coverage, cross-browser Playwright coverage, OpenAPI documentation, and security/race guards. Fixed the public landing page's mobile overflow and icon 404. The applying endpoint now accepts POST only.

Automated results on the current branch:

- Backend: **36 passed, 1 skipped**. Skip is the optional Tesseract OCR test.
- Frontend unit tests: **6 passed**.
- Browser tests: **26 passed, 13 skipped** in the serialized full suite. Seven role/public interaction workflows passed across Chromium, Firefox, and WebKit; the route matrix and synthetic timing check run in Chromium only. The opt-in real-service flow passes separately.
- Production build: passed; route-level chunks are emitted.
- OpenAPI document: parses as valid YAML (44 paths).
- Lighthouse after the stylesheet change: two repeated runs scored Performance **98**, Accessibility/Best Practices/SEO **100**, with LCP **2.288–2.290s**, CLS **0.0098**, and TBT **0ms**. A single synthetic Event Timing interaction measured **88ms** in an isolated-worker suite run; it is not a field INP measurement. Before the stylesheet change, repeated LCP measured 2.484–2.526s and an earlier run scored Performance 71 due to a 1.87s unattributed task.

## Stack and system inventory

| Area | Implementation |
|---|---|
| Frontend | React 19, Vite 7, React Router 7, Axios, Bootstrap 5, Chart.js |
| API and persistence | Flask, Flask-JWT-Extended, Flask-SQLAlchemy, SQLite |
| Cache and jobs | Redis, Flask-Caching, Celery, Celery Beat |
| Email | Configurable SMTP; MailHog is documented for local use |
| Main records | User, Student, Company, Drive, Application, SavedDrive, ExportJob, PasswordResetToken, Notification |
| Roles | Student, company/recruiter, admin/placement office |
| Local commands | Setup and service commands are in `README.md`; initial admin is configured via environment with local demo defaults documented there |

## Feature matrix

“Verified” means an automated test exercised that workflow. “Partial” means only part of the path was tested, or code was inspected without a full integration run.

| Feature | Role | Route / API | Status and evidence |
|---|---|---|---|
| Landing, navigation, responsive shell | Public | `/` | All 6 public routes verified at 360, 768, 1024, 1440, 1920px in Chromium; no horizontal overflow, browser page errors, or console errors. |
| Login and role access | All | `/login`, `POST /login`, `GET /whoami` | API tests verify login and role boundaries; browser tests verify unauthorized redirect. Browser tests stub auth/API responses. |
| Registration | Student, company | `/register`, `POST /student/register`, `POST /company/register` | Student validation and duplicate handling are API tested. Real-service browser flow creates both accounts, logs in, and approves the company in the admin UI. |
| Logout and session expiry | All | Auth context/JWT | Code inspected; password reset revokes existing JWTs and is API tested. Natural JWT expiry across a browser session is not tested. |
| Password reset | All | `POST /password-reset/request`, `/password-reset/confirm` | Verified: neutral unknown-account response, one-time token, password change, prior-session revocation. SMTP delivery itself is mocked. |
| Student profile | Student | `/student/profile`, `POST /student/update` | API test covers profile update and invalid CGPA; real-service browser flow edits and saves the profile. |
| Resume upload/download | Student, company | `/student/resume`, `/company/drive/{drive}/resume/{student}` | API tests cover valid DOCX, wrong type, oversized upload, applicant download, and cross-company denial using isolated temporary storage. Real-service browser flow uploads a valid DOCX and recruiter downloads it. |
| Discover/search/filter/sort/load-more drives | Student | `/student/jobs`, `GET /student/drives`, `GET /student/drive/{id}` | Real-service browser flow browses the approved drive and saves/applies. API test verifies a branch-ineligible student cannot apply. Search, eligibility filters, sorting, and load-more are implemented; the full filter/sort matrix is not covered. |
| Saved drives | Student | `GET /student/saved`, `POST/DELETE /student/saved/{drive_id}` | API lifecycle and browser save/list/remove interactions verified. |
| Apply, duplicate prevention, tracking | Student | `POST /student/drive/apply`, `GET /student/applications` | API tests cover apply, duplicate 409, and GET not mutating; browser tests cover apply/history flow with mocked requests. |
| Withdraw and offer response | Student | `/student/applications/{drive_id}/withdraw`, `/offer` | API tests cover valid and repeated transitions; browser test covers withdraw and accept. Decline is covered at API level through response/state validation but not browser UI. |
| Student CSV report | Student | `/student/report`, `/student/report/status/{id}`, `/student/report/{id}` | API queue/status/download flow and another student's job access are tested. Real-service browser flow requests and downloads a worker-generated CSV and confirms its completion email in MailHog. |
| Company profile and drive creation | Company | `/company/profile`, `/company/new_drive`, `/company/update` | Real-service browser flow creates the company, edits HR profile details, and submits a drive; API tests reject an unsafe website value. |
| Edit pending drive and close approved drive | Company | `PATCH /company/drives/{id}`, `POST /company/drives/{id}/close` | API tests cover owner/status restrictions and successful edit/close. Real-service browser flow creates/edits a pending drive and closes the approved drive after hiring. |
| Applicant review/status/interview/offer | Company | `/company/drive/applicant`, `/company/drive/applicant/update` | API hiring workflow verifies shortlist, future interview, and offer. Real-service browser flow shortlists, schedules, sends an offer, then accepts it as a student. |
| Bulk shortlist/reject and CSV export | Company | `/company/drives/{id}/applicants/bulk`, `/export` | API tests cover success, invalid/duplicate/missing IDs, state constraints, and cross-company access. Mocked browser tests cover CSV export; real-service browser flow exercises bulk shortlist, scheduling, resume download, and offer. |
| Company approval/deactivation | Admin | `/admin/companies`, approve/reject/block routes | Real-service browser flow approves a company. API tests exercise reject, block, restore, and enforcement of inactive access. |
| Student management | Admin | `/admin/students`, `/admin/flag_student/{id}` | UI supports search and deactivate/reactivate; complete browser/API lifecycle not covered. |
| Drive approval/criteria | Admin | `/admin/drives`, `/admin/verify_drive/{id}` | API workflow verifies drive approval. Changing criteria is handled through pending-drive edits; admin criteria editing is not a separate feature. |
| Announcements | Admin → students/company users | `POST /admin/announcements` | API validates admin-only access and input. Real-service browser flow sends an announcement and verifies it in the student's notification list. |
| Notifications | All authenticated users | `/notifications`, read/read-all routes | Announcement/application notifications, own-notice read, and cross-user read denial are API tested; real-service browser flow reads the offer notice. |
| Analytics | Public and roles | `/analytics`, `/analytics/{student,company,admin}`, `/api/public/stats` | Real-service workflow fetches public, student, company, and admin analytics; browser route sweeps exercise empty chart states, labels, and responsive layouts with mock payloads. Full populated analytics data assertions remain partial. |
| ATS screening | Public | `/ats`, `/api/ats/score`, `/api/ats/analyze` | Scoring, DOCX parsing, upload validation tested. OCR test is skipped when local Tesseract is unavailable. |
| Admin directories: search/pagination | Admin | `/admin/{companies,students,drives,applications}` | SQL pagination helpers have tests; some admin browser routes are mocked. Exhaustive search and page-boundary tests remain partial. |
| Scheduled reminders/monthly email | Background services | Celery `deadline`, `admin_report` | Task bodies were exercised synchronously with mocked mail; broker-backed student export completed with isolated Redis and MailHog. Beat cron fields/timezone are asserted in tests: daily 09:00 and monthly day 1 at 08:00 in `Asia/Kolkata`. Transient SMTP retry behavior is tested with simulated connection failures; actual wall-clock Beat dispatch remains unverified. |
| PWA/offline shell | Public | manifest/service worker | Source inspected. Offline cache behavior and install/update prompt were not browser-tested. |

## Changes and defect log

| Severity | Finding or requested workflow | Root cause | Change and verification | Commit |
|---|---|---|---|---|
| Medium | Landing overflowed by 7px at 360px | Bootstrap row gutters exceeded the mobile shell padding | Adjusted mobile hero row gutters; verified five widths and refreshed screenshots | Not committed |
| Low | Browser requested missing `/favicon.ico` | Existing app icon was not linked from the HTML head | Linked the existing 192px icon; landing smoke had no app console error after the change | Not committed |
| Medium | `GET /student/drive/apply` could create an application | Apply handler accepted a read method | Restricted apply to POST; API test confirms GET cannot create an application | Not committed |
| High | Password recovery and session revocation missing | No reset-token lifecycle or versioned JWT session invalidation | Added expiring, one-time hashed reset tokens, rate limits, reset forms, and session version checks; API tests pass | Not committed |
| Medium | Students could not save/withdraw/respond to offers | Missing relationship and transitions/routes/UI | Added saved-drive records, withdraw and accept/decline endpoints and student UI; API/browser workflow tests pass | Not committed |
| Medium | Recruiters could not correct pending drives or close a drive | No owner-scoped edit/close APIs | Added validated owner-scoped PATCH/close endpoints and screens; API tests pass | Not committed |
| Medium | Recruiters lacked multi-applicant action and export | Applicant workflow only exposed individual updates | Added atomic validated bulk shortlist/reject route, CSV injection-safe export, selection controls and download; API/browser tests pass | Not committed |
| Medium | Admin lacked broadcast updates | No announcement UI/API model flow | Added role-protected announcement route and per-user notification broadcast; API/browser tests pass | Not committed |
| Medium | Applying could race on duplicate submissions | Duplicate check alone is not sufficient under concurrent requests | Database composite key remains the final guard; integrity errors map to 409; duplicate API test passes | Not committed |
| Medium | Landing copy/brand/footer text failed WCAG contrast check | Muted foreground colors were too light against the cool gray page background | Darkened affected colors; Lighthouse and repeated route axe audits pass. Added accessible names to analytics chart canvases found by axe. | Not committed |
| Low | Local Lighthouse treated `robots.txt` as the SPA HTML document | Static robots directives were absent, so the history fallback returned `index.html` | Added a `robots.txt` that permits public crawling and excludes signed-in areas; Lighthouse SEO is now 100 | Not committed |
| Low | Mail transport had not been exercised | Prior task tests mocked email delivery | Sent a test email through the real SMTP function into a local MailHog inbox and verified its subject and recipient via the MailHog API | Not committed |
| Low | Backend tests emitted 158 ORM and naive-UTC deprecation warnings | Legacy `Query.get()` lookups and `datetime.utcnow()` calls | Replaced with `Session.get()` and timezone-aware UTC clock values while preserving naive database timestamps; backend suite now passes with zero warnings | Not committed |
| High | Flask CLI served a proxy bound to an app context, causing CORS preflight failures | Wildcard route import replaced the Flask app variable with the route module's `current_app` proxy | Import the route module without rebinding `app`; factory contexts no longer leak. Verified by successful real-service browser preflights and end-to-end workflow. | Not committed |
| Medium | Placement status email failures were not retried by Celery | `application_update` had no transient SMTP retry policy | Added exponential-backoff retries with three attempts for network/SMTP failures; unit test simulates two transient failures and confirms the third succeeds. | Not committed |

**Commit note:** No commits were made. The checkout already contained extensive user changes, including a React migration, backend changes, and a modified local SQLite database. The working branch is in place, but creating narrow commits safely would require separating this task's hunks from the pre-existing dirty work. Nothing was staged or committed.

## UI and responsive evidence

The existing React UI was extended with an editorial card grid for drive discovery, saved-drive actions, application-state controls, sorting/load-more, related opportunities, recruiter bulk actions, admin announcement form, mobile quick navigation, a route error boundary, shared color/spacing/radius/shadow tokens, dark-theme support, reduced-motion handling, visible loading/error/empty states, and route-level lazy chunks. Bootstrap 5.3.3 is now bundled locally, and the unused Bootstrap Icons CDN stylesheet was removed. Data-dense recruiter/admin screens remain tables and directory rows.

All 34 public and authenticated routes were checked at 360, 768, 1024, 1440, and 1920px. The matrix asserts no horizontal overflow, a visible focus indicator after Tab, zero page/console errors, and automated axe checks at 360px and 1440px in light mode plus 360px in dark mode. Chromium screenshots for all 170 route/width pairs are saved under [`output/responsive/`](output/responsive/). Discovery cards include a generated campus/career cover image, company initials, key-fact chips, saved actions, filters, load-more, related roles, mobile navigation, dark mode, and reduced-motion behavior. The cover is decorative rather than company-specific branding; there is no company logo upload. A before-image comparison is unavailable because no baseline screenshots were captured from this automated workflow.

| Width | Screenshot |
|---:|---|
| 360px | [`output/placement-landing-360.png`](output/placement-landing-360.png) |
| 768px | [`output/placement-landing-768.png`](output/placement-landing-768.png) |
| 1024px | [`output/placement-landing-1024.png`](output/placement-landing-1024.png) |
| 1440px | [`output/placement-landing-1440.png`](output/placement-landing-1440.png) |
| 1920px | [`output/placement-landing-1920.png`](output/placement-landing-1920.png) |

Earlier representative screenshots remain available below; the complete refreshed route screenshots are in `output/responsive/`.

| Screen | 360px | 768px | 1024px | 1440px | 1920px |
|---|---|---|---|---|---|
| Student jobs | [View](output/placement-student-jobs-360.png) | [View](output/placement-student-jobs-768.png) | [View](output/placement-student-jobs-1024.png) | [View](output/placement-student-jobs-1440.png) | [View](output/placement-student-jobs-1920.png) |
| Recruiter applicants | [View](output/placement-company-applicants-360.png) | [View](output/placement-company-applicants-768.png) | [View](output/placement-company-applicants-1024.png) | [View](output/placement-company-applicants-1440.png) | [View](output/placement-company-applicants-1920.png) |
| Admin companies | [View](output/placement-admin-companies-360.png) | [View](output/placement-admin-companies-768.png) | [View](output/placement-admin-companies-1024.png) | [View](output/placement-admin-companies-1440.png) | [View](output/placement-admin-companies-1920.png) |

There is no before screenshot set from the same automated workflow, so visual before/after comparisons and image-level quality scoring are unavailable.

## Performance and accessibility

| Measurement | Result |
|---|---|
| Production frontend build | Passed with non-fatal React Router `use client` directive warnings |
| Main entry chunk | JavaScript 312.59 kB raw / 101.67 kB gzip; combined local CSS 257.56 kB raw / 37.10 kB gzip |
| Largest lazy chunk | Analytics/chart chunk: 176.13 kB raw / 61.41 kB gzip |
| Route splitting | Present; student, company, admin, analytics, ATS, settings, and notifications emit separate chunks |
| Lighthouse standard categories | Latest production-preview runs after bundling Bootstrap locally: Performance 98, Accessibility/Best Practices/SEO 100. Earlier results before this change were 97/96 and an outlier at Performance 71 due to a 1.87s unattributed task. |
| Additional Lighthouse category | Agentic Browsing reports 50 in Lighthouse 13.6; it checks extra agent discovery formats and conformance beyond the four standard categories. Its scoring model is separate from the weighted 0–100 categories ([Chrome scoring details](https://developer.chrome.com/docs/lighthouse/agentic-browsing/scoring)). |
| LCP / CLS | Latest repeat runs measured 2.288–2.290s / 0.0098. Both meet `<2.5s` and `<0.1` lab targets. |
| Interaction timing | Single synthetic theme-toggle interaction: **88ms** worst Event Timing duration. This lab sample is not field INP and does not establish real-user `<200ms` compliance. |
| WCAG 2.2 AA | Axe found zero violations on 34 public/authenticated routes in light mode at 360 and 1440px and dark mode at 360px; visible focus and no page/console errors are asserted per route. Manual macOS VoiceOver and keyboard review was performed in Chrome on the public landing, sign-in, both registration variants, student dashboard/profile, company dashboard/profile/edit form, and admin overview/company management. Keyboard traversal reached form controls and actions in order with a visible focus indicator; blank sign-in validation returned focus to the required email field and student registration focused the missing required CGPA field. With VoiceOver enabled, the accessibility tree exposed the main navigation landmarks, heading levels, named links and buttons, labeled fields, definition lists, and student application table headers. The temporary student and company test accounts were created and signed out in an isolated `/tmp` SQLite database; the student, admin, and company workflows were exercised without real user data or external submissions. VoiceOver’s caption panel did not appear in the automation capture, so spoken wording could not be independently verified. This was a focused role-based pass, not a route-by-route review of spoken output on all 34 routes. |

Because there is no captured pre-change Lighthouse/bundle baseline, a like-for-like before/after performance comparison is not available. Both final runs met the Lighthouse >=90 target for the four standard categories.

## Verification record

| Check | Result |
| Backend suite | `36 passed, 1 skipped` with `.venv/bin/python -m pytest backend/tests -q --tb=no`; includes production startup/CORS/SMTP, Redis URL parsing, retry behavior, schedule registration, company access, eligibility rules, and offer decline. |
| Frontend unit tests | `6 passed` with `npm test` |
| Browser workflows | `26 passed, 13 skipped` with `npm run test:e2e -- --workers=1`; seven role/public interaction workflows pass in Chromium, Firefox, and WebKit. Four responsive route sweeps plus the synthetic interaction check run in Chromium. The opt-in `@live` workflow passes in Chromium against real isolated API/worker/SMTP services, covering account registration, approvals, profile edit, drive edit/close, resume, hiring, announcement, analytics, CSV download, and SMTP capture. |
| Firefox runtime | Playwright's Firefox process initially could not locate its profile on this macOS host. Giving the Firefox project a private `CFFIXED_USER_HOME` resolved it; the default all-browser command now passes. |
| Production build | `npm run build` passed; Vite emits non-fatal `use client` warnings |
| OpenAPI | Parsed successfully with PyYAML: 44 paths |
| Lighthouse artifact | [`output/lighthouse-post-bundle-a.json`](output/lighthouse-post-bundle-a.json) and [`output/lighthouse-post-bundle-b.json`](output/lighthouse-post-bundle-b.json) preserve the final repeated Vite production-preview runs; these are lab results, not field-user telemetry |
| SMTP capture | Real-service browser flow confirmed the export completion email through MailHog's API; production SMTP TLS/auth behavior is covered by a unit test. |
| Responsive widths | All 34 public/authenticated routes have six-width Chromium overflow checks (360, 768, 1024, 1280, 1440, and 1920px). **204 screenshots** are in `output/responsive/`; per-role axe results are `axe-public.json`, `axe-student.json`, `axe-company.json`, and `axe-admin.json`. |
| Browser console | All 34 route sweeps assert no `pageerror` or console error. |
| Redis/Celery/SMTP | `redis-cli ping` confirmed the user's Redis service; isolated broker-backed task/export tests captured MailHog delivery and generated the export file and notice in temporary SQLite. Beat entries and timezone were registered and inspected in an isolated temporary database; no wall-clock Beat run was needed to verify cron registration. |

## Remaining risks and release blockers

- Collect real-user INP or representative field data; local Event Timing samples are only synthetic proxies, and the latest interaction did not emit a reportable entry.
- Extend manual VoiceOver review to remaining authenticated screens and verify spoken announcements route by route. Representative student, company, and admin workflows and the public authentication flows received a focused keyboard and VoiceOver pass; automated focus and axe checks do not replace route-specific assistive-technology review.
- Rerun Lighthouse under a controlled CPU/host and profile the source of the earlier 1.87s unattributed task. The final two runs meet the LCP target, but measurements can vary across host load.
- Profile the analytics chunk (176.13 kB raw / 61.41 kB gzip) and the remaining external Google Fonts request.
- Extend the live-service browser suite to negative validation cases, offer decline, admin rejection/blocking, and more eligibility/filter combinations. These cases are API-tested but are not all exercised through a live browser flow.
- Verify actual Celery Beat wall-clock dispatch in a deployed-like environment. Local cron registration and simulated transient retry tests pass.
- Validate an actual deployed environment: secure-cookie/CSRF strategy, HTTPS, managed secrets, persistent storage/backups, Redis rate-limit availability, and SMTP credentials. Production config fails closed and has local tests, but this checkout has no deployment target or public URL.

The implementation is materially more complete and regression-protected; the final two lab runs meet the standard Lighthouse category and LCP targets, the core real-service browser workflow passes, and a focused role-based keyboard and VoiceOver review is recorded above. The definition of done still requires field INP evidence, broader route-by-route assistive-technology review, broader live negative-path coverage, and validation on a real deployment, so the correct verdict remains **not production-ready**.


## Complete UI/UX audit follow-up (2026-11-27)

| Page/component | Issue found | Severity | Status |
|---|---|---:|---|
| Signed-in navigation | Duplicate analytics links, no active-page state, and undersized mobile targets. | Medium | Fixed: role-aware navigation, active `aria-current`, four-item mobile quick links, and 24px top-nav targets. |
| Student drive discovery | Mobile heading aligned opposite the search/filter controls; empty results had no reset action. | Medium | Fixed: aligned the header and added a clear-filters action. |
| Student profile resume upload | Native file chooser text clipped on narrow screens. | Medium | Fixed: stack and widen the input at phone widths; add a 360px assertion. |
| Company drive create/edit | Edit form mishandled Flask’s RFC date serialization; date limits could allow values the API rejects. | High | Fixed: parse ISO/RFC dates correctly, preserve submitted calendar dates, and align form minimums with the API’s UTC validation. Verified through the real API in Asia/Kolkata. |
| Registration role selector | Selected Student/Company state was visual-only. | Medium | Fixed: added a labeled button group with `aria-pressed` state. |
| Analytics charts | Canvas descriptions named each chart but didn’t expose its values to assistive technology. | Medium | Fixed: added visually hidden, captioned data tables for public and role analytics. Verified on populated live analytics. |
| Admin directories and student drive filters | Empty searches/filters could not be cleared in place. | Medium | Fixed: contextual empty copy and recovery actions; covered by browser interaction tests. |
| Theme control | Small glyph was difficult to distinguish. | Low | Fixed: explicit inline SVG icon with its accessible name retained. |
| Responsive matrix | The previous sweep omitted 1280px. | Low | Fixed: all 34 route screens checked at 360, 768, 1024, 1280, 1440, and 1920px. |

**Verification:** Frontend unit tests passed (6/6), production build passed, and the full browser suite passed 26 checks with 13 expected skips. Core public, student, company, admin, navigation, filter, and notification flows passed in Chromium, Firefox, and WebKit. The 34-route overflow, focus, console, and Axe checks ran in Chromium; no horizontal overflow, page/console errors, or WCAG A/AA Axe violations were found in the audited light/dark states. Full Tab traversals cover the main form and workflow screens; all routes receive a visible-focus check. The separate live API flow passed, covering ATS scoring, account registration and approval, date-preserving drive edit, resume upload/download, save/apply, hiring, notification navigation/read, CSV export/email, drive close, and a populated analytics data table.

**Remaining verification blockers:** A native Safari smoke review was completed on the public landing and registration screens. Safari exposed the expected navigation landmarks, headings, labels, Student/Company toggle states, and company-specific fields; switching roles updated the form and keyboard focus advanced to the next labeled input. Full Safari route automation could not be run because Safari Remote Automation is disabled and enabling it requires administrator credentials. Microsoft Edge is not installed; Playwright's Edge installer also requires administrator privileges in this environment. VoiceOver is installed, but route-by-route spoken output could not be captured; automated Axe and browser accessibility-tree checks do not replace listening to announcements. Field-performance and deployed-environment checks remain outside this frontend code pass. No new frontend defect was observed in the additional Safari smoke review; the browser and spoken-output checks still prevent certification that every requested validation requirement is complete.
