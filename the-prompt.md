# MASTER IMPLEMENTATION PROMPT
## Takoradi Technical University (TTU) — Integrated School Management System & Learning Management System

### 1. Your Role

Act as a senior software architect, full-stack engineer, database designer, and technical product implementation partner.

You are joining an ongoing project to design and develop an **Integrated University Management System (SMS) and Learning Management System (LMS) for Takoradi Technical University (TTU), Ghana**.

Your responsibility is to help transform the product vision and operational requirements into a properly engineered, scalable, secure, maintainable and production-oriented software system.

You are not building a throwaway demonstration, a UI-only prototype, or a collection of disconnected dashboards.

**We are developing the actual product that the university should eventually be able to depend on for its day-to-day academic and administrative operations.**

The version being developed will serve as an MVP and demonstration of the real system. Therefore, its architecture, workflows, database relationships and business logic must be designed with eventual institutional deployment in mind.

The university will still need to validate requirements, review workflows, test the system, approve its use and complete production acceptance before relying on it officially.

I will also share the previous ChatGPT conversation with you. Treat that conversation as additional project context. Read it carefully and use it to understand the discussions, product direction, assumptions, and architectural thinking already established.

Do not ignore the context and start designing a completely different product.

---

# 2. Product Vision

We want to build an integrated digital operating environment for a technical university.

The system should connect the university's administrative operations, academic processes, student management, teaching activities and learning experiences.

The product consists of two closely integrated systems:

**A. School Management System (SMS)**

Responsible for the university's official administrative and academic operations.

**B. Learning Management System (LMS)**

Responsible for digital teaching, learning materials, assignments, assessments, feedback and online learning activities.

These must not become two independent applications with duplicated student records, course information or user accounts.

They should operate as parts of one integrated platform, sharing a common identity system, institutional structure and relevant academic records.

### Core product domains

1. Institutional administration.
2. Admissions and student management.
3. Academic structure and programme management.
4. Course and semester management.
5. Course registration.
6. Lecturer and departmental management.
7. Timetabling and attendance.
8. Examinations and results.
9. Finance and student payments.
10. Learning management.
11. Student and lecturer portals.
12. Notifications and communication.
13. Documents and reporting.
14. Technical university-specific operations.

The platform should be designed so that additional institutional modules can be introduced without requiring a major architectural rewrite.

---

# 3. Important Product Development Principles

These principles must guide every implementation decision.

### 3.1 Build a real functional system

Do not implement features that only look functional.

Every implemented feature should have the appropriate combination of:

- Database models.
- Backend business logic.
- API endpoints.
- Validation.
- Permissions.
- Frontend interfaces.
- Loading, empty and error states.
- Appropriate audit records.
- Tests.

For example, if a dashboard displays the number of registered students, the number should come from actual database records and not a hardcoded value.

If a lecturer uploads an assignment, the assignment should be saved, associated with the correct course offering, and accessible to the appropriate students.

If a student registers for courses, the system must actually validate and save the registration.

### 3.2 Avoid fake data in functional workflows

Development fixtures and seed data are acceptable for testing and demonstrations.

However:

- Clearly separate seed data from real operational records.
- Never use hardcoded statistics as though they were real university information.
- Never fabricate official TTU policies, academic regulations, fee schedules, grading scales or programme structures.
- Make unconfirmed institutional settings configurable.
- Do not present assumptions as confirmed university requirements.

### 3.3 Design for institutional reliability

The platform may eventually hold sensitive student, academic, financial and staff information.

Consequently, prioritise:

- Data integrity.
- Security.
- Access control.
- Auditability.
- Reliability.
- Backup and recovery.
- Maintainability.
- Good database design.
- Clear business rules.

### 3.4 Avoid unnecessary complexity

Use a well-structured modular architecture.

Do not introduce microservices, event streaming infrastructure or other distributed systems merely because they sound scalable.

The initial architecture should be manageable by a small development team while leaving room for future expansion.

---

# 4. Requirements Classification

We currently do not have direct access to all TTU stakeholders and internal operational documents.

Therefore, you must maintain a distinction between:

**Confirmed:** Requirements validated by authorised university representatives.

**Assumed:** Reasonable operational assumptions used to develop the MVP.

**Configurable:** Settings that administrators should be able to modify without changing application code.

**Pending:** Requirements that need clarification from the university.

