# TTU Platform — End-to-End Visual Walkthrough

**Coverage:** connected local workflows through TTU-4-05 (assignment setup, submissions and history).
**Project state recorded:** 15 December 2026
**Audience:** a partner reviewing the project manually in a browser.

## The story

Follow one person through the university: the Registrar prepares the institution and a course; an Applicant applies; Admissions reviews the application and issues an offer; the Applicant accepts; the Registrar onboards that same person as a Student; the Student registers for the course; and the Student and Lecturer use its learning space.

The walkthrough uses clearly illustrative local records. It shows how implemented screens and roles connect; it does not mean TTU has confirmed every policy choice.

## Prepare the local demo

Use local development only. Do not run demo seed commands against production or enter real applicant/student information. The demo personas share a password chosen locally at the command prompt; share it separately and securely with your partner. This file contains no credentials.

1. Install Docker Desktop with Docker Compose. On a fresh checkout, copy `.env.example` to `.env`.
2. From the repository root, start the services:

   ```powershell
   docker compose up --build -d
   ```

3. In an interactive PowerShell terminal, prepare repeatable local fixtures:

   ```powershell
   docker compose exec backend python manage.py seed_ui_test_data
   ```

   Enter a local test password twice when prompted. This command requires `DEBUG=true`. Rerunning resets passwords for reserved test accounts but does not rewind application or registration history.

