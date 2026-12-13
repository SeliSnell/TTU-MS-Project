# TTU Integrated University Management & Learning Platform

An evolving university operations product for Takoradi Technical University. Product workflows and institutional policies remain subject to TTU validation; demo records must be labelled as illustrative.

## Current state

The current development foundation includes a Django 5.2/DRF API, JWT authentication, shared identity and scoped role assignments, configurable institutional and academic structure, an append-only audit foundation, and a React/Vite portal. The admissions slice supports applicant accounts, private applications/documents, scoped review and decision history, separate offers, and registrar-controlled onboarding from accepted offer to student profile and cohort enrolment. Student identifiers require an explicitly configured institution rule; no TTU format is assumed. The portal provides a printable offer summary and registrar onboarding action, while official offer terms/template await TTU approval. The platform also includes academic calendars, curriculum requirements, cohorts, student programme enrolment and period standing. This is development scaffolding, not production-ready software.

## Run locally

1. Install Docker Desktop with Docker Compose.
2. Copy `.env.example` to `.env`.
3. From this directory, run `docker compose up --build`.
4. Open the frontend at `http://localhost:5173`. The API health endpoint is `http://localhost:8000/api/v1/health/`; Django admin is at `http://localhost:8000/admin/`.
5. Create a development administrator with `docker compose exec backend python manage.py createsuperuser`.

Compose uses development-only credentials and Django's development server. Do not deploy it as production infrastructure. Private admissions files use the `admissions_private_media` Docker volume and are never served from Django's static or public media routes. Backend startup applies migration files already in the source tree and does not generate schema changes. To create a migration during development, run `docker compose exec backend python manage.py makemigrations <app_label>`, inspect the result, and add it to version control. The frontend installs exactly from its lockfile with `npm ci` and uses system fonts without external font requests.

## Production deployment on Coolify

Use `compose.production.yaml` as a separate production stack; it does not change the local development Compose workflow. The frontend image builds the SPA and serves it with Nginx. Nginx proxies `/api/`, `/admin/` and `/static/` to Django, so configure only the `frontend` service as public in Coolify. Set its domain to the app's HTTPS hostname and internal port `80`. The API and PostgreSQL have no published host ports.

In Coolify, create a Git-based application from this repository, select the Docker Compose build strategy, set the base directory to the repository root, and set the Compose file to `compose.production.yaml`. Add the public domain to the `frontend` service on port `80`, enable HTTPS, then deploy.

Set these variables in the Coolify resource before deploying:

- `APP_DOMAIN`: hostname only, such as `portal.example.com` (no scheme or path).
- `DJANGO_SECRET_KEY`: a unique, randomly generated secret.
- `POSTGRES_PASSWORD`: a strong database password.

`POSTGRES_DB` and `POSTGRES_USER` default to `ttu_platform` and `ttu_app`; override them in Coolify if desired. Django runs with debug disabled, trusts the Coolify HTTPS proxy headers, redirects HTTP to HTTPS, and marks session/CSRF cookies secure. `DJANGO_SECURE_HSTS_SECONDS` defaults to `0`; after HTTPS and the domain are verified, set it to `31536000` to enable one-year HSTS.

Compose runs database migrations as a one-off service before starting the API. PostgreSQL data and private admissions documents use separate persistent volumes. Configure and test backups for both volumes in Coolify or your infrastructure provider; the uploaded documents contain private applicant data. This deployment uses local filesystem storage for those documents and does not yet support S3-compatible storage.

## Repeatable validation

Start the services with `docker compose up --build -d`, then run `./scripts/validate.ps1` from PowerShell. It runs Django's system check, checks migration consistency, executes the backend test suite and performs a clean frontend install/build. The script expects the Compose backend and database services to be running.

## Illustrative demo data

Run `docker compose exec backend python manage.py seed_demo_data` to create the clearly labelled Takoradi Technical University demo institution, sample academic structure, course, curriculum and cohort. The command is safe to repeat. It does not create student accounts, official identifiers or confirmed TTU policy values.

## Visual admissions walkthrough

With the local Compose services running, run `docker compose exec backend python manage.py seed_ui_test_data` from PowerShell. Use an interactive terminal: the command prompts for a local-only password twice, checks it against Django's password rules, then assigns it to five reserved `.test` accounts. It runs only when `DEBUG=true`; it never prints or stores the chosen password in the project files. The command creates/reuses an applicant, an institution-assigned admissions officer and registrar, a faculty-scoped Dean, a department-scoped HOD, an illustrative draft application, a submitted application with a private fake PDF, and a clearly marked demo identifier rule. Re-running resets these test-account passwords but does not rewind application history or duplicate fixture records.