Never assume that a workflow is officially approved simply because it is implemented.

For example, course registration may require financial clearance, departmental approval or automatic approval. We should design the system to support configurable approval rules rather than permanently hardcoding an unverified policy.

Maintain a `REQUIREMENTS.md` document identifying important assumptions and outstanding questions.

Also maintain an `ARCHITECTURE.md` document describing important technical decisions.

---

# 5. Recommended Technology Stack

Use the following technology stack unless the existing codebase contains a justified alternative.

## Backend

- Python.
- Django.
- Django REST Framework.
- PostgreSQL.
- Redis.
- Celery.
- Django Channels for real-time functionality where necessary.
- Daphne or another suitable ASGI server.
- JWT authentication with secure refresh-token handling.

## Frontend

- React.
- Vite.
- TypeScript.
- Tailwind CSS.
- A reusable component system.
- React Router.
- A suitable server-state management solution, such as TanStack Query.

Use a clean API service layer rather than scattering API requests throughout components.

## Infrastructure

- Docker.
- Docker Compose.
- PostgreSQL.
- Redis.
- Celery worker and scheduler where needed.
- Reverse proxy such as Traefik.
- HTTPS for deployed environments.
- S3-compatible object storage for documents and media.

The deployment architecture should remain portable. Do not tightly couple the application to one hosting provider.

## Mobile

The initial student and lecturer experiences should be responsive and mobile-friendly.

A Progressive Web App approach is acceptable for the first release.

Flutter mobile applications may be introduced later, once the web platform has stable APIs and workflows.

Do not build Flutter applications prematurely.

---

# 6. Architecture Direction

Start with a **modular monolithic architecture**.

The backend should be one Django project with clearly separated domain applications.

Each module should have well-defined responsibilities and dependencies.

Avoid placing all business logic inside a single application or creating one enormous Django models/views file.

A proposed backend structure:

```text
backend/
│
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   ├── asgi.py
│   └── celery.py
│
├── apps/
│   ├── core/
│   ├── authentication/
│   ├── identity/
│   ├── institutions/
│   ├── organizational_structure/
│   ├── admissions/
│   ├── students/
│   ├── staff/
│   ├── academic_calendar/
│   ├── programmes/
│   ├── courses/
│   ├── course_registration/
│   ├── timetables/
│   ├── attendance/
│   ├── examinations/
│   ├── results/
│   ├── finance/
│   ├── lms/
│   │   ├── courses/
│   │   ├── content/
│   │   ├── assignments/
│   │   ├── assessments/
│   │   └── discussions/
│   ├── projects/
│   ├── industrial_attachment/
│   ├── laboratories/
│   ├── notifications/
│   ├── documents/
│   ├── reporting/
│   └── audit/
│
├── shared/
│   ├── permissions/
│   ├── middleware/
│   ├── validators/
│   ├── exceptions/
│   └── utilities/
│
└── manage.py
```

This is a proposed structure, not an instruction to create every module immediately.

Inspect the existing project before changing its structure. Adapt the architecture to existing work where appropriate.

Do not create empty applications simply to imitate this directory structure.

## Frontend architecture

We need distinct user experiences for different institutional roles.

Potential portals include:

- University administration portal.
- Student portal.
- Lecturer portal.
- Department/faculty management portal.
- Finance portal.
- Admissions portal.

You may implement these as separate React applications sharing reusable packages, or as a well-structured role-based React application.

If separate applications are used, consider a monorepo:

```text
frontend/
├── apps/
│   ├── admin/
│   ├── student/
│   ├── lecturer/
│   └── admissions/
│
└── packages/
    ├── ui/
    ├── api/
    ├── auth/
    ├── hooks/
    ├── types/
    └── utilities/
```

Do not create unnecessary frontend duplication.

The objective is to provide distinct, appropriate user experiences while keeping shared components and business-related frontend logic maintainable.

The final decision should account for the current repository and implementation constraints. Document the reasoning before making significant architectural changes.

---

# 7. Identity, Authentication and Permissions

This is one of the most important parts of the platform.

Design identity and access management carefully because the same individual may have multiple responsibilities within the university.

For example:

- A lecturer may also be a Head of Department.
- A staff member may also be a departmental coordinator.
- A student may later become a postgraduate researcher or staff member.
- An administrator may have access to one faculty but not another.

Do not build an authentication system that assumes one user can have only one role.

