# TTU Integrated University Management & Learning Platform

## Purpose and status

This document records the implemented architecture and planned domain boundaries for the platform being developed for Takoradi Technical University (TTU). It reflects the product direction and technical discussion in `the-chat.md` and `the-prompt.md`.

The target is a dependable university operations product. A demonstration should exercise the actual product workflows, not a separate prototype. The current implementation is Django/DRF, PostgreSQL and React/Vite in Docker Compose, with a modular-monolith backend. Production deployment topology and institutional architecture approval remain pending. Institutional workflows and policies that have not been validated are labelled as assumptions or pending decisions below.

## Architectural goals

- Support real university administration, academic operations, teaching and learning, and technical-university activities through connected workflows.
- Keep authoritative student and academic records consistent and traceable.
- Reuse one institutional identity and shared academic data across the SMS and LMS.
- Reflect different institutional responsibilities through scoped permissions and approvals.
- Start with an architecture a small team can build and operate; add complexity only when scale or validated needs justify it.
- Work well on mobile and with constrained connectivity, especially for students and lecturers.
- Keep institutional configuration and policy out of hardcoded assumptions where practical.
- Preserve useful existing code. Repository-specific architectural decisions remain pending the requested codebase assessment.

## Proposed system shape

Use a **modular monolith** as the initial backend architecture, with a shared authoritative PostgreSQL database and a versioned API. Keep SMS and LMS responsibilities distinct within the system while sharing identity, institutional structure and course-offering data.

```text
Administrative portal ─┐
Lecturer portal ────────┼── React web experience / responsive PWA
Student portal ────────┘              │
                                      │ HTTPS, versioned API
                         Django + Django REST Framework
             ┌────────────────────────┼────────────────────────┐
             │                        │                        │
       SMS domains                 LMS domains           Shared services
       admissions                  course spaces         identity/access
       students                    content               notifications
       academics                   assignments           documents
       registration                quizzes/feedback      audit/reporting
       results/finance             discussions            integrations
             └────────────────────────┼────────────────────────┘
                                      │
                                  PostgreSQL
                Redis / background workers / private file storage
```

The diagram is logical, not a deployment commitment. The exact frontend packaging, hosting, storage provider and production topology should be chosen after repository inspection and stakeholder validation.

### Current implementation state

The implementation includes a Django/DRF backend, JWT endpoints, central email accounts and scoped role assignments, institutional and academic structure, an append-only audit foundation, and a React admissions portal. Applicants can register, choose open programme cohorts, maintain drafts, submit/resubmit when required documents are present, and upload supporting files. Assigned admissions officers can review cases only in their institution; applicant-owned cases cannot be self-reviewed. Return, approve-for-offer and reject actions create immutable decision history with numbered submission versions, separate applicant messages and internal notes, and audited status transitions. Assigned officers can issue one offer for an approved application; applicants can view and accept or decline their own offers. Offer history is immutable and audited. A registrar assigned to the institution can onboard an accepted offer when its cohort is open and a configured identifier rule covers the cohort entry date. The transaction creates or links an institution-specific student profile, allocates a configured identifier where needed, assigns the student role, creates or reuses an active cohort enrolment, records history/audit and marks the application onboarded; retries return the existing result. No official TTU identifier format or default rule is assumed. Student identifier rules are registrar-scoped and versioned; a rule cannot change after it allocates identifiers. A printable offer summary is provided, while official offer terms/template remain pending TTU approval. Applicant views exclude reviewer-only notes and do not expose student identifiers. Applicants see their own files; an admissions officer can retrieve files only in an institution to which they are actively assigned. Document requirements are institution-scoped and configurable by admissions officers or registrars. File bytes use a local private Docker volume, are not exposed by static/public media URLs, and are streamed through an audited, attachment-only API endpoint. Uploads are currently limited to signature-checked PDF/JPG/PNG files up to 10 MB; TTU's operational document rules remain unconfirmed. Production object storage, encryption and backup practices remain rollout work. Academic calendars, curriculum, cohorts, student programme enrolment and period standing remain in place. Git tracking remains deferred because this workspace has no Git repository. This is development scaffolding, not production-ready software.

