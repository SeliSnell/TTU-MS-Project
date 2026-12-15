# TTU Integrated University Management & Learning Platform — Implementation Plan

## Purpose and working rules

This plan turns `the-chat.md` and `the-prompt.md` into a staged engineering approach for the Takoradi Technical University (TTU) platform. The goal is a dependable product for university work; demonstrations should run on the real implementation.

We cannot currently rely on on-site research, so early workflows and data are MVP assumptions. Mark each requirement as **Assumed**, **Configurable**, **Confirmed** or **Pending**. Do not represent assumed structures, fees, regulations or approval rules as TTU-approved facts.

Preserve useful existing work. Start with repository assessment, report findings and a proposed sequence, then wait for the product owner's review before major architectural changes or broad implementation. Deliver in small, coherent increments. Do not build every domain at once.

## Delivery approach

For every increment:

1. State the user and operational problem it addresses.
2. Identify affected roles, records, upstream/downstream workflows and unresolved assumptions.
3. Agree the smallest complete vertical slice (data model, backend rules/API, permissions, UI and documentation as applicable).
4. Implement while retaining working existing functionality.
5. Verify the slice at the appropriate level and record evidence and known gaps.
6. Update architecture, workflow and tracker documents; distinguish implemented from partial, planned, pending and blocked.

## Phase 0 — Repository assessment and product baseline

**Outcome:** a factual picture of the current project and a reviewed first implementation roadmap.

- Inspect directory structure, frontend/backend apps, models and relationships, APIs, authentication, permissions, UI, Docker/deployment configuration, environment handling, tests and documentation.
- Identify implemented features, partial features, UI-only placeholders, broken workflows, schema risks, security concerns and missing foundations.
- Record actual technologies and dependencies; reconcile them with the proposed stack instead of assuming a rewrite.
- Produce an implementation assessment and proposed sequence. Identify high-cost decisions and state what can proceed with documented assumptions.
- Present the assessment for product-owner review before major architectural changes or large-scale implementation.

**Exit checkpoint:** assessment reviewed; initial scope and first vertical slice agreed.