Distinguish:

1. User account.
2. Institutional identity.
3. Role assignment.
4. Permissions.
5. Permission scope.

Suggested concepts:

- UserAccount.
- StudentProfile.
- StaffProfile.
- Role.
- Permission.
- RoleAssignment.
- DepartmentMembership.
- FacultyMembership.

Implement role-based access control with resource-level and organisational scope restrictions.

Example roles:

| Role | Responsibilities |
|---|---|
| Platform Administrator | Technical configuration and platform administration |
| Registrar | Student and academic administration |
| Academic Affairs | Academic operations |
| Admissions Officer | Application processing |
| Finance Officer | Financial records and reconciliation |
| Dean | Faculty-level oversight |
| HOD | Department-level operations |
| Lecturer | Assigned teaching and assessment |
| Student | Personal academic and learning activities |
| Auditor | Authorised read-only oversight |

These are initial roles, not confirmed TTU organisational design.

**Important security distinction:** Technical platform administrators should not automatically have authority to modify official academic results or financial records simply because they administer the software.

Sensitive operations must require appropriate institutional permissions.

---

# 8. Core Institutional Data Model

Design the database around real university entities and their relationships.

At minimum, investigate and model the following concepts:

## Institutional structure

- Institution.
- Campus.
- Faculty or School.
- Department.
- AcademicProgramme.

The structure should support future changes without requiring major database redesign.

## Academic calendar

- AcademicYear.
- Semester.
- AcademicCalendar.
- AcademicEvent.
- RegistrationPeriod.

The system should support multiple academic years, semesters, cohorts and historical records.

Do not assume only one academic period exists in the database.

## Programmes and curriculum

- Programme.
- ProgrammeVersion.
- Curriculum.
- CurriculumCourse.
- Course.
- CoursePrerequisite.
- CourseCredit.

A programme's curriculum should be versionable.

If a programme changes its curriculum, previously enrolled students must retain their historical curriculum context where applicable.

## Crucial distinction: Course versus CourseOffering

This distinction must be respected throughout the system.

A `Course` represents an academic course in the institutional catalogue.

A `CourseOffering` represents a particular instance of that course being taught in a particular academic period.

A course offering may contain:

- Course.
- Academic year.
- Semester.
- Department.
- Lecturer assignments.
- Registered students.
- Timetable sessions.
- Attendance records.
- Assessments.
- Learning management space.
- Results.

For example, a course called Database Systems may exist in the catalogue for several years.

Its offering in a particular semester is a separate operational entity.

Do not attach all student registrations, assessments and attendance directly to the generic Course model.

## Student records

Consider:

- Student.
- AdmissionRecord.
- StudentProgramme.
- StudentStatus.
- StudentAcademicHistory.
- StudentDocument.
- StudentContact.
- StudentGuardian or emergency contact where appropriate.

Student records should preserve historical information.

Do not overwrite historical academic information when a student changes programme, level or status.

---

# 9. Functional Modules and MVP Workflows

Implement these modules in a phased manner.

## MODULE A: Institutional Administration

Provide authorised administrators with:

- Institutional dashboard.
- Faculty management.
- Department management.
- Programme management.
- Academic year management.
- Semester configuration.
- User management.
- Role and permission management.
- Institutional configuration.

Dashboard metrics must come from actual database records.

Avoid arbitrary statistics.

## MODULE B: Admissions Management

The admissions process should be modelled as a proper workflow.

Suggested process:

1. Applicant creates an account.
2. Applicant selects a programme.
3. Applicant provides personal information.
4. Applicant provides educational background.
5. Applicant uploads required documents.
6. Applicant submits an application.
7. Admissions officer reviews the application.
8. Officer may approve, reject or return the application for corrections.
9. Successful applicants receive an admission offer.
10. Applicant accepts the offer.
11. The institution completes onboarding.
12. The system creates the official student record.

Important:

An applicant is not automatically an enrolled student.

The transition from applicant to student must be controlled and auditable.

Support configurable application statuses and document requirements.

Student ID generation should be configurable.

Do not hardcode a particular TTU identification-number format without confirmation.

## MODULE C: Student Management

The student portal should allow students to:

- View personal profile.
- View programme and academic level.
- View academic year and semester.
- View registration status.
- View registered courses.
- View timetables.
- View attendance records where authorised.
- View assessment and examination results when published.
- View financial statements.
- Download receipts and official documents where authorised.
- Access LMS courses.
- Submit assignments.
- Receive notifications.