Open `http://localhost:5173` and sign in as `applicant.ui-demo@example.test` with the password you chose. Inspect the draft/submitted applications and the sample document. Sign out, then sign in as `admissions.ui-demo@example.test`; start review on the submitted demo application, approve it with a visible message or internal reason, and issue its offer. Sign out, sign in again as the applicant, accept the offer, then sign out and sign in as `registrar.ui-demo@example.test` to complete onboarding. The resulting identifier uses the `TTU-DEMO` test institution and is illustrative only, not TTU's official format. Sign in as `dean.ui-demo@example.test` to check faculty-scoped read-only administration screens, then as `hod.ui-demo@example.test` to check department-scoped read-only screens. The test command also leaves one draft application for practicing upload and submission from the portal.

## API foundation

- `POST /api/v1/auth/token/` and `POST /api/v1/auth/token/refresh/` issue and refresh JWTs. `POST /api/v1/auth/applicant-register/` creates an applicant account and returns JWTs.
- `GET /api/v1/health/` returns service health.
- `GET /api/v1/me/` returns the authenticated account profile.
- Institution-scoped audit history is available through `/api/v1/audit-events/` to platform administrators and institution-level registrars or Academic Affairs. The read-only list supports `action`, `entity_type` and `q` filters; retrieve an event at `/api/v1/audit-events/{id}/` for before/after state and metadata. Results are limited to the caller's institution scope.
- `GET /api/v1/public/open-cohorts/` lists programmes with an open intake for the applicant portal. `GET /api/v1/applicant-profile/` returns the signed-in user's applicant profile. `/api/v1/admission-applications/` lists that user's applications and supports creating and editing draft applications only; submission and admissions review are later workflow steps.
- `GET /api/v1/public/institutions/{institution_id}/application-document-requirements/` lists active document requirements. Institution-scoped admissions officers or registrars can configure requirements through `/api/v1/application-document-requirements/`; other users cannot manage them.
- `/api/v1/admission-documents/` supports applicant-owned draft uploads and lists only documents the applicant owns or an assigned admissions officer may review. Uploads use multipart fields `application`, `requirement` and `file`; PDF, JPG and PNG files up to 10 MB are accepted after a content-signature check. Download through `/api/v1/admission-documents/{id}/download/`; responses are attachment-only, private, and audited. The file field has no public URL.
- Applicants submit and resubmit through `/api/v1/admission-applications/{id}/submit/` and `/resubmit/`; submission is blocked until active required document requirements have files. Each submission version is retained in immutable decision history. Assigned admissions officers review only applications in their institution using `/start-review/`, `/return-for-correction/`, `/approve/` and `/reject/`. `GET /api/v1/admission-applications/{id}/decision-history/` returns applicant-visible events to the applicant and the full history, including internal notes, only to assigned reviewers. Review actions write immutable decision records and audited status transitions; applicants cannot review their own application, even if they also hold an admissions role.
- Assigned admissions officers issue one offer for an `approved_for_offer` application through `POST /api/v1/admission-offers/`; applicants list their own offers and respond through `/{id}/accept/` or `/{id}/decline/`. `/{id}/history/` returns offer events. Optional deadline and conditions are recorded. Acceptance is separate from student creation and enrolment; no student record is created by offer response.
- Institution-assigned registrars configure institution-scoped identifier rules through `/api/v1/student-identifier-rules/` and complete onboarding with `POST /api/v1/admission-offers/{id}/onboard/`. The accepted offer must target an open cohort and an active rule effective for that cohort's entry date. Onboarding atomically creates or links the institution-specific student profile, identifier, student role and cohort enrolment; it records an immutable onboarding row, application decision and audit events. Repeated calls return the existing result. No default official TTU format is provided.
- Institutional reads are filtered by active role scope. Registrar and Academic Affairs roles can write within their institution; Deans and HODs have faculty/department-scoped read access. Destructive actions and institution creation are reserved for global platform administrators.
- Role-assignment administration requires a platform administrator; only a Django superuser can grant the platform administrator role.
- `/api/v1/role-assignments/`, `/institutions/`, `/campuses/`, `/calendar-tracks/`, `/faculties/`, `/departments/`, `/programmes/`, `/courses/`, `/curriculum-versions/`, `/curriculum-courses/`, `/cohorts/`, `/student-enrolments/`, `/period-standings/`, `/academic-years/`, `/semesters/` and `/calendar-events/` expose the current records. Academic years have draft, published and closed states; publish/close actions are available at `/academic-years/{id}/publish/` and `/academic-years/{id}/close/`. Curriculum versions have draft, published and retired states; cohorts have planned, open and closed states. Student enrolments end through `/student-enrolments/{id}/end/`. Calendar events can be published at `/calendar-events/{id}/publish/`.

## Run backend tests

The repeatable validation script runs all backend tests. To run only the institutional API suite, use `docker compose exec backend python manage.py test apps.institutions.tests`.

## Project documents

- [Architecture](architecture.md)
- [Implementation plan](implementation-plan.md)
- [Master tracker](Master-Tracker.md)

