# TTU Integrated University Management & Learning Platform — Master Tracker

This is the project-wide checklist for the Takoradi Technical University (TTU) platform. Check items only when the work is complete and its outcome/evidence is recorded. Use **Assumed**, **Configurable**, **Confirmed** and **Pending** to distinguish MVP design choices from validated TTU requirements.

Status key: `[ ]` Not started · `[x]` Complete · Add `(In progress)`, `(Pending decision/input)` or `(Blocked)` beside an open item when useful.

Task ID format: `TTU-<phase>-<sequence>` (for example, `TTU-0-01`). Paired frontend work uses `TTU-FE-<phase>-<sequence>` and cross-phase work uses `TTU-FE-X-##`. Cross-phase governance uses `TTU-G-##`; cross-phase quality/documentation uses `TTU-X-##`. IDs are stable references: do not renumber a task because another task is added or completed.

## Integrated phase dashboard

| Phase | Name | Backend tasks | Paired frontend tasks | Integrated status / next work |
|---|---|---:|---:|---|
| 0 | Repository assessment | 13/13 | 1/1 | Complete |
| 1 | Identity and institutional structure | 22/24 (2 Git tasks deferred) | 10/10 | Complete except the two deferred Git tasks |
| 2 | Admissions and student administration | 9/9 | 9/9 | Complete |
| 3 | Academic operations and registration | 9/9 | 9/9 | Complete |
| 4 | LMS and learning operations | 4/10 | 4/10 | In progress; TTU-4-05 verification pending |
| 5 | Attendance, examinations and official results | 0/10 | 0/10 | Queued |
| 6 | Finance and reporting | 0/8 | 0/8 | Queued |
| 7 | Technical university extensions and integrations | 0/6 | 0/6 | Queued |
| 8 | Production readiness and institutional rollout | 0/10 | 0/10 | Queued |
| — | Product direction and governance | 2/6 | — | In progress |
| — | Quality, documentation and shared UI foundations | 3/11 | — | In progress |

**Current position:** Phase 0 is complete. Phase 1 is complete except the two Git tasks deferred at the user's request. Phase 2 is complete. Phase 3 is complete, including the product owner's integrated registration walkthrough under TTU-FE-3-09. TTU-4-01 through TTU-4-04 and their paired frontend tasks are complete; TTU-4-01 through TTU-4-04 have visual confirmation.

**Execution rule:** Follow the integrated task groups from Phase 0 downward. Each frontend item sits directly under its backend dependency and is complete when it is API-wired and passes a concise visual check in its intended role. Keep deferred Git items skipped as requested. Record evidence in the completion notes below the task list for that phase.



## Cross-phase — Product direction and governance

**Status:** In progress — 2/6 tasks complete.

- [x] TTU-G-01 Establish product direction: integrated university management and learning platform for Takoradi Technical University.
- [x] TTU-G-02 Record that the demonstration is the working product being developed, not a disconnected mockup.
- [ ] TTU-G-03 Maintain separation between assumed MVP behavior and confirmed TTU policy.
- [ ] TTU-G-04 Start a decision and assumption log, with owner and date for each entry.
- [ ] TTU-G-05 Identify stakeholders and approval owners for requirements, architecture and institutional policy.
- [ ] TTU-G-06 Define change-request and requirement-validation process.

## Phase 0 — Repository assessment

**Status:** Complete — 13/13 backend tasks and 1/1 paired frontend baseline task complete.

- [x] TTU-0-01 Record repository structure and actual frontend/backend technologies. (Workspace contains project Markdown documents only; no application source.)
- [x] TTU-0-02 Assess backend applications, models, relationships and migrations. (None present.)
- [x] TTU-0-03 Assess API endpoints, validation, errors and documentation. (None present.)
- [x] TTU-0-04 Assess authentication, roles, permissions and resource-level access. (No implementation present.)
- [x] TTU-0-05 Assess current UI routes, role-specific experiences and nonfunctional placeholders. (No frontend present.)
  - [x] TTU-FE-0-01 (paired with TTU-0-05, TTU-0-11) Record the original frontend baseline: no application frontend existed; a React shell was recommended for the first runnable slice.