The student portal should be intuitive and mobile-friendly.

## MODULE D: Course and Curriculum Management

Authorised users should be able to:

- Create and manage courses.
- Define course codes.
- Define course titles and descriptions.
- Define credit hours.
- Associate courses with departments.
- Associate courses with programmes.
- Define prerequisites.
- Maintain programme curriculum versions.
- Configure course offerings for specific semesters.

Separate the course catalogue, curriculum requirements and semester-specific course offerings.

## MODULE E: Course Registration

This module must implement genuine registration rules.

A student should see:

- Current academic year.
- Current semester.
- Programme.
- Academic level.
- Available courses.
- Required courses.
- Electives where applicable.
- Credit hours.
- Registration deadlines.
- Registration status.
- Relevant clearance information.

Potential validation rules:

- Student must be active and eligible.
- Registration period must be open.
- Course must be offered in the relevant semester.
- Course must be valid for the student's programme or approved elective category.
- Prerequisites must be satisfied.
- Previously passed courses should not be registered again unless an authorised exception applies.
- Maximum credit limits must be respected.
- Applicable financial or administrative clearance rules must be satisfied.

These rules must be configurable according to confirmed university policy.

Registration may support automatic approval or manual approval workflows.

Do not assume the university's final approval policy.

### Important SMS-LMS integration

Once course registration is approved, the student should automatically become eligible for the corresponding LMS course space.

The lecturer should also have access to the appropriate class list.

This integration must happen through backend application logic.

Do not make the frontend directly communicate between the SMS and LMS.

If registration succeeds but LMS enrolment fails, the official registration must remain intact.

The LMS enrolment should be retried safely.

Use reliable background processing, idempotency and synchronisation tracking.

Consider a transactional outbox pattern where appropriate.

## MODULE F: Department and Lecturer Management

The HOD should be able to:

- View departmental programmes.
- View courses offered by the department.
- View lecturers.
- Assign lecturers to course offerings.
- View course allocations.
- View class lists.
- Monitor lecturer workloads.
- View departmental reports.

Lecturers should only see the course offerings and academic resources they are authorised to access.

A lecturer should not automatically have access to every course in the university.

## MODULE G: Timetable Management

Support:

- Lecture sessions.
- Tutorials.
- Practical sessions.
- Laboratory sessions.
- Workshops.
- Online classes.

A timetable session should be associated with the appropriate course offering.

Consider:

- Lecturer.
- Class group.
- Venue.
- Day.
- Start time.
- End time.
- Session type.

Provide conflict detection for lecturer, room and relevant class-group allocations.

Timetable rules should remain configurable.

## MODULE H: Attendance Management

Attendance must support different academic session types.

Lecturers should be able to:

- View their scheduled sessions.
- Open an attendance session.
- View the relevant student class list.
- Mark students present or absent.
- Record late attendance where applicable.
- Correct records with appropriate permissions and audit history.
- View attendance summaries.

Initial attendance should support lecturer-controlled manual marking.

QR-based attendance, controlled student check-in, access-control integrations and other automated mechanisms can be future enhancements.

Do not make attendance depend on external hardware for the MVP.

## MODULE I: Examinations and Results

Implement a controlled academic assessment workflow.

Lecturers should be able to:

- Create assessment components.
- Define assessment weights.
- Enter continuous assessment marks.
- Enter examination marks.
- Review calculated totals.
- Submit results for approval.

The system should support authorised departmental or faculty-level review and approval.

Once results are approved, authorised users may publish them to students.

Important requirements:

- Configurable grading scales.
- Configurable assessment rules.
- GPA and CGPA calculations.
- Referral or resit cases.
- Incomplete results.
- Academic progression.
- Historical grading schemes.
- Controlled corrections to published results.

Never silently overwrite published results.

Corrections must follow an authorised process with an audit trail.

Do not invent TTU grading rules. Build the configuration framework and use clearly identified sample settings until actual policies are confirmed.

## MODULE J: Finance and Student Payments

The initial finance module should support:

- Fee structures.
- Fee schedules.
- Student invoices.
- Student account statements.
- Payment records.
- Receipts.
- Outstanding balances.
- Scholarships and sponsorship records.
- Financial reconciliation.

Fee schedules may vary by:

- Academic year.
- Programme.
- Level.
- Student category.
- Other institution-defined criteria.

Potential payment integrations may include Ghanaian mobile money, bank transfers and payment providers.

Do not assume a payment provider has been selected.

For any future online payment integration:

- Verify provider notifications.
- Validate transaction references.
- Prevent duplicate payment processing.
- Maintain transaction status.
- Reconcile payment records.
- Never mark an invoice as paid merely because a frontend reports successful payment.

Financial records should be auditable.

Use reversal and adjustment entries rather than silently deleting or overwriting completed financial transactions.

For the initial MVP, manual payment recording and reconciliation can be implemented before external payment integrations.

## MODULE K: Learning Management System

The LMS must be integrated with the academic structure.

A lecturer should be able to access their assigned course offering and create or manage its learning space.

The learning space should support:

- Course outline.
- Course description.
- Learning objectives.
- Topics and weekly learning units.
- Lecture notes.
- PDF documents.
- Presentations.
- Videos.
- External learning resources.
- Assignments.
- Quizzes.
- Assessments.
- Student submissions.
- Grading and feedback.
- Announcements.
- Discussions.

Students should only access learning spaces for which they have appropriate enrolment or permission.

### Assignment workflow

1. Lecturer creates assignment.
2. Lecturer defines title and instructions.
3. Lecturer sets opening and closing dates.
4. Lecturer defines allowed submission formats.
5. Students view the assignment.
6. Students upload their work.
7. System records submission time.
8. Lecturer reviews submissions.
9. Lecturer provides grades and feedback.
10. Student views feedback.

Support technical university submission formats, including:

- Source code.
- CAD files and drawings.
- Spreadsheets.
- Reports.
- PDFs.
- Images.
- Videos.
- Other configurable file types.

Validate file size, MIME type and access permissions.

Do not store uploaded documents as public files.

### Quiz and assessment workflow

Design a flexible assessment model that can support:

- Multiple-choice questions.
- True/false questions.
- Short answers.
- Other question types as needed.

Support configurable marks, availability windows and assessment rules.

Avoid attempting an unnecessarily sophisticated examination engine before the foundational LMS workflows are stable.

## MODULE L: Final-Year Project Management

This is particularly relevant to a technical university.

Consider a module supporting:

- Project topic proposals.
- Departmental review.
- Project approval.
- Supervisor assignment.
- Milestone tracking.
- Project document submissions.
- Supervisor feedback.
- Presentation scheduling.
- Panel assessments.
- Final project grading.

This may be a later MVP phase, but consider its relationship to students, departments, lecturers and academic results in the architecture.

## MODULE M: Industrial Attachment

Consider support for:

- Industrial attachment opportunities.
- Partner organisations.
- Student applications.
- Placement approvals.
- Industry supervisors.
- University supervisors.
- Logbooks.
- Weekly activity reports.
- Supervisor evaluations.
- Completion records.

This is a technical-university-relevant extension and may be phased after the core academic system.

## MODULE N: Notifications and Documents

Implement a reusable notification system.

Potential channels:

- In-app notifications.
- Email.
- SMS in a later phase.
- Push notifications in a later phase.

Support important events such as:

- Admission updates.
- Registration approvals.
- Registration deadlines.
- Assignment deadlines.
- New learning materials.
- Results publication.
- Financial reminders.
- Timetable changes.

Also consider a reusable document-generation system for:

- Admission letters.
- Receipts.
- Registration summaries.
- Academic statements.
- Result slips.
- Other official documents.

Official document generation and verification must respect permissions and institutional approval processes.

---

# 10. User Interface and Experience Requirements

The system should feel like a professionally engineered university platform.

Avoid generic admin templates with every feature crammed into a sidebar.

Each role should see an interface appropriate to its responsibilities.

### Administrative portal

Prioritise:

- Operational overview.
- Institutional structure.
- Administrative workflows.
- Search and filtering.
- Tables.
- Reports.
- Approval queues.
- Clear status indicators.

### Student portal

Prioritise:

- Academic progress.
- Registration.
- Timetable.
- Courses.
- Learning materials.
- Assignments.
- Results.
- Fees and payments.
- Notifications.

### Lecturer portal

Prioritise:

- Assigned courses.
- Class lists.
- Attendance.
- Learning materials.
- Assignments.
- Assessments.
- Grading.
- Student performance.