## Main domains and boundaries

### Shared institutional foundation

- **Identity and access:** one authenticated account may be linked to an institution-specific student profile and programme-enrolment history while holding other staff roles. Authentication is separate from institutional roles and assignments. Active role assignments carry institution, faculty or department scope and effective dates; role changes are audited. Authorized platform administrators use the account directory and role-assignment interface to administer them, while backend permissions remain authoritative. Institution, campus, faculty, department and programme screens use the same scoped APIs; users can browse their allowed scope and only users with institution-management capability can write. Institution creation is reserved for global platform administrators. The internal UUID remains the technical key; a student-facing identifier is issued only through configured, registrar-controlled onboarding.
- **Organisation and academic periods:** institution, optional campus, faculty/school, department, programme, calendar track, academic year, semester and calendar events. A calendar track may have its own concurrent academic-year cycle; closed years and semesters remain queryable. Semester dates belong within their academic year; event dates belong within their year and optional semester. Registration and offerings reference explicit academic periods rather than floating dates.
- **Course catalogue and curriculum:** reusable course definitions are institution-scoped. A curriculum version maps courses with optional recommended level/period, version-specific credits, and required/elective designation. Published curriculum contents are protected from edits. These records remain separate from a course actually offered in a particular semester.
- **Notifications, documents, audit and reporting:** applicant files are stored privately and served through resource-authorized, audited download endpoints; document requirements can be configured by institution. Immutable admissions decisions separate applicant-visible messages from internal reviewer notes. Offers have a separate audited lifecycle, and the applicant portal renders a printable offer summary. Audit events are append-only and available through a read-only, institution-scoped API and browse/detail workspace for platform administrators and institution-level registrars or Academic Affairs. Dean/HOD audit access remains unavailable because current audit records do not preserve faculty/department scope; that should be added before widening access.

### SMS: authoritative institutional operations

- Admissions and applicant records.
- Student onboarding, student identity and status.
- Programme enrolment, academic registration and course offerings.
- Lecturer assignment, timetable and attendance administration.
- Assessment aggregation, result submission, review, approval and publication.
- Student finance records, charges, invoices, payments, reconciliation and receipts.

The SMS is authoritative for official student identity, academic registration, academic history and officially published results. Financial posting and correction processes must be auditable; payment records should be corrected through explicit reversal or adjustment workflows rather than silent overwrites.

### LMS: teaching and learning activity

- Learning spaces associated with semester course offerings.
- Learning materials, announcements and discussions.
- Assignments, supported file submissions, quizzes, marking and feedback.
- Learning activity and engagement information.

The LMS should only expose course spaces to appropriately enrolled students, except for explicitly designated open resources. LMS assessment activity may contribute marks to official results only through a defined, authorized integration and approval workflow.

The initial LMS slice models one learning space per course offering. Institution-scoped academic managers create and review spaces; creation and edits are audited. Space access is derived live from approved course registration items and current effective-dated lecturer assignments. The API reports a live synchronization check instead of storing duplicate membership rows, so approval or assignment changes are reflected on the next request and cannot leave stale memberships.

Learning materials and announcements are created and edited by currently assigned lecturers and read by active course participants. Discussions are available to approved students and assigned lecturers in the same space. Content endpoints derive their accessible spaces from those source records; organizational staff visibility of a space does not grant access to its course content. Materials support notes and external links; private file attachments are handled in the later assignment/submission workflow.