4. Open the portal at [http://localhost:5173](http://localhost:5173). The API health URL is [http://localhost:8000/api/v1/health/](http://localhost:8000/api/v1/health/).

The seed provides these local-only accounts, all using the password entered at the prompt:

| Role | Account | Used in this story for |
| --- | --- | --- |
| Applicant | `applicant.ui-demo@example.test` | Applying, uploading a fake document, accepting an offer, then accessing the Student workspace |
| Admissions officer | `admissions.ui-demo@example.test` | Reviewing applications and issuing offers |
| Registrar | `registrar.ui-demo@example.test` | Institution setup, onboarding, course operations and learning-space review |
| Dean | `dean.ui-demo@example.test` | Checking faculty-scoped read views |
| HOD | `hod.ui-demo@example.test` | Checking department-scoped views and making the HOD registration decision |
| Lecturer | `lecturer.ui-demo@example.test` | Teaching assignment, class list and learning-space content |
| Student fixture | `student.ui-demo@example.test` | A fallback for registration and LMS checks if the story's newly onboarded account cannot be used |

The fixture includes illustrative institutional structure, an open intake, curricula/cohort data, registration rules, a Semester 1 offering and a separate Semester 2 offering (`UI-DEMO-COMP-101-S2`) with an active lecturer assignment. Semester 2 has an HOD approval rule and is intended for a fresh registration. The seed also supplies a draft application, a submitted example with a fake private PDF, a learning space for the Semester 2 offering and one published sample assignment. If the separate Student fixture already has an approved Semester 2 registration and no submission history, seeding adds one clearly illustrative private PDF attempt. Existing records are not reset to their original workflow state on rerun.

### How to mark each checkpoint

At each checkpoint, select one result and note the date/browser. If a case is blocked because its demo record already advanced, create a fresh illustrative application or use the fallback Student fixture; do not reset or overwrite unrelated history.

`Result: [ ] Pass  [ ] Fail  [ ] Blocked`
`Notes / date / browser: ______________________________________________`

## Story walkthrough

### Act 1 — The Registrar prepares the university

#### 1. Confirm the portal and sign in

1. Open the portal and API health URL. Confirm both respond.
2. Sign in as `registrar.ui-demo@example.test`.
3. Confirm the Registrar workspace and role-appropriate navigation appear.

**Expected:** the portal loads, the API reports healthy, and the account opens an institutional workspace.

Result: [ ] Pass  [ ] Fail  [ ] Blocked

Notes / date / browser: ______________________________________________

#### 2. Review the institution and the people who work in it

1. Open the institution structure and browse campus, faculty, department and programme records.
2. Review the role-assignment workspace, including organization scope and effective dates.
3. Sign in as the Dean and then the HOD. Confirm their views follow faculty and department scope and do not expose other organizations' records.
4. Return as the Registrar and open **Audit events**. Find a recent demo change and inspect its details.

**Expected:** organizational hierarchy and role scope are clear; audit history is read-only and shows available change details. A denied scope/action gives a clear message and does not change a record.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 3. Check the academic calendar, curriculum and intake

1. As the Registrar, inspect calendar tracks, academic years, semesters and events. Review date and lifecycle information.
2. Open **Curricula and cohorts**. Inspect the programme's curriculum version, course requirements and intake cohort.
3. Open **Student record** and inspect the demo student's enrolment/cohort and period-standing timeline.
4. If you try a write, use a clearly named demo record and observe the form's date/lifecycle validation.

**Expected:** academic periods, curriculum requirements, cohorts and student enrolment history are distinct and understandable. Demo standing labels and dates are not treated as confirmed TTU policy.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 4. Prepare a course for the coming student

1. Open the course catalogue and inspect the demo course's code, title, credits and status.
2. Review its curriculum requirement. Confirm the catalogue course and curriculum requirement are distinct from a semester offering.
3. Open **Course offerings** and review `UI-DEMO-COMP-101-S2`, its semester and availability. Inspect any class groups.
4. Open **Registration rules** and inspect the HOD approval route, date bounds, credit limit and eligibility flags. These values are illustrative assumptions pending TTU confirmation.
5. Open **Lecturer assignments** and confirm the demo Lecturer is actively assigned to this offering.

**Expected:** the offered course is connected to the academic setup and has an active lecturer and registration rule. Offering, group, curriculum and catalogue records are distinguishable.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

### Act 2 — An Applicant applies

#### 5. Open the applicant portal and prepare an application

1. Sign in as `applicant.ui-demo@example.test` and open the applicant workspace. If starting from the public page, confirm account creation and sign-in forms switch correctly.
2. Open the seeded draft application. If it has already been submitted or advanced, create a fresh illustrative application for the open intake.
3. Complete or edit the form and attach a clearly fake PDF, JPG or PNG that meets the displayed document requirement. Never upload a real person's document.
4. Review the application and its document list before submission.

**Expected:** the Applicant can see and edit their own draft and private documents. Required documents and validation messages are visible before submission.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 6. Submit the application and follow its status

1. Submit the application.
2. Reopen it and review its status, next-step message and decision-history view.
3. Confirm the attached document can be accessed by its owner and is not exposed as a public media URL.

**Expected:** the application enters the submitted/review workflow only when required documents are present; the Applicant sees a clear status and applicant-facing history.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

### Act 3 — Admissions reviews and offers a place

#### 7. Review, request a correction and decide

1. Sign in as `admissions.ui-demo@example.test` and open the assigned application queue.
2. Open the newly submitted application and start review.
3. To exercise the correction loop, return it with a clear message. Do not put internal notes in the applicant message.
4. Sign in as the Applicant, read the message, correct the application if needed and resubmit.
5. Return as the Admissions officer and approve the application for an offer.

**Expected:** only authorized Admissions staff can review; applicant-facing messages are distinct from staff-only notes; resubmission and decision history preserve the earlier event.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 8. Issue and accept the offer

1. As the Admissions officer, issue an offer for the approved application.
2. Sign in as the Applicant and review the offer summary, conditions and response options.
3. Accept the offer. Use this illustrative application for the story so the same person can continue into onboarding.

**Expected:** the Applicant can view and respond to their own offer; the offer and its history show the new state. Accepting the offer alone does not create a student record.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

### Act 4 — The Registrar onboards the Applicant as a Student

#### 9. Onboard the accepted Applicant

1. Sign in as `registrar.ui-demo@example.test` and open the onboarding queue.
2. Select the accepted offer and onboard that same Applicant.
3. Inspect the configured identifier rule first if the UI requires it. The seeded identifier format is illustrative and is not TTU's confirmed official format.
4. Refresh the queue or retry the completed record and confirm it resolves to the existing student rather than creating a duplicate.
5. Open the resulting student record and review the profile, programme/cohort enrolment and history.

**Expected:** an authorized Registrar can onboard an eligible accepted offer; the account gains its Student record/role and cohort enrolment; retry is safe; audit/history reflects the change.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 10. The same person enters the Student workspace

1. Sign in again with the onboarded Applicant account.
2. Select or open the Student workspace if the account offers more than one workspace.
3. Review the student profile/status and programme/cohort enrolment timeline.
4. Confirm staff-only admission notes are not shown in the Student workspace.

**Expected:** the Applicant's account now has a Student experience associated with the onboarded record, while private staff notes remain staff-only.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

### Act 5 — The new Student registers for the prepared course

#### 11. Preview eligibility before choosing the course

1. In the Student workspace, open course registration and select `UI-DEMO-COMP-101-S2`.
2. Run the eligibility preview and read each result: profile/enrolment, offering/curriculum, credit checks and approval route.
3. Confirm the preview itself has not submitted a registration.

**Expected:** the Student sees an actionable eligibility result. Evidence that is not present in the system (for example official prior results or finance clearance) is shown as pending when a configured rule requires it, not silently treated as satisfied.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 12. Submit and follow the HOD decision

1. If eligible, submit the Semester 2 course selection.
2. Sign in as the Registrar and open **Registration approvals**. Confirm the HOD-routed request is not in the Registrar's decision queue.
3. Sign in as the matching `hod.ui-demo@example.test`, open the request and approve it. Alternatively, request changes with a message, correct/resubmit as the Student, then approve it.
4. Return to the same newly onboarded person's Student workspace and inspect the current status and decision history.

**Expected:** eligibility is checked again at submission; only the matching HOD can decide the HOD-routed request; history records decisions and resubmission. Approval makes the course visible to downstream schedule/class-list views.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

### Act 6 — The Student joins the course and meets the Lecturer

#### 13. Add a class meeting and check schedules

1. As the Registrar, open **Timetable** and add a weekly session for `UI-DEMO-COMP-101-S2`, for example Monday 09:00–10:00 in `Room T1`. Choose a free time/venue; overlapping same-course/group or same-venue sessions are blocked.
2. Refresh as the Student and confirm the session appears under the approved course.
3. Sign in as the Lecturer and confirm the assigned offering appears in the Lecturer timetable.
4. As the Registrar, cancel and restore the demo session, confirming its state remains visible.

**Expected:** the Student sees meetings for approved courses; the Lecturer sees assigned offerings; cancelled sessions are retained with their state.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 14. Check the roster created by the Student's approval

1. As the Lecturer, open **Class lists** and find the Semester 2 offering.
2. Confirm the newly onboarded Student appears after approval and export the CSV report.
3. As the Student, confirm the course appears in **My course schedule**.

**Expected:** approved registration drives the roster and schedule; pending or returned requests are excluded; the Lecturer sees only active assigned offerings.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 15. Confirm the course learning space

1. As the Registrar, open **Learning spaces** and find the seeded space for `UI-DEMO-COMP-101-S2`.
2. Confirm the space displays its offering and semester, and that the offering is no longer offered in the create form because it already has a space.
3. Refresh and confirm the space persists.

**Expected:** the Registrar-created demo learning space is associated with the offering and remains after refresh.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 16. Confirm the Student and Lecturer have access

1. As the newly onboarded Student, open **My learning spaces** and select the new space.
2. Choose **Check my access** and confirm access is in sync from the approved registration.
3. Sign in as the Lecturer and check the same space; confirm access is based on the active teaching assignment.
4. As the Registrar, open **View members** and review member counts and source labels.

**Expected:** membership is derived from current registration and assignment records, with a visible synchronization state and source.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 17. The Lecturer sets up an assignment

1. As the assigned Lecturer, open **Learning spaces** → **Open space** → **Assignments**.
2. Review the seeded published sample and its allowed formats/deadline.
3. Set up another clearly illustrative assignment with a title and instructions, choose an opening time and deadline, select at least two allowed formats, and save it as a draft.
4. Confirm the draft appears to the Lecturer. Sign in as the Student and confirm this draft is not visible.
5. Return as the Lecturer, edit the assignment and publish it. Sign in as the Student and confirm the published title, instructions, dates and allowed formats appear.
6. Try a deadline earlier than the opening time or clearing every allowed format; confirm the UI/API explains the invalid setup and does not save it.

**Expected:** only the assigned Lecturer can create/edit assignments; supported formats and date ordering are validated; students see published assignments only.

Result: [x] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: Product owner confirmed assignment setup — 15 December 2026.

#### 18. The Student submits work and checks submission history

1. As the Student, open the same published assignment. Choose a file with one of its allowed formats and keep it under 10 MB.
2. Submit it. Watch the upload progress and confirm a receipt appears with the attempt number and server submission time.
3. Submit another file before the deadline. If the separate seeded Student fixture has a sample attempt, confirm your new attempt receives the next number; otherwise upload twice and confirm both attempts remain in history with separate timestamps and increasing attempt numbers.
4. Download each attempt from the Student account and confirm the files are intact.
5. Sign in as the assigned Lecturer and confirm the submission history includes the Student's attempts and the Lecturer can download them.
6. Try a disallowed extension, a mismatched file (for example a text file renamed `.pdf`), and a file larger than 10 MB. Confirm each is rejected and no failed upload appears as a submission attempt.
7. If the assignment has an opening or deadline, try submitting before it opens or after its deadline using a disposable test assignment. Confirm the server rejects the upload with a clear message.

**Expected:** only an approved Student can submit; files are private and available only to their owner and currently assigned Lecturer; supported format, file signature and size are validated; successful uploads create immutable, numbered attempts. The current default treats the deadline as a strict cutoff, pending TTU policy confirmation.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

#### 19. Share learning materials and discuss them

1. As the assigned Lecturer, open the same course space.
2. Publish a learning material using notes or an HTTPS link, then post an announcement.
3. Sign in as the same Student and confirm both items appear in this course space.
4. As the Student, start a discussion and reply. Return as the Lecturer and confirm the topic and reply are visible.
5. Confirm the Student cannot publish or edit lecturer materials/announcements and that course content remains scoped to this space.

**Expected:** current course participants can read content and participate in discussions; only an active assigned Lecturer can publish learning materials and announcements.

Result: [ ] Pass  [ ] Fail  [ ] Blocked
Notes / date / browser: ______________________________________________

## If the story cannot continue with one person

The UI seed includes an existing Student fixture, but it is separate from the seeded Applicant. Some local history may already have advanced an application or used a semester registration. If the newly onboarded account cannot continue because a fixture or prerequisite is unavailable, record that as blocked and use `student.ui-demo@example.test` to review registration and learning-space screens. Keep notes clear about where the person changes; do not report the fallback as a single-person lifecycle.

## Current coverage boundary

This story now includes TTU-4-04 assignment setup and TTU-4-05 submissions. Grading, quizzes, official marks handoff and later phases are not part of this walkthrough yet. Complete the new submission checkpoint in the browser before treating TTU-4-05 as visually confirmed.

The portal is development scaffolding. Calendar rules, identifier format, registration/approval policy, standing labels and other institutional choices remain configurable or pending TTU validation. Record what you observe; do not treat illustrative demo values as approved policy.