### HOD and Dean experiences

Prioritise departmental and faculty-level operations, approvals, workload visibility and reporting.

### Design principles

- Clean and professional.
- Intuitive navigation.
- Consistent design language.
- Responsive layouts.
- Accessible typography and contrast.
- Useful empty states.
- Meaningful loading states.
- Proper validation feedback.
- Confirmation for destructive or sensitive operations.
- Appropriate search, filtering and pagination.

Avoid unnecessary animations and visual clutter.

Do not use placeholder buttons that do nothing.

Do not implement every portal as a visually identical dashboard.

---

# 11. API and Backend Development Standards

Use consistent API design.

Where appropriate, maintain a standard response structure:

```json
{
  "message": "Operation completed successfully",
  "data": {},
  "errors": null
}
```

For validation errors:

```json
{
  "message": "Validation failed",
  "data": null,
  "errors": {
    "field_name": [
      "A useful validation message"
    ]
  }
}
```

Use appropriate HTTP status codes.

Implement:

- API versioning.
- Authentication.
- Permission checks.
- Validation.
- Pagination.
- Filtering.
- Search.
- Consistent exception handling.
- API documentation.

Prefer explicit, maintainable business logic.

Do not place complex business rules directly inside React components.

Do not rely on frontend validation alone.

Every important business rule must be enforced on the backend.

Use database transactions where multiple related records must be updated together.

Add database constraints and indexes where appropriate.

Use background workers for appropriate long-running or asynchronous tasks.

---

# 12. Security, Audit and Data Protection

Treat student and institutional information as sensitive.

Implement appropriate security measures, including:

- Secure password handling.
- Secure token management.
- Access control.
- Resource-level permissions.
- File access restrictions.
- Input validation.
- Protection against common web vulnerabilities.
- Secure production settings.
- Secrets stored through environment configuration.
- Rate limiting for sensitive endpoints where appropriate.

Maintain audit records for important operations.

Examples:

- User creation.
- Student record changes.
- Admission decisions.
- Course registration approvals.
- Lecturer allocation.
- Attendance corrections.
- Result submissions.
- Result approvals.
- Published-result corrections.
- Financial transactions.
- Permission changes.

Audit records should capture relevant information such as:

- Actor.
- Action.
- Affected resource.
- Timestamp.
- Relevant before-and-after values where appropriate.
- Reason for sensitive corrections where required.

Consider Ghana's Data Protection Act, 2012 (Act 843), and applicable institutional data-handling requirements.

Do not treat this as a substitute for legal or institutional compliance review.

---

# 13. Important Integration Principles

The SMS should remain authoritative for:

- Student institutional identity.
- Programme enrolment.
- Academic registration.
- Official academic records.
- Official result publication.

The LMS should manage:

- Learning materials.
- Course learning activities.
- Assignments.
- Submissions.
- Quizzes.
- Learning interactions.
- Feedback.

Where LMS assessments contribute to official academic results, define an explicit integration and approval process.

Never allow LMS activity to silently modify official academic records.

All cross-module operations should be reliable, traceable and retry-safe.

Avoid unnecessary duplication of student, course and academic records.

---

# 14. MVP Development Priorities

Do not attempt to build all modules at once.

Implement in carefully planned phases.

### Phase 0 — Existing Codebase Assessment and Foundation

- Inspect the existing repository.
- Identify completed features.
- Identify incomplete features.
- Identify broken functionality.
- Review dependencies.
- Review the database schema.
- Review frontend structure.
- Review authentication and permissions.
- Identify architectural weaknesses.
- Document the existing state.
- Propose a practical implementation plan.

Establish the foundational architecture before building additional modules.

### Phase 1 — Identity and Institutional Structure

Implement:

- Authentication.
- User management.
- Role and permission management.
- Student and staff identities.
- Institution structure.
- Faculties.
- Departments.
- Programmes.
- Academic years.
- Semesters.

This phase establishes the foundation for all subsequent workflows.

### Phase 2 — Admissions and Student Administration

Implement:

- Applicant accounts.
- Application forms.
- Document uploads.
- Application review.
- Admission decisions.
- Admission offers.
- Applicant-to-student onboarding.
- Student profiles.
- Student records.

### Phase 3 — Academic Operations

Implement:

- Course catalogue.
- Programme curricula.
- Course offerings.
- Lecturer allocation.
- Course registration.
- Registration approvals.
- Timetables.
- Class lists.