Course assignments are configured inside a learning space by its currently assigned lecturer. A brief stores instructions, optional opening/deadline timestamps, a required non-empty list of supported formats, and draft/published visibility. Deadlines must follow opening times. Students can read published briefs for their approved course spaces; drafts remain lecturer-only. Each upload creates an immutable numbered attempt with a server timestamp, sanitized filename, size, content type and SHA-256 value. Files are limited to 10 MB, checked against the allowed extension and file contents, and stored in the private media volume with no public URL. Students can access only their own attempts; current lecturers assigned to the course can review/download its submissions. Opening times and deadlines are enforced at submission, including a strict due-time cutoff. The supported-format list is configurable per assignment; the 10 MB limit and strict cutoff are initial implementation choices pending TTU validation. Grading, feedback and official results remain separate later workflows.

The first LMS slice models one learning space per course offering. Institution-scoped academic managers create and review spaces; creation and edits are audited. Membership synchronization from approved registrations and lecturer assignments is the next slice, so creating a space alone does not grant student or lecturer access.

### Technical-university extensions

Plan for final-year project lifecycles, industrial attachment, laboratories/workshops, equipment and practical sessions. These depend on student, programme, staff and course foundations. Their detailed scope and sequence are to be validated; the initial release should prioritize the connected core academic lifecycle.

Library, hostel, HR/payroll, procurement, inventory, maintenance, research, alumni, helpdesk and transport are potential roadmap domains, not assumed first-release commitments.

## Core data concepts

The current records and intended boundaries are:

- **User account**: credentials and account status.
- **Person / institutional identity**: person-level information and links to student or staff records.
- **Role assignment**: institutional role with scope, such as institution, faculty, department or assigned course; roles should be combinable for one account.
- **Applicant and student**: keep applicants distinct from enrolled students; onboarding creates or links an official student record through a controlled transition.
- **Academic organisation**: faculty, department, programme, academic level, academic year and semester.
- **Course and curriculum**: programme curriculum versions have explicit effective dates and lifecycle state; each intake cohort records its selected curriculum version and entry semester. Course catalogue entries and versioned curriculum requirements are implemented, kept distinct from course offerings in a particular academic period.
- **Course offering**: a course catalogue entry scheduled for one semester, with an institution-scoped offering code, optional programme and optional curriculum-requirement link. Offerings and class groups are separate from catalogue courses and curriculum requirements. Lecturer assignments, class lists and timetable sessions attach to the offering; LMS space, attendance, assessments and results remain later slices.
- **Course registration**: student's requested and approved registration for an offering, with eligibility and status history.
- **Course registration request**: one student-owned submission per semester, linked to the matching programme enrolment, applicable registration-rule snapshot and selected course offerings. A request is pending approval, approved or returned for changes. Automatic rules approve at submission; HOD, Dean and Registrar rules route decisions to an active role assignment matching the programme's department/faculty or institution. Every submission, resubmission and decision has immutable history and an audit event. Eligibility is checked again at submission. A request returned for changes may be edited and resubmitted; its prior selected course set remains in history. Class-group assignment and class-list updates are separate later work.
- **Assessment and result**: preserve component marks, calculation rules/version, review and approval state, publication state, and correction history.
- **Financial transaction**: charges and payment events with reconciliation status and traceable corrections.

Academic years, semesters, calendar revisions, grading configurations and student cohorts must retain historical context. Student programme enrolment and period standing are historical records, not mutable labels. Changing a current policy must not silently rewrite prior approved results.

### Calendar, curriculum and cohort history