- [x] TTU-0-06 Assess Docker, environment configuration, secrets handling and deployment setup. (No deployment/configuration files present.)
- [x] TTU-0-07 Review existing tests and identify critical workflow coverage gaps. (No test suite present; workflow tests remain to be added with implementation.)
- [x] TTU-0-08 Review project documentation and identify stale or missing guidance. (Planning docs present; no implementation/setup/API documentation yet.)
- [x] TTU-0-09 Classify features as implemented, partial, UI-only, broken, planned or missing. (No application features implemented in this workspace.)
- [x] TTU-0-10 Record data integrity, privacy, security and architecture concerns.
- [x] TTU-0-11 Record repository implementation assessment and proposed roadmap in [implementation-plan.md](implementation-plan.md#phase-0--repository-assessment-and-product-baseline).
- [x] TTU-0-12 Review assessment with product owner before proceeding. (Product owner said “proceed”; first slice follows the written recommendation.)
- [x] TTU-0-13 Agree first vertical slice and initial acceptance criteria. (Runnable foundation plus identity and institutional structure.)


### Completion notes

- Historical baseline is recorded in [implementation-plan.md](implementation-plan.md#phase-0--repository-assessment-and-product-baseline).

## Phase 1 — Identity and institutional structure

**Status:** Backend foundations complete for non-Git scope (22/24; two Git tasks deferred); paired frontend work complete (10/10).

**Execution order:** Work through the integrated backend/frontend items from top to bottom. The two version-control tracking items are deferred at the product owner's request; continue past them. Do not begin a later phase's open UI item before completing earlier non-deferred paired work.

- [x] TTU-1-01 Implement central email-based account model; student and staff profile records remain future work.
  - [x] TTU-FE-1-01 (paired with TTU-1-01, TTU-1-02, TTU-1-03, TTU-1-10, TTU-1-11, TTU-1-12) Provide sign-in, session/account context, role-aware navigation and unauthorized/scope-denied states for student and institutional staff experiences.
- [x] TTU-1-02 Implement role-assignment records with institution/faculty/department scope. (Course-level role scope is deferred to lecturer assignment and course-offering work.)
  - [x] TTU-FE-1-02 (paired with TTU-1-02) Build an institution-scoped role-assignment screen for authorized administrators, including assignment dates and scope visibility.
- [x] TTU-1-03 Separate technical administration from authority over official records. (Institutional APIs use role assignments; Django superuser privileges are reserved for technical/global administration.)
- [x] TTU-1-04 Define institution/campus/faculty/department/programme relationships as configurable data. (Initial models and API are present.)
  - [x] TTU-FE-1-03 (paired with TTU-1-04) Build institution, campus, faculty, department and programme browse/edit screens that reflect assigned scope.
- [x] TTU-1-05 Implement academic-year and semester records.
  - [x] TTU-FE-1-04 (paired with TTU-1-05, TTU-1-07) Build calendar-track, academic-year, semester and calendar-event management screens with lifecycle and date-validation feedback.
- [x] TTU-1-06 Define broader academic calendar and cohort-history behavior. ([Architecture and pending assumptions](architecture.md#calendar-curriculum-and-cohort-history); calendar, curriculum-version, cohort, student enrolment history and period standing foundations implemented.)
  - [x] TTU-FE-1-05 (paired with TTU-1-06, TTU-1-08) Build curriculum-version, course-requirement and programme-cohort management screens with effective dates and lifecycle states.
- [x] TTU-1-07 Implement calendar tracks, academic-year lifecycle, calendar events and validated period rules. (Calendar routes, institution-scoped APIs, lifecycle actions, semester/event date validation and a migration backfill are implemented.)
- [x] TTU-1-08 Define and implement versioned programme curricula and programme intake cohorts. (Curriculum versions have effective dates and draft/published/retired lifecycle; cohorts link the selected curriculum version and entry semester with planned/open/closed lifecycle.)
- [x] TTU-1-09 Implement effective-dated student programme enrolment and period standing. (Enrolments preserve start/end dates and periods, use an explicit end action, prevent overlapping records in one cohort, and record period level/standing; TTU standing labels remain configurable and pending confirmation.)
  - [x] TTU-FE-1-06 (paired with TTU-1-09) Build student programme-enrolment timeline and period-standing views for authorized staff and students.
- [x] TTU-1-10 Establish initial backend authorization convention. (Permission classes enforce assigned role and organization scope.)
- [x] TTU-1-11 Implement role-based permission enforcement and write isolation for institution/faculty/department scopes.
- [x] TTU-1-12 Add API scope tests for cross-institution isolation, Dean/HOD scope, write restrictions, role grants and staff separation.
- [x] TTU-1-13 Execute the authorization, calendar, curriculum, cohort, enrolment and standing API tests in Docker. (23 tests pass through `scripts/validate.ps1`.)
  - [x] TTU-FE-1-07 (paired with TTU-1-13) Show permission-aware actions, validation messages and read-only states when backend scope rules reject access or writes.
- [x] TTU-1-14 Add Django migrations and remove migration generation from normal startup. (Identity and institution migrations are present; startup applies them; model drift check passes.)
- [ ] TTU-1-15 Track migration files in version control. (This workspace currently has no `.git` repository.)
- [x] TTU-1-16 Generate and validate the frontend lockfile after dependency installation. (`npm ci` and `npm run build` pass in Docker.)
- [ ] TTU-1-17 Track `frontend/package-lock.json` in version control after the Git repository is initialized or attached.
- [x] TTU-1-18 Add and document repeatable frontend/backend build and validation workflow. (`scripts/validate.ps1` runs Django checks, migration consistency, backend tests and an isolated frontend `npm ci` production build.)
- [x] TTU-1-19 Define the course catalogue and versioned curriculum course requirements separately from period-specific course offerings. (Institution-scoped courses map into draft curriculum versions with configurable level, period, credits and requirement status; published versions and their mapped content are protected.)
  - [x] TTU-FE-1-08 (paired with TTU-1-19) Build institution-scoped course catalogue and versioned curriculum-course management screens.
- [x] TTU-1-20 Establish audit event foundation for sensitive operations. (Append-only audit events cover role assignment, calendar/curriculum/cohort lifecycle, course and student enrolment/standing writes; Django admin is read-only and superuser-only.)
- [x] TTU-FE-1-09 (paired with TTU-1-20) Build an authorized audit-event browse/detail view for sensitive changes.
- [x] TTU-1-21 Create clearly labelled TTU-oriented demo seed data (not confirmed institutional data). (`python manage.py seed_demo_data` creates illustrative Takoradi Technical University structure and academic records; repeated execution creates no duplicates and creates no accounts or official identifiers.)
  - [x] TTU-FE-X-01 (paired with TTU-1-21) Provide documented local applicant, admissions-officer, registrar, Dean and HOD test personas with repeatable illustrative workflow data; do not add shared production credentials.
- [x] TTU-1-22 Create minimum React development shell and API health connection.
  - [x] TTU-FE-1-10 (paired with TTU-1-16, TTU-1-18, TTU-1-22, TTU-1-23, TTU-1-24) Provide the React/Vite shell, API health connection, Docker-served frontend and repeatable production build. The current admissions portal grew from this shell.
- [x] TTU-1-23 Add local Docker Compose configuration for PostgreSQL, backend and frontend.
- [x] TTU-1-24 Verify full local startup after dependency installation is available. (`docker compose up --build -d` succeeded; API health and frontend both returned HTTP 200.)


### Completion notes

- The React portal is connected to the API, but identity and academic-management screens above remain open. The original shell task did not deliver a complete administration portal.
- The frontend runs in Compose at `http://localhost:5173`; API health is at `http://localhost:8000/api/v1/health/`.
- **TTU-FE-1-01 complete — 2026-12-12:** Added active role/scope details to the authenticated `/me/` account context, role-aware workspace selection for applicant, admissions/registrar and student accounts, and a signed-in state for valid roles whose workspace is planned but not yet available. Expired sessions return to sign-in; a denied scope shows an access message and retry action. Frontend production build and Django system check passed. The user visually confirmed the applicant, admissions and registrar frontend checks.
- **TTU-FE-1-02 complete — 2026-12-12:** Added an authorized account directory endpoint for role administrators and a role-assignment workspace to assign roles with institution/faculty/department scope and effective dates, review existing/current/historical assignments, and end active assignments with an audit-recorded end date. API permissions still restrict role management to platform administrators, while backend validation enforces allowed role scopes. Docker frontend production build and Django system check passed; the user visually confirmed the role-assignment experience and permission boundary using the local platform-administrator flow.
- **TTU-FE-1-03 complete — 2026-12-12:** Added institution, campus, faculty, department and programme browse/edit tabs wired to the existing scoped APIs. Parent selectors follow the organizational hierarchy, writes are shown only for roles with institution-management capability, and institution creation remains limited to global platform administrators. Docker frontend production build and Django system check passed; the user confirmed the institutional structure frontend checks passed.
- **TTU-FE-1-04 complete — 2026-12-12:** Added scoped calendar-track, academic-year, semester and calendar-event management screens using the existing lifecycle endpoints. The UI includes year publish/close and event publish actions, status/history views, parent-scope selectors, and client feedback for semester/event dates that fall outside their selected year/semester; API validation remains authoritative. Docker frontend production build and Django system check passed; the user confirmed the academic-calendar visual walkthrough.
- **TTU-FE-1-05 complete — 2026-12-12:** Added the curricula and cohorts workspace with curriculum version creation and publish/retire actions, draft curriculum course-requirement entry, and planned/open/closed cohort workflows. Frontend production build passes in Docker; the user confirmed the visual checks. Next: TTU-1-09 + TTU-FE-1-06.
- **TTU-FE-1-06 complete — 2026-12-12:** Added a scope-limited staff view of programme enrolment timelines and period-standing history, with student/programme search. Enrolment and standing APIs return read-only display details needed by the view; the student self-service history remains available. Docker frontend build and Django check passed; the user confirmed the visual walkthrough. Next: TTU-1-13 + TTU-FE-1-07.
- **TTU-FE-1-07 complete — 2026-12-13:** Existing management screens hide write controls for read-only roles and display API validation errors. Centralized a clear, actionable 403 message stating the scope/permission boundary and that records remain unchanged. Added local Dean/HOD test personas for faculty/department read-only walkthroughs; the user confirmed the experience. Next: TTU-1-19 + TTU-FE-1-08.
- **TTU-FE-1-08 complete — 2026-12-13:** Added institution-scoped course catalogue browse/create/edit and complete draft curriculum-course add/edit/remove workflows. Course options follow the selected programme institution, and course requirements can only be changed while a curriculum version is draft. Docker frontend production build passes; the user confirmed the visual walkthrough. Next: TTU-1-20 + TTU-FE-1-09.
- **TTU-FE-1-09 complete — 2026-12-13:** Added a read-only audit-event API and browser with institution scoping, action/entity/search filters, pagination and before/after detail. Access is restricted to authorized institution managers and global platform administrators. Five Docker API tests pass (institution isolation, detail, role denial, read-only behavior and search); Django system check and frontend production build pass. The user confirmed the registrar can see the **Audit events** workspace and that its event list loads.

## Phase 2 — Admissions and student administration

**Status:** Complete — backend 9/9 and paired frontend 9/9 complete.

- [x] TTU-2-01 Define applicant lifecycle and statuses.
  - [x] TTU-FE-2-01 (paired with TTU-2-01) Present lifecycle states, next steps and applicant messages in plain language; distinguish applicant and staff labels.
- [x] TTU-2-02 Implement applicant account, application form and programme selection.
  - [x] TTU-FE-2-02 (paired with TTU-2-02) Provide applicant registration/sign-in, open-intake browsing, profile details and draft application create/edit screens wired to the API.
- [x] TTU-2-03 Implement private application document upload and retrieval permissions.
  - [x] TTU-FE-2-03 (paired with TTU-2-03) Provide applicant document requirement/upload/download screens and reviewer document-access states.
- [x] TTU-2-04 Implement admissions review, return, accept/reject and decision history.
  - [x] TTU-FE-2-04 (paired with TTU-2-04) Provide admissions queue, application review, correction/decision forms, applicant messages and role-filtered decision history.
- [x] TTU-2-05 Implement offer generation and acceptance workflow.
  - [x] TTU-FE-2-05 (paired with TTU-2-05) Browser-walk offer generation, applicant offer view, accept/decline and print-summary behavior using separate applicant and officer personas; record UI defects.
- [x] TTU-2-06 Define configurable student identifier generation (format pending TTU confirmation).
  - [x] TTU-FE-2-06 (paired with TTU-2-06, TTU-2-07) Build a registrar screen to create/review institution-scoped, effective-dated identifier rules; explain supported components and use backend validation.
- [x] TTU-2-07 Implement controlled applicant-to-student onboarding.
  - [x] TTU-FE-2-07 (paired with TTU-2-07) Complete the registrar onboarding queue/action with accepted-offer eligibility, readable missing-rule errors, clear success and safe retry feedback.
- [x] TTU-2-08 Implement student profile, status and academic history foundations.
  - [x] TTU-FE-2-08 (paired with TTU-2-08) Build student workspace screens for profile, status, programme/cohort, period timeline and academic history with role boundaries.
- [x] TTU-2-09 Verify end-to-end admissions workflow and audit trail.
  - [x] TTU-FE-2-09 (paired with TTU-2-09) Browser-walk the applicant-to-student lifecycle, confirm role visibility and record workflow evidence.

### Completion notes

- **TTU-2-01:** [Implementation plan](implementation-plan.md#phase-2--admissions-and-student-administration) defines applicant/application/offer/onboarding boundaries, status flow, access boundaries and pending policy decisions.
- **TTU-2-02:** Email-based applicant registration/login, personal profile, public open-intake catalogue, private draft create/list/edit API and portal are implemented; 5 admissions tests and the 28-test backend suite passed, and the frontend production build succeeded.
- **TTU-2-03:** Institution-scoped document requirements, signature-checked PDF/JPG/PNG uploads up to 10 MB, private Docker-volume storage, owner/assigned-admissions-officer list and download permissions, attachment-only audited downloads and applicant upload/download UI are implemented. The 10 admissions tests and 33-test backend suite passed; frontend build, Django checks, migration checks and live health/catalogue endpoint checks succeeded.
- **TTU-2-04:** Applicants submit/resubmit only after required documents are present; assigned officers can start review, return for correction, approve for offer or reject. Immutable history records actors, timestamps, status transitions and numbered submission versions while keeping internal notes hidden from applicants; self-review is blocked. All 39 backend tests passed, including 16 admissions tests; the frontend build, Django/migration checks and running backend migration/health checks succeeded.
- **TTU-2-05:** Assigned admissions officers can issue a single offer for an approved application with optional response deadline and conditions; applicants can view, accept or decline their own offers. Offer events are immutable and audited. The portal provides a print/save-as-PDF offer summary; institutional letter terms/template remain pending TTU approval. Acceptance does not create a student record. All 41 backend tests passed, including 18 admissions tests; frontend production build, Django checks, migration consistency and migration application succeeded. Expiry/withdrawal actions and related authority remain policy-dependent and not enabled.
- **TTU-2-06:** [Architecture](architecture.md#student-identifier-and-controlled-onboarding) defines the identity boundary, configurable rule components, transactional sequence allocation, uniqueness, immutability, retry safety and privacy. TTU's actual format, sequence scope/reset, effective-date rules and operational owners remain pending. No ID is generated at application/offer acceptance; definition-only task, no migration needed.
- **TTU-2-07:** Accepted offers can be onboarded by an institution-assigned registrar through a controlled transaction. It creates or links a student profile, allocates an identifier from an active effective-dated rule, grants the institution-scoped student role, creates or reuses the active cohort enrolment, records immutable onboarding/decision history and audit events, and moves the application to `onboarded`. Retries return the existing result. No identifier is generated until a registrar configures a rule; no official TTU format is assumed. Registrar authority and intake-period handling are initial implementation assumptions pending TTU confirmation. All 43 backend tests passed, including 20 admissions tests; Django checks, migration consistency, migration application and frontend production build succeeded.
- **TTU-2-09 complete — 2026-12-13:** Strengthened the registrar-onboarding integration test to exercise API-created application, document upload and submission, admissions review and approval, offer issue and acceptance, registrar identifier-rule setup and onboarding, student workspace access, and the registrar audit feed. All 21 admissions tests pass in Docker.
- **TTU-FE-2-09 complete — 2026-12-13:** The applicant-to-student UI workflow was visually confirmed across applicant, admissions officer and registrar roles: review/approval, offer issue and acceptance, registrar onboarding, and student visibility. The registrar can also open the Audit events workspace and load its event list. The user directed that this final visual task be checked off.


#### Paired frontend and visual-check notes

- Applicant registration, draft application, document upload/download, admissions review/history, offer response and the initial registrar onboarding action are in [frontend/src/App.tsx](frontend/src/App.tsx). These now have partial browser-walkthrough evidence in addition to backend-test/build coverage; remaining coverage is listed below.
- **Local UI test personas updated — 2026-12-12:** Extended `seed_ui_test_data` with `dean.ui-demo@example.test` (faculty-scoped to the illustrative Faculty of Applied Sciences) and `hod.ui-demo@example.test` (department-scoped to the illustrative Department of Computing). Both use the local-only password entered at the command prompt; rerunning resets passwords for all five reserved `.test` personas. The user visually confirmed read-only administration views under TTU-FE-1-07.
- **Browser smoke record — 2026-12-12:** Role: unauthenticated applicant/public visitor. Route: `http://localhost:5173/`. Check: confirm the illustrative open intake; switch between Create account and Sign in; confirm the correct fields appear and each has an associated label; check the selected-mode state. Result: passed; one demo intake displayed, both forms switched correctly, all visible fields had labels, and no browser console errors appeared.
- **Authenticated browser walkthrough — 2026-12-12:** Roles: applicant, admissions officer, registrar. Route: `http://localhost:5173/`. On the illustrative UI-test application, confirmed applicant application/document and decision-history views; officer review, approval, and offer issuance; applicant offer summary contents and acceptance; then registrar onboarding. Result: onboarding completed and the UI displayed identifier `DEMO-2026-0001`; the registrar queue and application record showed the application as onboarded. Used only the clearly labelled local demo application and preconfigured illustrative identifier rule. Known gaps at that walkthrough: offer decline and the summary's Print / Save as PDF button were not exercised; identifier-rule setup, missing-rule behavior, and onboarding retry/idempotency were not exercised, so TTU-FE-2-05 through TTU-FE-2-07 remained open at that point. During offer issuance the UI showed `Cannot read properties of null (reading 'reset')`; the handler was fixed to retain the form reference before awaiting the request, and the Docker frontend production build passed afterward. The fixed form-reset path was not re-exercised in the browser because the offer had already been issued.
- **TTU-FE-2-05 follow-up — 2026-12-12:** Rechecked offer issuance after removing the stale form-reset call; the applicant UI displayed the success message with no error. In the applicant workspace, verified an issued offer and used the print-summary action to open the generated Admission Offer view. Declined only the clearly labelled synthetic Serve Fix QA offer; the UI displayed Offer declined. TTU-FE-2-05 is complete. Identifier-rule setup and onboarding implementation were completed afterward under TTU-FE-2-06 and TTU-FE-2-07; their consolidated browser check is deferred to TTU-FE-2-09.
- **TTU-FE-2-01/06/07 implementation — 2026-12-12:** Applicant application states now use plain-language labels and next-step guidance; admissions messages are labelled separately from staff-only notes. The registrar can create and review institution-scoped, effective-dated identifier-rule versions with ordered supported components. Onboarding errors now preserve nested backend validation detail, and the idempotent retry path can confirm the existing student identifier without creating a duplicate. Docker frontend production build passed. Per the user request to prioritize implementation, the dedicated browser walkthrough for identifier-rule setup/onboarding is deferred to the consolidated TTU-FE-2-09 lifecycle check.
- **TTU-2-08 + TTU-FE-2-08 complete — 2026-12-12:** Added a self-only student-workspace API response for the active student role, returning the institution-specific profile, programme enrolment history, cohort and start/end periods, and recorded period standings. Added the student workspace with profile/status, enrolment and period-history views plus account workspace switching. Staff-only information and unpublished results are excluded. Docker frontend build and the focused onboarding/student-workspace API test passed. No database migration is needed; broader browser walkthrough remains in TTU-FE-2-09.

## Phase 3 — Academic operations and registration

**Status:** In progress — backend 6/9 complete and paired frontend 5/9 complete. TTU-FE-3-06 awaits manual visual review.

- [x] TTU-3-01 Implement course catalogue and versioned programme curriculum management. (Catalogue and curriculum requirements are implemented; period-specific course offerings remain a separate open task.)
- [x] TTU-FE-3-01 (paired with TTU-3-01) Build course catalogue, curriculum-version and curriculum-requirement browse/edit screens; distinguish requirements from term offerings.
- [x] TTU-3-02 Implement academic-period course offerings and class groups as needed.
  - [x] TTU-FE-3-02 (paired with TTU-3-02) Build academic-period course-offering and class-group creation/detail/availability screens.
- [x] TTU-3-03 Implement lecturer assignment and scoped course access.
  - [x] TTU-FE-3-03 (paired with TTU-3-03) Build lecturer assignment and assigned-course views with course-scoped access feedback.
- [x] TTU-3-04 Define configurable registration and approval rules; mark unconfirmed policy as assumed. (Institution/programme/semester scope, date bounds, credit limit, eligibility flags and approval mode are stored, institution-scoped and audited.)
  - [x] TTU-FE-3-04 (paired with TTU-3-04) Present configurable registration windows, approval paths and policy assumptions in staff configuration screens. (Product owner completed the manual visual check.)
- [x] TTU-3-05 Implement eligibility checks (student status, programme, availability, prerequisites, prior passes, credit limits and configured clearance). (Self-only preview evaluates supported data; absent prerequisite/results/finance evidence is explicitly pending when policy requires it.)
  - [x] TTU-FE-3-05 (paired with TTU-3-05) Show actionable student eligibility results, prerequisites, credit limits, availability and configured clearance requirements. (Product owner completed the manual visual check.)
- [x] TTU-3-06 Implement student course selection, submission, approval and history. (Eligibility is rechecked on submit; configured automatic approval or scoped HOD/Dean/Registrar review is applied. Rejected requests can be corrected and resubmitted with immutable event history.)
- [x] TTU-FE-3-06 (Product owner visually confirmed.) Build student course search/selection, submission, approval status and registration history screens, plus the scoped approval queue.
- [x] TTU-3-07 Ensure approved registration updates class lists and reporting. (Class lists are derived live from approved registrations with scoped queries and per-offering counts.)
- [x] TTU-FE-3-07 (Product owner visually confirmed.) Show approved registration in student course schedules and staff class lists with clear update behavior and CSV reporting. Timetable meeting details are provided by TTU-3-08.
- [x] TTU-3-08 Implement timetable foundation and schedule visibility. (Weekly recurring offering sessions store activity, day, local time, venue and optional class group. Same-offering/group and venue conflicts are blocked; role-scoped schedules and audited cancellation/restoration are available.)
  - [x] TTU-FE-3-08 (Product owner visually confirmed.) Build timetable views for students, lecturers and administrators, with session setup for authorized schedulers.
- [x] TTU-3-09 Verify registration workflow and boundary/permission behavior. (Five end-to-end API tests cover workflow, eligibility, institution boundaries, HOD/Dean/Registrar authorities, privacy, resubmission history, and approval-driven class-list/timetable visibility; all 36 institutional tests pass.)
  - [x] TTU-FE-3-09 Browser-walk course setup through approved registration, including role and eligibility boundaries. (Product owner confirmed the integrated visual walkthrough.)

### Completion notes

- **TTU-3-01 + TTU-FE-3-01 complete — 2026-12-13:** Course catalogue, curriculum versions and requirements were implemented and visually confirmed under TTU-1-19 + TTU-FE-1-08. The Phase 3 companion is recorded complete without repeating that work.
- **TTU-3-02 + TTU-FE-3-02 complete — 2026-12-14:** Added semester-specific course offerings and class groups, institution scoping, matching published curriculum links, planned/open/closed availability, optional group capacity, pause/restore controls and audit events. Four focused offering tests and all institutional API tests pass in Docker; Django checks and migration consistency pass, the migration is applied locally, and the frontend production build passes. In the local registrar browser walkthrough, `VISUAL-2026S1-A` was created as planned, class group `A / Visual Check A` was added with capacity 30, the offering was opened, the group was paused and restored, and the offering was closed. The final UI state showed the offering as closed with the group available.
- **TTU-3-03 + TTU-FE-3-03 complete — 2026-12-14:** Added effective-dated lecturer assignments to course offerings, institution-scoped assignment APIs, lecturer-only course visibility, optional primary-lead designation, assignment end actions and audit events. Two focused assignment tests pass in Docker; migration 0008 applies successfully and the frontend production build passes. The registrar/lecturer browser walkthrough was confirmed.
- **TTU-3-04 implementation — 2026-12-14:** Added institution-scoped registration rules with optional programme/semester scope, registration dates, credit limits, configurable prerequisite/prior-pass/financial-clearance flags and automatic/HOD/Dean/Registrar approval paths. API validation and audit events are present; staff UI supports create, edit and activate/deactivate, filters semester options to the selected institution, and labels the settings as assumptions pending TTU confirmation. Rule matching and eligibility were implemented under TTU-3-05.
- **TTU-FE-3-04 visual check — 2026-12-14:** Product owner confirmed the visual check and requested progression to the next logical task.
- **TTU-3-05 implementation — 2026-12-14:** Added a self-only, non-persistent student eligibility preview. It checks active profile/enrolment, offering/course/year and class-group availability, semester/rule dates, cohort curriculum membership and combined credit limits. Rule precedence is exact programme+semester, semester-only, programme-only, then institution-wide; duplicate active rules at one scope block the preview. Prerequisite relationships, official result history and finance clearance data do not exist yet, so required checks return pending with an explanation. The student workspace supports selecting offerings and displays per-course checks plus an aggregate result. Django system check and frontend TypeScript/production build pass; the product owner confirmed the visual check under the following note.
- **TTU-FE-3-05 visual check — 2026-12-14:** Product owner confirmed the visual check and requested the next logical task.
- **TTU-3-06 implementation — 2026-12-14:** Added student course registration requests, selected-course rows and immutable event history. Student requests are self-only, unique per semester, eligibility is rechecked during submission, and the exact registration-policy snapshot is retained for each submission. Automatic rules approve immediately; HOD/Dean/Registrar requests are actionable only within matching active role scope. Returned requests include a required message and can be corrected and resubmitted with the prior submission's course set preserved in history. The student portal shows selection, submission, current status and history; staff get a scoped approval queue. Migrations 0010 and 0011 are applied locally; Django system check, migration consistency and frontend TypeScript/production build pass. API tests and browser visual walkthrough were not run during implementation.
- **TTU-FE-3-06 visual check — 2026-12-14:** Product owner confirmed the student submission and scoped HOD decision walkthrough.
- **TTU-3-07 implementation — 2026-12-14:** Added a read-only /api/v1/course-class-lists/ report derived from approved registration items, with per-offering totals and students scoped to their own record, active lecturer assignments, HOD department, Dean faculty, or Registrar/Academic Affairs institution. Added a student approved-course semester view, staff class-list workspace with refresh and CSV export, and documentation. No duplicate class-list table or migration is needed; approvals appear in the next query. Product owner visually confirmed the class-list walkthrough; timetable times and rooms are implemented under TTU-3-08.
- **TTU-FE-3-07 visual check — 2026-12-14:** Product owner confirmed the student schedule and staff class-list/CSV walkthrough.
- **TTU-3-08 implementation — 2026-12-14:** Added weekly recurring timetable sessions with optional class group, activity, weekday, local start/end time and venue. Model validation blocks overlapping sessions for the same offering/group and same-institution venue conflicts. Institutional changes are audited; cancelled sessions are retained and can be restored. The role-scoped API provides approved-registration schedules to students, active assigned offerings to lecturers, organizational views to HODs/Deans and institutional views to Registrar/Academic Affairs. Student group assignment, room inventory, dated exceptions and student/lecturer clash detection remain policy-dependent follow-up. Migration 0012 is applied locally; Django system check, migration consistency, Python compilation and frontend TypeScript/production build pass. The product owner confirmed the timetable visual walkthrough. TTU-3-09 API coverage also verifies student and lecturer schedule visibility.
- **TTU-FE-3-08 visual check — 2026-12-14:** Product owner confirmed the registrar session setup, student and lecturer visibility, and cancel/restore walkthrough.
- **TTU-3-09 API and visual verification — 2026-12-14:** Added five focused API integration tests covering self-only non-persistent eligibility previews, inactive-student/prerequisite fail-closed cases, cross-institution and duplicate-course boundaries, HOD/Dean/Registrar decision scopes, mandatory return messages, changed-policy resubmission snapshots, student-private registration history, and approved-registration class-list/timetable visibility. The focused workflow suite passes (5 tests), all 36 institutional API tests pass, and the product owner confirmed the integrated browser walkthrough.
- **TTU-4-01 implementation and visual check — 2026-12-14:** Added one institution-scoped learning space per course offering, audited create/update API operations, and an administration screen to create and review spaces. Migration 0013 is applied locally; the product owner confirmed creation and persistence after refresh.
- **TTU-4-02 implementation and visual check — 2026-12-14:** Learning-space reads are filtered to a student's approved registrations and a lecturer's currently effective assignments; scoped academic managers can review their organizational spaces. A membership endpoint returns current students/lecturers and a live in-sync timestamp directly from SMS source records, with no duplicated membership table to drift. The product owner confirmed the student/lecturer membership walkthrough.
- **TTU-4-03 implementation and visual check — 2026-12-14:** Added institution/course-space-scoped learning materials, lecturer announcements, discussion topics and replies. Only currently assigned lecturers can publish or edit materials/announcements; approved students and assigned lecturers can read content and participate in discussions. Sensitive changes are audited and content cannot be moved across spaces. Migration 0014 is applied locally; Django checks and migration consistency plus frontend production build pass. Product owner confirmed the lecturer/student content walkthrough.

## Phase 4 — LMS and learning operations

**Status:** Not started — backend 0/10; paired frontend 0/10.

- [x] TTU-4-01 Create learning spaces associated with course offerings. (One institution-scoped space per offering, audited API and manager workspace.)
  - [x] TTU-FE-4-01 Build learning-space creation and overview screens linked to course offerings. (Product owner visually confirmed creation and persistence.)
- [x] TTU-4-02 Synchronize access for approved students and assigned lecturers. (Space access is derived live from approved registration and effective-dated lecturer assignment.)
  - [x] TTU-FE-4-02 Show student/lecturer membership and synchronization status from approved registration and assignment. (Product owner visually confirmed student, lecturer and registrar membership views.)
- [x] TTU-4-03 Implement learning materials, announcements and discussions as scoped. (Learning-space content is limited to active course participants; lecturers publish materials/announcements and students/lecturers discuss.)
  - [x] TTU-FE-4-03 Build learning-material, announcement and discussion views for each course role. (Product owner confirmed the lecturer/student content walkthrough.)
- [x] TTU-4-04 Implement assignment setup, deadlines and allowed submission formats. (Draft/published assignments store optional opening/deadline times and supported formats; changes are scoped to assigned lecturers and audited.)
  - [x] TTU-FE-4-04 (paired with TTU-4-04) Build lecturer assignment setup, deadlines and allowed-format configuration. (Product owner confirmed the assignment setup flow visually.)
- **TTU-4-04 complete — 2026-12-15:** Added lecturer assignment creation/editing, draft/published visibility, opening/deadline and allowed-format validation, student access to published briefs, audit events, and an illustrative seeded assignment. The product owner confirmed assignment setup works in the local browser. The initial serializer validation error was fixed before confirmation.
- [ ] TTU-4-05 Implement private, validated submissions and submission timestamps/history. (Implementation added; checks and migration verification pending.)
  - [ ] TTU-FE-4-05 (paired with TTU-4-05) Build student submission, upload progress, receipt and history screens. (Manual browser review pending.)
- **TTU-4-05 implementation in progress — 2026-12-15:** Added private, size/format-validated submission uploads, strict opening/deadline checks, immutable numbered attempts, owner/assigned-lecturer history and downloads, audit events, upload progress/receipt UI, and conditional illustrative submission fixture data. Backend checks, migration consistency, frontend build and browser review remain pending in this environment.
- [ ] TTU-4-06 Implement lecturer grading and feedback.
  - [ ] TTU-FE-4-06 (paired with TTU-4-06) Build lecturer grading and student feedback views with draft/submitted/published states.
- [ ] TTU-4-07 Implement basic quiz/assessment workflows within agreed scope.
  - [ ] TTU-FE-4-07 (paired with TTU-4-07) Build quiz and assessment-taking/results views within agreed scope.
- [ ] TTU-4-08 Define controlled handoff of LMS marks to official results workflow.
  - [ ] TTU-FE-4-08 (paired with TTU-4-08) Show marks-handoff state and distinguish LMS feedback from official results.
- [ ] TTU-4-09 Implement visible synchronization status/retry behavior where asynchronous integration is used.
  - [ ] TTU-FE-4-09 (paired with TTU-4-09) Show synchronization status, failures and safe retry controls where needed.
- [ ] TTU-4-10 Verify student access is limited to appropriate course spaces.
  - [ ] TTU-FE-4-10 (paired with TTU-4-10) Browser-check student and lecturer access to appropriate learning spaces and activities.

## Phase 5 — Attendance, examinations and official results

**Status:** Not started — backend 0/10; paired frontend 0/10.

- [ ] TTU-5-01 Define attendance session model for lectures, practicals, labs and other scheduled activities.
  - [ ] TTU-FE-5-01 (paired with TTU-5-01) Build attendance-session setup and roster views for lectures, practicals, labs and other activities.
- [ ] TTU-5-02 Implement attendance recording, correction history and recorder audit.
  - [ ] TTU-FE-5-02 (paired with TTU-5-02) Build attendance capture, correction request and correction-history screens with recorder details.
- [ ] TTU-5-03 Define assessment components and versioned grading configuration.
  - [ ] TTU-FE-5-03 (paired with TTU-5-03) Build assessment-component and grading configuration screens with version/period context.
- [ ] TTU-5-04 Implement lecturer mark entry and result submission.
  - [ ] TTU-FE-5-04 (paired with TTU-5-04) Build lecturer mark-entry, validation and results-submission screens.
- [ ] TTU-5-05 Implement departmental/faculty/authorized review and approval workflow.
  - [ ] TTU-FE-5-05 (paired with TTU-5-05) Build authorized review/approval queues with decision history.
- [ ] TTU-5-06 Implement controlled result publication and student access.
  - [ ] TTU-FE-5-06 (paired with TTU-5-06) Build controlled result publication and student result views that hide unpublished results.
- [ ] TTU-5-07 Implement authorized correction workflow for published results.
  - [ ] TTU-FE-5-07 (paired with TTU-5-07) Build authorized correction request/approval views and explain changes to affected users.
- [ ] TTU-5-08 Preserve historical grading rules for prior results.
  - [ ] TTU-FE-5-08 (paired with TTU-5-08) Display the grading configuration that applies to historical results.
- [ ] TTU-5-09 Scope GPA/CGPA, resit/referral, progression, transcript and graduation checks with validated assumptions.
  - [ ] TTU-FE-5-09 (paired with TTU-5-09) Present GPA/progression/transcript views only after policy scope is agreed.
- [ ] TTU-5-10 Verify results permissions, calculations and audit history.
  - [ ] TTU-FE-5-10 (paired with TTU-5-10) Browser-check result permissions, publication timing, correction history and role boundaries.

## Phase 6 — Finance and reporting

**Status:** Not started — backend 0/8; paired frontend 0/8.

- [ ] TTU-6-01 Define configurable charges and fee schedules by applicable student/programme/period attributes.
  - [ ] TTU-FE-6-01 (paired with TTU-6-01) Build fee-schedule configuration and preview for approved student/programme/period attributes.
- [ ] TTU-6-02 Implement invoices, statements and outstanding balance views.
  - [ ] TTU-FE-6-02 (paired with TTU-6-02) Build student invoice, statement and outstanding-balance views.
- [ ] TTU-6-03 Implement payment recording and verification.
  - [ ] TTU-FE-6-03 (paired with TTU-6-03) Build authorized payment-recording and verification screens.
- [ ] TTU-6-04 Define bank/mobile money/card provider scope only after requirements are established.
  - [ ] TTU-FE-6-04 (paired with TTU-6-04) Build provider/channel setup only after requirements and choices are confirmed.
- [ ] TTU-6-05 Implement reconciliation and idempotent verified payment callback handling where integrated.
  - [ ] TTU-FE-6-05 (paired with TTU-6-05) Show reconciliation, callback verification and retry states to finance users.
- [ ] TTU-6-06 Implement receipts, reversals/adjustments and approved refunds with audit trails.
  - [ ] TTU-FE-6-06 (paired with TTU-6-06) Build receipt, adjustment, reversal and approved-refund workflows with transaction history.
- [ ] TTU-6-07 Implement role-scoped financial and institutional reports.
  - [ ] TTU-FE-6-07 (paired with TTU-6-07) Build role-scoped operational and financial reports with filters and export states.
- [ ] TTU-6-08 Verify invoice-to-payment-to-receipt workflow and transaction integrity.
  - [ ] TTU-FE-6-08 (paired with TTU-6-08) Browser-walk invoice-to-payment-to-receipt, reconciliation and reporting with correct roles.

## Phase 7 — Technical university extensions and integrations

**Status:** Not started — backend 0/6; paired frontend 0/6.

- [ ] TTU-7-01 Prioritize and define final-year project lifecycle.
  - [ ] TTU-FE-7-01 (paired with TTU-7-01) Prototype prioritized final-year project roles, milestones and review screens after scope is agreed.
- [ ] TTU-7-02 Prioritize and define industrial attachment lifecycle and partner roles.
  - [ ] TTU-FE-7-02 (paired with TTU-7-02) Prototype student, university and industry-supervisor attachment workflows after roles are agreed.
- [ ] TTU-7-03 Prioritize laboratory/workshop scheduling, practical attendance and equipment needs.
  - [ ] TTU-FE-7-03 (paired with TTU-7-03) Map prioritized laboratory/workshop scheduling, practical attendance and equipment screens with operational owners.
- [ ] TTU-7-04 Identify existing TTU systems and integration/replacement needs when research becomes possible.
  - [ ] TTU-FE-7-04 (paired with TTU-7-04) Build integration status/mapping screens only for confirmed TTU systems and exchange needs.
- [ ] TTU-7-05 Select notification channels and providers based on validated needs.
  - [ ] TTU-FE-7-05 (paired with TTU-7-05) Add notification preference/status screens after channels and providers are selected.
- [ ] TTU-7-06 Assess conferencing, library, hostel, HR/payroll, inventory, research, helpdesk and other roadmap requests.
  - [ ] TTU-FE-7-06 (paired with TTU-7-06) Prototype separately approved library, hostel, HR/payroll, inventory, research, helpdesk or other roadmap interfaces.

## Phase 8 — Production readiness and institutional rollout

**Status:** Not started — backend 0/10; paired frontend 0/10.

- [ ] TTU-8-01 Decide hosting approach with TTU (university-hosted, cloud or hybrid).
  - [ ] TTU-FE-8-01 (paired with TTU-8-01) Validate user-facing deployment behavior in the TTU-approved hosting environment and supported devices.
- [ ] TTU-8-02 Define data ownership, access, licensing, source control and vendor dependency arrangements.
  - [ ] TTU-FE-8-02 (paired with TTU-8-02) Document user-facing account, role, data ownership and support boundaries in interface/help content.
- [ ] TTU-8-03 Define migration scope and validate mappings/reconciliation against source records.
  - [ ] TTU-FE-8-03 (paired with TTU-8-03) Build migration reconciliation and exception-review screens if approved migration requires them.
- [ ] TTU-8-04 Establish production secrets, HTTPS, monitoring and release procedures.
  - [ ] TTU-FE-8-04 (paired with TTU-8-04) Verify production error, maintenance, session-expiry and service-status experiences without exposing secrets.
- [ ] TTU-8-05 Establish database and file backups; perform restore exercises.
  - [ ] TTU-FE-8-05 (paired with TTU-8-05) Verify user-facing file/database restore effects and missing-file handling after restore exercises.
- [ ] TTU-8-06 Define incident response, disaster recovery, support and operational ownership.
  - [ ] TTU-FE-8-06 (paired with TTU-8-06) Provide agreed operational support and incident-reporting entry points.
- [ ] TTU-8-07 Complete security, permissions and performance review.
  - [ ] TTU-FE-8-07 (paired with TTU-8-07) Review accessibility, privacy, responsive layout and role permissions across the full UI.
- [ ] TTU-8-08 Conduct stakeholder workflow validation and user acceptance.
  - [ ] TTU-FE-8-08 (paired with TTU-8-08) Run stakeholder user-acceptance walkthroughs and capture findings in these tracker notes.
- [ ] TTU-8-09 Prepare training, controlled rollout and handover materials.
  - [ ] TTU-FE-8-09 (paired with TTU-8-09) Prepare role-based onboarding, training and handover material using implemented screens.
- [ ] TTU-8-10 Confirm launch readiness and acceptance criteria with authorized stakeholders.
  - [ ] TTU-FE-8-10 (paired with TTU-8-10) Validate the release UI against agreed launch/acceptance criteria with authorized stakeholders.

## Cross-phase — Quality and documentation

**Status:** In progress — 3/11 shared quality and UI-foundation tasks complete.

- [ ] TTU-X-01 Maintain role-specific responsive experiences for administration, lecturers and students.
  - [x] TTU-FE-X-02 (paired with TTU-X-01) Establish responsive navigation, keyboard access, labels, contrast and consistent loading/empty/error/success patterns across role workspaces.
- [ ] TTU-X-02 Keep backend business rules authoritative and API behavior consistent.
- [ ] TTU-X-03 Validate private file handling and upload constraints.
- [ ] TTU-X-04 Maintain audit coverage for sensitive identity, academic and financial changes.
- [ ] TTU-X-05 Add and maintain tests for permissions, business rules and connected workflows.
  - [x] TTU-FE-X-03 (paired with TTU-X-05) Maintain browser smoke walkthroughs and record tested role, route, result and known gap alongside each phase's frontend notes.
- [ ] TTU-X-06 Keep architecture, implementation plan, workflow/API/setup/deployment docs aligned with actual behavior.
- [ ] TTU-X-07 Label demo records and distinguish implemented, partial, planned, pending and blocked work.
- [ ] TTU-X-08 Track Ghana Data Protection Act, 2012 (Act 843) considerations and institutional review needs.


### Completion notes

- Frontend validation runs the TypeScript check and Vite production build in Docker. TTU-FE-X-01 provides the documented local personas and illustrative workflow data; instructions are in [README.md](README.md#visual-admissions-walkthrough).
- TTU-FE-X-02 adds visible keyboard focus, accessible pressed-state workspace/account controls, stronger text contrast, larger small labels and status text, responsive single-column layouts, reduced-motion and forced-color support, and explicit loading/error/empty/success announcements. The applicant landing/sign-in view was visually checked at desktop and 320 px; no horizontal overflow or browser console errors were observed. Registrar-only workspace routing was corrected. Authenticated officer and registrar paths now have smoke evidence under TTU-FE-X-03; offer decline, print-summary and the consolidated applicant-to-student lifecycle walkthrough are complete under TTU-FE-2-09.
- TTU-FE-X-03 establishes the smoke-record format used under each frontend phase: date, task/role, route, check/result and known gap. Phase 2 records public and authenticated applicant/officer/registrar walkthrough results below; Phase 2's final integrated visual check is complete.

## Open decisions to resolve progressively

- Existing TTU platforms and which should be integrated, improved or replaced.
- Official organizational hierarchy, programme catalogue, study modes and academic calendar.
- Student identifier format and identity-source systems.
- Registration rules, financial clearance, approval chains and timetable ownership.
- Grading schemes, moderation, results authority, correction process and historical rules.
- Fee structures, payment channels, reconciliation ownership and refunds.
- Hosting, data migration, support, backup and disaster-recovery ownership.
- First-release scope and operational acceptance criteria for each stakeholder group.