The phase 0 repository assessment found that the starting workspace contained only the product conversation, generated prompt and initial planning documents: no application code, schema, API, frontend, test suite or deployment setup existed. The recommendation was to preserve that context, establish a minimal runnable Django/DRF + PostgreSQL and React/Vite foundation, and proceed in tested vertical slices. Existing systems outside this workspace were not assessed. This is the historical baseline; the platform implementation now exists as described under [Current implementation progress](#current-implementation-progress).

## Phase 1 — Identity, access and institutional structure

**Outcome:** a coherent foundation shared by SMS and LMS.

- Define account, person, student identity and staff identity relationships; support multiple roles for one person.
- Implement role assignments with institutional, faculty, department and course scope as required.
- Model institution and organizational units, programmes, academic years, semesters and calendars in a configurable way.
- Implement an institution-scoped course catalogue and versioned programme course requirements, distinct from semester course offerings.
- Add audit foundations for sensitive changes.

**Dependencies:** repository assessment; decisions about identity and organizational model. Use illustrative seed data only and label it clearly.

## Phase 2 — Admissions and student administration

**Outcome:** applicant-to-student lifecycle with persistent records and controlled access.

Keep applicants, applications, offers, student profiles and programme enrolments as separate records. The state and workflow rules below are MVP definitions, not confirmed TTU policy; keep unconfirmed outcomes configurable.

| Application status | Meaning and next step |
|---|---|
| `draft` | Applicant is preparing a private application; can be edited before submission. |
| `submitted` | Applicant submitted the required information/documents; assigned admissions officer may start review. |
| `under_review` | Admissions officer is reviewing; may return for correction, approve for offer or reject. |
| `returned_for_correction` | Applicant receives a visible explanation, edits and resubmits as a new numbered submission version. |
| `approved_for_offer` | Application is approved to receive a separate offer; it is not an accepted offer or a student record. |
| `rejected` | Terminal decision; explanation is visible to applicant. Appeals/reversals need an explicit authorized history event or a new application. |
| `onboarded` | Accepted offer completed the controlled onboarding transaction and student profile/enrolment handoff. |

`waitlisted`, application withdrawal and appeal/reversal are product-policy candidates, not currently implemented application states. Offer status is separate (`issued`, `accepted`, `declined`, `expired`, `withdrawn`); issuance and applicant acceptance/decline are implemented, while expiry/withdrawal actions await policy and authority decisions. Submission, review, offer and onboarding events retain actor/time/status history; internal review notes and applicant-visible messages remain separate.

| Record | MVP lifecycle / rule |
|---|---|
| Application | `draft` → `submitted` → `under_review`; review may return it for correction, approve it for an offer, or reject it. Submission versions and decisions are immutable history. `onboarded` is reached only after successful controlled onboarding. |
| Offer | Separate from application status. An approved application may receive one issued offer; the applicant can accept or decline. Acceptance alone does not create a student. Optional response deadlines and conditions are recorded. |
| Student profile | Created or linked only through onboarding after an accepted offer. The account UUID is the technical key; the student identifier is a separate institution-facing value. |
| Programme enrolment | Effective-dated history for the selected cohort; not an applicant status or a mutable current-programme label. |

Applicants can manage their own drafts/corrections, submit applications, view released outcomes and offers, and respond to their offers. Assigned admissions officers review only within their institution. Reviewer-only notes stay private; applicant-visible explanations are separate. Applicants cannot review their own case, even if they also hold an admissions role. Onboarding currently requires an institution-assigned Registrar, an active applicant account/profile, an accepted offer, an open cohort, and an active identifier rule covering the cohort entry date. Registrar authority and the cohort-entry date behavior are assumptions pending TTU confirmation.

Applicant registration, profiles, public selection of active programmes with open cohorts, private draft application create/list/edit, document handling and institution-scoped review are implemented. Applicants submit/resubmit only after required files are present; assigned officers can start review, request corrections, approve for offer or reject. Immutable history separates applicant messages from internal notes. Assigned admissions officers can issue one offer for an approved application, with optional response deadline and conditions; applicants can view and accept or decline their own offer. Offer responses are audited and do not create student records. The applicant portal provides a printable offer summary; official TTU letter template and wording require approval. Expiry and withdrawal operations are not enabled pending policy. Applicants cannot review their own applications. Drafts and reviewed applications remain distinct from offers and student records. Current 10 MB/file-type limits and admissions outcome rules are implementation defaults pending TTU confirmation.

- Applicant accounts, application forms, programme selection and private document uploads.
- Review, return-for-correction, decision workflow, offer issuance and applicant acceptance/decline.
- Configurable student identifiers: rule components, transactional sequence allocation, institution-scoped uniqueness, immutable issued values, retry-safe onboarding and legacy import/reconciliation behavior are described under [Student identifier and controlled onboarding](architecture.md#student-identifier-and-controlled-onboarding). Official TTU format and sequence rules remain pending.
- Controlled onboarding from an accepted offer through an institution-assigned registrar. The transaction creates or links a student profile, issues an identifier only from a configured effective-dated rule, grants the student role, creates or reuses cohort enrolment, writes audit/history and moves the application to `onboarded`. Retry returns the existing onboarding result. Registrar authority and cohort timing are initial assumptions pending TTU confirmation.
- Institution-scoped student identifier rules are managed through `/api/v1/student-identifier-rules/` by assigned registrars. No default TTU rule is seeded; onboarding fails closed until a valid active rule covers the cohort entry date.
- Student profile, status and academic history foundations: expose a self-only `/api/v1/student-workspace/` read view for active institution-scoped student roles, returning the student identifier/status, institution, effective-dated programme enrolments, cohort/start/end periods and recorded period standings. Keep enrolment and standing history read-only in this view; do not infer progression or show unpublished grades or staff notes.

**Dependencies:** identity, programme structure, document access and admissions assumptions.

## Phase 3 — Academic operations and registration

**Outcome:** semester-specific teaching assignments and student registrations drive class lists.

- Course catalogue and curriculum requirements are implemented and visually verified under TTU-1-19 + TTU-FE-1-08. Build each semester's course offerings separately from those reusable definitions.
- TTU-3-02 implementation: institution-scoped course offerings attach to one semester, optionally a programme and a matching published curriculum requirement. Offering codes are unique within a semester. Planned offerings open only for active courses in published academic years; open offerings can close. Optional class groups belong to one offering, use per-offering codes and optional capacity, and can be paused/restored while the offering is open. The new `course-offerings` and `class-groups` APIs are surfaced in the registrar Course offerings workspace. These defaults are implementation assumptions pending TTU confirmation.
- Lecturer assignments and assigned-course access remain TTU-3-03; they are not implied by creating an offering.
- TTU-3-04 registration policy rules are institution-scoped, audited and configurable by optional programme/semester, dates, credit limit, prerequisite/prior-pass/clearance flags and approval path. Defaults remain assumptions.
- TTU-3-05 provides a self-only, non-persistent student eligibility preview for selected offerings. It evaluates active student profile/enrolment, course/year/offering and class-group availability, semester and applicable rule dates, curriculum membership, and aggregate selected credits. Missing prerequisite graph, official results and finance clearance are returned as pending evidence when required; they are not treated as passed.
- TTU-3-06 implements one student request per semester with selected offerings, server-side eligibility recheck, automatic approval or role-scoped HOD/Dean/Registrar review, returned-for-changes resubmission, immutable event history and audit events. The complete matched registration-rule settings and course selection are snapshotted per submission. This scope and the single-request-per-semester rule are assumptions pending TTU confirmation.
- TTU-3-07 derives approved class lists directly from approved registration items, so approval updates the student course schedule and staff roster without a duplicate synchronization table. The scoped report includes per-offering enrolment counts and CSV export; pending or returned requests are excluded. Timetable meetings are modeled under TTU-3-08.
- TTU-3-08 models weekly course sessions with optional class-group assignment, activity, weekday, local time and venue. Same-offering/group overlaps and venue conflicts are blocked; cancellation/restoration is audited and history is retained. Students see sessions for approved offerings, lecturers see active assigned offerings, and authorized academic roles see institutional or organizational scope. Student-to-group assignment, individual lecturer assignment per session, room inventory, and student/lecturer conflict checking remain future policy-dependent extensions.
- Keep prerequisite, prior-pass and finance-clearance checks fail-closed when required evidence is unavailable; approval routing is configurable according to the selected rule.
- Preserve timetable, class-list, registration status and approval history.

**Dependencies:** student lifecycle, academic calendar and offerings. Financial clearance behavior remains configurable until confirmed.

## Phase 4 — LMS core and SMS synchronization

**Outcome:** approved course registration opens the corresponding learning space.

- Create LMS spaces from course offerings and provision access for assigned lecturers and approved students.
- Publish materials and course announcements; configure assignment briefs with optional opening/deadline times and allowed formats for assigned course lecturers.
- Accept authorized, privately stored and validated submissions in the next LMS slice; assignment setup does not itself imply upload or deadline enforcement.
- Provide lecturer review, feedback and basic quizzes/assessments.
- Track synchronization state and handle retries safely if implemented asynchronously.
- Keep official registration in SMS and define a controlled path for LMS marks entering result processing.

**Dependencies:** course offerings, lecturer assignments, approved registrations and file-security foundation.

## Phase 5 — Attendance, examinations and official results

**Outcome:** traceable academic participation and governed results publication.

- Record attendance sessions against scheduled activities; capture recorder, timestamp and correction history.
- Configure assessment components and grading rules by applicable cohort/academic period.
- Lecturer mark entry and submission, review and approval chain, controlled publication and correction workflow.
- GPA/CGPA, resits/referrals, incomplete results, progression and transcript foundations as validated.
- Preserve grading-rule versions so historical approved results retain their original basis.

**Dependencies:** offerings, registration, scoped permissions and institution-approved rule assumptions.

## Phase 6 — Finance and institutional reporting

**Outcome:** financial visibility with auditable charges and payment reconciliation.

- Configurable fee structures and charges by relevant period, programme, level or student category.
- Invoices/statements, payment recording, provider/bank reconciliation, receipts, adjustments and approved refunds.
- Verify external payment notifications before posting; keep a traceable transaction history.
- Role-scoped academic, operational and financial reports.

**Dependencies:** student identities, academic periods, finance roles and validated fee/payment processes. Provider integrations are selected later.

## Phase 7 — Technical-university extensions and integrations

**Outcome:** extend the proven core to specialized operations.

- Final-year project lifecycle: proposals, review, supervisor assignment, milestones, feedback, presentations and assessment handoff.
- Industrial attachment: partner organizations, placements, logbooks, university/industry supervision and completion records.
- Laboratory/workshop sessions, equipment allocation and practical assessments where prioritized.
- Notifications and integrations (email, SMS, mobile money/banks, conferencing and other existing university systems) based on validated needs.
- Consider library, hostel, HR/payroll, procurement, inventory, maintenance, research, alumni, helpdesk and transport as separately scoped roadmap items.

**Dependencies:** confirmed priority, operational owners, data exchange needs and core identity/academic records.

## Phase 8 — Production readiness and institutional rollout

**Outcome:** the product can be operated responsibly in an agreed TTU environment.

- Validate security, permissions, audit, performance and operational failure handling.
- Define migration scope, mappings, data quality checks and reconciliation with source records.
- Confirm hosting (university-hosted, cloud or hybrid), access ownership, environment management and release procedures.
- Establish monitored backups, restore exercises, incident response, disaster recovery, support and training.
- Conduct stakeholder workflow validation and user acceptance using real institutional rules when available.
- Prepare a controlled rollout, support plan and handover documentation.

**Exit checkpoint:** operational, institutional and acceptance criteria approved by the appropriate stakeholders. A successful demo alone is not production readiness.

## Cross-cutting requirements

- **Security and privacy:** least privilege, resource-level authorization, private documents, backend validation, safe secrets, secure sessions/tokens and consideration of Ghana's Data Protection Act, 2012 (Act 843).
- **Data integrity:** explicit business services, transactions and database constraints; no silent edits to approved results or financial records.
- **Reliability:** idempotent integrations, retryable asynchronous work where needed, visible failure/synchronization state and audit trails.
- **Accessibility/connectivity:** mobile-first responsive experiences, lightweight pages, downloadable resources and resilient uploads where practical.
- **Frontend delivery:** pair role-facing screens and API wiring with the backend workflow that enables them. Track these slices in the frontend sections of [Master-Tracker.md](Master-Tracker.md); do not treat a successful frontend build as a browser workflow check. Keep browser walkthroughs and role-specific evidence as explicit tasks.
- **Documentation:** keep actual architecture, API, permissions, workflows, setup, deployment, testing and open questions aligned with implementation.
- **Quality evidence:** verify each meaningful workflow at the relevant layer; test data behavior and API outcomes, not just page rendering.

## Scope and sequencing guidance

SMS foundations precede broad LMS features because identity, course structure, offerings and approved registration determine who should teach and learn in each space. The LMS is still designed into the shared model from the start. The core release should prove connected workflows rather than maximize module count. Projects, attachment, research and peripheral administration should not delay identity, admissions, registration, teaching, results and finance foundations.

## Review and change control

Keep a decision/assumption log and update `Master-Tracker.md` as work proceeds. When a major requirement remains unclear, ask a focused question before committing to a costly policy or architecture. For smaller uncertainties, choose a reversible configurable assumption and record it. Any change to phase order should state its dependency or validated reason.

## Current implementation progress

The Phase 0 assessment found no application code in the starting workspace. The implementation now includes local Compose setup, Django/DRF API, email identity and scoped roles, institutional structure, academic calendars, course catalogue and versioned curriculum requirements, semester-specific course offerings and class groups, cohorts, effective-dated programme enrolment and period standing, admissions through offer acceptance and registrar-controlled onboarding, configurable identifier and registration rules, a student eligibility preview, submitted course registrations and scoped approval history, audited learning-space setup and membership, scoped course materials, announcements, discussions, assignment setup and private assignment submissions, audit history, JWT endpoints, and the React admissions/onboarding and academic-administration portal. TTU-4-04 assignment setup was visually confirmed by the product owner. TTU-4-05 migration/system checks, frontend build and visual review remain pending because Docker is unavailable and local dependencies are not installed. The institutional API suite has 36 previously passing tests. Product owner visual walkthroughs have confirmed registration and LMS workflows through TTU-FE-4-04; TTU-4-05 awaits local and browser verification. Demo records remain clearly illustrative. Git tracking remains deferred as requested. Official TTU identifier, calendar, offering/class-group policy, student standing and production deployment choices remain pending confirmation.

Calendar, cohort, curriculum, offering, registration-policy, timetable, student-history and LMS invariants are documented in [architecture.md](architecture.md). Phase 1 is complete apart from the two Git tasks deferred at the user's request; Phase 2 and Phase 3 are complete, including the integrated TTU-FE-3-09 browser walkthrough. TTU-4-01 implements institution-scoped, audited learning spaces linked one-to-one with course offerings and provides the registrar create/overview screen, visually confirmed by the product owner. TTU-4-02 scopes access to approved student registrations and active lecturer assignments and reports a live synchronization state. TTU-4-04 assignment setup has also been visually confirmed by the product owner. TTU-4-05 private submission/history workflows have been implemented and added to the walkthrough, but backend/system checks, frontend build and visual confirmation remain pending in this environment.