- Academic years are dated records within a calendar track with draft, published and closed lifecycle. A new cycle creates new records; prior periods are retained. Whether overlapping periods are prohibited remains subject to TTU calendar policy.
- A semester is the initial academic-period type and owns the canonical registration window. Dated events such as teaching blocks, examinations, breaks and deadlines belong to an academic year and may belong to a semester. Do not duplicate the semester registration window as a calendar event.
- Registration policy is stored as institution-scoped rules with optional programme and semester scope, optional opening/closing dates, maximum credits, prerequisite/prior-pass/financial-clearance flags and an approval mode (automatic, HOD, Dean or Registrar). Missing dates mean no additional rule-level date bound; the semester's canonical registration window remains separate. These values and defaults (including 24 credits, prerequisite checks and HOD approval) are MVP assumptions, not confirmed TTU policy. Rules are configurable and audited. Rule application precedence is described with the eligibility preview below and remains pending TTU confirmation.
- The student eligibility preview (`POST /api/v1/student-registration-eligibility/`) is self-only and does not create a registration. It checks active student profile/enrolment across the target semester, course/academic-year availability, class-group availability, semester and matched-rule date windows, curriculum membership and combined selected-course credits. Rule precedence is combined programme+semester, semester-only, programme-only, then institution-wide; duplicate active rules at the same scope block the preview. This precedence is an implementation assumption pending TTU confirmation. A required prerequisite check, prior-pass check or financial clearance is reported as pending because the project does not yet contain prerequisite relationships, official result history or finance clearance records. Pending evidence never displays as passed. Registration submission and approval remain separate work.
- Student submissions are available through `/api/v1/student-course-registrations/`; the student can retrieve only their own requests and history. Submission reruns eligibility, accepts pending approval-path checks but blocks any other pending or blocked requirement. A request stores the chosen approval mode/rule so later policy edits do not change its routing. One request per student and semester is an MVP assumption. Scope, approval authorities, request re-submission semantics and the one-request-per-semester rule remain pending TTU confirmation.
- `/api/v1/registration-approval-queue/` only returns pending requests that match the caller's active HOD/department, Dean/faculty or Registrar/institution assignment. Decision routes are `/api/v1/student-course-registrations/{id}/approve/` and `/reject/`; returning a request requires a student-visible explanation. Approval history records each request decision and each submitted course set.
- `/api/v1/course-class-lists/` derives live class lists and offering counts from approved registration items; it does not copy registrations into a second enrolment table. Students see only their own approved course offerings, lecturers see active assigned offerings, HODs/Deans see their department/faculty, and institutional academic managers see their institution. Pending and returned requests do not appear. The portal provides a CSV report. Course/semester visibility is available now; the timetable session slice adds weekly meeting times and venues.
- **Timetable session**: a weekly recurring meeting for one course offering, optionally limited to one class group, with activity type, weekday, local start/end time and free-text venue. Sessions are institution-managed, audited, and may be cancelled/restored without deleting history. End time must follow start time; overlaps are blocked for the same course/group and for a venue in the same institution. Room names are not yet validated against a facility inventory. A student with an approved offering sees its sessions, including group-specific options where present; the platform does not yet assign a student to a class group or check student/lecturer timetable conflicts. This is an MVP foundation pending TTU validation of calendar, room and group-allocation policies.
- `/api/v1/timetable-sessions/` serves role-scoped weekly schedules: a student sees sessions for their own approved registrations, a lecturer sees active assigned offerings, HOD/Dean see department/faculty scope, and Registrar/Academic Affairs see their institution. Authorized institutional managers can create sessions and cancel/restore them. Cancelled sessions remain visible in schedules with a clear label. No daily date-specific exception, holiday override, or room directory is modeled yet.
- Course offerings point to an explicit semester; they do not copy semester registration dates. A planned offering can open only when its course is active and its academic year is published. Open offerings can close; closed records are retained. An optional curriculum link must be a published requirement for the same course and selected programme, effective at the semester start.
- A class group is a section inside one course offering. Its code is unique within that offering and its capacity is optional. Group selection is available only when the parent offering is open and that group is marked available. Group structure is set while the offering is planned; an open offering permits pausing/restoring group availability. These are initial operational assumptions; TTU's offering codes, class-group meaning/capacity policy, cross-programme sharing and approval owner need validation.
- A programme intake cohort links a programme, entry semester and selected versioned curriculum. It is distinct from academic level, class group, course offering and course registration. A repeater retains their original cohort.
- Programme curricula have effective dates and explicit versions. Later curriculum changes do not silently move existing cohorts or reinterpret history. Published curriculum mappings are preserved.
- Student programme enrolment is effective-dated history. Ending, transferring, changing programme or readmitting creates a traceable transition/new record; prior enrolments are retained. Period standing records the configured standing/level for a specific period; calendar rollover alone does not imply progression.
- The student workspace is self-service and institution-scoped: an authenticated user with an active student role can read only their own student profile, programme-enrolment history and recorded period standings through `/api/v1/student-workspace/`. The initial view does not expose staff notes, infer academic progression or present unpublished grades/results.
- The MVP assumes a semester-based calendar and allows multiple tracks. TTU's calendar labels/dates, study-mode tracks, registration windows, cohort identity, progression/standing codes, repeater/readmission rules and curriculum-transition authorities are pending confirmation.