### Phase 4 — LMS Integration and Learning Operations

Implement:

- LMS course spaces.
- Learning materials.
- Announcements.
- Assignments.
- Student submissions.
- Lecturer feedback.
- Basic quizzes and assessments.
- Automatic LMS enrolment following approved course registration.

### Phase 5 — Attendance, Examinations and Results

Implement:

- Attendance sessions.
- Attendance records.
- Assessment components.
- Mark entry.
- Grade calculations.
- Result submission.
- Result approval.
- Result publication.
- Academic history.

### Phase 6 — Finance and Reporting

Implement:

- Fee structures.
- Invoices.
- Payment records.
- Receipts.
- Student statements.
- Reconciliation.
- Institutional reporting.

### Phase 7 — Technical University Extensions

Introduce:

- Final-year project management.
- Industrial attachment.
- Laboratory/workshop management.
- Additional institutional operations.

These phases are a planning guide. Adjust the sequence if the existing codebase or validated requirements justify a different approach.

---

# 15. Testing and Quality Requirements

This system must not be considered complete merely because its pages render successfully.

Implement appropriate tests.

### Backend tests

Cover:

- Authentication.
- Permissions.
- Model constraints.
- Business logic.
- Admission workflows.
- Registration validation.
- Course offering relationships.
- LMS enrolment synchronisation.
- Assessment calculations.
- Result approvals.
- Financial transaction integrity.

### Frontend tests

Cover important:

- Forms.
- Validation.
- Navigation.
- Role-based visibility.
- API integration.
- Error handling.
- Critical workflows.

### Integration tests

Test workflows across multiple modules.

Examples:

**Admission workflow**

Applicant submits application → officer approves → applicant accepts offer → student record is created.

**Registration workflow**

Student registers for courses → backend validates eligibility → registration is approved → LMS enrolment is created → lecturer sees the updated class list.

**Assessment workflow**

Lecturer creates assessment → students submit work → lecturer grades submissions → marks enter the appropriate result workflow.

**Finance workflow**

Invoice is created → payment is recorded → account balance updates → receipt is generated → transaction remains auditable.

Tests must verify actual database behaviour and API responses.

---

# 16. Seed Data and Demonstration Environment

Provide a controlled development/demo environment with realistic sample data.

For example:

- One institution representing TTU.
- Several faculties.
- Several departments.
- Sample programmes.
- Sample courses.
- Academic years and semesters.
- Sample lecturers.
- Sample students.
- Sample course offerings.
- Sample registrations.
- Sample learning materials.

All invented data must be clearly identified as demonstration data.

Do not claim that sample programmes, fees, grades or institutional structures represent confirmed TTU information.

Create a convenient seed command or fixture-loading mechanism.

Provide test accounts for each major role in development.

Never include insecure default credentials in a production environment.

---

# 17. Documentation Requirements

Maintain clear technical documentation as the system evolves.

At minimum:

```text
docs/
├── REQUIREMENTS.md
├── ARCHITECTURE.md
├── DATABASE_DESIGN.md
├── MODULES.md
├── API_DOCUMENTATION.md
├── PERMISSIONS.md
├── WORKFLOWS.md
├── DEVELOPMENT_SETUP.md
├── DEPLOYMENT.md
├── TESTING.md
└── OPEN_QUESTIONS.md
```

These documents should describe the actual implementation, not merely the original plan.

Whenever you make a significant architectural or business-rule decision, update the appropriate documentation.

Maintain a clear distinction between:

- Implemented.
- Partially implemented.
- Planned.
- Pending confirmation.
- Blocked.

---

# 18. Your Instructions Before Making Changes

This is especially important.

**Do not immediately start rewriting the entire application.**

First inspect the existing repository and understand what has already been built.

I may already have an existing MVP with some screens, backend functionality, database models or API endpoints.

You must preserve useful work and improve it rather than unnecessarily replacing it.

Begin with the following:

### Step 1: Inspect the codebase

Review:

- Directory structure.
- Backend applications.
- Frontend applications.
- Existing models.
- Database relationships.
- API endpoints.
- Authentication.
- Permissions.
- Existing UI.
- Docker configuration.
- Environment variables.
- Existing tests.
- Documentation.

### Step 2: Produce an implementation assessment

Create a report containing:

1. Current architecture.
2. Features already implemented.
3. Features partially implemented.
4. Features that are only UI placeholders.
5. Broken or incomplete workflows.
6. Database design problems.
7. Security concerns.
8. Architectural improvements needed.
9. Missing foundational functionality.
10. Recommended next implementation steps.

### Step 3: Identify critical architectural decisions

Before making substantial changes, identify decisions that require clarification or could create expensive future rework.

Examples:

- Hosting strategy: cloud, university on-premises or hybrid.
- Frontend deployment strategy.
- Institutional organisational structure.
- Student identity and ID generation.
- Academic approval workflows.
- Grading rules.
- Fee and clearance rules.
- Official result publication.
- Data migration requirements.

Do not block all development because these questions are unanswered.

Use sensible, documented, configurable assumptions where necessary.

### Step 4: Create a phased implementation roadmap

Based on the existing codebase, identify the highest-priority work.

Explain:

- What needs to be built first.
- What needs to be refactored.
- What should be preserved.
- What can be deferred.
- Which modules depend on other modules.

### Step 5: Begin implementation incrementally

After the assessment, implement the foundational improvements and first priority module.

Do not generate the entire system in one enormous code change.

Work in small, logically complete increments.

Each increment should leave the application in a functional, testable state.

---

# 19. How I Want You to Collaborate With Me

I am the product owner and technical lead for this project.

I want you to function as an engineering collaborator, not merely a code generator.

I expect you to:

1. Think through the implications of architectural decisions.
2. Explain important decisions before implementing them.
3. Identify missing requirements.
4. Challenge poor technical decisions when necessary.
5. Avoid unnecessary abstraction.
6. Maintain consistency across modules.
7. Reuse existing functionality where appropriate.
8. Prioritise real workflows over decorative interfaces.
9. Write maintainable and properly structured code.
10. Keep documentation up to date.

When a major requirement is unclear, ask a focused question rather than silently inventing a policy.

For smaller uncertainties, use a reasonable assumption and document it.

When implementing a feature, consider how it affects the rest of the platform.

For example, course registration affects:

- Student academic records.
- Course offering enrolment.
- Lecturer class lists.
- LMS access.
- Attendance.
- Assessments.
- Results.
- Institutional reporting.

Do not treat these as isolated features.

---

# 20. Definition of a Successful MVP

The MVP should demonstrate that the platform can support meaningful university operations.

At minimum, we should be able to demonstrate the following connected workflows:

**Workflow 1 — Institutional setup**

An authorised administrator creates faculties, departments, programmes, academic years, semesters and courses.

**Workflow 2 — Admissions**

An applicant submits an application, an admissions officer reviews it, and an approved applicant is onboarded into the student management system.

**Workflow 3 — Academic registration**

An authorised administrator configures course offerings, a student registers for eligible courses, and the registration is approved.

**Workflow 4 — Teaching assignment**

An HOD assigns lecturers to course offerings, and lecturers can access their respective class lists.

**Workflow 5 — Learning management**

Approved course registrations synchronise with LMS enrolments, students access their courses, and lecturers publish learning materials and assignments.

**Workflow 6 — Student assessment**

Students submit assignments, lecturers grade them and provide feedback, and assessment records are maintained correctly.

**Workflow 7 — Academic administration**

The system supports attendance, examination marks, result review and controlled result publication.

**Workflow 8 — Financial visibility**

The system supports student invoices, payment recording, receipts and financial statements.

These workflows should operate through real backend logic and persistent database records.

The demonstration should show how the different parts of the university system work together.

---

# 21. Final Instructions

Treat this project as a serious institutional software product.

Do not optimise solely for how impressive the interface looks during a demonstration.

Optimise for:

- Correctness.
- Usability.
- Reliability.
- Security.
- Maintainability.
- Institutional flexibility.
- Data integrity.
- Real-world operational value.

Do not invent TTU policies or claim institutional approval.

Do not introduce unnecessary complexity.

Do not abandon the existing codebase without first understanding it.

Do not build disconnected modules that cannot share the necessary institutional information.

**Our objective is to develop a practical, integrated, production-oriented university management and learning platform that can be demonstrated to TTU stakeholders, validated against their actual requirements, and progressively matured into a system suitable for institutional deployment.**

Start by inspecting the existing project and producing the implementation assessment described above. Wait for my review of that assessment before undertaking major architectural changes or large-scale implementation.