### Student identifier and controlled onboarding

- The central account UUID remains the technical key. A student identifier is a separate institution-facing value attached to a student profile; it is not an application ID, enrolment ID or assumed login key.
- A separate student profile is created/linked only through authorized onboarding after an offer is accepted. Offer acceptance alone does not create a student or issue an identifier.
- Identifier rules are institution-scoped and versioned. The implemented rule supports an ordered constrained list of `institution_code`, `entry_year`, `programme_code` and `sequence`, plus prefix, separator, sequence width/scope and effective dates. No default or official TTU format is assumed; onboarding fails closed unless a registrar has configured an active rule covering the cohort entry date.
- Allocate sequences transactionally, enforce institution-scoped uniqueness, never recycle issued numbers, and preserve the rule version with the generated value. Rule edits are blocked after allocation; subsequent formats use a new rule. Retries of the same onboarding return its existing profile/identifier/enrolment without consuming another sequence.
- Onboarding is currently restricted to an institution-assigned Registrar (an implementation assumption pending TTU confirmation). It links/creates the student profile, assigns the student role, creates or reuses the active cohort enrolment, records immutable application/onboarding history and audit events, and marks the application `onboarded` atomically.
- Official structure, allowed characters, sequence reset/scope, rule approval authority, external-system constraints, legacy-ID reconciliation and treatment of transfers/readmissions remain pending. No birth date, gender, nationality or name is used in the identifier by default.

## Key workflows and system interactions

1. An admissions officer reviews an application; an offer is accepted; onboarding creates the official student record and configured student identifier.
2. A student previews course eligibility; backend rules check available status, programme/curriculum, registration dates and credit limits, while missing prerequisite/result/finance evidence is surfaced as pending. On submission, eligibility is checked again; matching approval roles review the request, which is retained with its decision history. Class-list synchronization follows as a separate step.
3. Approved registration synchronizes the student into the matching LMS course space. The LMS does not become a second source of truth for registration.
4. A lecturer publishes learning activities and assesses work in the course space. Any marks destined for official records are submitted through an explicit controlled results workflow.
5. Results are reviewed, approved and published by authorized roles. Published-result corrections require an auditable process.
6. Finance records charges and verified payments, reconciles them, issues receipts and produces statements. External payment notifications must be verified before account balances change.

Cross-domain updates must be transactional where appropriate. For asynchronous work, use retry-safe operations and track synchronization status. A transactional outbox and background workers are options where the assessed codebase and failure modes justify them; they are proposed reliability mechanisms, not a precondition for the first implementation increment.

The identifier and onboarding constraints in [Student identifier and controlled onboarding](#student-identifier-and-controlled-onboarding) apply to the admissions and student-record integration.

## Roles, permissions and audit

Use role-based access control supplemented by resource-level and organizational scope. Illustrative roles include platform administrator, Registrar, Academic Affairs, Finance Officer, Dean, HOD, lecturer, student, admissions officer, examinations officer and industrial liaison officer.

Separate technical administration from authority to alter institutional records. A lecturer may submit marks for assigned offerings without being able to alter approved results. A Dean's access is limited to an assigned faculty; an HOD's to an assigned department; a student to their own records and enrolled learning spaces. One person may hold several roles without multiple accounts.

Audit sensitive operations, including admissions decisions, changes to student records, registration approvals, attendance corrections, lecturer assignments, result submission/approval/publication/correction, financial transactions and permission changes. Record actor, action, affected resource, timestamp, and relevant before/after values or correction reason where appropriate.

## API, files and background work

- Use versioned API routes, consistent validation and error handling, appropriate HTTP status codes, pagination, filtering, search and API documentation.
- Enforce business rules and permissions on the backend; frontend validation is supplementary.
- Use database constraints and transactions for integrity. Keep complex business rules out of UI components.
- Store uploaded student and academic documents privately; validate file type, size and authorization on upload and retrieval.
- Use background workers for suitable long-running work such as notifications, report generation and retryable synchronization, once justified by the implementation.
- External payment, SMS, email, WhatsApp and conferencing services are integrations, not assumed choices. Verify provider callbacks and make processing idempotent.

## User experience and connectivity

Provide role-appropriate experiences rather than a single generic dashboard. Administrative users need operational queues, search, filters, approvals and reports; lecturers need assigned offerings, class lists, learning activities and grading; students need registration, timetable, materials, assignments, results, financial statements and notifications.

Prioritize responsive, mobile-first student and lecturer experiences. Keep pages lightweight, support downloadable materials and consider resumable uploads and offline access as the product and connectivity requirements are validated. Avoid nonfunctional controls and decorative features that do not support a workflow.

## Deployment and operations

The conversation proposes Django, Django REST Framework, PostgreSQL, React/Vite/Tailwind, and potentially Redis/Celery, Django Channels, object storage and Docker. Treat these as the working technical direction to reconcile with the existing repository, not a verified inventory or mandatory rewrite.

Production topology and hosting (university-hosted, cloud or hybrid) are pending. Plan for environment-based secrets, HTTPS, monitoring, database and file backups, restoration exercises, incident recovery, documented deployments and operational ownership. TTU should retain appropriate control over its data and be able to understand the infrastructure, source, licensing and vendor dependencies; contractual arrangements require stakeholder discussion.

## Security and data protection

Treat student, staff, financial and academic information as sensitive. Design for secure authentication and token/session handling, least privilege, resource permissions, input validation, protected files, rate limits where appropriate, secure production settings and auditable administration. Consider Ghana's Data Protection Act, 2012 (Act 843) and TTU requirements; this document is not a compliance determination.

## Assumptions, decisions and validation

Maintain an explicit distinction in requirements and implementation records:

- **Assumed:** plausible MVP behavior used until institutional research is possible.
- **Configurable:** behavior or structure intended to be changed through configuration.
- **Confirmed:** validated by an authorized TTU stakeholder.
- **Pending:** requires discovery, institutional decision or technical assessment.

Current assumptions include a semester-based technical-university lifecycle, HND/BTech and other configurable programme types, multiple levels and study modes, and the need for admissions, registration, results and finance workflows. These examples do not confirm TTU's exact organizational structure, regulations, grading, fees, student-ID format or approval chains.

Pending decisions include existing systems and integration/replacement scope, data migration, exact academic structure, identity/ID rules, registration and clearance policies, grading and result authorities, fee rules and payment providers, hosting, frontend deployment and operational ownership. Do not block independent foundational work; document and isolate assumptions until validated.

## Architecture decision checkpoints

Before committing to expensive or repository-wide changes:

1. Assess the current codebase and preserve useful implementation.
2. Validate the modular-monolith direction against actual repository structure and team needs.
3. Confirm core identity, academic structure, course-offering and result lifecycle models.
4. Decide which portals share a frontend deployment and component library.
5. Confirm integration reliability mechanisms and external providers as workflows require them.
6. Validate hosting, migration, backup, recovery and operational ownership before production deployment.

