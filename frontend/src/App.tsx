import { FormEvent, useEffect, useMemo, useState } from "react";

type Cohort = {
  id: string;
  label: string;
  programme_id: string;
  programme_name: string;
  programme_code: string;
  institution_id: string;
  award_type: string;
  department_name: string;
  faculty_name: string;
  semester_name: string;
  academic_year_name: string;
};
type Applicant = { id: string; email: string; first_name: string; last_name: string; phone_number: string; address: string; date_of_birth: string | null };
type Application = {
  id: string;
  programme: string;
  programme_name: string;
  programme_code: string;
  intended_cohort: string;
  cohort_label: string;
  previous_institution: string;
  highest_qualification: string;
  qualification_completion_year: number | null;
  status: string;
  created_at: string;
  institution_id: string;
  applicant_first_name: string;
  applicant_last_name: string;
  applicant_email: string;
  latest_applicant_message: string;
};
type AdmissionOffer = { id: string; application_id: string; status: string; response_deadline: string | null; offer_conditions: string; issued_at: string; responded_at: string | null; programme_name: string; programme_code: string; cohort_label: string; applicant_first_name: string; applicant_last_name: string };
type DocumentRequirement = { id: string; code: string; name: string; description: string; is_required: boolean };
type ApplicantDocument = { id: string; requirement: string; requirement_name: string; original_filename: string; size_bytes: number; created_at: string };
type InstitutionOption = { id: string; name: string; code: string; is_active: boolean };
type CampusOption = { id: string; institution: string; name: string; code: string; is_active: boolean };
type FacultyOption = { id: string; institution: string; name: string; code: string; is_active: boolean };
type DepartmentOption = { id: string; faculty: string; institution: string; name: string; code: string; is_active: boolean };
type ProgrammeOption = { id: string; department: string; name: string; code: string; award_type: "hnd" | "btech" | "other"; is_active: boolean };
type CourseOption = { id: string; institution: string; code: string; title: string; description: string; is_active: boolean };
type CurriculumVersion = { id: string; programme: string; version: string; name: string; effective_from: string; effective_to: string | null; status: "draft" | "published" | "retired" };
type CurriculumRequirement = { id: string; curriculum_version: string; course: string; recommended_level: number; recommended_period: number; credits: string; is_required: boolean; notes: string };
type ManagedCohort = { id: string; programme: string; curriculum_version: string; entry_semester: string; label: string; status: "planned" | "open" | "closed" };
type CalendarTrackOption = { id: string; institution: string; name: string; code: string; is_active: boolean };
type AcademicYearOption = { id: string; calendar_track: string; institution: string; name: string; starts_on: string; ends_on: string; status: "draft" | "published" | "closed"; is_current: boolean };
type SemesterOption = { id: string; academic_year: string; name: string; number: number; starts_on: string; ends_on: string; registration_opens_on: string | null; registration_closes_on: string | null };
type CalendarEventOption = { id: string; academic_year: string; semester: string | null; title: string; event_type: string; starts_on: string; ends_on: string; description: string; is_published: boolean };
type CourseOfferingOption = { id: string; institution: string; course: string; course_code: string; course_title: string; semester: string; semester_name: string; academic_year_name: string; programme: string | null; curriculum_requirement: string | null; offering_code: string; status: "planned" | "open" | "closed"; is_available: boolean };
type LearningSpaceOption = { id: string; institution: string; offering: string; offering_code: string; course_code: string; course_title: string; semester_name: string; academic_year_name: string; title: string; description: string; status: "active" | "archived"; created_at: string; updated_at: string; my_membership_roles: Array<"student" | "lecturer"> };
type LearningSpaceMembership = { space_id: string; synchronization_status: "in_sync"; synchronization_mode: "live"; checked_at: string; student_count: number; lecturer_count: number; members: Array<{ user_id: string; email: string; name: string; role: "student" | "lecturer"; source: "approved_registration" | "active_lecturer_assignment"; source_id: string; active_since: string | null }> };
type LearningMaterialRecord = { id: string; learning_space: string; title: string; description: string; external_url: string; created_by: string; author_name: string; created_at: string; updated_at: string };
type CourseAnnouncementRecord = { id: string; learning_space: string; title: string; body: string; created_by: string; author_name: string; created_at: string; updated_at: string };
type DiscussionReplyRecord = { id: string; body: string; created_by: string; author_name: string; created_at: string; updated_at: string };
type DiscussionThreadRecord = { id: string; learning_space: string; title: string; body: string; created_by: string; author_name: string; created_at: string; updated_at: string; replies: DiscussionReplyRecord[] };
type CourseAssignmentRecord = { id: string; learning_space: string; learning_space_title: string; offering_code: string; course_code: string; title: string; instructions: string; opens_at: string | null; due_at: string | null; allowed_formats: string[]; status: "draft" | "published"; created_by: string; created_at: string; updated_at: string };
type CourseAssignmentSubmissionRecord = { id: string; assignment: string; assignment_title: string; course_code: string; student: string; student_name: string; student_email: string; submission_number: number; file_name: string; file_format: string; size_bytes: number; mime_type: string; submitted_at: string; download_url: string };
type EligibilityCheck = { code: string; status: "pass" | "blocked" | "pending" | "not_required"; message: string };
type EligibilityPreview = { status: "eligible" | "blocked" | "needs_review"; can_submit: boolean; checked_on: string; credit_summary: { total_credits: string; maximum_credits: string | null; status: string; message: string }; results: Array<{ offering_id: string; semester_id: string; course_code: string; course_title: string; semester: string; academic_year: string; credits: string | null; rule_name: string | null; registration_rule_id: string | null; approval_mode: string | null; checks: EligibilityCheck[] }> };
type ClassGroupOption = { id: string; institution: string; offering: string; offering_code: string; course_code: string; semester_name: string; offering_status: CourseOfferingOption["status"]; code: string; name: string; capacity: number | null; is_available: boolean };
type LecturerAssignmentOption = { id: string; institution: string; offering: string; offering_code: string; course_code: string; course_title: string; semester_name: string; lecturer: string; lecturer_name: string; lecturer_email: string; is_primary: boolean; starts_at: string | null; ends_at: string | null };
type RegistrationRuleOption = { id: string; institution: string; institution_name: string; institution_code: string; programme: string | null; programme_name: string | null; programme_code: string | null; semester: string | null; semester_name: string | null; academic_year_name: string | null; name: string; opens_on: string | null; closes_on: string | null; maximum_credits: string; require_prerequisites: boolean; require_prior_passes: boolean; require_financial_clearance: boolean; approval_mode: "automatic" | "hod" | "dean" | "registrar"; is_active: boolean };
type AccountOption = { id: string; email: string; first_name: string; last_name: string };
type RoleAssignmentRecord = { id: string; user: string; role: string; scope: string; institution: string | null; faculty: string | null; department: string | null; starts_at: string | null; ends_at: string | null; created_at: string };
type IdentifierComponent = "institution_code" | "entry_year" | "programme_code" | "sequence";
type StudentIdentifierRule = { id: string; institution: string; version: string; prefix: string; components: IdentifierComponent[]; separator: string; sequence_width: number; sequence_scope: "institution" | "entry_year"; effective_from: string; effective_to: string | null; is_active: boolean; created_by: string; created_at: string };
type StudentWorkspaceProfile = {
  id: string; student_identifier: string; status: string; created_at: string;
  institution: { name: string; code: string };
  programme_enrolments: Array<{
    id: string; status: string; effective_from: string; effective_to: string | null;
    programme: { name: string; code: string; award_type: string };
    department: string; faculty: string; cohort: { label: string; status: string; entry_period: StudentPeriod };
    start_period: StudentPeriod; end_period: StudentPeriod | null;
    period_history: Array<{ id: string; period: StudentPeriod; level: number; standing: string; recorded_at: string }>;
  }>;
};
type StaffEnrolment = { id: string; student: string; student_email: string; student_first_name: string; student_last_name: string; cohort: string; cohort_label: string; programme_name: string; programme_code: string; effective_from: string; effective_to: string | null; status: string; start_period_name: string; start_period_year: string; end_period_name: string | null; end_period_year: string | null };
type StaffStanding = { id: string; enrolment: string; semester_name: string; academic_year_name: string; level: number; standing: string; recorded_at: string; notes: string };
type RegistrationPolicySnapshot = { name: string; maximum_credits: string; approval_mode: string; require_prerequisites: boolean; require_prior_passes: boolean; require_financial_clearance: boolean };
type CourseRegistrationRecord = { id: string; student: string; student_email: string; student_name: string; programme_name: string; programme_code: string; semester: string; semester_name: string; academic_year_name: string; approval_mode: string; approval_label: string; policy_snapshot: RegistrationPolicySnapshot; status: "pending_approval" | "approved" | "rejected"; submitted_at: string; reviewed_at: string | null; review_message: string; items: Array<{ id: string; offering: string; offering_code: string; course_code: string; course_title: string }>; history: Array<{ id: string; event_type: string; event_label: string; from_status: string; to_status: string; message: string; details: Record<string, unknown>; actor_name: string; created_at: string }> };
type ClassListRecord = { offering_id: string; offering_code: string; course_code: string; course_title: string; semester_name: string; academic_year_name: string; enrollment_count: number; students: Array<{ student_id: string; student_name: string; student_email: string; programme_name: string }> };
type TimetableSessionOption = { id: string; institution: string; offering: string; offering_code: string; course_code: string; course_title: string; semester_name: string; academic_year_name: string; class_group: string | null; class_group_code: string | null; activity_type: "lecture" | "tutorial" | "practical" | "lab" | "other"; activity_label: string; day_of_week: number; day_label: string; starts_at: string; ends_at: string; venue: string; is_cancelled: boolean; created_at: string };
type AuditEvent = { id: string; actor_name: string; actor_email: string | null; institution: string | null; institution_name: string | null; institution_code: string | null; entity_type: string; entity_id: string; action: string; before_state: Record<string, unknown> | null; after_state: Record<string, unknown> | null; metadata: Record<string, unknown>; created_at: string };
type StudentPeriod = { id: string; name: string; starts_on: string; ends_on: string; academic_year: string; academic_year_status: string };
type Decision = { id: string; event_type: string; from_status: string; to_status: string; submission_version: number; applicant_message: string; actor_name?: string; created_at: string; internal_note?: string };
type RoleAssignmentSummary = { role: string; role_label: string; scope: string; scope_label: string; institution_name: string | null; faculty_name: string | null; department_name: string | null };
type CurrentUser = { id: string; email: string; first_name: string; last_name: string; role_assignments: RoleAssignmentSummary[]; can_manage_role_assignments: boolean; can_assign_platform_admin: boolean; can_view_institution_structure: boolean; can_manage_institution_structure: boolean; can_create_institution: boolean; can_review_admissions: boolean; can_onboard_students: boolean; can_access_student_workspace: boolean; can_view_audit_events: boolean; can_access_assigned_courses: boolean; can_manage_lecturer_assignments: boolean };
type TokenPair = { access: string; refresh: string };
type ApiError = { detail?: string; [key: string]: unknown };

function applicantStatusCopy(status: string, offer?: AdmissionOffer) {
  if (status === "onboarded") return { label: "Student onboarding complete", nextStep: "Your accepted offer has been handed over to student administration and onboarding is complete." };
  if (offer?.status === "issued") return {
    label: "Offer available",
    nextStep: `Review the admission offer and respond${offer.response_deadline ? ` by ${offer.response_deadline}` : " when you are ready"}.`,
  };
  if (offer?.status === "accepted") return { label: "Offer accepted", nextStep: "Your offer has been accepted. The registrar will complete student onboarding and update this application when it is done." };
  if (offer?.status === "declined") return { label: "Offer declined", nextStep: "You declined this offer. Read any admissions message below for further information." };
  if (offer?.status === "expired") return { label: "Offer expired", nextStep: "The response period has ended. Read any admissions message below or contact the admissions office for guidance." };
  if (offer?.status === "withdrawn") return { label: "Offer withdrawn", nextStep: "This offer is no longer available. Read any admissions message below for further information." };

  switch (status) {
    case "draft": return { label: "Draft", nextStep: "Continue editing your application and submit it when your details and documents are ready." };
    case "submitted": return { label: "Application received", nextStep: "Your application has been submitted and is waiting for admissions review." };
    case "under_review": return { label: "Being reviewed", nextStep: "An admissions officer is reviewing your application. Check here for updates." };
    case "returned_for_correction": return { label: "Changes requested", nextStep: "Read the message below, update the requested details or documents, then resubmit your application." };
    case "approved_for_offer": return { label: "Approved for an offer", nextStep: "Your application is approved. Admissions is preparing an offer, which will appear here when issued." };
    case "rejected": return { label: "Application not approved", nextStep: "Read the admissions message below for the decision explanation and any stated next steps." };
    default: return { label: "Application update", nextStep: "Check the latest admissions message below for your next step." };
  }
}

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
const tokenKey = "ttu-session";
const legacyTokenKey = "ttu-applicant-token";
function localDateToday() {
  const today = new Date();
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
}

class ApiRequestError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

function formatApiErrorValue(value: unknown): string {
  if (Array.isArray(value)) return value.map(formatApiErrorValue).filter(Boolean).join(" ");
  if (value && typeof value === "object") {
    return Object.entries(value as Record<string, unknown>)
      .map(([key, nested]) => {
        const detail = formatApiErrorValue(nested);
        return key === "__all__" ? detail : `${key.replaceAll("_", " ")}: ${detail}`;
      })
      .filter(Boolean)
      .join(" ");
  }
  return value == null ? "" : String(value);
}

async function api<T>(path: string, options: RequestInit = {}, access?: string): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (access) headers.set("Authorization", `Bearer ${access}`);
  const response = await fetch(`${apiBaseUrl}${path}`, { ...options, headers });
  if (!response.ok) {
    if (response.status === 403) {
      throw new ApiRequestError("Your account does not have permission to perform this action within the assigned organizational scope. Your records remain unchanged. Contact an institutional administrator if you believe access should be granted.", 403);
    }
    const body = await response.json().catch(() => ({})) as ApiError;
    const message = body.detail ? String(body.detail) : Object.entries(body).map(([key, value]) => `${key.replaceAll("_", " ")}: ${formatApiErrorValue(value)}`).join(" · ");
    throw new ApiRequestError(String(message) || "Request failed", response.status);
  }
  return response.json() as Promise<T>;
}

function ApplicationDocuments({ application, access, canUpload = true }: { application: Application; access: string; canUpload?: boolean }) {
  const [requirements, setRequirements] = useState<DocumentRequirement[]>([]);
  const [documents, setDocuments] = useState<ApplicantDocument[]>([]);
  const [selectedRequirement, setSelectedRequirement] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);

  async function reloadDocuments() {
    const result = await api<{ results: ApplicantDocument[] }>(`/admission-documents/?application=${application.id}`, {}, access);
    setDocuments(result.results);
  }

  useEffect(() => {
    let active = true;
    Promise.all([
      api<DocumentRequirement[]>(`/public/institutions/${application.institution_id}/application-document-requirements/`),
      api<{ results: ApplicantDocument[] }>(`/admission-documents/?application=${application.id}`, {}, access),
    ]).then(([catalogue, result]) => {
      if (!active) return;
      setRequirements(catalogue);
      setDocuments(result.results);
    }).catch((caught: unknown) => {
      if (active) { setLoadFailed(true); setError(caught instanceof Error ? caught.message : "Could not load document requirements."); }
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [application.id, application.institution_id, access]);

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    data.set("application", application.id);
    data.set("requirement", selectedRequirement);
    setBusy(true); setError("");
    try {
      await api<ApplicantDocument>("/admission-documents/", { method: "POST", body: data }, access);
      await reloadDocuments();
      form.reset();
      setSelectedRequirement("");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The file could not be uploaded.");
    } finally { setBusy(false); }
  }

  async function download(document: ApplicantDocument) {
    setError("");
    try {
      const response = await fetch(`${apiBaseUrl}/admission-documents/${document.id}/download/`, { headers: { Authorization: `Bearer ${access}` } });
      if (!response.ok) throw new Error("This document is unavailable or you no longer have access.");
      const blobUrl = URL.createObjectURL(await response.blob());
      const anchor = window.document.createElement("a");
      anchor.href = blobUrl;
      anchor.download = document.original_filename;
      anchor.click();
      window.setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The document could not be downloaded.");
    }
  }

  return <div className="documents-panel">
    {error && <p className="document-error" role="alert">{error}</p>}
    {loading ? <p className="state-panel" role="status" aria-live="polite" aria-busy="true">Loading document requirements…</p> : loadFailed ? null : <div className="requirement-list">
      {requirements.length === 0 ? <p className="document-empty">No document requirements have been configured for this institution yet.</p> : requirements.map((requirement) => {
        const uploaded = documents.filter((document) => document.requirement === requirement.id);
        return <div className="requirement-row" key={requirement.id}>
          <div className="requirement-heading"><span>{requirement.name} {requirement.is_required && <b>Required</b>}</span><small>{uploaded.length ? `${uploaded.length} file${uploaded.length === 1 ? "" : "s"} saved` : "No file uploaded"}</small></div>
          {requirement.description && <p>{requirement.description}</p>}
        </div>;
      })}
    </div>}
    {canUpload && ["draft", "returned_for_correction"].includes(application.status) && requirements.length > 0 && <form className="document-upload-form" onSubmit={upload}>
      <label>Document type<select name="requirement" value={selectedRequirement} onChange={(event) => setSelectedRequirement(event.target.value)} required><option value="">Choose a requirement</option>{requirements.map((requirement) => <option value={requirement.id} key={requirement.id}>{requirement.name}{requirement.is_required ? " · Required" : ""}</option>)}</select></label>
      <label>Choose a file<input name="file" type="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" required /></label>
      <span className="upload-hint">PDF, JPG or PNG · Maximum 10 MB per file</span>
      <button className="upload-button" type="submit" disabled={busy || !selectedRequirement}>{busy ? "Uploading…" : "Upload document"}<span>↑</span></button>
    </form>}
    {documents.length > 0 && <div className="uploaded-files"><strong>Uploaded files</strong>{documents.map((document) => <div className="uploaded-file" key={document.id}><span className="file-symbol">PDF</span><span className="file-details"><b>{document.original_filename}</b><small>{document.requirement_name} · {(document.size_bytes / 1024).toFixed(0)} KB</small></span><button onClick={() => download(document)} aria-label={`Download ${document.original_filename}`}>↓</button></div>)}</div>}
    {canUpload && ["draft", "returned_for_correction"].includes(application.status) && requirements.length > 0 && <p className="document-footnote">You can add another file for a requirement; earlier uploads remain in the application history.</p>}
  </div>;
}

function DecisionHistory({ applicationId, access, reviewer = false }: { applicationId: string; access: string; reviewer?: boolean }) {
  const [decisions, setDecisions] = useState<Decision[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api<Decision[]>(`/admission-applications/${applicationId}/decision-history/`, {}, access)
      .then((data) => { if (active) setDecisions(data); })
      .catch((caught: unknown) => { if (active) setError(caught instanceof Error ? caught.message : "Could not load the decision history."); });
    return () => { active = false; };
  }, [applicationId, access]);

  if (error) return <p className="document-error" role="alert">{error}</p>;
  if (!decisions) return <p className="history-empty">Loading decision history…</p>;
  return <ol className="decision-history">{decisions.map((decision) => <li key={decision.id}>
    <div className="decision-heading"><strong>{decision.event_type.replaceAll("_", " ")}{["submitted", "resubmitted"].includes(decision.event_type) ? ` · Submission ${decision.submission_version}` : ""}</strong><time>{new Date(decision.created_at).toLocaleString()}</time></div>
    <small>{decision.actor_name ? `${decision.actor_name} · ` : ""}{decision.from_status || "new"} → {decision.to_status}</small>
    {decision.applicant_message && <p>{decision.applicant_message}</p>}
    {reviewer && decision.internal_note && <p className="internal-note"><b>Internal note</b>{decision.internal_note}</p>}
  </li>)}</ol>;
}

function StudentWorkspace({ access }: { access: string }) {
  const [profiles, setProfiles] = useState<StudentWorkspaceProfile[]>([]);
  const [offerings, setOfferings] = useState<CourseOfferingOption[]>([]);
  const [registrations, setRegistrations] = useState<CourseRegistrationRecord[]>([]);
  const [timetableSessions, setTimetableSessions] = useState<TimetableSessionOption[]>([]);
  const [selectedOfferings, setSelectedOfferings] = useState<string[]>([]);
  const [eligibility, setEligibility] = useState<EligibilityPreview | null>(null);
  const [checkingEligibility, setCheckingEligibility] = useState(false);
  const [submittingRegistration, setSubmittingRegistration] = useState(false);
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadWorkspace() {
    setLoading(true); setError("");
    try {
      const [result, available, savedRegistrations, scheduledSessions] = await Promise.all([
        api<{ profiles: StudentWorkspaceProfile[] }>("/student-workspace/", {}, access),
        api<{ results: CourseOfferingOption[] }>("/course-offerings/", {}, access),
        api<CourseRegistrationRecord[]>("/student-course-registrations/", {}, access),
        api<{ results: TimetableSessionOption[] }>("/timetable-sessions/", {}, access),
      ]);
      setProfiles(result.profiles);
      setOfferings(available.results);
      setRegistrations(savedRegistrations);
      setTimetableSessions(scheduledSessions.results);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Student information could not be loaded.");
    } finally { setLoading(false); }
  }

  useEffect(() => { void loadWorkspace(); }, [access]);
  const lockedSemesters = new Set(registrations.filter((item) => item.status !== "rejected").map((item) => item.semester));

  async function checkEligibility() {
    setCheckingEligibility(true); setError("");
    try {
      const preview = await api<EligibilityPreview>("/student-registration-eligibility/", {
        method: "POST", body: JSON.stringify({ offering_ids: selectedOfferings }),
      }, access);
      setEligibility(preview);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Eligibility could not be checked."); }
    finally { setCheckingEligibility(false); }
  }

  async function submitRegistration() {
    setSubmittingRegistration(true); setError(""); setNotice("");
    try {
      const saved = await api<CourseRegistrationRecord>("/student-course-registrations/", {
        method: "POST", body: JSON.stringify({ offering_ids: selectedOfferings }),
      }, access);
      setRegistrations((current) => [saved, ...current.filter((item) => item.id !== saved.id)]);
      setSelectedOfferings([]); setEligibility(null);
      setNotice(`Course registration submitted: ${saved.status.replaceAll("_", " ")}.`);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Course registration could not be submitted."); }
    finally { setSubmittingRegistration(false); }
  }

  return <section className="student-workspace" aria-labelledby="student-workspace-title">
    <div className="section-heading"><div><p className="eyebrow">Student record</p><h2 id="student-workspace-title">Programme and academic history</h2><p className="subheading">Your student profile, enrolment status and recorded period standing.</p></div><button className="secondary-button" type="button" onClick={() => void loadWorkspace()} disabled={loading}>{loading ? "Refreshing…" : "Refresh record"}</button></div>
    {loading ? <div className="state-panel" role="status" aria-live="polite" aria-busy="true">Loading your student record…</div> : error ? <div className="state-panel error" role="alert"><p>{error}</p><button className="secondary-button" type="button" onClick={() => void loadWorkspace()}>Try again</button></div> : profiles.length === 0 ? <div className="empty-card"><h3>No student profile found</h3><p>Your account has student access, but no institution-scoped student profile is available yet. Contact the registrar if you think this is an error.</p></div> : <div className="student-profile-list">{profiles.map((profile) => <article className="student-profile-card" key={profile.id}>
      <div className="student-profile-heading"><div><p className="eyebrow">{profile.institution.name} · {profile.institution.code}</p><h3>{profile.student_identifier}</h3><p>Student identifier</p></div><span className={`status-badge ${profile.status}`}>{profile.status === "active" ? "Active student" : "Inactive student"}</span></div>
      {profile.programme_enrolments.length === 0 ? <div className="empty-inline"><strong>No programme enrolment history</strong><p>Your student profile exists, but no programme enrolment has been recorded.</p></div> : <div className="student-enrolment-list">{profile.programme_enrolments.map((enrolment) => <section className="student-enrolment-card" key={enrolment.id}>
        <div className="saved-top"><span className={`review-status ${enrolment.status === "active" ? "approved_for_offer" : ""}`}>{enrolment.status.replaceAll("_", " ")}</span><span>{enrolment.effective_from}{enrolment.effective_to ? ` – ${enrolment.effective_to}` : " onward"}</span></div>
        <h4>{enrolment.programme.name} <span>({enrolment.programme.code})</span></h4>
        <p>{enrolment.cohort.label} · {enrolment.department} · {enrolment.faculty}</p>
        <p className="student-period-caption">Entry period: {enrolment.cohort.entry_period.name} · {enrolment.cohort.entry_period.academic_year}. Started: {enrolment.start_period.name} · {enrolment.start_period.academic_year}{enrolment.end_period ? `. Ended: ${enrolment.end_period.name} · ${enrolment.end_period.academic_year}` : ""}</p>
        <div className="student-history"><h5>Academic period history</h5>{enrolment.period_history.length === 0 ? <p className="history-empty">No period standing has been recorded for this enrolment yet. This is not an academic result.</p> : <ol>{enrolment.period_history.map((period) => <li key={period.id}><div><strong>{period.period.name} · {period.period.academic_year}</strong><small>Level {period.level} · {period.standing}</small></div><time>{new Date(period.recorded_at).toLocaleDateString()}</time></li>)}</ol>}</div>
      </section>)}</div>}
      <section className="student-history" aria-labelledby="eligibility-title">
        <h5 id="eligibility-title">Course eligibility preview</h5>
        <p className="student-data-note">Select courses to see current availability, your programme and credit checks, and any policy items that still need staff verification. This preview does not submit a registration.</p>
        {offerings.length === 0 ? <p className="history-empty">No course offerings are visible in your institution scope.</p> : <div className="student-enrolment-list">{offerings.map((offering) => {
          const semesterLocked = lockedSemesters.has(offering.semester);
          return <label className="identifier-active-toggle" key={offering.id}><input type="checkbox" checked={selectedOfferings.includes(offering.id)} disabled={semesterLocked && !selectedOfferings.includes(offering.id)} onChange={(event) => { setSelectedOfferings((current) => event.target.checked ? [...current, offering.id] : current.filter((id) => id !== offering.id)); setEligibility(null); }} /> {offering.course_code} · {offering.course_title} — {offering.academic_year_name} / {offering.semester_name} ({offering.status}){semesterLocked ? " · registration already submitted" : ""}</label>;
        })}</div>}
        <button className="secondary-button" type="button" disabled={!selectedOfferings.length || checkingEligibility} onClick={() => void checkEligibility()}>{checkingEligibility ? "Checking…" : "Check selected courses"}</button>
        {eligibility && <div className="student-enrolment-list" role="status" aria-live="polite">
          <article className="calendar-record"><div><strong>Preview: {eligibility.status.replaceAll("_", " ")}</strong><span>Checked {eligibility.checked_on} · {eligibility.credit_summary.message}</span></div><span className={`status-pill ${eligibility.status === "eligible" ? "open" : eligibility.status === "blocked" ? "closed" : "planned"}`}>{eligibility.status.replaceAll("_", " ")}</span></article>
          {eligibility.results.map((result) => <article className="calendar-record" key={result.offering_id}><div><strong>{result.course_code} · {result.course_title}</strong><span>{result.academic_year} / {result.semester} · {result.credits ?? "Credits unavailable"} credits{result.rule_name ? ` · Rule: ${result.rule_name}` : " · No matching rule"}</span>{result.checks.map((check) => <span key={check.code}><b>{check.code.replaceAll("_", " ")}: {check.status.replaceAll("_", " ")}</b> — {check.message}</span>)}</div></article>)}
          {eligibility.can_submit && <button className="primary-button" type="button" disabled={submittingRegistration} onClick={() => void submitRegistration()}>{submittingRegistration ? "Submitting…" : "Submit course registration"}<span>→</span></button>}
        </div>}
      </section>
      {notice && <p className="message success" role="status">{notice}</p>}
      <section className="student-history" aria-labelledby="approved-courses-title">
        <h5 id="approved-courses-title">My course schedule</h5>
        <p className="student-data-note">Approved courses are grouped by semester. Where an offering has several class groups, each group's meeting is listed until student group assignment is available.</p>
        {registrations.filter((registration) => registration.status === "approved").length === 0 ? <p className="history-empty">No course registrations have been approved yet.</p> : <div className="student-enrolment-list">{registrations.filter((registration) => registration.status === "approved").map((registration) => <article className="student-enrolment-card" key={registration.id}>
          <div className="saved-top"><strong>{registration.academic_year_name} · {registration.semester_name}</strong><span className="review-status approved_for_offer">Approved</span></div>
          <ul className="role-scope-list">{registration.items.map((item) => {
            const meetings = timetableSessions.filter((session) => session.offering === item.offering);
            return <li key={item.id}><strong>{item.course_code} · {item.course_title}</strong><span>{item.offering_code}</span>{meetings.length === 0 ? <small>Meeting schedule has not been published.</small> : meetings.map((meeting) => <small className={meeting.is_cancelled ? "timetable-cancelled" : ""} key={meeting.id}>{meeting.day_label} · {meeting.starts_at.slice(0, 5)}–{meeting.ends_at.slice(0, 5)}{meeting.venue ? ` · ${meeting.venue}` : ""}{meeting.class_group_code ? ` · Group ${meeting.class_group_code}` : ""}{meeting.is_cancelled ? " · Cancelled" : ` · ${meeting.activity_label}`}</small>)}
            </li>;
          })}</ul>
        </article>)}</div>}
      </section>
      <section className="student-history" aria-labelledby="registration-history-title">
        <h5 id="registration-history-title">Course registrations and history</h5>
        {registrations.length === 0 ? <p className="history-empty">You have not submitted course registrations yet.</p> : <div className="student-enrolment-list">{registrations.map((registration) => <article className="student-enrolment-card" key={registration.id}>
          <div className="saved-top"><span className={`review-status ${registration.status === "approved" ? "approved_for_offer" : registration.status === "pending_approval" ? "under_review" : "returned_for_correction"}`}>{registration.status === "rejected" ? "Changes requested" : registration.status.replaceAll("_", " ")}</span><span>{registration.academic_year_name} · {registration.semester_name}</span></div>
          <h4>{registration.programme_name} ({registration.programme_code})</h4><p>{registration.items.map((item) => `${item.course_code} · ${item.course_title}`).join("; ")}</p>
          <p className="student-period-caption">Rule: {registration.policy_snapshot.name} · {registration.approval_label} · Maximum {registration.policy_snapshot.maximum_credits} credits{registration.review_message ? ` · ${registration.review_message}` : ""}</p>
          <div className="student-history"><h5>Decision history</h5><ol>{registration.history.map((event) => <li key={event.id}><div><strong>{event.event_label}</strong><small>{event.actor_name} · {event.from_status || "new"} → {event.to_status}{event.message ? ` · ${event.message}` : ""}</small>{Array.isArray(event.details.offerings) && <small>Courses at submission: {(event.details.offerings as Array<{ course_code: string; course_title: string }>).map((course) => `${course.course_code} · ${course.course_title}`).join("; ")}</small>}</div><time>{new Date(event.created_at).toLocaleString()}</time></li>)}</ol></div>
        </article>)}</div>}
      </section>
    </article>)}</div>}
  </section>;
}

function ClassListWorkspace({ access }: { access: string }) {
  const [classLists, setClassLists] = useState<ClassListRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError("");
    try { setClassLists(await api<ClassListRecord[]>("/course-class-lists/", {}, access)); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Class lists could not be loaded."); }
    finally { setLoading(false); }
  }

  useEffect(() => { void load(); }, [access]);

  function exportReport() {
    const quote = (value: string | number) => `"${String(value).replaceAll('"', '""')}"`;
    const rows = [["Academic year", "Semester", "Offering", "Course code", "Course title", "Student", "Student email", "Programme"]];
    classLists.forEach((list) => list.students.forEach((student) => rows.push([
      list.academic_year_name, list.semester_name, list.offering_code, list.course_code,
      list.course_title, student.student_name, student.student_email, student.programme_name,
    ])));
    const file = new Blob([rows.map((row) => row.map(quote).join(",")).join("\r\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(file);
    const link = document.createElement("a"); link.href = url; link.download = "approved-course-class-lists.csv"; link.click();
    URL.revokeObjectURL(url);
  }

  return <section className="calendar-panel" aria-labelledby="class-list-title">
    <div className="section-heading"><div><p className="eyebrow">Academic operations</p><h2 id="class-list-title">Approved course class lists</h2><p className="subheading">Class lists update from approved registrations. Pending and returned requests are not counted.</p></div><div className="header-actions"><span className="count-pill">{loading ? "Loading…" : `${classLists.length} offerings`}</span><button className="secondary-button" type="button" disabled={loading || classLists.length === 0} onClick={exportReport}>Export CSV report</button><button className="secondary-button" type="button" disabled={loading} onClick={() => void load()}>{loading ? "Refreshing…" : "Refresh class lists"}</button></div></div>
    {error && <div className="state-panel error" role="alert"><p>{error}</p><button className="secondary-button" type="button" onClick={() => void load()}>Try again</button></div>}
    {!loading && !error && classLists.length === 0 && <div className="empty-inline">No approved students are listed for the course offerings in your scope.</div>}
    {!loading && !error && <div className="student-enrolment-list">{classLists.map((list) => <article className="student-enrolment-card" key={list.offering_id}>
      <div className="saved-top"><span>{list.academic_year_name} · {list.semester_name}</span><span className="count-pill">{list.enrollment_count} {list.enrollment_count === 1 ? "student" : "students"}</span></div>
      <h3>{list.course_code} · {list.course_title}</h3><p className="student-period-caption">Offering {list.offering_code}</p>
      {list.students.length === 0 ? <p className="history-empty">No approved students.</p> : <div className="table-wrap"><table><thead><tr><th>Student</th><th>Email</th><th>Programme</th></tr></thead><tbody>{list.students.map((student) => <tr key={student.student_id}><td>{student.student_name}</td><td>{student.student_email}</td><td>{student.programme_name}</td></tr>)}</tbody></table></div>}
    </article>)}</div>}
  </section>;
}

function TimetableWorkspace({ access, canManage }: { access: string; canManage: boolean }) {
  const [sessions, setSessions] = useState<TimetableSessionOption[]>([]);
  const [offerings, setOfferings] = useState<CourseOfferingOption[]>([]);
  const [groups, setGroups] = useState<ClassGroupOption[]>([]);
  const [selectedOffering, setSelectedOffering] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

  async function load() {
    setLoading(true); setError("");
    try {
      const requests: Promise<unknown>[] = [api<{ results: TimetableSessionOption[] }>("/timetable-sessions/", {}, access)];
      if (canManage) {
        requests.push(api<{ results: CourseOfferingOption[] }>("/course-offerings/", {}, access));
        requests.push(api<{ results: ClassGroupOption[] }>("/class-groups/", {}, access));
      }
      const [sessionRows, offeringRows, groupRows] = await Promise.all(requests) as [
        { results: TimetableSessionOption[] }, { results: CourseOfferingOption[] } | undefined, { results: ClassGroupOption[] } | undefined,
      ];
      setSessions(sessionRows.results);
      setOfferings(offeringRows?.results ?? []);
      setGroups(groupRows?.results ?? []);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The timetable could not be loaded."); }
    finally { setLoading(false); }
  }

  useEffect(() => { void load(); }, [access, canManage]);

  async function createSession(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setSaving(true); setError(""); setNotice("");
    try {
      await api<TimetableSessionOption>("/timetable-sessions/", {
        method: "POST",
        body: JSON.stringify({
          offering: data.get("offering"), class_group: data.get("class_group") || null,
          activity_type: data.get("activity_type"), day_of_week: Number(data.get("day_of_week")),
          starts_at: data.get("starts_at"), ends_at: data.get("ends_at"), venue: data.get("venue"),
        }),
      }, access);
      form.reset(); setSelectedOffering("");
      await load(); setNotice("Timetable session saved and recorded.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The timetable session could not be saved."); }
    finally { setSaving(false); }
  }

  async function setSessionCancelled(session: TimetableSessionOption, cancelled: boolean) {
    setSaving(true); setError(""); setNotice("");
    try {
      await api<TimetableSessionOption>(`/timetable-sessions/${session.id}/${cancelled ? "cancel" : "restore"}/`, { method: "POST", body: JSON.stringify({}) }, access);
      await load(); setNotice(cancelled ? "Session cancelled; it remains visible in history." : "Session restored to the timetable.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The timetable session could not be updated."); }
    finally { setSaving(false); }
  }

  const groupsForOffering = groups.filter((group) => group.offering === selectedOffering);
  return <section className="calendar-panel" aria-labelledby="timetable-title">
    <div className="section-heading"><div><p className="eyebrow">Academic operations</p><h2 id="timetable-title">Weekly timetable</h2><p className="subheading">Recurring course sessions by weekday. Cancelled entries remain visible and can be restored.</p></div><button className="secondary-button" type="button" disabled={loading} onClick={() => void load()}>{loading ? "Refreshing…" : "Refresh timetable"}</button></div>
    {error && <div className="state-panel error" role="alert"><p>{error}</p></div>}
    {notice && <p className="message success" role="status">{notice}</p>}
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading timetable…</div> : sessions.length === 0 ? <div className="empty-inline">No timetable sessions are visible in your role scope.</div> : <div className="timetable-week">{weekdays.map((day, dayIndex) => {
      const daySessions = sessions.filter((session) => session.day_of_week === dayIndex).sort((a, b) => a.starts_at.localeCompare(b.starts_at));
      if (daySessions.length === 0) return null;
      return <section className="timetable-day" key={day}><h3>{day}</h3>{daySessions.map((session) => <article className={`timetable-session${session.is_cancelled ? " cancelled" : ""}`} key={session.id}>
        <div className="timetable-time"><strong>{session.starts_at.slice(0, 5)}–{session.ends_at.slice(0, 5)}</strong><span>{session.activity_label}</span></div>
        <div className="timetable-detail"><strong>{session.course_code} · {session.course_title}</strong><span>{session.academic_year_name} · {session.semester_name} · {session.offering_code}</span><small>{session.venue || "Venue not set"}{session.class_group_code ? ` · Group ${session.class_group_code}` : " · All groups"}</small></div>
        {session.is_cancelled && <span className="timetable-cancelled">Cancelled</span>}
        {canManage && <button className="secondary-button" type="button" disabled={saving} onClick={() => void setSessionCancelled(session, !session.is_cancelled)}>{session.is_cancelled ? "Restore" : "Cancel session"}</button>}
      </article>)}</section>;
    })}</div>}
    {canManage && <form className="form-stack calendar-form timetable-form" onSubmit={createSession}>
      <h3>Add a recurring session</h3>
      <p className="student-data-note">Times are local institutional time and repeat weekly during the offering semester. Room conflicts and overlapping sessions for the same course/group are blocked.</p>
      <label>Course offering<select name="offering" value={selectedOffering} onChange={(event) => setSelectedOffering(event.target.value)} required><option value="">Choose offering</option>{offerings.map((offering) => <option value={offering.id} key={offering.id}>{offering.offering_code} · {offering.course_code} · {offering.semester_name}</option>)}</select></label>
      <label>Class group <span className="optional">Optional — blank applies to all groups</span><select name="class_group" disabled={!selectedOffering || groupsForOffering.length === 0}><option value="">All groups / no group</option>{groupsForOffering.map((group) => <option value={group.id} key={group.id}>{group.code} · {group.name}</option>)}</select></label>
      <div className="field-row"><label>Activity<select name="activity_type"><option value="lecture">Lecture</option><option value="tutorial">Tutorial</option><option value="practical">Practical</option><option value="lab">Laboratory</option><option value="other">Other</option></select></label><label>Weekday<select name="day_of_week" required>{weekdays.map((day, index) => <option value={index} key={day}>{day}</option>)}</select></label></div>
      <div className="field-row"><label>Starts at<input name="starts_at" type="time" required /></label><label>Ends at<input name="ends_at" type="time" required /></label></div>
      <label>Venue <span className="optional">Optional</span><input name="venue" maxLength={120} placeholder="Room or location" /></label>
      <button type="submit" className="primary-button" disabled={saving || offerings.length === 0}>{saving ? "Saving…" : "Save timetable session"}<span>→</span></button>
    </form>}
  </section>;
}

function RegistrationApprovalWorkspace({ access }: { access: string }) {
  const [queue, setQueue] = useState<CourseRegistrationRecord[]>([]);
  const [messages, setMessages] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      setQueue(await api<CourseRegistrationRecord[]>("/registration-approval-queue/", {}, access));
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Registration approvals could not be loaded."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [access]);

  async function decide(registration: CourseRegistrationRecord, decision: "approve" | "reject") {
    const message = messages[registration.id]?.trim() ?? "";
    if (decision === "reject" && !message) { setError("Add a message explaining what the student needs to correct."); return; }
    setSavingId(registration.id); setError(""); setNotice("");
    try {
      const result = await api<CourseRegistrationRecord>(`/student-course-registrations/${registration.id}/${decision}/`, {
        method: "POST", body: JSON.stringify({ message }),
      }, access);
      setQueue((current) => current.filter((item) => item.id !== result.id));
      setNotice(decision === "approve" ? "Course registration approved." : "Registration returned to the student with your message.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The registration decision could not be saved."); }
    finally { setSavingId(""); }
  }

  return <section className="student-workspace" aria-labelledby="registration-approvals-title">
    <div className="section-heading"><div><p className="eyebrow">Academic operations</p><h2 id="registration-approvals-title">Course registration approvals</h2><p className="subheading">Review requests routed to your active HOD, Dean or Registrar authority.</p></div><button className="secondary-button" type="button" onClick={() => void load()} disabled={loading}>{loading ? "Refreshing…" : "Refresh queue"}</button></div>
    {error && <div className="state-panel error" role="alert"><p>{error}</p></div>}
    {notice && <p className="message success" role="status">{notice}</p>}
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading registration approvals…</div> : queue.length === 0 ? <div className="empty-card"><h3>No registrations awaiting your decision</h3><p>New requests appear here when their configured approval path matches your role and scope.</p></div> : <div className="student-enrolment-list">{queue.map((registration) => <article className="student-enrolment-card" key={registration.id}>
      <div className="saved-top"><span className="review-status under_review">Pending approval</span><span>{registration.academic_year_name} · {registration.semester_name}</span></div>
      <h4>{registration.student_name}</h4><p>{registration.student_email} · {registration.programme_name} ({registration.programme_code})</p>
      <p>{registration.items.map((item) => `${item.course_code} · ${item.course_title}`).join("; ")}</p>
      <p className="student-period-caption">Submitted {new Date(registration.submitted_at).toLocaleString()} · {registration.approval_label}</p>
      <label>Decision message <span className="optional">Required when requesting changes</span><textarea value={messages[registration.id] ?? ""} onChange={(event) => setMessages((current) => ({ ...current, [registration.id]: event.target.value }))} rows={2} /></label>
      <div className="review-actions"><button className="primary-button" type="button" disabled={savingId === registration.id} onClick={() => void decide(registration, "approve")}>{savingId === registration.id ? "Saving…" : "Approve registration"}</button><button className="secondary-button" type="button" disabled={savingId === registration.id || !messages[registration.id]?.trim()} onClick={() => void decide(registration, "reject")}>Request changes</button></div>
    </article>)}</div>}
  </section>;
}

function StudentRecordsWorkspace({ access }: { access: string }) {
  const [enrolments, setEnrolments] = useState<StaffEnrolment[]>([]);
  const [standings, setStandings] = useState<StaffStanding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  async function load() {
    setLoading(true); setError("");
    try {
      const [e, s] = await Promise.all([
        api<{ results: StaffEnrolment[] }>("/student-enrolments/", {}, access),
        api<{ results: StaffStanding[] }>("/period-standings/", {}, access),
      ]);
      setEnrolments(e.results); setStandings(s.results);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Student programme records could not be loaded."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [access]);
  const filtered = enrolments.filter((item) => `${item.student_first_name} ${item.student_last_name} ${item.student_email} ${item.programme_name} ${item.cohort_label}`.toLowerCase().includes(query.toLowerCase()));
  return <section className="student-workspace" aria-labelledby="student-records-title">
    <div className="section-heading"><div><p className="eyebrow">Registrar workspace</p><h2 id="student-records-title">Student programme history</h2><p className="subheading">Review scoped enrolment timelines and period-standing records.</p></div><button className="secondary-button" type="button" onClick={() => void load()} disabled={loading}>{loading ? "Refreshing…" : "Refresh records"}</button></div>
    <label className="student-record-search">Search student or programme<input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Name, email, programme or cohort" /></label>
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading scoped student records…</div> : error ? <div className="state-panel error" role="alert"><p>{error}</p><button className="secondary-button" type="button" onClick={() => void load()}>Try again</button></div> : filtered.length === 0 ? <div className="empty-card"><h3>No matching programme enrolments</h3><p>Enrolments appear here when available within your assigned institutional scope.</p></div> : <div className="student-enrolment-list">{filtered.map((item) => {
      const history = standings.filter((standing) => standing.enrolment === item.id);
      return <article className="student-enrolment-card" key={item.id}>
        <div className="saved-top"><span className={`review-status ${item.status === "active" ? "approved_for_offer" : ""}`}>{item.status.replaceAll("_", " ")}</span><span>{item.effective_from}{item.effective_to ? ` – ${item.effective_to}` : " onward"}</span></div>
        <h4>{[item.student_first_name, item.student_last_name].filter(Boolean).join(" ") || item.student_email}</h4><p>{item.student_email}</p>
        <p><strong>{item.programme_name}</strong> ({item.programme_code}) · {item.cohort_label}</p>
        <p className="student-period-caption">Started: {item.start_period_name} · {item.start_period_year}{item.end_period_name ? ` · Ended: ${item.end_period_name} · ${item.end_period_year}` : ""}</p>
        <div className="student-history"><h5>Academic period history</h5>{history.length === 0 ? <p className="history-empty">No period standing has been recorded. This is not an academic result.</p> : <ol>{history.map((row) => <li key={row.id}><div><strong>{row.semester_name} · {row.academic_year_name}</strong><small>Level {row.level} · {row.standing}</small></div><time>{new Date(row.recorded_at).toLocaleDateString()}</time></li>)}</ol>}</div>
      </article>;
    })}</div>}
    <p className="student-data-note">This view contains enrolment and standing history only. It does not show published grades or course registration.</p>
  </section>;
}

function AuditWorkspace({ access }: { access: string }) {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [query, setQuery] = useState("");
  const [action, setAction] = useState("");
  const [entityType, setEntityType] = useState("");
  const [page, setPage] = useState(1);
  const [hasNextPage, setHasNextPage] = useState(false);
  const [hasPreviousPage, setHasPreviousPage] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load(filters = { query, action, entityType, page }) {
    setLoading(true); setError("");
    const params = new URLSearchParams();
    if (filters.query.trim()) params.set("q", filters.query.trim());
    if (filters.action) params.set("action", filters.action);
    if (filters.entityType) params.set("entity_type", filters.entityType);
    params.set("page", String(filters.page));
    const suffix = params.size ? `?${params.toString()}` : "";
    try {
      const response = await api<{ results: AuditEvent[]; next: string | null; previous: string | null }>(`/audit-events/${suffix}`, {}, access);
      setEvents(response.results);
      setHasNextPage(Boolean(response.next)); setHasPreviousPage(Boolean(response.previous)); setPage(filters.page);
      setSelectedId((current) => response.results.some((item) => item.id === current) ? current : "");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Audit history could not be loaded."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load({ query: "", action: "", entityType: "", page: 1 }); }, [access]);
  const actions = [...new Set(events.map((item) => item.action))].sort();
  const entities = [...new Set(events.map((item) => item.entity_type))].sort();
  const selected = events.find((item) => item.id === selectedId);
  function stateBlock(title: string, value: Record<string, unknown> | null) {
    return <div className="audit-state-block"><h4>{title}</h4>{value && Object.keys(value).length ? <pre>{JSON.stringify(value, null, 2)}</pre> : <p>No {title.toLowerCase()} recorded.</p>}</div>;
  }
  return <section className="audit-workspace" aria-labelledby="audit-title">
    <div className="section-heading"><div><p className="eyebrow">Governance and traceability</p><h2 id="audit-title">Audit events</h2><p className="subheading">Review recorded administrative changes in institutions you are authorized to manage.</p></div><button className="secondary-button" type="button" onClick={() => void load()} disabled={loading}>{loading ? "Refreshing…" : "Refresh events"}</button></div>
    <form className="audit-filters" onSubmit={(event) => { event.preventDefault(); void load({ query, action, entityType, page: 1 }); }}>
      <label>Search events<input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Action, record ID, entity or actor email" /></label>
      <label>Action<select value={action} onChange={(event) => setAction(event.target.value)}><option value="">All actions</option>{actions.map((item) => <option key={item} value={item}>{item.replaceAll("_", " ")}</option>)}</select></label>
      <label>Record type<select value={entityType} onChange={(event) => setEntityType(event.target.value)}><option value="">All record types</option>{entities.map((item) => <option key={item} value={item}>{item.replaceAll(".", " ")}</option>)}</select></label>
      <button type="submit" className="primary-button">Apply filters <span>→</span></button>
    </form>
    {error && <div className="state-panel error" role="alert"><p>{error}</p><button type="button" className="secondary-button" onClick={() => void load()}>Try again</button></div>}
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading audit events…</div> : events.length === 0 ? <div className="empty-card"><h3>No audit events found</h3><p>Events in your authorized institution scope will appear here as recorded actions occur.</p></div> : <div className="audit-grid">
      <div className="audit-event-list" aria-label="Audit event results">{events.map((item) => <button type="button" key={item.id} className={`audit-event-row ${selectedId === item.id ? "active" : ""}`} aria-pressed={selectedId === item.id} onClick={() => setSelectedId(item.id)}><span className="audit-event-heading"><strong>{item.action.replaceAll("_", " ")}</strong><time>{new Date(item.created_at).toLocaleString()}</time></span><span>{item.entity_type} · {item.entity_id}</span><small>{item.actor_name} · {item.institution_name ?? "No institution"}</small></button>)}</div>
      {selected ? <article className="audit-event-detail"><p className="eyebrow">Event detail</p><h3>{selected.action.replaceAll("_", " ")}</h3><dl><div><dt>When</dt><dd>{new Date(selected.created_at).toLocaleString()}</dd></div><div><dt>Actor</dt><dd>{selected.actor_name}{selected.actor_email ? ` · ${selected.actor_email}` : ""}</dd></div><div><dt>Institution</dt><dd>{selected.institution_name ? `${selected.institution_name} (${selected.institution_code})` : "No institution recorded"}</dd></div><div><dt>Record</dt><dd>{selected.entity_type} · {selected.entity_id}</dd></div></dl>{stateBlock("Before state", selected.before_state)}{stateBlock("After state", selected.after_state)}{stateBlock("Metadata", selected.metadata)}</article> : <div className="empty-inline">Select an event to inspect its recorded details.</div>}
    </div>}
    {!loading && !error && events.length > 0 && <div className="audit-pagination"><button type="button" className="secondary-button" disabled={!hasPreviousPage} onClick={() => void load({ query, action, entityType, page: page - 1 })}>Newer events</button><span>Page {page}</span><button type="button" className="secondary-button" disabled={!hasNextPage} onClick={() => void load({ query, action, entityType, page: page + 1 })}>Older events</button></div>}
    <p className="student-data-note">Audit events are read-only and institution-scoped. Sensitive records remain available only to authorized roles.</p>
  </section>;
}

function ReviewWorkspace({ applications, offers, access, canOnboard, canReview, reload, reloadOffers }: { applications: Application[]; offers: AdmissionOffer[]; access: string; canOnboard: boolean; canReview: boolean; reload: () => Promise<void>; reloadOffers: () => Promise<void> }) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [offerBusy, setOfferBusy] = useState(false);
  const [onboardingBusy, setOnboardingBusy] = useState(false);
  const queue = applications.filter((application) => application.status !== "draft" && (canReview || application.status === "onboarded" || (application.status === "approved_for_offer" && offers.some((offer) => offer.application_id === application.id && offer.status === "accepted"))));
  const selected = queue.find((application) => application.id === selectedId) ?? queue[0];

  async function runAction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    const form = event.currentTarget;
    const submitter = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null;
    const action = submitter?.value as "return-for-correction" | "approve" | "reject" | undefined;
    if (!action) return;
    const data = new FormData(form);
    setError(""); setNotice(""); setBusy(true);
    try {
      await api<Application>(`/admission-applications/${selected.id}/${action}/`, {
        method: "POST",
        body: JSON.stringify({ applicant_message: data.get("applicant_message"), internal_note: data.get("internal_note") }),
      }, access);
      await reload();
      setNotice(action === "return-for-correction" ? "Correction request sent to the applicant." : action === "approve" ? "Application approved for an offer." : "Application rejected and applicant notified.");
      form.reset();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The review action could not be saved.");
    } finally { setBusy(false); }
  }

  async function startReview() {
    if (!selected) return;
    setError(""); setNotice(""); setBusy(true);
    try {
      await api<Application>(`/admission-applications/${selected.id}/start-review/`, { method: "POST", body: JSON.stringify({}) }, access);
      await reload();
      setNotice("Application moved into review.");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not start the review.");
    } finally { setBusy(false); }
  }

  async function issueOffer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    setOfferBusy(true); setError(""); setNotice("");
    try {
      await api<AdmissionOffer>("/admission-offers/", { method: "POST", body: JSON.stringify({ application: selected.id, response_deadline: data.get("response_deadline") || null, offer_conditions: data.get("offer_conditions") }) }, access);
      await reloadOffers();
      setNotice("Admission offer issued to the applicant.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Could not issue the offer."); }
    finally { setOfferBusy(false); }
  }

  async function completeOnboarding(offer: AdmissionOffer) {
    setError(""); setNotice(""); setOnboardingBusy(true);
    try {
      const result = await api<{ student_identifier: string; created: boolean }>(`/admission-offers/${offer.id}/onboard/`, { method: "POST", body: JSON.stringify({}) }, access);
      await Promise.all([reload(), reloadOffers()]);
      setNotice(result.created
        ? `Student onboarding completed. Assigned identifier: ${result.student_identifier}`
        : `Onboarding was already complete. Confirmed the existing student identifier: ${result.student_identifier}. No duplicate record was created.`);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Student onboarding could not be completed."); }
    finally { setOnboardingBusy(false); }
  }

  return <>
    {canOnboard && <IdentifierRuleWorkspace access={access} />}
    <div className="review-workspace">
    {(error || notice) && <div className={`message ${error ? "error" : "success"}`} role={error ? "alert" : "status"} aria-live={error ? "assertive" : "polite"}>{error || notice}</div>}
    <section className="review-queue">
      <div className="section-heading compact"><div><p className="eyebrow">{canReview ? "Admissions officer" : "Registrar"}</p><h2>{canReview ? "Review queue" : "Onboarding queue"}</h2></div><span className="count-pill">{queue.length} applications</span></div>
      {queue.length === 0 ? <div className="empty-card"><span className="empty-icon">✓</span><h3>{canReview ? "No applications awaiting review" : "No approved applications awaiting onboarding"}</h3><p>{canReview ? "Submitted applications in your assigned institution will appear here." : "Accepted offers for approved applications will appear here."}</p></div> : <div className="saved-list">{queue.map((application) => <button className={`queue-card ${selected?.id === application.id ? "selected" : ""}`} key={application.id} onClick={() => setSelectedId(application.id)}>
        <div className="saved-top"><span className={`review-status ${application.status}`}>{application.status.replaceAll("_", " ")}</span><span>{application.programme_code}</span></div>
        <h3>{application.applicant_first_name} {application.applicant_last_name}</h3><p>{application.programme_name} · {application.cohort_label}</p><small>{application.applicant_email}</small>
      </button>)}</div>}
    </section>
    {selected && <section className="review-detail">
      <div className="section-heading"><div><p className="eyebrow">Application record</p><h2>{selected.applicant_first_name} {selected.applicant_last_name}</h2><p className="subheading">{selected.programme_name} · {selected.cohort_label}</p></div><span className={`review-status ${selected.status}`}>{selected.status.replaceAll("_", " ")}</span></div>
      <article className="review-info"><div><small>Applicant</small><strong>{selected.applicant_email}</strong></div><div><small>Previous school</small><strong>{selected.previous_institution}</strong></div><div><small>Qualification</small><strong>{selected.highest_qualification}{selected.qualification_completion_year ? ` · ${selected.qualification_completion_year}` : ""}</strong></div></article>
      {selected.status === "submitted" && canReview && <button className="primary-button" onClick={startReview} disabled={busy}>Start review<span>→</span></button>}
      {selected.status === "under_review" && canReview && <form className="review-action-form" onSubmit={runAction}>
        <label>Message to applicant<textarea name="applicant_message" rows={3} placeholder="Required when returning or rejecting. Explain the next step or outcome." /></label>
        <label>Internal review note<textarea name="internal_note" rows={2} placeholder="Visible only to assigned admissions officers." /></label>
        <div className="review-actions">
          <button className="review-button return" type="submit" name="action" value="return-for-correction" disabled={busy}>Return for correction</button>
          <button className="review-button approve" type="submit" name="action" value="approve" disabled={busy}>Approve for offer</button>
          <button className="review-button reject" type="submit" name="action" value="reject" disabled={busy}>Reject</button>
        </div>
      </form>}
      {selected.status === "returned_for_correction" && <div className="empty-inline">Waiting for the applicant to make corrections and resubmit.</div>}
      {selected.status === "approved_for_offer" && (() => { const offer = offers.find((item) => item.application_id === selected.id); return offer ? <div className="empty-inline">Offer {offer.status.replaceAll("_", " ")} · issued {new Date(offer.issued_at).toLocaleDateString()}{offer.response_deadline ? ` · response by ${offer.response_deadline}` : ""}{offer.status === "accepted" && canOnboard && <><p>Onboarding requires an active identifier rule covering this intake entry date. If no rule matches, the error will explain what needs configuration.</p><button className="review-button approve" disabled={onboardingBusy} onClick={() => completeOnboarding(offer)}>{onboardingBusy ? "Completing onboarding…" : "Complete student onboarding"}</button></>}</div> : <form className="review-action-form" onSubmit={issueOffer}><h3>Generate admission offer</h3><p>Issue a print-ready offer for this approved application. Any response deadline and conditions must reflect authorized TTU policy.</p><label>Response deadline <span className="optional">Optional</span><input name="response_deadline" type="date" min={new Date().toISOString().slice(0, 10)} /></label><label>Offer conditions <span className="optional">Optional</span><textarea name="offer_conditions" rows={3} maxLength={5000} /></label><button className="review-button approve" disabled={offerBusy}>{offerBusy ? "Issuing…" : "Issue offer"}</button></form>; })()}
      {selected.status === "onboarded" && <div className="empty-inline">Student onboarding is complete for this application.{canOnboard && (() => { const offer = offers.find((item) => item.application_id === selected.id && item.status === "accepted"); return offer && <><p>You can safely verify the existing result. The onboarding endpoint returns the same record without allocating another identifier.</p><button className="review-button approve" disabled={onboardingBusy} onClick={() => completeOnboarding(offer)}>{onboardingBusy ? "Checking onboarding…" : "Verify completed onboarding"}</button></>; })()}</div>}
      {selected.status === "rejected" && <div className="empty-inline">This application is closed after rejection.</div>}
      {canReview && <><details className="review-section"><summary>Application documents</summary><ApplicationDocuments application={selected} access={access} canUpload={false} /></details>
      <details className="review-section"><summary>Decision history and internal notes</summary><DecisionHistory applicationId={selected.id} access={access} reviewer /></details></>}
    </section>}
    </div>
  </>;
}

const identifierComponentLabels: Record<IdentifierComponent, string> = {
  institution_code: "Institution code",
  entry_year: "Entry year",
  programme_code: "Programme code",
  sequence: "Sequence number",
};

function IdentifierRuleWorkspace({ access }: { access: string }) {
  const [institutions, setInstitutions] = useState<InstitutionOption[]>([]);
  const [rules, setRules] = useState<StudentIdentifierRule[]>([]);
  const [institutionId, setInstitutionId] = useState("");
  const [components, setComponents] = useState<IdentifierComponent[]>(["institution_code", "entry_year", "sequence"]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadRules() {
    setLoading(true); setError("");
    try {
      const [institutionRows, ruleRows] = await Promise.all([
        api<{ results: InstitutionOption[] }>("/institutions/", {}, access),
        api<{ results: StudentIdentifierRule[] }>("/student-identifier-rules/", {}, access),
      ]);
      setInstitutions(institutionRows.results.filter((institution) => institution.is_active));
      setRules(ruleRows.results);
      setInstitutionId((current) => current || institutionRows.results.find((institution) => institution.is_active)?.id || "");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Identifier rules could not be loaded.");
    } finally { setLoading(false); }
  }

  useEffect(() => { void loadRules(); }, [access]);

  function toggleComponent(component: IdentifierComponent) {
    setComponents((current) => current.includes(component)
      ? current.filter((item) => item !== component)
      : [...current, component]);
  }

  function moveComponent(index: number, offset: -1 | 1) {
    setComponents((current) => {
      const target = index + offset;
      if (target < 0 || target >= current.length) return current;
      const next = [...current];
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });
  }

  async function saveRule(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const effectiveFrom = String(data.get("effective_from") || "");
    const effectiveTo = String(data.get("effective_to") || "");
    if (!components.includes("sequence")) {
      setError("Include the required sequence number in the identifier components."); setNotice(""); return;
    }
    if (components.length === 0) {
      setError("Choose at least one identifier component."); setNotice(""); return;
    }
    if (effectiveTo && effectiveTo < effectiveFrom) {
      setError("The end date must be on or after the effective date."); setNotice(""); return;
    }
    setSaving(true); setError(""); setNotice("");
    try {
      await api<StudentIdentifierRule>("/student-identifier-rules/", {
        method: "POST",
        body: JSON.stringify({
          institution: institutionId,
          version: data.get("version"),
          prefix: data.get("prefix"),
          components,
          separator: data.get("separator"),
          sequence_width: Number(data.get("sequence_width")),
          sequence_scope: data.get("sequence_scope"),
          effective_from: effectiveFrom,
          effective_to: effectiveTo || null,
          is_active: data.get("is_active") === "on",
        }),
      }, access);
      await loadRules();
      setNotice("Identifier rule saved. Existing identifiers keep the rule version that created them.");
      form.reset();
      setComponents(["institution_code", "entry_year", "sequence"]);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The identifier rule could not be saved.");
    } finally { setSaving(false); }
  }

  const selectedInstitution = institutions.find((institution) => institution.id === institutionId);

  return <section className="identifier-rules-panel" aria-labelledby="identifier-rules-title">
    <div className="section-heading"><div><p className="eyebrow">Registrar setup</p><h2 id="identifier-rules-title">Student identifier rules</h2><p className="subheading">Configure the identifier pattern used when an accepted applicant is onboarded.</p></div></div>
    <div className="identifier-rules-grid">
      <form className="review-action-form identifier-rule-form" onSubmit={saveRule}>
        <h3>Create a rule version</h3>
        <p>Rules apply only to the selected institution and entry dates. No official TTU format is preconfigured.</p>
        {!loading && institutions.length === 0 && <div className="empty-inline" role="status">No active institution is available in this registrar account. An institution-scoped registrar assignment is required before a rule can be created.</div>}
        {institutions.length > 1 && <label>Institution<select value={institutionId} onChange={(event) => setInstitutionId(event.target.value)} required>{institutions.map((institution) => <option value={institution.id} key={institution.id}>{institution.name} ({institution.code})</option>)}</select></label>}
        {institutions.length === 1 && selectedInstitution && <div className="empty-inline"><strong>Institution scope</strong><br />{selectedInstitution.name} ({selectedInstitution.code})</div>}
        <label>Rule version<input name="version" maxLength={40} placeholder="For example, LOCAL-2026-1" required /></label>
        <label>Prefix <span className="optional">Optional</span><input name="prefix" maxLength={32} placeholder="For example, STU" /></label>
        <fieldset className="identifier-components"><legend>Identifier components · arrange in order</legend><p>Choose supported components, then use the arrows to set their order. Sequence number is required.</p>
          <div className="identifier-component-options">{(Object.keys(identifierComponentLabels) as IdentifierComponent[]).map((component) => <label key={component}><input type="checkbox" checked={components.includes(component)} onChange={() => toggleComponent(component)} />{identifierComponentLabels[component]}{component === "sequence" && <span className="optional">Required</span>}</label>)}</div>
          <ol className="identifier-component-order">{components.map((component, index) => <li key={component}><span>{index + 1}. {identifierComponentLabels[component]}</span><span><button type="button" aria-label={`Move ${identifierComponentLabels[component]} up`} onClick={() => moveComponent(index, -1)} disabled={index === 0}>↑</button><button type="button" aria-label={`Move ${identifierComponentLabels[component]} down`} onClick={() => moveComponent(index, 1)} disabled={index === components.length - 1}>↓</button></span></li>)}</ol>
        </fieldset>
        <div className="field-row"><label>Separator<input name="separator" maxLength={8} defaultValue="-" /></label><label>Sequence width<input name="sequence_width" type="number" min="1" max="18" defaultValue="6" required /></label></div>
        <label>Sequence resets<select name="sequence_scope" defaultValue="institution"><option value="institution">Once per institution</option><option value="entry_year">Each entry year</option></select></label>
        <div className="field-row"><label>Effective from<input name="effective_from" type="date" required /></label><label>Effective to <span className="optional">Optional</span><input name="effective_to" type="date" /></label></div>
        <label className="identifier-active-toggle"><input name="is_active" type="checkbox" defaultChecked /> Active for onboarding</label>
        <button className="review-button approve" type="submit" disabled={saving || loading || institutions.length === 0 || !institutionId}>{saving ? "Saving rule…" : "Save identifier rule"}</button>
      </form>
      <div className="identifier-rule-list">
        <div className="section-heading compact"><div><p className="eyebrow">Configuration history</p><h3>Saved rule versions</h3></div><span className="count-pill">{rules.length} rules</span></div>
        {loading ? <div className="state-panel" role="status" aria-live="polite" aria-busy="true">Loading institutions and identifier rules…</div> : error && rules.length === 0 ? <div className="state-panel error" role="alert"><p>{error}</p><button type="button" className="secondary-button" onClick={() => void loadRules()}>Try again</button></div> : rules.length === 0 ? <div className="empty-card"><h3>No identifier rules yet</h3><p>Create a rule before onboarding an accepted offer. Onboarding remains unavailable until an active rule covers the cohort entry date.</p></div> : <div className="saved-list">{rules.map((rule) => <article className="identifier-rule-card" key={rule.id}>
          <div className="saved-top"><span className={`review-status ${rule.is_active ? "approved_for_offer" : ""}`}>{rule.is_active ? "Active" : "Inactive"}</span><span>{rule.version}</span></div>
          <h3>{institutions.find((institution) => institution.id === rule.institution)?.name ?? "Assigned institution"}</h3>
          <p><strong>Format:</strong> {[rule.prefix, ...rule.components.map((component) => identifierComponentLabels[component])].filter(Boolean).join(` ${rule.separator} `)} · {rule.sequence_scope === "entry_year" ? "resets each entry year" : "one sequence per institution"} · {rule.sequence_width} digits</p>
          <p><strong>Effective:</strong> {rule.effective_from}{rule.effective_to ? ` to ${rule.effective_to}` : " onward"}</p>
          <p className="identifier-rule-note">Issued identifiers are immutable. If a rule has allocated identifiers, the backend prevents changes; create a new version for future formats.</p>
        </article>)}</div>}
      </div>
    </div>
    {(error && rules.length > 0) && <p className="document-error" role="alert">{error}</p>}
    {notice && <p className="message success" role="status" aria-live="polite">{notice}</p>}
  </section>;
}

const roleScopeDefaults: Record<string, "institution" | "faculty" | "department"> = {
  platform_admin: "institution", registrar: "institution", academic_affairs: "institution",
  admissions_officer: "institution", finance_officer: "institution", dean: "faculty", hod: "department",
  lecturer: "department", student: "institution",
};
const roleNames: Record<string, string> = {
  platform_admin: "Platform administrator", registrar: "Registrar", academic_affairs: "Academic Affairs",
  admissions_officer: "Admissions officer", finance_officer: "Finance officer", dean: "Dean",
  hod: "Head of department", lecturer: "Lecturer", student: "Student",
};

function RoleAssignmentWorkspace({ access, canAssignPlatformAdmin }: { access: string; canAssignPlatformAdmin: boolean }) {
  const [accounts, setAccounts] = useState<AccountOption[]>([]);
  const [assignments, setAssignments] = useState<RoleAssignmentRecord[]>([]);
  const [institutions, setInstitutions] = useState<InstitutionOption[]>([]);
  const [faculties, setFaculties] = useState<FacultyOption[]>([]);
  const [departments, setDepartments] = useState<DepartmentOption[]>([]);
  const [scope, setScope] = useState<"institution" | "faculty" | "department">("institution");
  const [selectedInstitution, setSelectedInstitution] = useState("");
  const [selectedFaculty, setSelectedFaculty] = useState("");
  const [selectedDepartment, setSelectedDepartment] = useState("");
  const [role, setRole] = useState("registrar");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadAssignments() {
    setLoading(true); setError("");
    try {
      const [accountRows, assignmentRows, institutionRows, facultyRows, departmentRows] = await Promise.all([
        api<{ results: AccountOption[] }>("/users/", {}, access),
        api<{ results: RoleAssignmentRecord[] }>("/role-assignments/", {}, access),
        api<{ results: InstitutionOption[] }>("/institutions/", {}, access),
        api<{ results: FacultyOption[] }>("/faculties/", {}, access),
        api<{ results: DepartmentOption[] }>("/departments/", {}, access),
      ]);
      setAccounts(accountRows.results);
      setAssignments(assignmentRows.results);
      setInstitutions(institutionRows.results);
      setFaculties(facultyRows.results);
      setDepartments(departmentRows.results);
      setSelectedInstitution((current) => current || institutionRows.results.find((item) => item.is_active)?.id || "");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Role assignments could not be loaded.");
    } finally { setLoading(false); }
  }

  useEffect(() => { void loadAssignments(); }, [access]);

  const eligibleRoles = Object.keys(roleNames).filter((item) => item !== "platform_admin" || canAssignPlatformAdmin);
  const availableFaculties = faculties.filter((item) => item.is_active && item.institution === selectedInstitution);
  const availableDepartments = departments.filter((item) => item.is_active && item.faculty === selectedFaculty);

  function updateRole(nextRole: string) {
    setRole(nextRole);
    setScope(roleScopeDefaults[nextRole] ?? "institution");
    setSelectedFaculty("");
    setSelectedDepartment("");
  }

  function scopeFor(assignment: RoleAssignmentRecord) {
    const institution = institutions.find((item) => item.id === assignment.institution)?.name;
    const faculty = faculties.find((item) => item.id === assignment.faculty)?.name;
    const department = departments.find((item) => item.id === assignment.department)?.name;
    return [institution, faculty, department].filter(Boolean).join(" · ") || "Global scope";
  }

  async function createAssignment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setSaving(true); setError(""); setNotice("");
    try {
      const payload = {
        user: data.get("user"), role, scope,
        institution: selectedInstitution || null,
        faculty: scope === "faculty" || scope === "department" ? selectedFaculty || null : null,
        department: scope === "department" ? selectedDepartment || null : null,
        starts_at: data.get("starts_at") || null,
        ends_at: data.get("ends_at") || null,
      };
      await api<RoleAssignmentRecord>("/role-assignments/", { method: "POST", body: JSON.stringify(payload) }, access);
      await loadAssignments();
      setNotice("Role assignment saved and recorded.");
      form.reset();
      setSelectedFaculty("");
      setSelectedDepartment("");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The role assignment could not be saved.");
    } finally { setSaving(false); }
  }

  async function endAssignment(assignment: RoleAssignmentRecord) {
    setError(""); setNotice("");
    try {
      await api<RoleAssignmentRecord>(`/role-assignments/${assignment.id}/`, {
        method: "PATCH", body: JSON.stringify({ ends_at: localDateToday() }),
      }, access);
      await loadAssignments();
      setNotice("The role assignment end date was recorded.");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The assignment end date could not be saved.");
    }
  }

  return <section className="role-assignment-panel" aria-labelledby="role-assignment-title">
    <div className="section-heading"><div><p className="eyebrow">Identity administration</p><h2 id="role-assignment-title">Role assignments</h2><p className="subheading">Grant institutional roles within an organization scope and record when each assignment applies.</p></div><span className="count-pill">{assignments.length} assignments</span></div>
    {error && <div className="state-panel error" role="alert"><p>{error}</p><button type="button" className="secondary-button" onClick={() => void loadAssignments()}>Reload role assignments</button></div>}
    {notice && <p className="message success" role="status" aria-live="polite">{notice}</p>}
    <div className="role-assignment-grid">
      <form className="review-action-form role-assignment-form" onSubmit={createAssignment}>
        <h3>Assign a role</h3>
        <p>Only active accounts are listed. Role and organizational scope are enforced again by the API.</p>
        <label>Account<select name="user" required defaultValue=""><option value="" disabled>Choose an account</option>{accounts.map((account) => <option value={account.id} key={account.id}>{[account.first_name, account.last_name].filter(Boolean).join(" ") || account.email} · {account.email}</option>)}</select></label>
        <label>Role<select value={role} onChange={(event) => updateRole(event.target.value)}>{eligibleRoles.map((item) => <option value={item} key={item}>{roleNames[item]}</option>)}</select></label>
        {role === "lecturer" && <label>Assignment scope<select value={scope} onChange={(event) => { setScope(event.target.value as typeof scope); setSelectedFaculty(""); setSelectedDepartment(""); }}><option value="institution">Institution</option><option value="faculty">Faculty</option><option value="department">Department</option></select></label>}
        {role === "platform_admin" ? <label>Institution scope<select value={selectedInstitution} onChange={(event) => setSelectedInstitution(event.target.value)}><option value="">Global platform scope</option>{institutions.filter((item) => item.is_active).map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select><span className="field-hint">A global platform assignment has no institution. An institution selection limits the assignment context.</span></label> : <label>Institution<select value={selectedInstitution} onChange={(event) => { setSelectedInstitution(event.target.value); setSelectedFaculty(""); setSelectedDepartment(""); }} required><option value="">Choose institution</option>{institutions.filter((item) => item.is_active).map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label>}
        {(scope === "faculty" || scope === "department") && <label>Faculty<select value={selectedFaculty} onChange={(event) => { setSelectedFaculty(event.target.value); setSelectedDepartment(""); }} required><option value="">Choose faculty</option>{availableFaculties.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label>}
        {scope === "department" && <label>Department<select name="department" value={selectedDepartment} onChange={(event) => setSelectedDepartment(event.target.value)} required><option value="">Choose department</option>{availableDepartments.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label>}
        <div className="empty-inline"><strong>Effective assignment scope:</strong> {scope === "institution" ? role === "platform_admin" && !selectedInstitution ? "Global platform" : institutions.find((item) => item.id === selectedInstitution)?.name || "Select an institution" : scope === "faculty" ? faculties.find((item) => item.id === selectedFaculty)?.name || "Select a faculty" : departments.find((item) => item.id === selectedDepartment)?.name || "Select a department"}</div>
        <div className="field-row"><label>Starts on <span className="optional">Optional</span><input name="starts_at" type="date" /></label><label>Ends on <span className="optional">Optional</span><input name="ends_at" type="date" /></label></div>
        <p className="field-hint">Dean roles require faculty scope; HOD roles require department scope. Registrar, Academic Affairs, admissions, finance, and student roles are institution-scoped.</p>
        <button className="review-button approve" type="submit" disabled={saving || loading || accounts.length === 0 || (scope === "institution" && role !== "platform_admin" && !selectedInstitution) || (scope !== "institution" && !selectedInstitution) || ((scope === "faculty" || scope === "department") && !selectedFaculty) || (scope === "department" && !selectedDepartment)}>{saving ? "Saving assignment…" : "Save role assignment"}</button>
      </form>
      <section className="role-assignment-list" aria-labelledby="existing-roles-title">
        <div className="section-heading compact"><div><p className="eyebrow">Current and historical</p><h3 id="existing-roles-title">Assigned roles</h3></div></div>
        {loading ? <div className="state-panel" role="status" aria-live="polite" aria-busy="true">Loading accounts and role assignments…</div> : assignments.length === 0 ? <div className="empty-card small"><h3>No role assignments</h3><p>New assignments will appear here with their scope and effective dates.</p></div> : <div className="saved-list">{assignments.map((assignment) => {
          const account = accounts.find((item) => item.id === assignment.user);
          const today = localDateToday();
          const ended = Boolean(assignment.ends_at && assignment.ends_at < today);
          const endsToday = Boolean(assignment.ends_at === today);
          const startsLater = Boolean(assignment.starts_at && assignment.starts_at > today);
          const statusLabel = ended ? "Ended" : startsLater ? "Scheduled" : endsToday ? "Ending today" : "Active";
          return <article className="role-assignment-card" key={assignment.id}><div className="saved-top"><span className={`review-status ${ended ? "rejected" : startsLater || endsToday ? "returned_for_correction" : "approved_for_offer"}`}>{statusLabel}</span><span>{roleNames[assignment.role] ?? assignment.role}</span></div><h4>{account ? [account.first_name, account.last_name].filter(Boolean).join(" ") || account.email : "Account"}</h4><p>{account?.email ?? assignment.user}</p><p><strong>Scope:</strong> {scopeFor(assignment)} · {assignment.scope}</p><p><strong>Effective:</strong> {assignment.starts_at || "Immediately"} to {assignment.ends_at || "No end date"}</p>{!ended && !endsToday && !startsLater && <button type="button" className="text-button" onClick={() => void endAssignment(assignment)}>End assignment today</button>}</article>;
        })}</div>}
      </section>
    </div>
  </section>;
}

type StructureKind = "institutions" | "campuses" | "faculties" | "departments" | "programmes";
const structureLabels: Record<StructureKind, string> = { institutions: "Institutions", campuses: "Campuses", faculties: "Faculties", departments: "Departments", programmes: "Programmes" };
const structureEndpoints: Record<StructureKind, string> = { institutions: "/institutions/", campuses: "/campuses/", faculties: "/faculties/", departments: "/departments/", programmes: "/programmes/" };
type StructureRecord = InstitutionOption | CampusOption | FacultyOption | DepartmentOption | ProgrammeOption;

function InstitutionStructureWorkspace({ access, canManage, canCreateInstitution }: { access: string; canManage: boolean; canCreateInstitution: boolean }) {
  const [activeKind, setActiveKind] = useState<StructureKind>("institutions");
  const [institutions, setInstitutions] = useState<InstitutionOption[]>([]);
  const [campuses, setCampuses] = useState<CampusOption[]>([]);
  const [faculties, setFaculties] = useState<FacultyOption[]>([]);
  const [departments, setDepartments] = useState<DepartmentOption[]>([]);
  const [programmes, setProgrammes] = useState<ProgrammeOption[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [institutionId, setInstitutionId] = useState("");
  const [facultyId, setFacultyId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [awardType, setAwardType] = useState<ProgrammeOption["award_type"]>("hnd");
  const [isActive, setIsActive] = useState(true);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadStructure() {
    setLoading(true); setError("");
    try {
      const [institutionRows, campusRows, facultyRows, departmentRows, programmeRows] = await Promise.all([
        api<{ results: InstitutionOption[] }>("/institutions/", {}, access),
        api<{ results: CampusOption[] }>("/campuses/", {}, access),
        api<{ results: FacultyOption[] }>("/faculties/", {}, access),
        api<{ results: DepartmentOption[] }>("/departments/", {}, access),
        api<{ results: ProgrammeOption[] }>("/programmes/", {}, access),
      ]);
      setInstitutions(institutionRows.results);
      setCampuses(campusRows.results);
      setFaculties(facultyRows.results);
      setDepartments(departmentRows.results);
      setProgrammes(programmeRows.results);
      setInstitutionId((current) => current || institutionRows.results.find((row) => row.is_active)?.id || "");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Institution structure could not be loaded.");
    } finally { setLoading(false); }
  }

  useEffect(() => { void loadStructure(); }, [access]);

  const records: Record<StructureKind, StructureRecord[]> = { institutions, campuses, faculties, departments, programmes };
  const activeFaculties = faculties.filter((item) => item.is_active && item.institution === institutionId);
  const activeDepartments = departments.filter((item) => item.is_active && item.faculty === facultyId);
  const activeInstitutions = institutions.filter((item) => item.is_active);

  function resetForm(kind = activeKind) {
    setSelectedId(""); setName(""); setCode(""); setIsActive(true);
    setAwardType("hnd"); setFacultyId(""); setDepartmentId("");
    if (kind === "institutions") setInstitutionId("");
  }

  function chooseKind(kind: StructureKind) {
    setActiveKind(kind); resetForm(kind); setError(""); setNotice("");
  }

  function editRecord(item: StructureRecord) {
    setSelectedId(item.id); setName(item.name); setCode(item.code); setIsActive(item.is_active);
    if ("institution" in item) setInstitutionId(item.institution);
    if ("faculty" in item) setFacultyId(item.faculty);
    if ("department" in item) {
      setDepartmentId(item.department);
      const parentDepartment = departments.find((row) => row.id === item.department);
      if (parentDepartment) { setFacultyId(parentDepartment.faculty); setInstitutionId(parentDepartment.institution); }
    }
    if ("award_type" in item) setAwardType(item.award_type);
    setError(""); setNotice("");
  }

  function parentSummary(item: StructureRecord) {
    if (activeKind === "campuses" || activeKind === "faculties") {
      const parent = institutions.find((row) => row.id === (item as CampusOption | FacultyOption).institution);
      return parent?.name ?? "Assigned institution";
    }
    if (activeKind === "departments") {
      const parent = faculties.find((row) => row.id === (item as DepartmentOption).faculty);
      return parent ? `${institutions.find((row) => row.id === parent.institution)?.name ?? "Institution"} · ${parent.name}` : "Assigned faculty";
    }
    if (activeKind === "programmes") {
      const parent = departments.find((row) => row.id === (item as ProgrammeOption).department);
      const faculty = parent && faculties.find((row) => row.id === parent.faculty);
      return parent ? `${faculty?.name ?? "Faculty"} · ${parent.name}` : "Assigned department";
    }
    return "University-wide record";
  }

  async function saveStructure(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const payload: Record<string, unknown> = { name: name.trim(), code: code.trim(), is_active: isActive };
    if (activeKind === "campuses" || activeKind === "faculties") payload.institution = institutionId;
    if (activeKind === "departments") payload.faculty = facultyId;
    if (activeKind === "programmes") { payload.department = departmentId; payload.award_type = awardType; }
    setSaving(true); setError(""); setNotice("");
    try {
      await api<StructureRecord>(selectedId ? `${structureEndpoints[activeKind]}${selectedId}/` : structureEndpoints[activeKind], {
        method: selectedId ? "PATCH" : "POST", body: JSON.stringify(payload),
      }, access);
      await loadStructure();
      setNotice(`${structureLabels[activeKind].slice(0, -1)} ${selectedId ? "updated" : "created"}.`);
      resetForm();
      form.reset();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The institutional record could not be saved.");
    } finally { setSaving(false); }
  }

  const visibleRecords = records[activeKind];

  return <section className="structure-panel" aria-labelledby="structure-title">
    <div className="section-heading"><div><p className="eyebrow">Institutional administration</p><h2 id="structure-title">Institution structure</h2><p className="subheading">Browse and maintain organizational records within your assigned scope.</p></div><span className="count-pill">{loading ? "Loading scope…" : `${visibleRecords.length} ${activeKind}`}</span></div>
    <nav className="structure-tabs" aria-label="Institution structure sections">{(Object.keys(structureLabels) as StructureKind[]).map((kind) => <button type="button" key={kind} aria-current={activeKind === kind ? "page" : undefined} className={activeKind === kind ? "active" : ""} onClick={() => chooseKind(kind)}>{structureLabels[kind]}</button>)}</nav>
    {!canManage && <div className="empty-inline" role="status">You can view records within your assigned scope. Your role does not allow changes to this structure.</div>}
    {error && <div className="state-panel error" role="alert"><p>{error}</p><button type="button" className="secondary-button" onClick={() => void loadStructure()}>Reload structure</button></div>}
    {notice && <p className="message success" role="status" aria-live="polite">{notice}</p>}
    <div className="structure-grid">
      <section className="structure-list" aria-label={`${structureLabels[activeKind]} in assigned scope`}>
        {loading ? <div className="state-panel" role="status" aria-live="polite" aria-busy="true">Loading {structureLabels[activeKind].toLowerCase()} in your assigned scope…</div> : visibleRecords.length === 0 ? <div className="empty-card small"><h3>No {structureLabels[activeKind].toLowerCase()} found</h3><p>Records in your authorized scope will appear here.</p></div> : <div className="saved-list">{visibleRecords.map((item) => <article className="structure-record" key={item.id}><div className="saved-top"><span className={`review-status ${item.is_active ? "approved_for_offer" : "rejected"}`}>{item.is_active ? "Active" : "Inactive"}</span><code>{item.code}</code></div><h3>{item.name}{"award_type" in item ? <span> · {item.award_type.toUpperCase()}</span> : null}</h3><p>{parentSummary(item)}</p>{canManage && <button type="button" className="text-button" onClick={() => editRecord(item)}>Edit record</button>}</article>)}</div>}
      </section>
      {canManage && <form className="review-action-form structure-form" onSubmit={saveStructure}>
        <h3>{selectedId ? `Edit ${structureLabels[activeKind].toLowerCase().slice(0, -1)}` : `Add ${structureLabels[activeKind].toLowerCase().slice(0, -1)}`}</h3>
        {activeKind === "institutions" && !canCreateInstitution && !selectedId && <p className="field-hint">Only a global platform administrator can create an institution. You may edit an institution in your assigned scope.</p>}
        {(activeKind !== "institutions" || !selectedId) && <label>Existing record <span className="optional">Optional</span><select value={selectedId} onChange={(event) => { const next = visibleRecords.find((row) => row.id === event.target.value); if (next) editRecord(next); else resetForm(); }}><option value="">Create a new record</option>{visibleRecords.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label>}
        {activeKind !== "institutions" && <label>Institution<select value={institutionId} onChange={(event) => { setInstitutionId(event.target.value); setFacultyId(""); setDepartmentId(""); }} required><option value="">Choose an institution</option>{activeInstitutions.map((item) => <option key={item.id} value={item.id}>{item.name} ({item.code})</option>)}</select></label>}
        {(activeKind === "departments" || activeKind === "programmes") && <label>Faculty<select value={facultyId} onChange={(event) => { setFacultyId(event.target.value); setDepartmentId(""); }} required><option value="">Choose a faculty</option>{activeFaculties.map((item) => <option key={item.id} value={item.id}>{item.name} ({item.code})</option>)}</select></label>}
        {activeKind === "programmes" && <label>Department<select value={departmentId} onChange={(event) => setDepartmentId(event.target.value)} required><option value="">Choose a department</option>{activeDepartments.map((item) => <option key={item.id} value={item.id}>{item.name} ({item.code})</option>)}</select></label>}
        <label>Name<input value={name} onChange={(event) => setName(event.target.value)} maxLength={200} required /></label>
        <label>Code<input value={code} onChange={(event) => setCode(event.target.value)} maxLength={32} required /></label>
        {activeKind === "programmes" && <label>Award type<select value={awardType} onChange={(event) => setAwardType(event.target.value as ProgrammeOption["award_type"])}><option value="hnd">HND</option><option value="btech">BTech</option><option value="other">Other</option></select></label>}
        <label className="identifier-active-toggle"><input type="checkbox" checked={isActive} onChange={(event) => setIsActive(event.target.checked)} /> Active</label>
        {activeKind === "institutions" && !selectedId && !canCreateInstitution ? <button className="review-button approve" type="button" disabled>Create institution (platform administrator only)</button> : <div className="review-actions"><button className="review-button approve" type="submit" disabled={saving || loading || !name.trim() || !code.trim() || (activeKind !== "institutions" && !institutionId) || ((activeKind === "departments" || activeKind === "programmes") && !facultyId) || (activeKind === "programmes" && !departmentId)}>{saving ? "Saving…" : selectedId ? "Save changes" : "Create record"}</button>{selectedId && <button type="button" className="review-button return" onClick={() => resetForm()}>Cancel edit</button>}</div>}
      </form>}
    </div>
  </section>;
}

type CurriculumSection = "catalogue" | "versions" | "requirements" | "cohorts";

function CurriculumWorkspace({ access, canManage }: { access: string; canManage: boolean }) {
  const [section, setSection] = useState<CurriculumSection>("versions");
  const [institutions, setInstitutions] = useState<InstitutionOption[]>([]);
  const [departments, setDepartments] = useState<DepartmentOption[]>([]);
  const [programmes, setProgrammes] = useState<ProgrammeOption[]>([]);
  const [courses, setCourses] = useState<CourseOption[]>([]);
  const [versions, setVersions] = useState<CurriculumVersion[]>([]);
  const [requirements, setRequirements] = useState<CurriculumRequirement[]>([]);
  const [semesters, setSemesters] = useState<SemesterOption[]>([]);
  const [years, setYears] = useState<AcademicYearOption[]>([]);
  const [cohorts, setCohorts] = useState<ManagedCohort[]>([]);
  const [programmeId, setProgrammeId] = useState("");
  const [institutionId, setInstitutionId] = useState("");
  const [versionId, setVersionId] = useState("");
  const [courseId, setCourseId] = useState("");
  const [editingCourseId, setEditingCourseId] = useState("");
  const [editingRequirementId, setEditingRequirementId] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [i, d, p, c, v, r, y, s, h] = await Promise.all([
        api<{ results: InstitutionOption[] }>("/institutions/", {}, access), api<{ results: DepartmentOption[] }>("/departments/", {}, access),
        api<{ results: ProgrammeOption[] }>("/programmes/", {}, access), api<{ results: CourseOption[] }>("/courses/", {}, access),
        api<{ results: CurriculumVersion[] }>("/curriculum-versions/", {}, access), api<{ results: CurriculumRequirement[] }>("/curriculum-courses/", {}, access),
        api<{ results: AcademicYearOption[] }>("/academic-years/", {}, access), api<{ results: SemesterOption[] }>("/semesters/", {}, access), api<{ results: ManagedCohort[] }>("/cohorts/", {}, access),
      ]);
      setInstitutions(i.results); setDepartments(d.results); setProgrammes(p.results); setCourses(c.results); setVersions(v.results); setRequirements(r.results); setYears(y.results); setSemesters(s.results); setCohorts(h.results);
      setInstitutionId((current) => current || i.results[0]?.id || "");
      setProgrammeId((current) => current || p.results[0]?.id || "");
      setVersionId((current) => current || v.results[0]?.id || "");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Curriculum and cohort records could not be loaded."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [access]);
  const programmeVersions = versions.filter((item) => item.programme === programmeId);
  const selectedVersion = versions.find((item) => item.id === versionId);
  const versionRequirements = requirements.filter((item) => item.curriculum_version === versionId);
  const filteredCohorts = cohorts.filter((item) => item.programme === programmeId);
  const programme = programmes.find((item) => item.id === programmeId);
  const programmeInstitutionId = departments.find((item) => item.id === programme?.department)?.institution;
  const curriculumCourses = courses.filter((item) => item.institution === programmeInstitutionId && item.is_active);
  const filteredSemesters = semesters.filter((semester) => years.find((year) => year.id === semester.academic_year)?.institution === programmeInstitutionId);
  const catalogueCourses = courses.filter((item) => item.institution === institutionId);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const form = event.currentTarget; const data = new FormData(form); setSaving(true); setError(""); setNotice("");
    try {
      let endpoint = ""; let payload: Record<string, unknown> = {};
      if (section === "catalogue") {
        endpoint = editingCourseId ? `/courses/${editingCourseId}/` : "/courses/";
        payload = { institution: institutionId, code: data.get("code"), title: data.get("title"), description: data.get("description"), is_active: data.get("is_active") === "on" };
      } else if (section === "versions") {
        const from = String(data.get("effective_from") ?? ""); const to = String(data.get("effective_to") ?? "");
        if (to && to < from) throw new Error("The effective end date must be on or after the start date.");
        endpoint = "/curriculum-versions/"; payload = { programme: programmeId, version: data.get("version"), name: data.get("name"), effective_from: from, effective_to: to || null };
      } else if (section === "requirements") {
        endpoint = editingRequirementId ? `/curriculum-courses/${editingRequirementId}/` : "/curriculum-courses/"; payload = { curriculum_version: versionId, course: courseId, recommended_level: Number(data.get("recommended_level")), recommended_period: Number(data.get("recommended_period")), credits: data.get("credits"), is_required: data.get("is_required") === "on", notes: data.get("notes") };
      } else {
        endpoint = "/cohorts/"; payload = { programme: programmeId, curriculum_version: versionId, entry_semester: data.get("entry_semester"), label: data.get("label") };
      }
      await api(endpoint, { method: (section === "catalogue" && editingCourseId) || (section === "requirements" && editingRequirementId) ? "PATCH" : "POST", body: JSON.stringify(payload) }, access);
      await load(); setNotice(section === "catalogue" ? `Course ${editingCourseId ? "updated" : "created"}.` : section === "versions" ? "Curriculum version created as a draft." : section === "requirements" ? `Course requirement ${editingRequirementId ? "updated" : "added"}.` : "Programme cohort created as planned."); setEditingCourseId(""); setEditingRequirementId(""); setCourseId(""); form.reset();
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The record could not be saved."); }
    finally { setSaving(false); }
  }
  async function transition(path: string, label: string) {
    setError(""); setNotice("");
    try { await api(path, { method: "POST", body: JSON.stringify({}) }, access); await load(); setNotice(label); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "The lifecycle action could not be completed."); }
  }
  async function removeRequirement(item: CurriculumRequirement) {
    if (!window.confirm("Remove this course from the draft curriculum?")) return;
    setError(""); setNotice("");
    try { await api(`/curriculum-courses/${item.id}/`, { method: "DELETE" }, access); await load(); setNotice("Course requirement removed from the draft curriculum."); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "The course requirement could not be removed."); }
  }
  function editCourse(item: CourseOption) { setEditingCourseId(item.id); setInstitutionId(item.institution); setError(""); setNotice(""); }
  function editRequirement(item: CurriculumRequirement) { setEditingRequirementId(item.id); setVersionId(item.curriculum_version); setCourseId(item.course); setError(""); setNotice(""); }
  function changeSection(next: CurriculumSection) { setSection(next); setEditingCourseId(""); setEditingRequirementId(""); setCourseId(""); setError(""); setNotice(""); }
  const editingCourse = courses.find((item) => item.id === editingCourseId);
  const editingRequirement = requirements.find((item) => item.id === editingRequirementId);

  return <section className="calendar-panel" aria-labelledby="curriculum-title">
    <div className="section-heading"><div><p className="eyebrow">Academic administration</p><h2 id="curriculum-title">Curricula and programme cohorts</h2><p className="subheading">Manage effective dated curriculum versions, their course requirements and the cohorts admitted under them.</p></div><span className="count-pill">{loading ? "Loading…" : `${versions.length} versions · ${cohorts.length} cohorts`}</span></div>
    <nav className="structure-tabs" aria-label="Curriculum sections">{([["catalogue", "Course catalogue"], ["versions", "Curriculum versions"], ["requirements", "Course requirements"], ["cohorts", "Programme cohorts"]] as [CurriculumSection, string][]).map(([id, label]) => <button type="button" key={id} className={section === id ? "active" : ""} aria-current={section === id ? "page" : undefined} onClick={() => changeSection(id)}>{label}</button>)}</nav>
    {!canManage && <div className="empty-inline" role="status">You can view curriculum and cohort records in your assigned scope. Your role does not allow changes.</div>}
    {error && <div className="state-panel error" role="alert"><p>{error}</p><button className="secondary-button" type="button" onClick={() => void load()}>Reload records</button></div>}{notice && <p className="message success" role="status">{notice}</p>}
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading curriculum and cohort records…</div> : <div className="calendar-grid">
      <div className="calendar-record-list">
        {section === "catalogue" && <>{catalogueCourses.length === 0 ? <div className="empty-inline">No catalogue courses found for this institution.</div> : catalogueCourses.map((item) => <article className="calendar-record" key={item.id}><div><strong>{item.code} · {item.title}</strong><span>{item.description || "No course description"}</span></div><span className={`status-pill ${item.is_active ? "published" : "closed"}`}>{item.is_active ? "Active" : "Inactive"}</span>{canManage && <button type="button" className="secondary-button" onClick={() => editCourse(item)}>Edit</button>}</article>)}</>}
        {section === "versions" && <>{programmeVersions.length === 0 ? <div className="empty-inline">No curriculum versions for this programme yet.</div> : programmeVersions.map((item) => <article className="calendar-record" key={item.id}><div><strong>{item.name}</strong><span>Version {item.version} · {item.effective_from}{item.effective_to ? ` to ${item.effective_to}` : " onward"}</span></div><span className={`status-pill ${item.status}`}>{item.status}</span>{canManage && item.status === "draft" && <button type="button" className="secondary-button" disabled={versionRequirements.length === 0} title={versionRequirements.length === 0 ? "Add at least one course requirement first" : "Publish curriculum"} onClick={() => void transition(`/curriculum-versions/${item.id}/publish/`, "Curriculum version published.")}>Publish</button>}{canManage && item.status === "published" && <button type="button" className="secondary-button" onClick={() => void transition(`/curriculum-versions/${item.id}/retire/`, "Curriculum version retired.")}>Retire</button>}</article>)}</>}
        {section === "requirements" && <>{versionRequirements.length === 0 ? <div className="empty-inline">No course requirements are mapped to this version yet.</div> : versionRequirements.map((item) => <article className="calendar-record" key={item.id}><div><strong>{courses.find((course) => course.id === item.course)?.code ?? "Course"} · {courses.find((course) => course.id === item.course)?.title ?? "Unavailable course"}</strong><span>Level {item.recommended_level} · Period {item.recommended_period} · {item.credits} credits · {item.is_required ? "Required" : "Elective"}{item.notes ? ` · ${item.notes}` : ""}</span></div>{canManage && selectedVersion?.status === "draft" && <><button type="button" className="secondary-button" onClick={() => editRequirement(item)}>Edit</button><button type="button" className="secondary-button" onClick={() => void removeRequirement(item)}>Remove</button></>}</article>)}</>}
        {section === "cohorts" && <>{filteredCohorts.length === 0 ? <div className="empty-inline">No cohorts for this programme yet.</div> : filteredCohorts.map((item) => <article className="calendar-record" key={item.id}><div><strong>{item.label}</strong><span>{versions.find((version) => version.id === item.curriculum_version)?.name ?? "Curriculum"} · {semesters.find((semester) => semester.id === item.entry_semester)?.name ?? "Entry period"}</span></div><span className={`status-pill ${item.status}`}>{item.status}</span>{canManage && item.status === "planned" && <button type="button" className="secondary-button" onClick={() => void transition(`/cohorts/${item.id}/open/`, "Programme cohort opened.")}>Open intake</button>}{canManage && item.status === "open" && <button type="button" className="secondary-button" onClick={() => void transition(`/cohorts/${item.id}/close/`, "Programme cohort closed.")}>Close intake</button>}</article>)}</>}
      </div>
      {canManage && <form key={`${section}-${editingCourseId || editingRequirementId || "new"}`} className="form-stack calendar-form" onSubmit={submit}>
        <h3>{section === "catalogue" ? `${editingCourseId ? "Edit" : "Add"} catalogue course` : section === "versions" ? "Add curriculum version" : section === "requirements" ? `${editingRequirementId ? "Edit" : "Add"} course requirement` : "Add programme cohort"}</h3>
        {section === "catalogue" && <><label>Institution<select value={institutionId} onChange={(event) => setInstitutionId(event.target.value)} required><option value="">Choose institution</option>{institutions.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label><label>Course code<input name="code" defaultValue={editingCourse?.code ?? ""} maxLength={32} required /></label><label>Course title<input name="title" defaultValue={editingCourse?.title ?? ""} maxLength={160} required /></label><label>Description <span className="optional">Optional</span><textarea name="description" rows={3} defaultValue={editingCourse?.description ?? ""} /></label><label className="identifier-active-toggle"><input type="checkbox" name="is_active" defaultChecked={editingCourse?.is_active ?? true} /> Active in catalogue</label>{editingCourseId && <button type="button" className="text-button" onClick={() => setEditingCourseId("")}>Cancel edit</button>}</>}
        {section !== "catalogue" && <label>Programme<select value={programmeId} onChange={(event) => { setProgrammeId(event.target.value); setVersionId(""); setEditingRequirementId(""); setCourseId(""); }} required><option value="">Choose programme</option>{programmes.map((item) => <option key={item.id} value={item.id}>{item.code} · {item.name}</option>)}</select></label>}
        {section === "versions" && <><label>Version<input name="version" maxLength={32} placeholder="For example, 2026" required /></label><label>Curriculum name<input name="name" maxLength={120} placeholder="For example, 2026 curriculum" required /></label><div className="field-row"><label>Effective from<input name="effective_from" type="date" required /></label><label>Effective to <span className="optional">Optional</span><input name="effective_to" type="date" /></label></div></>}
        {section !== "versions" && section !== "catalogue" && <label>Curriculum version<select value={versionId} onChange={(event) => { setVersionId(event.target.value); setEditingRequirementId(""); }} required><option value="">Choose version</option>{programmeVersions.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.status}</option>)}</select></label>}
        {section === "requirements" && <>{selectedVersion?.status !== "draft" && <div className="empty-inline" role="status">Only draft curriculum versions can be changed. Select a draft version to add or edit requirements.</div>}<label>Course<select value={courseId} onChange={(event) => setCourseId(event.target.value)} required><option value="">Choose course</option>{curriculumCourses.map((item) => <option key={item.id} value={item.id}>{item.code} · {item.title}</option>)}</select></label><div className="field-row"><label>Recommended level<input name="recommended_level" type="number" min="1" defaultValue={editingRequirement?.recommended_level ?? ""} required /></label><label>Recommended period<input name="recommended_period" type="number" min="1" defaultValue={editingRequirement?.recommended_period ?? ""} required /></label></div><div className="field-row"><label>Credits<input name="credits" type="number" min="0.5" step="0.5" defaultValue={editingRequirement?.credits ?? ""} required /></label><label className="identifier-active-toggle"><input name="is_required" type="checkbox" defaultChecked={editingRequirement?.is_required ?? true} /> Required</label></div><label>Notes <span className="optional">Optional</span><textarea name="notes" rows={2} defaultValue={editingRequirement?.notes ?? ""} /></label>{editingRequirementId && <button type="button" className="text-button" onClick={() => { setEditingRequirementId(""); setCourseId(""); }}>Cancel edit</button>}</>}
        {section === "cohorts" && <><label>Entry semester<select name="entry_semester" required><option value="">Choose entry semester</option>{filteredSemesters.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.starts_on}</option>)}</select></label><label>Cohort label<input name="label" maxLength={120} placeholder="For example, 2026/2027 Year 1" required /></label></>}
        <button type="submit" className="primary-button" disabled={saving || (section === "catalogue" ? !institutionId : !programmeId || (section !== "versions" && !versionId)) || (section === "requirements" && selectedVersion?.status !== "draft")}>{saving ? "Saving…" : "Save record"}<span>→</span></button>
      </form>}
    </div>}
  </section>;
}

function CourseOfferingWorkspace({ access, canManage }: { access: string; canManage: boolean }) {
  const [offerings, setOfferings] = useState<CourseOfferingOption[]>([]);
  const [groups, setGroups] = useState<ClassGroupOption[]>([]);
  const [courses, setCourses] = useState<CourseOption[]>([]);
  const [programmes, setProgrammes] = useState<ProgrammeOption[]>([]);
  const [departments, setDepartments] = useState<DepartmentOption[]>([]);
  const [semesters, setSemesters] = useState<SemesterOption[]>([]);
  const [years, setYears] = useState<AcademicYearOption[]>([]);
  const [versions, setVersions] = useState<CurriculumVersion[]>([]);
  const [requirements, setRequirements] = useState<CurriculumRequirement[]>([]);
  const [courseId, setCourseId] = useState("");
  const [semesterId, setSemesterId] = useState("");
  const [programmeId, setProgrammeId] = useState("");
  const [requirementId, setRequirementId] = useState("");
  const [selectedOfferingId, setSelectedOfferingId] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [o, g, c, p, d, s, y, v, r] = await Promise.all([
        api<{ results: CourseOfferingOption[] }>("/course-offerings/", {}, access),
        api<{ results: ClassGroupOption[] }>("/class-groups/", {}, access),
        api<{ results: CourseOption[] }>("/courses/", {}, access),
        api<{ results: ProgrammeOption[] }>("/programmes/", {}, access),
        api<{ results: DepartmentOption[] }>("/departments/", {}, access),
        api<{ results: SemesterOption[] }>("/semesters/", {}, access),
        api<{ results: AcademicYearOption[] }>("/academic-years/", {}, access),
        api<{ results: CurriculumVersion[] }>("/curriculum-versions/", {}, access),
        api<{ results: CurriculumRequirement[] }>("/curriculum-courses/", {}, access),
      ]);
      setOfferings(o.results); setGroups(g.results); setCourses(c.results); setProgrammes(p.results); setDepartments(d.results); setSemesters(s.results); setYears(y.results); setVersions(v.results); setRequirements(r.results);
      setSelectedOfferingId((current) => current || o.results[0]?.id || "");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Course offerings could not be loaded."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [access]);

  const activeCourses = courses.filter((item) => item.is_active);
  const programmeInstitution = departments.find((item) => item.id === programmes.find((program) => program.id === programmeId)?.department)?.institution;
  const matchingRequirements = requirements.filter((item) => item.course === courseId && versions.some((version) => version.id === item.curriculum_version && version.programme === programmeId && version.status === "published"));
  const selectedOffering = offerings.find((item) => item.id === selectedOfferingId);
  const visibleProgrammes = programmes.filter((program) => !programmeInstitution || departments.find((item) => item.id === program.department)?.institution === programmeInstitution);

  async function createOffering(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const form = event.currentTarget; const data = new FormData(form); setSaving(true); setError(""); setNotice("");
    try {
      const created = await api<CourseOfferingOption>("/course-offerings/", { method: "POST", body: JSON.stringify({
        course: courseId, semester: semesterId, programme: programmeId || null, curriculum_requirement: requirementId || null, offering_code: data.get("offering_code"),
      }) }, access);
      await load(); setSelectedOfferingId(created.id); setCourseId(""); setSemesterId(""); setProgrammeId(""); setRequirementId(""); form.reset(); setNotice("Course offering created as planned. Add its class groups before opening it.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The course offering could not be created."); }
    finally { setSaving(false); }
  }

  async function createGroup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const form = event.currentTarget; const data = new FormData(form); setSaving(true); setError(""); setNotice("");
    try {
      await api<ClassGroupOption>("/class-groups/", { method: "POST", body: JSON.stringify({
        offering: selectedOfferingId, code: data.get("code"), name: data.get("name"), capacity: data.get("capacity") ? Number(data.get("capacity")) : null,
      }) }, access);
      await load(); form.reset(); setNotice("Class group added to the planned offering.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The class group could not be created."); }
    finally { setSaving(false); }
  }

  async function runAction(path: string, body: Record<string, unknown>, success: string) {
    setError(""); setNotice("");
    try { await api(path, { method: "POST", body: JSON.stringify(body) }, access); await load(); setNotice(success); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "The requested change could not be saved."); }
  }

  return <section className="calendar-panel" aria-labelledby="offerings-title">
    <div className="section-heading"><div><p className="eyebrow">Academic operations</p><h2 id="offerings-title">Course offerings and class groups</h2><p className="subheading">Create a course run for a semester, organize its class groups, and control when it is available for registration.</p></div><span className="count-pill">{loading ? "Loading…" : `${offerings.length} offerings · ${groups.length} groups`}</span></div>
    {!canManage && <div className="empty-inline" role="status">You can view offerings in your assigned scope. Your role does not allow changes.</div>}
    {error && <div className="state-panel error" role="alert"><p>{error}</p><button className="secondary-button" type="button" onClick={() => void load()}>Reload offerings</button></div>}{notice && <p className="message success" role="status">{notice}</p>}
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading course offerings and class groups…</div> : <div className="calendar-grid">
      <div className="calendar-record-list">
        {offerings.length === 0 ? <div className="empty-inline">No course offerings have been created yet.</div> : offerings.map((item) => {
          const itemGroups = groups.filter((group) => group.offering === item.id);
          return <article className="calendar-record" key={item.id}>
            <div><strong>{item.offering_code} · {item.course_code} — {item.course_title}</strong><span>{item.semester_name} · {item.academic_year_name}{item.programme ? ` · ${programmes.find((program) => program.id === item.programme)?.code ?? "Programme"}` : " · Institution-wide"}</span><span>{itemGroups.length} class group{itemGroups.length === 1 ? "" : "s"} · {itemGroups.filter((group) => group.is_available).length} available</span></div>
            <span className={`status-pill ${item.status}`}>{item.status === "open" ? "Open for registration" : item.status}</span>
            {canManage && <button type="button" className="secondary-button" aria-pressed={selectedOfferingId === item.id} onClick={() => setSelectedOfferingId(item.id)}>{selectedOfferingId === item.id ? "Selected" : "Manage groups"}</button>}
            {canManage && item.status === "planned" && <button type="button" className="secondary-button" onClick={() => void runAction(`/course-offerings/${item.id}/open/`, {}, "Offering is open for registration.")}>Open availability</button>}
            {canManage && item.status === "open" && <button type="button" className="secondary-button" onClick={() => void runAction(`/course-offerings/${item.id}/close/`, {}, "Offering closed for registration.")}>Close availability</button>}
            <div className="calendar-record-actions" aria-label={`${item.offering_code} class groups`}>
              {itemGroups.length === 0 ? <span className="field-hint">No class groups yet.</span> : itemGroups.map((group) => <p key={group.id}><strong>{group.code} · {group.name}</strong> · {group.capacity ? `Capacity ${group.capacity}` : "No capacity limit"} · {group.is_available ? "Available" : "Paused"}{canManage && item.status === "open" && <button type="button" className="text-button" onClick={() => void runAction(`/class-groups/${group.id}/availability/`, { is_available: !group.is_available }, `Class group ${group.code} ${group.is_available ? "paused" : "made available"}.`)}>{group.is_available ? "Pause group" : "Make available"}</button>}</p>)}
            </div>
          </article>;
        })}
      </div>
      {canManage && <div className="form-stack calendar-form">
        <form className="form-stack" onSubmit={createOffering}>
          <h3>Create course offering</h3>
          <label>Course<select value={courseId} onChange={(event) => { setCourseId(event.target.value); setRequirementId(""); }} required><option value="">Choose catalogue course</option>{activeCourses.map((item) => <option key={item.id} value={item.id}>{item.code} · {item.title}</option>)}</select></label>
          <label>Academic semester<select value={semesterId} onChange={(event) => setSemesterId(event.target.value)} required><option value="">Choose semester</option>{semesters.map((item) => <option key={item.id} value={item.id}>{item.name} · {years.find((year) => year.id === item.academic_year)?.name ?? "Academic year"} ({years.find((year) => year.id === item.academic_year)?.status ?? "unknown"})</option>)}</select></label>
          <label>Programme <span className="optional">Optional</span><select value={programmeId} onChange={(event) => { setProgrammeId(event.target.value); setRequirementId(""); }}><option value="">Institution-wide offering</option>{visibleProgrammes.map((item) => <option key={item.id} value={item.id}>{item.code} · {item.name}</option>)}</select></label>
          {programmeId && <label>Curriculum requirement <span className="optional">Optional</span><select value={requirementId} onChange={(event) => setRequirementId(event.target.value)}><option value="">Not linked to a requirement</option>{matchingRequirements.map((item) => <option key={item.id} value={item.id}>{item.recommended_level ? `Level ${item.recommended_level} · Period ${item.recommended_period} · ` : ""}{item.credits} credits</option>)}</select><span className="field-hint">Only matching requirements from published curriculum versions are available.</span></label>}
          <label>Offering code<input name="offering_code" maxLength={48} placeholder="For example, COMP101-2026S1-A" required /></label>
          <button type="submit" className="primary-button" disabled={saving || !courseId || !semesterId}>{saving ? "Saving…" : "Create planned offering"}<span>→</span></button>
        </form>
        <form className="form-stack" onSubmit={createGroup}>
          <h3>Add a class group</h3>
          {!selectedOffering ? <div className="empty-inline">Create or select a planned offering first.</div> : selectedOffering.status !== "planned" ? <div className="empty-inline">Class groups are configured while an offering is planned. Once open, you can pause or restore availability for an existing group.</div> : <>
            <p className="field-hint">For {selectedOffering.offering_code} · {selectedOffering.course_code}</p>
            <label>Group code<input name="code" maxLength={32} placeholder="For example, A" required /></label>
            <label>Group name<input name="name" maxLength={120} placeholder="For example, Class A" required /></label>
            <label>Capacity <span className="optional">Optional</span><input name="capacity" type="number" min="1" step="1" /></label>
            <button type="submit" className="primary-button" disabled={saving}>{saving ? "Saving…" : "Add class group"}<span>→</span></button>
          </>}
        </form>
      </div>}
    </div>}
  </section>;
}

function toLocalDateTimeInput(value: string | null) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function LearningSpaceContentWorkspace({ access, space, canTeach }: { access: string; space: LearningSpaceOption; canTeach: boolean }) {
  const [tab, setTab] = useState<"materials" | "announcements" | "discussions" | "assignments">("materials");
  const [materials, setMaterials] = useState<LearningMaterialRecord[]>([]);
  const [announcements, setAnnouncements] = useState<CourseAnnouncementRecord[]>([]);
  const [threads, setThreads] = useState<DiscussionThreadRecord[]>([]);
  const [assignments, setAssignments] = useState<CourseAssignmentRecord[]>([]);
  const [submissions, setSubmissions] = useState<CourseAssignmentSubmissionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingAssignmentId, setUploadingAssignmentId] = useState("");
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editingAssignmentId, setEditingAssignmentId] = useState("");
  const [assignmentTitle, setAssignmentTitle] = useState("");
  const [assignmentInstructions, setAssignmentInstructions] = useState("");
  const [assignmentOpensAt, setAssignmentOpensAt] = useState("");
  const [assignmentDueAt, setAssignmentDueAt] = useState("");
  const [assignmentFormats, setAssignmentFormats] = useState<string[]>(["pdf"]);
  const [assignmentStatus, setAssignmentStatus] = useState<"draft" | "published">("draft");
  const formatOptions = ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt"];
  const canSubmit = space.my_membership_roles.includes("student");

  async function load() {
    setLoading(true); setError("");
    try {
      const query = `?learning_space=${encodeURIComponent(space.id)}`;
      const [materialRows, announcementRows, threadRows, assignmentRows, submissionRows] = await Promise.all([
        api<{ results: LearningMaterialRecord[] }>(`/learning-materials/${query}`, {}, access),
        api<{ results: CourseAnnouncementRecord[] }>(`/course-announcements/${query}`, {}, access),
        api<{ results: DiscussionThreadRecord[] }>(`/discussion-threads/${query}`, {}, access),
        api<{ results: CourseAssignmentRecord[] }>(`/course-assignments/${query}`, {}, access),
        api<{ results: CourseAssignmentSubmissionRecord[] }>(`/course-assignment-submissions/${query}`, {}, access),
      ]);
      setMaterials(materialRows.results); setAnnouncements(announcementRows.results); setThreads(threadRows.results); setAssignments(assignmentRows.results); setSubmissions(submissionRows.results);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Course space content could not be loaded."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [access, space.id]);

  async function submitContent(event: FormEvent<HTMLFormElement>, kind: "material" | "announcement" | "discussion") {
    event.preventDefault(); const form = event.currentTarget; const data = new FormData(form);
    const endpoints = { material: "/learning-materials/", announcement: "/course-announcements/", discussion: "/discussion-threads/" };
    const payload = kind === "material"
      ? { learning_space: space.id, title: data.get("title"), description: data.get("description"), external_url: data.get("external_url") }
      : kind === "announcement"
        ? { learning_space: space.id, title: data.get("title"), body: data.get("body") }
        : { learning_space: space.id, title: data.get("title"), body: data.get("body") };
    setSaving(true); setError(""); setNotice("");
    try {
      await api(endpoints[kind], { method: "POST", body: JSON.stringify(payload) }, access);
      form.reset(); await load(); setNotice(kind === "material" ? "Learning material published." : kind === "announcement" ? "Course announcement posted." : "Discussion started.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Your course content could not be saved."); }
    finally { setSaving(false); }
  }

  async function reply(event: FormEvent<HTMLFormElement>, thread: DiscussionThreadRecord) {
    event.preventDefault(); const form = event.currentTarget; const data = new FormData(form);
    setSaving(true); setError(""); setNotice("");
    try {
      await api<DiscussionThreadRecord>(`/discussion-threads/${thread.id}/reply/`, { method: "POST", body: JSON.stringify({ body: data.get("body") }) }, access);
      form.reset(); await load(); setNotice("Reply added to the discussion.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Your reply could not be posted."); }
    finally { setSaving(false); }
  }

  function resetAssignmentForm() {
    setEditingAssignmentId(""); setAssignmentTitle(""); setAssignmentInstructions("");
    setAssignmentOpensAt(""); setAssignmentDueAt(""); setAssignmentFormats(["pdf"]); setAssignmentStatus("draft");
  }

  function editAssignment(assignment: CourseAssignmentRecord) {
    setEditingAssignmentId(assignment.id); setAssignmentTitle(assignment.title); setAssignmentInstructions(assignment.instructions);
    setAssignmentOpensAt(toLocalDateTimeInput(assignment.opens_at)); setAssignmentDueAt(toLocalDateTimeInput(assignment.due_at));
    setAssignmentFormats(assignment.allowed_formats); setAssignmentStatus(assignment.status);
  }

  async function saveAssignment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSaving(true); setError(""); setNotice("");
    const payload = {
      learning_space: space.id,
      title: assignmentTitle,
      instructions: assignmentInstructions,
      opens_at: assignmentOpensAt ? new Date(assignmentOpensAt).toISOString() : null,
      due_at: assignmentDueAt ? new Date(assignmentDueAt).toISOString() : null,
      allowed_formats: assignmentFormats,
      status: assignmentStatus,
    };
    try {
      await api<CourseAssignmentRecord>(editingAssignmentId ? `/course-assignments/${editingAssignmentId}/` : "/course-assignments/", {
        method: editingAssignmentId ? "PATCH" : "POST", body: JSON.stringify(payload),
      }, access);
      resetAssignmentForm(); await load(); setNotice(editingAssignmentId ? "Assignment setup updated." : "Assignment setup saved.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The assignment could not be saved."); }
    finally { setSaving(false); }
  }

  async function uploadSubmission(event: FormEvent<HTMLFormElement>, assignment: CourseAssignmentRecord) {
    event.preventDefault();
    const form = event.currentTarget;
    const formData = new FormData(form);
    const file = formData.get("file");
    if (!(file instanceof File) || !file.size) { setError("Choose a file before submitting."); return; }
    formData.set("assignment", assignment.id);
    setUploadingAssignmentId(assignment.id); setUploadProgress(0); setError(""); setNotice("");
    try {
      await new Promise<void>((resolve, reject) => {
        const request = new XMLHttpRequest();
        request.open("POST", `${apiBaseUrl}/course-assignment-submissions/`);
        request.setRequestHeader("Authorization", `Bearer ${access}`);
        request.upload.onprogress = (progressEvent) => {
          if (progressEvent.lengthComputable) setUploadProgress(Math.round((progressEvent.loaded / progressEvent.total) * 100));
        };
        request.onload = () => {
          if (request.status >= 200 && request.status < 300) { resolve(); return; }
          let body: ApiError = {};
          try { body = JSON.parse(request.responseText) as ApiError; } catch { /* use the HTTP status fallback */ }
          const message = body.detail ? String(body.detail) : Object.entries(body).map(([key, value]) => `${key.replaceAll("_", " ")}: ${formatApiErrorValue(value)}`).join(" · ");
          reject(new ApiRequestError(message || "The submission could not be uploaded.", request.status));
        };
        request.onerror = () => reject(new Error("The upload could not reach the server."));
        request.ontimeout = () => reject(new Error("The upload timed out. Check the submission history before trying again."));
        request.timeout = 120000;
        request.send(formData);
      });
      form.reset(); await load(); setNotice("Submission received. Its timestamp and attempt are now in your history.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The submission could not be uploaded."); }
    finally { setUploadingAssignmentId(""); setUploadProgress(null); }
  }

  async function downloadSubmission(submission: CourseAssignmentSubmissionRecord) {
    setError("");
    try {
      const response = await fetch(submission.download_url, { headers: { Authorization: `Bearer ${access}` } });
      if (!response.ok) throw new Error("This submission is unavailable or you no longer have access.");
      const blobUrl = URL.createObjectURL(await response.blob());
      const anchor = window.document.createElement("a");
      anchor.href = blobUrl; anchor.download = submission.file_name; anchor.click();
      window.setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The submission could not be downloaded."); }
  }

  return <section className="calendar-panel" aria-labelledby="space-content-title">
    <div className="section-heading"><div><p className="eyebrow">{space.offering_code} · {space.course_code}</p><h2 id="space-content-title">{space.title}</h2><p className="subheading">{space.academic_year_name} · {space.semester_name} · Content is available to approved students and currently assigned lecturers.</p></div><button type="button" className="secondary-button" disabled={loading} onClick={() => void load()}>{loading ? "Refreshing…" : "Refresh course space"}</button></div>
    {error && <div className="state-panel error" role="alert"><p>{error}</p></div>}{notice && <p className="message success" role="status">{notice}</p>}
    <div className="tabs" role="tablist" aria-label="Course space sections">
      {(["materials", "announcements", "discussions", "assignments"] as const).map((section) => <button key={section} type="button" role="tab" aria-selected={tab === section} className={tab === section ? "active" : ""} onClick={() => setTab(section)}>{section === "materials" ? "Learning materials" : section === "announcements" ? "Announcements" : section === "discussions" ? "Discussions" : "Assignments"}</button>)}
    </div>
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading course space content…</div> : <div className="calendar-grid">
      <div className="calendar-record-list">
        {tab === "materials" && (materials.length ? materials.map((item) => <article className="calendar-record" key={item.id}><div><strong>{item.title}</strong><span>Shared by {item.author_name} · {new Date(item.created_at).toLocaleString()}</span>{item.description && <p>{item.description}</p>}{item.external_url && <a href={item.external_url} target="_blank" rel="noreferrer">Open learning resource ↗</a>}</div></article>) : <div className="empty-inline">No learning materials have been shared in this course space.</div>)}
        {tab === "announcements" && (announcements.length ? announcements.map((item) => <article className="calendar-record" key={item.id}><div><strong>{item.title}</strong><span>Posted by {item.author_name} · {new Date(item.created_at).toLocaleString()}</span><p>{item.body}</p></div></article>) : <div className="empty-inline">No announcements have been posted.</div>)}
        {tab === "discussions" && (threads.length ? threads.map((thread) => <article className="calendar-record" key={thread.id}><div><strong>{thread.title}</strong><span>Started by {thread.author_name} · {new Date(thread.created_at).toLocaleString()}</span><p>{thread.body}</p><div className="calendar-record-actions">{thread.replies.map((post) => <p key={post.id}><strong>{post.author_name}</strong> · {new Date(post.created_at).toLocaleString()}<br />{post.body}</p>)}{thread.replies.length === 0 && <span className="field-hint">No replies yet.</span>}</div><form className="form-stack" onSubmit={(event) => void reply(event, thread)}><label>Reply<textarea name="body" rows={2} maxLength={5000} required placeholder="Add to the discussion" /></label><button type="submit" className="secondary-button" disabled={saving}>{saving ? "Posting…" : "Post reply"}</button></form></div></article>) : <div className="empty-inline">No discussions yet. Start a course question or topic.</div>)}
        {tab === "assignments" && (assignments.length ? assignments.map((assignment) => {
          const now = new Date();
          const hasOpened = !assignment.opens_at || now >= new Date(assignment.opens_at);
          const beforeDeadline = !assignment.due_at || now <= new Date(assignment.due_at);
          const canSubmitNow = assignment.status === "published" && hasOpened && beforeDeadline;
          const assignmentHistory = submissions.filter((submission) => submission.assignment === assignment.id);
          return <article className="calendar-record" key={assignment.id}><div>
            <strong>{assignment.title}</strong>
            <span>{assignment.status === "published" ? "Published" : "Draft"}{assignment.opens_at ? ` · Opens ${new Date(assignment.opens_at).toLocaleString()}` : " · Available now"}{assignment.due_at ? ` · Due ${new Date(assignment.due_at).toLocaleString()}` : " · No deadline set"}</span>
            {assignment.instructions && <p>{assignment.instructions}</p>}
            <p>Allowed formats: {assignment.allowed_formats.map((format) => format.toUpperCase()).join(", ")}</p>
            {canTeach && <button type="button" className="secondary-button" onClick={() => editAssignment(assignment)}>Edit setup</button>}
            {canSubmit && assignment.status === "published" && (canSubmitNow
              ? <form className="form-stack" onSubmit={(event) => void uploadSubmission(event, assignment)}><label>Choose a file<input name="file" type="file" accept={assignment.allowed_formats.map((format) => `.${format}`).join(",")} required /></label><span className="field-hint">Maximum file size: 10 MB. Each submission is saved as a separate attempt.</span>{uploadingAssignmentId === assignment.id && <div aria-live="polite"><label htmlFor={`submission-progress-${assignment.id}`}>Uploading: {uploadProgress ?? 0}%</label><progress id={`submission-progress-${assignment.id}`} max={100} value={uploadProgress ?? 0} /></div>}<button type="submit" className="primary-button" disabled={Boolean(uploadingAssignmentId)}>{uploadingAssignmentId === assignment.id ? `Uploading ${uploadProgress ?? 0}%…` : "Submit assignment"}<span>→</span></button></form>
              : <p className="field-hint">{!hasOpened ? `Submissions open ${new Date(assignment.opens_at!).toLocaleString()}.` : "The submission deadline has passed."}</p>)}
            <div className="calendar-record-actions"><strong>Submission history</strong>{assignmentHistory.length ? assignmentHistory.map((submission) => <p key={submission.id}>{canTeach ? `${submission.student_name} · ` : ""}Attempt {submission.submission_number} · {submission.file_name} · {Math.max(1, Math.ceil(submission.size_bytes / 1024))} KB · {new Date(submission.submitted_at).toLocaleString()} <button type="button" className="text-button" onClick={() => void downloadSubmission(submission)}>Download</button></p>) : <span className="field-hint">No submissions received.</span>}</div>
          </div></article>;
        }) : <div className="empty-inline">{canTeach ? "No assignments set up for this course yet." : "No published assignments are available in this course space yet."}</div>)}
      </div>
      {tab === "materials" && canTeach && <form className="form-stack calendar-form" onSubmit={(event) => void submitContent(event, "material")}><h3>Share learning material</h3><label>Title<input name="title" maxLength={180} required /></label><label>Notes <span className="optional">Optional if a link is provided</span><textarea name="description" rows={3} maxLength={5000} /></label><label>External URL <span className="optional">Optional if notes are provided</span><input name="external_url" type="url" placeholder="https://…" /></label><button type="submit" className="primary-button" disabled={saving}>{saving ? "Publishing…" : "Publish material"}<span>→</span></button></form>}
      {tab === "announcements" && canTeach && <form className="form-stack calendar-form" onSubmit={(event) => void submitContent(event, "announcement")}><h3>Post announcement</h3><label>Title<input name="title" maxLength={180} required /></label><label>Announcement<textarea name="body" rows={5} maxLength={10000} required /></label><button type="submit" className="primary-button" disabled={saving}>{saving ? "Posting…" : "Post announcement"}<span>→</span></button></form>}
      {tab === "discussions" && <form className="form-stack calendar-form" onSubmit={(event) => void submitContent(event, "discussion")}><h3>Start a discussion</h3><label>Topic<input name="title" maxLength={180} required /></label><label>Message<textarea name="body" rows={5} maxLength={10000} required /></label><button type="submit" className="primary-button" disabled={saving}>{saving ? "Posting…" : "Start discussion"}<span>→</span></button></form>}
      {tab === "assignments" && canTeach && <form className="form-stack calendar-form" onSubmit={(event) => void saveAssignment(event)}><h3>{editingAssignmentId ? "Edit assignment setup" : "Set up an assignment"}</h3><label>Title<input value={assignmentTitle} onChange={(event) => setAssignmentTitle(event.target.value)} maxLength={180} required /></label><label>Instructions<textarea value={assignmentInstructions} onChange={(event) => setAssignmentInstructions(event.target.value)} rows={4} maxLength={10000} /></label><label>Opens <span className="optional">Optional</span><input type="datetime-local" value={assignmentOpensAt} onChange={(event) => setAssignmentOpensAt(event.target.value)} /></label><label>Deadline <span className="optional">Optional</span><input type="datetime-local" value={assignmentDueAt} onChange={(event) => setAssignmentDueAt(event.target.value)} /></label><fieldset className="form-stack"><legend>Allowed submission formats</legend>{formatOptions.map((format) => <label key={format}><input type="checkbox" checked={assignmentFormats.includes(format)} onChange={(event) => setAssignmentFormats((selected) => event.target.checked ? [...selected, format] : selected.filter((item) => item !== format))} /> {format.toUpperCase()}</label>)}</fieldset><label>Visibility<select value={assignmentStatus} onChange={(event) => setAssignmentStatus(event.target.value as "draft" | "published")}><option value="draft">Save as draft</option><option value="published">Publish for students</option></select></label><div className="button-row"><button type="submit" className="primary-button" disabled={saving}>{saving ? "Saving…" : editingAssignmentId ? "Save changes" : "Save assignment"}<span>→</span></button>{editingAssignmentId && <button type="button" className="secondary-button" disabled={saving} onClick={resetAssignmentForm}>Cancel edit</button>}</div><p className="field-hint">Students can see published assignments. File submissions and deadline enforcement are part of a later task.</p></form>}
    </div>}
  </section>;
}

function LearningSpaceWorkspace({ access, canManage, canViewMembers, canOpenSpaces, canTeach }: { access: string; canManage: boolean; canViewMembers: boolean; canOpenSpaces: boolean; canTeach: boolean }) {
  const [spaces, setSpaces] = useState<LearningSpaceOption[]>([]);
  const [offerings, setOfferings] = useState<CourseOfferingOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [membership, setMembership] = useState<LearningSpaceMembership | null>(null);
  const [membershipSpace, setMembershipSpace] = useState("");
  const [checkingSpace, setCheckingSpace] = useState("");
  const [selectedSpaceId, setSelectedSpaceId] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const requests: Promise<unknown>[] = [api<{ results: LearningSpaceOption[] }>("/learning-spaces/", {}, access)];
      if (canManage) requests.push(api<{ results: CourseOfferingOption[] }>("/course-offerings/", {}, access));
      const [spaceRows, offeringRows] = await Promise.all(requests) as [{ results: LearningSpaceOption[] }, { results: CourseOfferingOption[] } | undefined];
      setSpaces(spaceRows.results); setOfferings(offeringRows?.results ?? []);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Learning spaces could not be loaded."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [access, canManage]);

  const availableOfferings = offerings.filter((item) => item.status !== "closed" && !spaces.some((space) => space.offering === item.id));
  const selectedSpace = spaces.find((space) => space.id === selectedSpaceId) ?? null;
  async function createSpace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const form = event.currentTarget; const data = new FormData(form);
    setSaving(true); setError(""); setNotice("");
    try {
      await api<LearningSpaceOption>("/learning-spaces/", { method: "POST", body: JSON.stringify({ offering: data.get("offering"), title: data.get("title"), description: data.get("description") }) }, access);
      form.reset(); await load(); setNotice("Learning space created and linked to its course offering.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The learning space could not be created."); }
    finally { setSaving(false); }
  }

  async function checkMembership(space: LearningSpaceOption) {
    setCheckingSpace(space.id); setError("");
    try {
      const current = await api<LearningSpaceMembership>(`/learning-spaces/${space.id}/members/`, {}, access);
      setMembership(current); setMembershipSpace(space.id);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Membership status could not be loaded."); }
    finally { setCheckingSpace(""); }
  }

  return <section className="calendar-panel" aria-labelledby="learning-spaces-title">
    <div className="section-heading"><div><p className="eyebrow">Teaching and learning</p><h2 id="learning-spaces-title">{canManage ? "Learning spaces" : "My learning spaces"}</h2><p className="subheading">{canManage ? "Create one LMS space for each semester course offering. Current members come from approved registrations and active lecturer assignments." : "Your spaces follow your approved course registrations or current lecturer assignments."}</p></div><button type="button" className="secondary-button" disabled={loading} onClick={() => void load()}>{loading ? "Refreshing…" : "Refresh spaces"}</button></div>
    {error && <div className="state-panel error" role="alert"><p>{error}</p></div>}{notice && <p className="message success" role="status">{notice}</p>}
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading learning spaces…</div> : <div className="calendar-grid">
      <div className="calendar-record-list">
        {spaces.length === 0 ? <div className="empty-inline">No learning spaces have been created yet.</div> : spaces.map((space) => <article className="calendar-record" key={space.id}>
          <div><strong>{space.title}</strong><span>{space.course_code} · {space.course_title}</span><span>{space.academic_year_name} · {space.semester_name} · {space.offering_code}</span>{space.description && <p>{space.description}</p>}</div>
          <span className={`status-pill ${space.status}`}>{space.status}</span>
      {canOpenSpaces && space.my_membership_roles.length > 0 && <button type="button" className="secondary-button" aria-pressed={selectedSpaceId === space.id} onClick={() => setSelectedSpaceId((selected) => selected === space.id ? "" : space.id)}>{selectedSpaceId === space.id ? "Close space" : "Open space"}</button>}
          <button type="button" className="secondary-button" disabled={checkingSpace === space.id} onClick={() => void checkMembership(space)}>{checkingSpace === space.id ? "Checking…" : canViewMembers ? "View members" : "Check my access"}</button>
          {membershipSpace === space.id && membership && <div className="calendar-record-actions" aria-live="polite"><strong>Membership: {membership.synchronization_status === "in_sync" ? "In sync" : membership.synchronization_status}</strong><span>Live from SMS · checked {new Date(membership.checked_at).toLocaleString()}</span>{canViewMembers && <span>{membership.student_count} student{membership.student_count === 1 ? "" : "s"} · {membership.lecturer_count} lecturer{membership.lecturer_count === 1 ? "" : "s"}</span>}<ul>{membership.members.map((member) => <li key={`${member.role}-${member.source_id}`}><strong>{member.role === "student" ? "Student" : "Lecturer"} · {member.name}</strong> · {member.source === "approved_registration" ? "Approved registration" : "Active lecturer assignment"}</li>)}</ul></div>}
        </article>)}
      </div>
      {canManage && <form className="form-stack calendar-form" onSubmit={createSpace}>
        <h3>Create learning space</h3>
        {availableOfferings.length === 0 ? <div className="empty-inline">Create a course offering first. Each offering can have one learning space; closed offerings are not eligible.</div> : <>
          <label>Course offering<select name="offering" required defaultValue=""><option value="" disabled>Choose an offering</option>{availableOfferings.map((item) => <option key={item.id} value={item.id}>{item.offering_code} · {item.course_code} · {item.semester_name} ({item.status})</option>)}</select></label>
          <label>Space title <span className="optional">Optional</span><input name="title" maxLength={160} placeholder="Defaults to the course name" /></label>
          <label>Description <span className="optional">Optional</span><textarea name="description" rows={4} placeholder="A short overview for this course space" /></label>
          <button type="submit" className="primary-button" disabled={saving}>{saving ? "Creating…" : "Create learning space"}<span>→</span></button>
        </>}
      </form>}
    </div>}
    {selectedSpace && <LearningSpaceContentWorkspace access={access} space={selectedSpace} canTeach={canTeach && selectedSpace.my_membership_roles.includes("lecturer")} />}
  </section>;
}

function RegistrationRuleWorkspace({ access, canManage }: { access: string; canManage: boolean }) {
  const [rules, setRules] = useState<RegistrationRuleOption[]>([]);
  const [institutions, setInstitutions] = useState<InstitutionOption[]>([]);
  const [programmes, setProgrammes] = useState<ProgrammeOption[]>([]);
  const [departments, setDepartments] = useState<DepartmentOption[]>([]);
  const [semesters, setSemesters] = useState<SemesterOption[]>([]);
  const [academicYears, setAcademicYears] = useState<AcademicYearOption[]>([]);
  const [editingRule, setEditingRule] = useState<RegistrationRuleOption | null>(null);
  const [institutionId, setInstitutionId] = useState("");
  const [programmeId, setProgrammeId] = useState("");
  const [semesterId, setSemesterId] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [ruleRows, institutionRows, programmeRows, departmentRows, semesterRows, yearRows] = await Promise.all([
        api<{ results: RegistrationRuleOption[] }>("/registration-rules/", {}, access),
        api<{ results: InstitutionOption[] }>("/institutions/", {}, access),
        api<{ results: ProgrammeOption[] }>("/programmes/", {}, access),
        api<{ results: DepartmentOption[] }>("/departments/", {}, access),
        api<{ results: SemesterOption[] }>("/semesters/", {}, access),
        api<{ results: AcademicYearOption[] }>("/academic-years/", {}, access),
      ]);
      setRules(ruleRows.results); setInstitutions(institutionRows.results); setProgrammes(programmeRows.results); setDepartments(departmentRows.results); setSemesters(semesterRows.results);
      setAcademicYears(yearRows.results);
      setInstitutionId((current) => current || institutionRows.results.find((item) => item.is_active)?.id || "");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Registration rules could not be loaded.");
    } finally { setLoading(false); }
  }

  useEffect(() => { void load(); }, [access]);

  async function saveRule(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setSaving(true); setError(""); setNotice("");
    try {
      await api<RegistrationRuleOption>(editingRule ? `/registration-rules/${editingRule.id}/` : "/registration-rules/", {
        method: editingRule ? "PATCH" : "POST",
        body: JSON.stringify({
          institution: institutionId,
          programme: programmeId || null,
          semester: semesterId || null,
          name: data.get("name"),
          opens_on: data.get("opens_on") || null,
          closes_on: data.get("closes_on") || null,
          maximum_credits: data.get("maximum_credits"),
          require_prerequisites: data.get("require_prerequisites") === "on",
          require_prior_passes: data.get("require_prior_passes") === "on",
          require_financial_clearance: data.get("require_financial_clearance") === "on",
          approval_mode: data.get("approval_mode"),
          is_active: data.get("is_active") === "on",
        }),
      }, access);
      await load();
      form.reset();
      setProgrammeId("");
      setSemesterId("");
      setNotice(editingRule ? "Registration rule updated and recorded." : "Registration rule saved and recorded.");
      setEditingRule(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The registration rule could not be saved.");
    } finally { setSaving(false); }
  }

  async function toggleRule(rule: RegistrationRuleOption) {
    setSaving(true); setError(""); setNotice("");
    try {
      await api<RegistrationRuleOption>(`/registration-rules/${rule.id}/`, { method: "PATCH", body: JSON.stringify({ is_active: !rule.is_active }) }, access);
      await load();
      setNotice(`Registration rule ${rule.is_active ? "deactivated" : "activated"}.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The registration rule could not be changed.");
    } finally { setSaving(false); }
  }

  const visibleProgrammes = programmes.filter((programme) => departments.find((department) => department.id === programme.department)?.institution === institutionId);
  const visibleYearIds = new Set(academicYears.filter((year) => year.institution === institutionId).map((year) => year.id));
  const visibleSemesters = semesters.filter((semester) => visibleYearIds.has(semester.academic_year));

  return <section className="calendar-panel" aria-labelledby="registration-rules-title">
    <div className="section-heading"><div><p className="eyebrow">Academic operations</p><h2 id="registration-rules-title">Course registration rules</h2><p className="subheading">Configure institution, programme or semester-specific registration windows and approval policy assumptions.</p></div><span className="count-pill">{loading ? "Loading…" : `${rules.length} rules`}</span></div>
    <div className="empty-inline" role="note">These settings are configurable MVP assumptions pending TTU policy confirmation. Registration eligibility and student course submission are handled in later workflow slices.</div>
    {error && <div className="state-panel error" role="alert"><p>{error}</p></div>}
    {notice && <p className="message success" role="status">{notice}</p>}
    {!canManage && <div className="empty-inline" role="status">Registration rules are read-only for your current scope.</div>}
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading registration rules…</div> : <div className="calendar-grid">
      <div className="calendar-record-list">
        {rules.length === 0 ? <div className="empty-inline">No course registration rules have been configured yet.</div> : rules.map((rule) => <article className="calendar-record" key={rule.id}>
          <div><strong>{rule.name}</strong><span>{rule.institution_name}{rule.programme_code ? ` · ${rule.programme_code}` : " · Institution-wide"}{rule.semester_name ? ` · ${rule.academic_year_name} / ${rule.semester_name}` : ""}</span><span>{rule.opens_on ?? "No opening date"} to {rule.closes_on ?? "No closing date"} · Maximum {rule.maximum_credits} credits · {rule.approval_mode}</span><span>Prerequisites: {rule.require_prerequisites ? "required" : "not required"} · Prior passes: {rule.require_prior_passes ? "required" : "not required"} · Financial clearance: {rule.require_financial_clearance ? "required" : "not required"}</span></div>
          <span className={`status-pill ${rule.is_active ? "open" : "closed"}`}>{rule.is_active ? "Active" : "Inactive"}</span>
          {canManage && <button type="button" className="secondary-button" disabled={saving} onClick={() => { setEditingRule(rule); setInstitutionId(rule.institution); setProgrammeId(rule.programme ?? ""); setSemesterId(rule.semester ?? ""); setNotice(""); setError(""); }}>{"Edit"}</button>}
          {canManage && <button type="button" className="secondary-button" disabled={saving} onClick={() => void toggleRule(rule)}>{rule.is_active ? "Deactivate" : "Activate"}</button>}
        </article>)}
      </div>
      {canManage && <form key={editingRule?.id ?? "new-rule"} className="form-stack calendar-form" onSubmit={saveRule}>
        <h3>{editingRule ? "Edit registration rule" : "Create registration rule"}</h3>
        <label>Institution<select value={institutionId} onChange={(event) => { setInstitutionId(event.target.value); setProgrammeId(""); setSemesterId(""); }} required><option value="">Choose institution</option>{institutions.map((institution) => <option value={institution.id} key={institution.id}>{institution.name}</option>)}</select></label>
        <label>Rule name<input name="name" maxLength={160} placeholder="For example, 2026 Semester 1 default" defaultValue={editingRule?.name ?? ""} required /></label>
        <label>Programme <span className="optional">Optional</span><select value={programmeId} onChange={(event) => setProgrammeId(event.target.value)}><option value="">Institution-wide</option>{visibleProgrammes.map((programme) => <option value={programme.id} key={programme.id}>{programme.code} · {programme.name}</option>)}</select></label>
        <label>Semester <span className="optional">Optional</span><select value={semesterId} onChange={(event) => setSemesterId(event.target.value)}><option value="">All applicable semesters</option>{visibleSemesters.map((semester) => <option value={semester.id} key={semester.id}>{academicYears.find((year) => year.id === semester.academic_year)?.name ?? "Academic year"} · {semester.name}</option>)}</select></label>
        <div className="field-row"><label>Opens on <span className="optional">Optional</span><input name="opens_on" type="date" defaultValue={editingRule?.opens_on ?? ""} /></label><label>Closes on <span className="optional">Optional</span><input name="closes_on" type="date" defaultValue={editingRule?.closes_on ?? ""} /></label></div>
        <label>Maximum credits<input name="maximum_credits" type="number" min="0" max="999" step="0.01" defaultValue={editingRule?.maximum_credits ?? "24"} required /></label>
        <label>Approval path<select name="approval_mode" defaultValue={editingRule?.approval_mode ?? "hod"}><option value="automatic">Automatic approval</option><option value="hod">HOD approval</option><option value="dean">Dean approval</option><option value="registrar">Registrar approval</option></select></label>
        <label className="identifier-active-toggle"><input name="require_prerequisites" type="checkbox" defaultChecked={editingRule?.require_prerequisites ?? true} /> Require prerequisites</label>
        <label className="identifier-active-toggle"><input name="require_prior_passes" type="checkbox" defaultChecked={editingRule?.require_prior_passes ?? true} /> Require prior passes</label>
        <label className="identifier-active-toggle"><input name="require_financial_clearance" type="checkbox" defaultChecked={editingRule?.require_financial_clearance ?? false} /> Require financial clearance</label>
        <label className="identifier-active-toggle"><input name="is_active" type="checkbox" defaultChecked={editingRule?.is_active ?? true} /> Active rule</label>
        <button type="submit" className="primary-button" disabled={saving || !institutionId}>{saving ? "Saving…" : editingRule ? "Update registration rule" : "Save registration rule"}<span>→</span></button>
        {editingRule && <button type="button" className="secondary-button" onClick={() => { setEditingRule(null); setProgrammeId(""); setSemesterId(""); }}>Cancel edit</button>}
      </form>}
    </div>}
  </section>;
}

function LecturerAssignmentWorkspace({ access, canManage }: { access: string; canManage: boolean }) {
  const [assignments, setAssignments] = useState<LecturerAssignmentOption[]>([]);
  const [offerings, setOfferings] = useState<CourseOfferingOption[]>([]);
  const [lecturers, setLecturers] = useState<AccountOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const requests: Promise<unknown>[] = [
        api<{ results: LecturerAssignmentOption[] }>("/lecturer-assignments/", {}, access),
      ];
      if (canManage) {
        requests.push(api<{ results: CourseOfferingOption[] }>("/course-offerings/", {}, access));
        requests.push(api<{ results: AccountOption[] }>("/lecturer-accounts/", {}, access));
      }
      const [assignmentRows, offeringRows, lecturerRows] = await Promise.all(requests) as [
        { results: LecturerAssignmentOption[] },
        { results: CourseOfferingOption[] } | undefined,
        { results: AccountOption[] } | undefined,
      ];
      setAssignments(assignmentRows.results);
      setOfferings(offeringRows?.results ?? []);
      setLecturers(lecturerRows?.results ?? []);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Lecturer assignments could not be loaded.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { void load(); }, [access, canManage]);

  async function createAssignment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setSaving(true); setError(""); setNotice("");
    try {
      await api<LecturerAssignmentOption>("/lecturer-assignments/", {
        method: "POST",
        body: JSON.stringify({
          offering: data.get("offering"),
          lecturer: data.get("lecturer"),
          is_primary: data.get("is_primary") === "on",
          starts_at: data.get("starts_at") || null,
          ends_at: data.get("ends_at") || null,
        }),
      }, access);
      await load();
      form.reset();
      setNotice("Lecturer assignment saved and recorded.");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The lecturer assignment could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  async function endAssignment(assignment: LecturerAssignmentOption) {
    setSaving(true); setError(""); setNotice("");
    try {
      await api<LecturerAssignmentOption>(`/lecturer-assignments/${assignment.id}/`, {
        method: "PATCH",
        body: JSON.stringify({ ends_at: new Date().toISOString().slice(0, 10) }),
      }, access);
      await load();
      setNotice(`Assignment for ${assignment.lecturer_name} was ended.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The assignment could not be ended.");
    } finally {
      setSaving(false);
    }
  }

  return <section className="calendar-panel" aria-labelledby="lecturer-assignment-title">
    <div className="section-heading"><div><p className="eyebrow">Academic operations</p><h2 id="lecturer-assignment-title">Lecturer assignments</h2><p className="subheading">Assign lecturers to semester course offerings and review effective teaching access.</p></div><span className="count-pill">{loading ? "Loading…" : `${assignments.length} assignments`}</span></div>
    {error && <div className="state-panel error" role="alert"><p>{error}</p></div>}
    {notice && <p className="message success" role="status">{notice}</p>}
    {loading ? <div className="state-panel" role="status" aria-busy="true">Loading lecturer assignments…</div> : <div className="calendar-grid">
      <div className="calendar-record-list">
        {assignments.length === 0 ? <div className="empty-inline">{canManage ? "No lecturer assignments have been created yet." : "No course offerings are assigned to you yet."}</div> : assignments.map((assignment) => <article className="calendar-record" key={assignment.id}>
          <div><strong>{assignment.course_code} — {assignment.course_title}</strong><span>{assignment.offering_code} · {assignment.semester_name}</span><span>{assignment.lecturer_name} · {assignment.lecturer_email}</span><span>{assignment.is_primary ? "Primary lecturer" : "Additional lecturer"}{assignment.ends_at ? ` · Ended ${assignment.ends_at}` : " · Active"}</span></div>
          {canManage && !assignment.ends_at && <button type="button" className="secondary-button" disabled={saving} onClick={() => void endAssignment(assignment)}>End assignment</button>}
        </article>)}
      </div>
      {canManage && <form className="form-stack calendar-form" onSubmit={createAssignment}>
        <h3>Assign a lecturer</h3>
        <label>Course offering<select name="offering" required><option value="">Choose offering</option>{offerings.map((offering) => <option value={offering.id} key={offering.id}>{offering.offering_code} · {offering.course_code} · {offering.semester_name}</option>)}</select></label>
        <label>Lecturer<select name="lecturer" required><option value="">Choose lecturer</option>{lecturers.map((lecturer) => <option value={lecturer.id} key={lecturer.id}>{lecturer.first_name} {lecturer.last_name} · {lecturer.email}</option>)}</select></label>
        <label className="identifier-active-toggle"><input name="is_primary" type="checkbox" defaultChecked /> Primary lecturer</label>
        <div className="field-row"><label>Start date <span className="optional">Optional</span><input name="starts_at" type="date" /></label><label>End date <span className="optional">Optional</span><input name="ends_at" type="date" /></label></div>
        <button type="submit" className="primary-button" disabled={saving || lecturers.length === 0 || offerings.length === 0}>{saving ? "Saving…" : "Save assignment"}<span>→</span></button>
      </form>}
    </div>}
  </section>;
}

type CalendarKind = "tracks" | "years" | "semesters" | "events";
const calendarLabels: Record<CalendarKind, string> = { tracks: "Calendar tracks", years: "Academic years", semesters: "Semesters", events: "Calendar events" };
const calendarEndpoints: Record<CalendarKind, string> = { tracks: "/calendar-tracks/", years: "/academic-years/", semesters: "/semesters/", events: "/calendar-events/" };
type CalendarRecord = CalendarTrackOption | AcademicYearOption | SemesterOption | CalendarEventOption;

function AcademicCalendarWorkspace({ access, canManage }: { access: string; canManage: boolean }) {
  const [activeKind, setActiveKind] = useState<CalendarKind>("tracks");
  const [institutions, setInstitutions] = useState<InstitutionOption[]>([]);
  const [tracks, setTracks] = useState<CalendarTrackOption[]>([]);
  const [years, setYears] = useState<AcademicYearOption[]>([]);
  const [semesters, setSemesters] = useState<SemesterOption[]>([]);
  const [events, setEvents] = useState<CalendarEventOption[]>([]);
  const [institutionId, setInstitutionId] = useState("");
  const [trackId, setTrackId] = useState("");
  const [yearId, setYearId] = useState("");
  const [semesterId, setSemesterId] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [eventType, setEventType] = useState("teaching");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadCalendar() {
    setLoading(true); setError("");
    try {
      const [institutionRows, trackRows, yearRows, semesterRows, eventRows] = await Promise.all([
        api<{ results: InstitutionOption[] }>("/institutions/", {}, access),
        api<{ results: CalendarTrackOption[] }>("/calendar-tracks/", {}, access),
        api<{ results: AcademicYearOption[] }>("/academic-years/", {}, access),
        api<{ results: SemesterOption[] }>("/semesters/", {}, access),
        api<{ results: CalendarEventOption[] }>("/calendar-events/", {}, access),
      ]);
      setInstitutions(institutionRows.results);
      setTracks(trackRows.results);
      setYears(yearRows.results);
      setSemesters(semesterRows.results);
      setEvents(eventRows.results);
      setInstitutionId((current) => current || institutionRows.results.find((item) => item.is_active)?.id || "");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Academic calendar records could not be loaded.");
    } finally { setLoading(false); }
  }

  useEffect(() => { void loadCalendar(); }, [access]);

  const records: Record<CalendarKind, CalendarRecord[]> = { tracks, years, semesters, events };
  const visibleTracks = tracks.filter((item) => item.institution === institutionId);
  const visibleYears = years.filter((item) => item.calendar_track === trackId);
  const visibleSemesters = semesters.filter((item) => item.academic_year === yearId);
  const activeRecords = records[activeKind];
  const selectedRecord = activeRecords.find((item) => item.id === selectedId) ?? null;

  function resetForm() { setSelectedId(""); setTrackId(""); setYearId(""); setSemesterId(""); setEventType("teaching"); }
  function changeKind(kind: CalendarKind) { setActiveKind(kind); resetForm(); setError(""); setNotice(""); }

  function editRecord(record: CalendarRecord) {
    setSelectedId(record.id); setError(""); setNotice("");
    if ("institution" in record) { setInstitutionId(record.institution); setTrackId(record.id); }
    if ("calendar_track" in record) {
      setTrackId(record.calendar_track);
      const parentTrack = tracks.find((item) => item.id === record.calendar_track);
      if (parentTrack) setInstitutionId(parentTrack.institution);
      setYearId(record.id);
    }
    if ("academic_year" in record) {
      setYearId(record.academic_year);
      const parentYear = years.find((item) => item.id === record.academic_year);
      if (parentYear) {
        setTrackId(parentYear.calendar_track);
        const parentTrack = tracks.find((item) => item.id === parentYear.calendar_track);
        if (parentTrack) setInstitutionId(parentTrack.institution);
      }
    }
    if ("number" in record) setSemesterId(record.id);
    if ("event_type" in record) { setSemesterId(record.semester ?? ""); setEventType(record.event_type); }
  }

  function recordName(record: CalendarRecord) {
    if ("title" in record) return record.title;
    return record.name;
  }

  function recordParent(record: CalendarRecord) {
    if ("calendar_track" in record) return tracks.find((item) => item.id === record.calendar_track)?.name ?? "Calendar track";
    if ("academic_year" in record) return years.find((item) => item.id === record.academic_year)?.name ?? "Academic year";
    if ("institution" in record) return institutions.find((item) => item.id === record.institution)?.name ?? "Assigned institution";
    return "";
  }

  function recordStatus(record: CalendarRecord) {
    if ("is_current" in record) return record.is_current ? "Current year" : record.status;
    if ("status" in record) return String(record.status);
    if ("is_published" in record) return record.is_published ? "Published" : "Draft";
    if ("is_active" in record) return record.is_active ? "Active" : "Inactive";
    return "Configured";
  }

  function recordDates(record: CalendarRecord) {
    return "starts_on" in record ? `${record.starts_on} to ${record.ends_on}` : "";
  }

  async function saveCalendarRecord(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const startsOn = String(data.get("starts_on") ?? "");
    const endsOn = String(data.get("ends_on") ?? "");
    if (activeKind !== "tracks" && endsOn < startsOn) { setError("The end date must be on or after the start date."); return; }
    if (activeKind === "semesters") {
      const year = years.find((item) => item.id === yearId);
      if (year && (startsOn < year.starts_on || endsOn > year.ends_on)) { setError("Semester dates must fall within the selected academic year."); return; }
      const open = String(data.get("registration_opens_on") ?? "");
      const close = String(data.get("registration_closes_on") ?? "");
      if (open && close && close < open) { setError("Registration must close on or after it opens."); return; }
      if (open && open > startsOn) { setError("Registration cannot open after the semester starts."); return; }
      if (close && close > endsOn) { setError("Registration cannot close after the semester ends."); return; }
    }
    if (activeKind === "events") {
      const year = years.find((item) => item.id === yearId);
      if (year && (startsOn < year.starts_on || endsOn > year.ends_on)) { setError("The event dates must fall within the selected academic year."); return; }
      const semester = semesters.find((item) => item.id === semesterId);
      if (semester && (startsOn < semester.starts_on || endsOn > semester.ends_on)) { setError("The event dates must fall within the selected semester."); return; }
    }

    const payload: Record<string, unknown> = {};
    if (activeKind === "tracks") Object.assign(payload, { institution: institutionId, name: data.get("name"), code: data.get("code"), is_active: data.get("is_active") === "on" });
    if (activeKind === "years") Object.assign(payload, { calendar_track: trackId, name: data.get("name"), starts_on: startsOn, ends_on: endsOn });
    if (activeKind === "semesters") Object.assign(payload, { academic_year: yearId, name: data.get("name"), number: Number(data.get("number")), starts_on: startsOn, ends_on: endsOn, registration_opens_on: data.get("registration_opens_on") || null, registration_closes_on: data.get("registration_closes_on") || null });
    if (activeKind === "events") Object.assign(payload, { academic_year: yearId, semester: semesterId || null, title: data.get("title"), event_type: eventType, starts_on: startsOn, ends_on: endsOn, description: data.get("description") });

    setSaving(true); setError(""); setNotice("");
    try {
      await api<CalendarRecord>(selectedId ? `${calendarEndpoints[activeKind]}${selectedId}/` : calendarEndpoints[activeKind], {
        method: selectedId ? "PATCH" : "POST", body: JSON.stringify(payload),
      }, access);
      await loadCalendar();
      setNotice(`${calendarLabels[activeKind].slice(0, -1)} ${selectedId ? "updated" : "created"}.`);
      resetForm(); form.reset();
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The calendar record could not be saved."); }
    finally { setSaving(false); }
  }

  async function transitionYear(year: AcademicYearOption, action: "publish" | "close") {
    setError(""); setNotice("");
    try {
      await api<AcademicYearOption>(`${calendarEndpoints.years}${year.id}/${action}/`, { method: "POST" }, access);
      await loadCalendar(); setNotice(`Academic year ${year.name} ${action === "publish" ? "published" : "closed"}.`);
    } catch (caught) { setError(caught instanceof Error ? caught.message : `The academic year could not be ${action === "publish" ? "published" : "closed"}.`); }
  }

  async function publishEvent(item: CalendarEventOption) {
    setError(""); setNotice("");
    try {
      await api<CalendarEventOption>(`${calendarEndpoints.events}${item.id}/publish/`, { method: "POST" }, access);
      await loadCalendar(); setNotice(`Calendar event “${item.title}” published.`);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "The calendar event could not be published."); }
  }

  function formFields() {
    if (activeKind === "tracks") return <><label>Institution<select value={institutionId} onChange={(event) => setInstitutionId(event.target.value)} required><option value="">Choose institution</option>{institutions.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label><label>Track name<input name="name" defaultValue={selectedRecord && "name" in selectedRecord ? selectedRecord.name : ""} maxLength={120} required /></label><label>Track code<input name="code" defaultValue={selectedRecord && "code" in selectedRecord ? selectedRecord.code : ""} maxLength={32} required /></label><label className="identifier-active-toggle"><input name="is_active" type="checkbox" defaultChecked={selectedRecord && "is_active" in selectedRecord ? selectedRecord.is_active : true} /> Active</label></>;
    if (activeKind === "years") return <><label>Institution<select value={institutionId} onChange={(event) => { setInstitutionId(event.target.value); setTrackId(""); }} required><option value="">Choose institution</option>{institutions.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label><label>Calendar track<select name="calendar_track" value={trackId} onChange={(event) => setTrackId(event.target.value)} required><option value="">Choose track</option>{visibleTracks.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label><label>Academic year name<input name="name" defaultValue={selectedRecord && "status" in selectedRecord ? selectedRecord.name : ""} maxLength={32} placeholder="For example, 2026/2027" required /></label><div className="field-row"><label>Starts on<input name="starts_on" type="date" defaultValue={selectedRecord && "status" in selectedRecord ? selectedRecord.starts_on : ""} required /></label><label>Ends on<input name="ends_on" type="date" defaultValue={selectedRecord && "status" in selectedRecord ? selectedRecord.ends_on : ""} required /></label></div></>;
    if (activeKind === "semesters") return <><label>Institution<select value={institutionId} onChange={(event) => { setInstitutionId(event.target.value); setTrackId(""); setYearId(""); }} required><option value="">Choose institution</option>{institutions.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label><label>Calendar track<select value={trackId} onChange={(event) => { setTrackId(event.target.value); setYearId(""); }} required><option value="">Choose track</option>{visibleTracks.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label><label>Academic year<select name="academic_year" value={yearId} onChange={(event) => setYearId(event.target.value)} required><option value="">Choose year</option>{visibleYears.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.status})</option>)}</select></label><label>Semester name<input name="name" defaultValue={selectedRecord && "number" in selectedRecord ? selectedRecord.name : ""} maxLength={64} required /></label><div className="field-row"><label>Semester number<input name="number" type="number" min="1" defaultValue={selectedRecord && "number" in selectedRecord ? selectedRecord.number : 1} required /></label><span /></div><div className="field-row"><label>Starts on<input name="starts_on" type="date" defaultValue={selectedRecord && "number" in selectedRecord ? selectedRecord.starts_on : ""} required /></label><label>Ends on<input name="ends_on" type="date" defaultValue={selectedRecord && "number" in selectedRecord ? selectedRecord.ends_on : ""} required /></label></div><div className="field-row"><label>Registration opens <span className="optional">Optional</span><input name="registration_opens_on" type="date" defaultValue={selectedRecord && "number" in selectedRecord ? selectedRecord.registration_opens_on ?? "" : ""} /></label><label>Registration closes <span className="optional">Optional</span><input name="registration_closes_on" type="date" defaultValue={selectedRecord && "number" in selectedRecord ? selectedRecord.registration_closes_on ?? "" : ""} /></label></div></>;
    return <><label>Institution<select value={institutionId} onChange={(event) => { setInstitutionId(event.target.value); setTrackId(""); setYearId(""); setSemesterId(""); }} required><option value="">Choose institution</option>{institutions.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label><label>Calendar track<select value={trackId} onChange={(event) => { setTrackId(event.target.value); setYearId(""); setSemesterId(""); }} required><option value="">Choose track</option>{visibleTracks.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.code})</option>)}</select></label><label>Academic year<select name="academic_year" value={yearId} onChange={(event) => { setYearId(event.target.value); setSemesterId(""); }} required><option value="">Choose year</option>{visibleYears.map((item) => <option value={item.id} key={item.id}>{item.name} · {item.starts_on} to {item.ends_on}</option>)}</select></label><label>Semester <span className="optional">Optional</span><select name="semester" value={semesterId} onChange={(event) => setSemesterId(event.target.value)}><option value="">Whole academic year</option>{visibleSemesters.map((item) => <option value={item.id} key={item.id}>{item.name} · {item.starts_on} to {item.ends_on}</option>)}</select></label><label>Event title<input name="title" defaultValue={selectedRecord && "title" in selectedRecord ? selectedRecord.title : ""} maxLength={160} required /></label><label>Event type<select value={eventType} onChange={(event) => setEventType(event.target.value)}>{[["teaching", "Teaching period"], ["add_drop", "Add/drop window"], ["examination", "Examination period"], ["break", "Break"], ["orientation", "Orientation"], ["deadline", "Deadline"], ["other", "Other"]].map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label><div className="field-row"><label>Starts on<input name="starts_on" type="date" defaultValue={selectedRecord && "title" in selectedRecord ? selectedRecord.starts_on : ""} required /></label><label>Ends on<input name="ends_on" type="date" defaultValue={selectedRecord && "title" in selectedRecord ? selectedRecord.ends_on : ""} required /></label></div><label>Description <span className="optional">Optional</span><textarea name="description" rows={3} defaultValue={selectedRecord && "title" in selectedRecord ? selectedRecord.description : ""} /></label></>;
  }

  return <section className="calendar-panel" aria-labelledby="calendar-title">
    <div className="section-heading"><div><p className="eyebrow">Academic administration</p><h2 id="calendar-title">Academic calendar</h2><p className="subheading">Maintain calendar tracks, academic years, semester dates and published events for the assigned institution.</p></div><span className="count-pill">{loading ? "Loading…" : `${activeRecords.length} ${activeKind}`}</span></div>
    <nav className="structure-tabs" aria-label="Academic calendar sections">{(Object.keys(calendarLabels) as CalendarKind[]).map((kind) => <button type="button" key={kind} aria-current={activeKind === kind ? "page" : undefined} className={activeKind === kind ? "active" : ""} onClick={() => changeKind(kind)}>{calendarLabels[kind]}</button>)}</nav>
    {!canManage && <div className="empty-inline" role="status">You can view calendar records within your assigned scope. Your role does not allow changes.</div>}
    {error && <div className="state-panel error" role="alert"><p>{error}</p><button type="button" className="secondary-button" onClick={() => void loadCalendar()}>Reload calendars</button></div>}
    {notice && <p className="message success" role="status" aria-live="polite">{notice}</p>}
    <div className="calendar-grid">
      <section className="calendar-record-list" aria-label={calendarLabels[activeKind]}>
        {loading ? <div className="state-panel" role="status" aria-live="polite" aria-busy="true">Loading {calendarLabels[activeKind].toLowerCase()} in your assigned scope…</div> : activeRecords.length === 0 ? <div className="empty-card small"><h3>No {calendarLabels[activeKind].toLowerCase()} found</h3><p>Create the foundation before adding dependent calendar records.</p></div> : <div className="saved-list">{activeRecords.map((record) => {
          const status = recordStatus(record);
          const statusClass = status === "Draft" || status === "draft" ? "returned_for_correction" : status === "closed" || status === "Inactive" ? "rejected" : "approved_for_offer";
          const editable = activeKind === "tracks" || activeKind === "semesters" || (activeKind === "years" && "status" in record && record.status === "draft") || (activeKind === "events" && "is_published" in record && !record.is_published);
          return <article className="calendar-record" key={record.id}>
            <div className="saved-top"><span className={`review-status ${statusClass}`}>{status}</span>{recordDates(record) && <time>{recordDates(record)}</time>}</div>
            <h3>{recordName(record)}{"number" in record ? ` · Semester ${record.number}` : ""}{"code" in record ? ` · ${record.code}` : ""}</h3>
            {recordParent(record) && <p>{recordParent(record)}</p>}
            {"registration_opens_on" in record && <p>Registration: {record.registration_opens_on || "Not set"} to {record.registration_closes_on || "Not set"}</p>}
            {"is_published" in record && <p>{record.event_type.replaceAll("_", " ")}{record.semester ? ` · ${semesters.find((item) => item.id === record.semester)?.name ?? "Semester"}` : " · Whole academic year"}</p>}
            {canManage && <div className="review-actions calendar-record-actions">
              {editable && <button type="button" className="text-button" onClick={() => editRecord(record)}>Edit</button>}
              {"status" in record && record.status === "draft" && <button type="button" className="review-button approve" onClick={() => void transitionYear(record, "publish")}>Publish year</button>}
              {"status" in record && record.status === "published" && <button type="button" className="review-button return" onClick={() => void transitionYear(record, "close")}>Close year</button>}
              {"is_published" in record && !record.is_published && <button type="button" className="review-button approve" onClick={() => void publishEvent(record)}>Publish event</button>}
            </div>}
          </article>;
        })}</div>}
      </section>
      {canManage && <form className="review-action-form calendar-form" key={`${activeKind}-${selectedId || "new"}`} onSubmit={saveCalendarRecord}>
        <h3>{selectedId ? `Edit ${calendarLabels[activeKind].toLowerCase().slice(0, -1)}` : `Add ${calendarLabels[activeKind].toLowerCase().slice(0, -1)}`}</h3>
        {activeRecords.length > 0 && <label>Existing record <span className="optional">Optional</span><select value={selectedId} onChange={(event) => { const next = activeRecords.find((item) => item.id === event.target.value); if (next) editRecord(next); else resetForm(); }}><option value="">Create a new record</option>{activeRecords.map((item) => <option value={item.id} key={item.id}>{recordName(item)}</option>)}</select></label>}
        {formFields()}
        <div className="review-actions"><button className="review-button approve" type="submit" disabled={saving || loading || (activeKind === "tracks" && !institutionId) || ((activeKind === "years" || activeKind === "semesters" || activeKind === "events") && !trackId) || ((activeKind === "semesters" || activeKind === "events") && !yearId)}>{saving ? "Saving…" : selectedId ? "Save changes" : "Save calendar record"}</button>{selectedId && <button type="button" className="review-button return" onClick={() => resetForm()}>Cancel edit</button>}</div>
      </form>}
    </div>
  </section>;
}

export function App() {
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [cohortsLoading, setCohortsLoading] = useState(true);
  const [cohortsError, setCohortsError] = useState("");
  const [token, setToken] = useState<TokenPair | null>(() => {
    const saved = sessionStorage.getItem(tokenKey) ?? sessionStorage.getItem(legacyTokenKey);
    if (!saved) return null;
    try {
      const parsed = JSON.parse(saved) as TokenPair;
      sessionStorage.setItem(tokenKey, saved);
      sessionStorage.removeItem(legacyTokenKey);
      return parsed;
    } catch {
      sessionStorage.removeItem(tokenKey);
      sessionStorage.removeItem(legacyTokenKey);
      return null;
    }
  });
  const [currentUser, setCurrentUser] = useState<CurrentUser | null>(null);
  const [applicant, setApplicant] = useState<Applicant | null>(null);
  const [applications, setApplications] = useState<Application[]>([]);
  const [offers, setOffers] = useState<AdmissionOffer[]>([]);
  const [mode, setMode] = useState<"login" | "register">("register");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [sessionError, setSessionError] = useState("");
  const [busy, setBusy] = useState(false);
  const [selectedCohort, setSelectedCohort] = useState("");
  const [editingApplication, setEditingApplication] = useState<Application | null>(null);
  const [activeDocumentApplication, setActiveDocumentApplication] = useState<string | null>(null);
  const [activeHistoryApplication, setActiveHistoryApplication] = useState<string | null>(null);
  const [workspaceMode, setWorkspaceMode] = useState<"applicant" | "review" | "student" | "student-records" | "registration-approvals" | "class-lists" | "timetable" | "roles" | "structure" | "calendar" | "curricula" | "offerings" | "lecturers" | "registration-rules" | "learning-spaces" | "audit">("applicant");

  const selected = cohorts.find((cohort) => cohort.id === selectedCohort);
  const programmeNames = useMemo(() => [...new Set(cohorts.map((cohort) => cohort.programme_name))], [cohorts]);

  async function loadOpenCohorts() {
    setCohortsLoading(true);
    setCohortsError("");
    try {
      setCohorts(await api<Cohort[]>("/public/open-cohorts/"));
    } catch {
      setCohortsError("Programme choices could not be loaded. Check your connection and try again.");
    } finally {
      setCohortsLoading(false);
    }
  }

  async function loadWorkspace(access: string) {
    const user = await api<CurrentUser>("/me/", {}, access);
    const profile = await api<Applicant>("/applicant-profile/", {}, access).catch(() => null);
    const canUseAdmissions = Boolean(profile || user.can_review_admissions || user.can_onboard_students);
    const [rows, offerRows] = canUseAdmissions ? await Promise.all([
      api<{ results: Application[] }>("/admission-applications/", {}, access),
      api<{ results: AdmissionOffer[] }>("/admission-offers/", {}, access),
    ]) : [{ results: [] as Application[] }, { results: [] as AdmissionOffer[] }];
    setCurrentUser(user);
    setApplicant(profile);
    setApplications(rows.results);
    setOffers(offerRows.results);
    if (!profile && (user.can_review_admissions || user.can_onboard_students)) setWorkspaceMode("review");
    else if (!profile && user.can_access_student_workspace) setWorkspaceMode("student");
    else if (!profile && user.can_manage_role_assignments) setWorkspaceMode("roles");
    else if (!profile && user.can_view_institution_structure) setWorkspaceMode("structure");
    else setWorkspaceMode("applicant");
  }

  async function reloadApplications() {
    if (!token) return;
    const rows = await api<{ results: Application[] }>("/admission-applications/", {}, token.access);
    setApplications(rows.results);
  }

  async function reloadOffers() {
    if (!token) return;
    const rows = await api<{ results: AdmissionOffer[] }>("/admission-offers/", {}, token.access);
    setOffers(rows.results);
  }

  useEffect(() => {
    void loadOpenCohorts();
  }, []);

  useEffect(() => {
    if (!token) {
      setCurrentUser(null);
      setApplicant(null);
      setApplications([]);
      setOffers([]);
      setSessionError("");
      return;
    }
    setSessionError("");
    loadWorkspace(token.access).catch((caught: unknown) => {
      const status = caught instanceof ApiRequestError ? caught.status : 0;
      if (status === 401) {
        sessionStorage.removeItem(tokenKey);
        setToken(null);
        setCurrentUser(null);
        setSessionError("Your sign-in has expired. Please sign in again.");
      } else if (status === 403) {
        setSessionError("Your account is signed in, but this workspace is outside its assigned access scope. Contact your institutional administrator if you think you should have access.");
      } else {
        setSessionError("We could not load your account context. Check your connection and try again.");
      }
    });
  }, [token?.access]);

  async function handleAccount(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(""); setNotice(""); setBusy(true);
    const data = new FormData(event.currentTarget);
    try {
      let pair: TokenPair;
      if (mode === "register") {
        pair = await api<TokenPair>("/auth/applicant-register/", {
          method: "POST",
          body: JSON.stringify({
            email: data.get("email"), password: data.get("password"), first_name: data.get("first_name"),
            last_name: data.get("last_name"), phone_number: data.get("phone_number"),
            date_of_birth: data.get("date_of_birth") || null, address: data.get("address") || "",
          }),
        });
      } else {
        pair = await api<TokenPair>("/auth/token/", { method: "POST", body: JSON.stringify({ email: data.get("email"), password: data.get("password") }) });
      }
      sessionStorage.setItem(tokenKey, JSON.stringify(pair));
      setToken(pair);
      setNotice(mode === "register" ? "Your applicant account is ready." : "You are signed in.");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not create your account.");
    } finally { setBusy(false); }
  }

  async function saveDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const programmeId = selected?.programme_id ?? (editingApplication?.intended_cohort === selectedCohort ? editingApplication.programme : undefined);
    if (!token || !programmeId || !selectedCohort) return;
    setError(""); setNotice(""); setBusy(true);
    const form = event.currentTarget;
    const data = new FormData(form);
    try {
      const created = await api<Application>("/admission-applications/", {
        method: editingApplication ? "PATCH" : "POST",
        body: JSON.stringify({
          programme: programmeId, intended_cohort: selectedCohort,
          previous_institution: data.get("previous_institution"), highest_qualification: data.get("highest_qualification"),
          qualification_completion_year: data.get("qualification_completion_year") || null,
        }),
      }, token.access);
      setApplications((rows) => editingApplication ? rows.map((row) => row.id === created.id ? created : row) : [created, ...rows]);
      setNotice(editingApplication ? "Your draft changes have been saved." : "Draft saved. You can add the documents listed for your selected institution before the later submission step.");
      form.reset();
      setEditingApplication(null);
      setSelectedCohort("");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not save the application draft.");
    } finally { setBusy(false); }
  }

  async function applicantWorkflowAction(application: Application) {
    if (!token) return;
    const action = application.status === "draft" ? "submit" : "resubmit";
    setBusy(true); setError(""); setNotice("");
    try {
      await api<Application>(`/admission-applications/${application.id}/${action}/`, { method: "POST", body: JSON.stringify({}) }, token.access);
      await reloadApplications();
      setNotice(action === "submit" ? "Application submitted for admissions review." : "Application resubmitted for admissions review.");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The application could not be submitted.");
    } finally { setBusy(false); }
  }

  async function offerResponse(offer: AdmissionOffer, action: "accept" | "decline") {
    if (!token) return;
    setBusy(true); setError(""); setNotice("");
    try { await api<AdmissionOffer>(`/admission-offers/${offer.id}/${action}/`, { method: "POST", body: JSON.stringify({}) }, token.access); await reloadOffers(); setNotice(action === "accept" ? "Offer accepted. Admissions will contact you about the next onboarding steps." : "Offer declined."); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Could not record your offer response."); }
    finally { setBusy(false); }
  }

  function signOut() {
    sessionStorage.removeItem(tokenKey);
    sessionStorage.removeItem(legacyTokenKey);
    setToken(null); setCurrentUser(null); setApplicant(null); setApplications([]); setOffers([]); setWorkspaceMode("applicant"); setError(""); setNotice("You have signed out.");
  }

  const reviewMode = Boolean(token && (currentUser?.can_review_admissions || currentUser?.can_onboard_students) && workspaceMode === "review");
  const studentMode = Boolean(token && currentUser?.can_access_student_workspace && workspaceMode === "student");
  const studentRecordsMode = Boolean(token && currentUser?.can_manage_institution_structure && workspaceMode === "student-records");
  const canReviewRegistrations = Boolean(currentUser?.role_assignments.some((assignment) => ["registrar", "dean", "hod"].includes(assignment.role)));
  const registrationApprovalsMode = Boolean(token && canReviewRegistrations && workspaceMode === "registration-approvals");
  const canViewClassLists = Boolean(currentUser?.role_assignments.some((assignment) => ["platform_admin", "registrar", "academic_affairs", "dean", "hod", "lecturer"].includes(assignment.role)));
  const classListsMode = Boolean(token && canViewClassLists && workspaceMode === "class-lists");
  const canViewTimetable = Boolean(currentUser?.role_assignments.some((assignment) => ["platform_admin", "registrar", "academic_affairs", "dean", "hod", "lecturer", "student"].includes(assignment.role)));
  const timetableMode = Boolean(token && canViewTimetable && workspaceMode === "timetable");
  const roleAdminMode = Boolean(token && currentUser?.can_manage_role_assignments && workspaceMode === "roles");
  const structureMode = Boolean(token && currentUser?.can_view_institution_structure && workspaceMode === "structure");
  const calendarMode = Boolean(token && currentUser?.can_view_institution_structure && workspaceMode === "calendar");
  const curriculaMode = Boolean(token && currentUser?.can_view_institution_structure && workspaceMode === "curricula");
  const offeringsMode = Boolean(token && currentUser?.can_view_institution_structure && workspaceMode === "offerings");
  const lecturersMode = Boolean(token && (currentUser?.can_access_assigned_courses || currentUser?.can_manage_lecturer_assignments) && workspaceMode === "lecturers");
  const registrationRulesMode = Boolean(token && currentUser?.can_manage_institution_structure && workspaceMode === "registration-rules");
  const canAccessLearningSpaces = Boolean(currentUser?.can_view_institution_structure || currentUser?.can_access_student_workspace || currentUser?.can_access_assigned_courses);
  const canOpenLearningSpaces = Boolean(currentUser?.can_access_student_workspace || currentUser?.can_access_assigned_courses);
  const canTeachLearningSpaces = Boolean(currentUser?.role_assignments.some((assignment) => assignment.role === "lecturer"));
  const canViewLearningSpaceMembers = Boolean(currentUser?.can_manage_institution_structure || currentUser?.role_assignments.some((assignment) => ["platform_admin", "registrar", "academic_affairs", "dean", "hod"].includes(assignment.role)));
  const learningSpacesMode = Boolean(token && canAccessLearningSpaces && workspaceMode === "learning-spaces");
  const canViewAuditEvents = Boolean(currentUser?.can_view_audit_events || currentUser?.role_assignments.some((assignment) => ["platform_admin", "registrar", "academic_affairs"].includes(assignment.role)));
  const auditMode = Boolean(token && canViewAuditEvents && workspaceMode === "audit");
  const workspaceModes = [
    ...(applicant ? [{ id: "applicant" as const, label: "My applicant account" }] : []),
    ...(currentUser?.can_review_admissions || currentUser?.can_onboard_students ? [{ id: "review" as const, label: "Admissions and onboarding" }] : []),
    ...(currentUser?.can_access_student_workspace ? [{ id: "student" as const, label: "Student record" }] : []),
    ...(currentUser?.can_manage_institution_structure ? [{ id: "student-records" as const, label: "Student histories" }] : []),
    ...(canReviewRegistrations ? [{ id: "registration-approvals" as const, label: "Registration approvals" }] : []),
    ...(canViewClassLists ? [{ id: "class-lists" as const, label: "Class lists" }] : []),
    ...(canViewTimetable ? [{ id: "timetable" as const, label: "Timetable" }] : []),
    ...(currentUser?.can_manage_role_assignments ? [{ id: "roles" as const, label: "Role assignments" }] : []),
    ...(currentUser?.can_view_institution_structure ? [{ id: "structure" as const, label: "Institution structure" }] : []),
    ...(currentUser?.can_view_institution_structure ? [{ id: "calendar" as const, label: "Academic calendar" }] : []),
    ...(currentUser?.can_view_institution_structure ? [{ id: "curricula" as const, label: "Curricula and cohorts" }] : []),
    ...(currentUser?.can_view_institution_structure ? [{ id: "offerings" as const, label: "Course offerings" }] : []),
    ...(canAccessLearningSpaces ? [{ id: "learning-spaces" as const, label: currentUser?.can_view_institution_structure ? "Learning spaces" : "My learning spaces" }] : []),
    ...(currentUser?.can_access_assigned_courses || currentUser?.can_manage_lecturer_assignments ? [{ id: "lecturers" as const, label: "Lecturer assignments" }] : []),
    ...(currentUser?.can_manage_institution_structure ? [{ id: "registration-rules" as const, label: "Registration rules" }] : []),
    ...(canViewAuditEvents ? [{ id: "audit" as const, label: "Audit events" }] : []),
  ];
  const implementedRoles = new Set(["platform_admin", "admissions_officer", "registrar", "dean", "hod", "student", "lecturer"]);
  const rolesWithoutWorkspace = currentUser?.role_assignments.filter((assignment) => !implementedRoles.has(assignment.role)) ?? [];
  const scopeText = (assignment: RoleAssignmentSummary) => [assignment.institution_name, assignment.faculty_name, assignment.department_name].filter(Boolean).join(" · ") || assignment.scope_label;

  async function retryAccountContext() {
    if (!token) return;
    setSessionError("");
    try { await loadWorkspace(token.access); }
    catch (caught) {
      setSessionError(caught instanceof Error ? caught.message : "We could not load your account context. Check your connection and try again.");
    }
  }

  return <main className="portal-shell">
    <header className="portal-header">
      <a className="brand" href="#home" aria-label="TTU Admissions home"><span className="brand-mark">T</span><span><small>Takoradi Technical University</small><strong>Admissions portal</strong></span></a>
      <div className="header-actions"><span className="demo-label">{reviewMode ? currentUser?.can_review_admissions ? "Admissions officer access" : "Registrar onboarding access" : studentMode ? "Student access" : studentRecordsMode ? "Registrar student records" : registrationApprovalsMode ? "Registration approvals" : classListsMode ? "Approved class lists" : timetableMode ? "Timetable" : learningSpacesMode ? "Learning spaces" : lecturersMode ? "Lecturer course access" : registrationRulesMode ? "Registration policy" : auditMode ? "Audit history access" : roleAdminMode ? "Platform administrator access" : structureMode ? "Institution structure" : calendarMode ? "Academic calendar" : curriculaMode ? "Curriculum administration" : offeringsMode ? "Course offerings" : token && currentUser ? applicant ? "Applicant access" : "Account access" : "Applicant access"}</span>{token && <button className="text-button" onClick={signOut}>Sign out</button>}</div>
    </header>

    <section className="hero" id="home">
      <div className="hero-copy"><p className="eyebrow">{reviewMode ? "Admissions workflow" : studentMode || studentRecordsMode ? "Student services" : registrationApprovalsMode ? "Academic approvals" : classListsMode ? "Academic reporting" : timetableMode ? "Academic schedule" : learningSpacesMode ? "Teaching and learning" : lecturersMode ? "Teaching operations" : registrationRulesMode ? "Academic policy" : auditMode || structureMode ? "Institutional administration" : calendarMode || curriculaMode || offeringsMode ? "Academic administration" : roleAdminMode ? "Identity administration" : "Your next chapter starts here"}</p><h1>{reviewMode ? <>Review applications.<br /><em>Record decisions.</em></> : studentMode ? <>Your programme.<br /><em>Your academic record.</em></> : studentRecordsMode ? <>Student history.<br /><em>Within your scope.</em></> : registrationApprovalsMode ? <>Review course requests.<br /><em>Record each decision.</em></> : classListsMode ? <>Approved registrations.<br /><em>Live class lists.</em></> : timetableMode ? <>See your weekly plan.<br /><em>Keep sessions aligned.</em></> : learningSpacesMode ? <>Open your course spaces.<br /><em>Stay in sync with SMS.</em></> : lecturersMode ? <>Your assigned courses.<br /><em>Teach with clear scope.</em></> : registrationRulesMode ? <>Set registration policy.<br /><em>Keep rules configurable.</em></> : auditMode ? <>Trace key changes.<br /><em>Within your authority.</em></> : structureMode ? <>Manage the university.<br /><em>Within your scope.</em></> : calendarMode ? <>Plan academic periods.<br /><em>Keep dates aligned.</em></> : curriculaMode ? <>Shape programme paths.<br /><em>Track each cohort.</em></> : offeringsMode ? <>Plan each course run.<br /><em>Manage availability.</em></> : roleAdminMode ? <>Assign roles.<br /><em>Keep access clear.</em></> : <>Find your programme.<br /><em>Start your application.</em></>}</h1><p>{learningSpacesMode ? "Your access follows approved course registrations or active lecturer assignments. Membership is checked live." : timetableMode ? currentUser?.can_manage_institution_structure ? "Set recurring sessions for course offerings, avoid clashes and publish a role-scoped weekly schedule." : "View course sessions for your approved courses or active teaching assignments." : classListsMode ? "Review approved students by course offering, with counts and a downloadable report." : reviewMode ? "Review applications assigned to your institution and keep every outcome traceable." : studentMode ? "View your student profile, programme enrolments and available period history." : studentRecordsMode ? "Review scoped programme enrolments and recorded period standing." : registrationApprovalsMode ? "Decide course registration requests routed to your role and organizational scope." : lecturersMode ? "View semester course offerings assigned to you and distinguish primary and additional teaching responsibilities." : registrationRulesMode ? "Configure registration windows, credit limits, prerequisite checks and approval paths as institutional assumptions." : auditMode ? "Search immutable administrative history for the institutions you are authorized to manage." : structureMode ? "Browse institutions, campuses, faculties, departments and programmes available to your account." : calendarMode ? "Maintain calendar tracks, academic years, semester dates and dated institutional events." : curriculaMode ? "Maintain programme curriculum versions, course requirements and linked intake cohorts." : offeringsMode ? "Create semester-specific course offerings and class groups, then control registration availability." : roleAdminMode ? "Manage scoped role assignments for existing accounts." : "Explore available intakes and keep your application details together in one place."}</p></div>
      <div className="hero-note"><span className="note-icon">↗</span><span>{reviewMode ? "Internal reviewer notes are restricted to assigned admissions officers. Applicant messages are recorded separately." : studentMode ? "Student information is limited to your own institution-scoped profile and academic records." : studentRecordsMode ? "Student enrolment and period-standing records follow your assigned institution, faculty or department scope." : registrationApprovalsMode ? "Only an HOD, Dean or Registrar with matching authority can decide each request. Student submissions and decisions are kept in history." : timetableMode ? currentUser?.can_manage_institution_structure ? "Weekly sessions use institutional local time. Changes are audited; cancellation keeps the timetable history." : "Your timetable is limited to approved courses or active teaching assignments." : learningSpacesMode ? currentUser?.can_manage_institution_structure ? "Membership is derived live from approved student registrations and active lecturer assignments." : "Only approved students and currently assigned lecturers can access each course space." : lecturersMode ? "Assigned-course access is limited to active lecturer assignments. Institutional assignment changes remain audited." : auditMode ? "Audit events are read-only, and the API limits results to your institution-level authority." : structureMode ? currentUser?.can_manage_institution_structure ? "Changes are checked against your assigned institutional scope by the API." : "This view is read-only for your current organizational scope." : calendarMode ? currentUser?.can_manage_institution_structure ? "Academic year and event lifecycle actions are validated and audited by the API." : "Calendar records are limited to the scope assigned to your account." : curriculaMode ? currentUser?.can_manage_institution_structure ? "Curriculum and cohort lifecycle changes are validated and audited by the API." : "Curriculum and cohort records are limited to your assigned scope." : offeringsMode ? currentUser?.can_manage_institution_structure ? "Offering lifecycle, class group limits and availability changes are checked and audited by the API." : "Offerings are read-only for your current organizational scope." : roleAdminMode ? "Role changes are restricted to authorized platform administrators and recorded for audit." : "Applications begin as drafts. Add required supporting documents, then review your details before submission."}</span></div>
    </section>

    {(error || notice) && <div className={`message ${error ? "error" : "success"}`} role={error ? "alert" : "status"} aria-live={error ? "assertive" : "polite"}>{error || notice}<button aria-label="Dismiss message" onClick={() => { setError(""); setNotice(""); }}>×</button></div>}

    {token && currentUser && <section className="session-context" aria-label="Signed-in account"><div><span className="eyebrow">Signed in as</span><strong>{[currentUser.first_name, currentUser.last_name].filter(Boolean).join(" ") || currentUser.email}</strong><span>{currentUser.email}</span></div><div className="session-roles"><span className="eyebrow">Active roles and scope</span>{currentUser.role_assignments.length ? currentUser.role_assignments.map((assignment, index) => <span className="role-chip" key={`${assignment.role}-${assignment.scope}-${index}`}>{assignment.role_label} · {scopeText(assignment)}</span>) : applicant ? <span className="role-chip">Applicant</span> : <span className="role-chip muted">No active institutional role</span>}</div></section>}

    {token && workspaceModes.length > 1 && <nav className="portal-mode-tabs" aria-label="Choose workspace">{workspaceModes.map((workspace) => <button type="button" key={workspace.id} aria-current={workspaceMode === workspace.id ? "page" : undefined} className={workspaceMode === workspace.id ? "active" : ""} onClick={() => setWorkspaceMode(workspace.id)}>{workspace.label}</button>)}</nav>}

    {token && sessionError ? <div className="state-panel error" role="alert"><p>{sessionError}</p>{sessionError.includes("expired") ? <button type="button" className="secondary-button" onClick={signOut}>Return to sign in</button> : <button type="button" className="secondary-button" onClick={() => void retryAccountContext()}>Try again</button>}</div> : token && !currentUser ? <div className="state-panel" role="status" aria-live="polite" aria-busy="true">Loading your account and assigned workspace…</div> : !token ? <div className="portal-grid">
      <section className="programme-section" aria-labelledby="programmes-title">
        <div className="section-heading"><div><p className="eyebrow">Explore available intakes</p><h2 id="programmes-title">Programmes open for application</h2></div><span className="count-pill">{cohortsLoading ? "Loading intakes…" : cohortsError ? "Unavailable" : `${cohorts.length} open ${cohorts.length === 1 ? "intake" : "intakes"}`}</span></div>
        {cohortsLoading ? <div className="state-panel" role="status" aria-live="polite" aria-busy="true">Loading open programme intakes…</div> : cohortsError ? <div className="state-panel error" role="alert"><p>{cohortsError}</p><button type="button" className="secondary-button" onClick={() => void loadOpenCohorts()}>Try again</button></div> : cohorts.length === 0 ? <div className="empty-card"><span className="empty-icon" aria-hidden="true">⌁</span><h3>No open intakes at the moment</h3><p>Check back later for programmes with an active intake.</p></div> : <div className="programme-list">{cohorts.map((cohort) => <article className="programme-card" key={cohort.id}><div className="programme-symbol" aria-hidden="true">{cohort.award_type.toUpperCase().slice(0, 1)}</div><div className="programme-details"><div className="programme-meta"><span>{cohort.programme_code}</span><span>{cohort.award_type.toUpperCase()}</span></div><h3>{cohort.programme_name}</h3><p>{cohort.department_name} · {cohort.faculty_name}</p><div className="cohort-tag">{cohort.label} <span aria-hidden="true">·</span> {cohort.semester_name} · {cohort.academic_year_name}</div></div></article>)}</div>}
        <div className="privacy-note"><span>◈</span><p>Your applications are private to your account. An application does not create a student record.</p></div>
      </section>

      <aside className="account-card">
        <div className="tabs" role="group" aria-label="Account options"><button type="button" aria-pressed={mode === "register"} className={mode === "register" ? "active" : ""} onClick={() => setMode("register")}>Create account</button><button type="button" aria-pressed={mode === "login"} className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>Sign in</button></div>
        <div className="form-heading"><p className="eyebrow">{mode === "register" ? "New to TTU admissions?" : "Welcome back"}</p><h2>{mode === "register" ? "Create your applicant account" : "Sign in to continue"}</h2><p>{mode === "register" ? "Use your email to save and manage your application." : "Access your saved application drafts."}</p></div>
        <form className="form-stack" onSubmit={handleAccount}>
          {mode === "register" && <div className="field-row"><label>First name<input name="first_name" autoComplete="given-name" required /></label><label>Last name<input name="last_name" autoComplete="family-name" required /></label></div>}
          <label>Email address<input type="email" name="email" autoComplete="email" required /></label>
          <label>Password<input type="password" name="password" autoComplete={mode === "register" ? "new-password" : "current-password"} minLength={8} required /><span className="field-hint">{mode === "register" ? "At least 8 characters; use a password that is hard to guess." : "Enter your account password."}</span></label>
          {mode === "register" && <>
            <label>Phone number<input type="tel" name="phone_number" autoComplete="tel" required /></label>
            <div className="field-row"><label>Date of birth <span className="optional">Optional</span><input type="date" name="date_of_birth" autoComplete="bday" /></label><label>Town / address <span className="optional">Optional</span><input name="address" autoComplete="street-address" /></label></div>
          </>}
          <button className="primary-button" type="submit" disabled={busy}>{busy ? "Please wait…" : mode === "register" ? "Create account" : "Sign in"}<span>→</span></button>
        </form>
        {mode === "register" && <p className="terms-copy">Your information is used to manage your application. Institutional admissions policies are subject to TTU confirmation.</p>}
      </aside>
    </div> : reviewMode && token ? <ReviewWorkspace applications={applications} offers={offers} access={token.access} canOnboard={Boolean(currentUser?.can_onboard_students)} canReview={Boolean(currentUser?.can_review_admissions)} reload={reloadApplications} reloadOffers={reloadOffers} /> : studentMode && token ? <StudentWorkspace access={token.access} /> : studentRecordsMode && token ? <StudentRecordsWorkspace access={token.access} /> : registrationApprovalsMode && token ? <RegistrationApprovalWorkspace access={token.access} /> : classListsMode && token ? <ClassListWorkspace access={token.access} /> : timetableMode && token ? <TimetableWorkspace access={token.access} canManage={Boolean(currentUser?.can_manage_institution_structure)} /> : learningSpacesMode && token ? <LearningSpaceWorkspace access={token.access} canManage={Boolean(currentUser?.can_manage_institution_structure)} canViewMembers={canViewLearningSpaceMembers} canOpenSpaces={canOpenLearningSpaces} canTeach={canTeachLearningSpaces} /> : auditMode && token ? <AuditWorkspace access={token.access} /> : roleAdminMode && token ? <RoleAssignmentWorkspace access={token.access} canAssignPlatformAdmin={Boolean(currentUser?.can_assign_platform_admin)} /> : structureMode && token ? <InstitutionStructureWorkspace access={token.access} canManage={Boolean(currentUser?.can_manage_institution_structure)} canCreateInstitution={Boolean(currentUser?.can_create_institution)} /> : calendarMode && token ? <AcademicCalendarWorkspace access={token.access} canManage={Boolean(currentUser?.can_manage_institution_structure)} /> : curriculaMode && token ? <CurriculumWorkspace access={token.access} canManage={Boolean(currentUser?.can_manage_institution_structure)} /> : offeringsMode && token ? <CourseOfferingWorkspace access={token.access} canManage={Boolean(currentUser?.can_manage_institution_structure)} /> : lecturersMode && token ? <LecturerAssignmentWorkspace access={token.access} canManage={Boolean(currentUser?.can_manage_lecturer_assignments)} /> : registrationRulesMode && token ? <RegistrationRuleWorkspace access={token.access} canManage={Boolean(currentUser?.can_manage_institution_structure)} /> : applicant ? <div className="workspace-grid">
      <section className="application-section">
        <div className="section-heading"><div><p className="eyebrow">Applicant workspace</p><h2>Hello, {applicant.first_name}</h2><p className="subheading">Create a draft or respond to a correction request.</p></div><span className="account-chip">{applicant.email}</span></div>
        <div className="application-form-card"><div className="card-title"><span className="step-number">01</span><div><h3>Programme and education</h3><p>Tell us what you want to study and your prior qualification.</p></div></div>
          {cohorts.length === 0 && !editingApplication ? <div className="empty-inline">There are no open programme intakes available right now.</div> : <form key={editingApplication?.id ?? "new-application"} className="form-stack application-form" onSubmit={saveDraft}>
            {editingApplication && <div className="edit-banner">{editingApplication.status === "returned_for_correction" ? "Responding to a correction request" : "Editing a saved draft"}<button type="button" onClick={() => { setEditingApplication(null); setSelectedCohort(""); }}>Cancel</button></div>}
            <label>Programme and intake<select value={selectedCohort} onChange={(event) => setSelectedCohort(event.target.value)} required><option value="">Choose an available intake</option>{editingApplication && !cohorts.some((cohort) => cohort.id === editingApplication.intended_cohort) && <option value={editingApplication.intended_cohort}>{editingApplication.programme_name} · {editingApplication.cohort_label} (current intake)</option>}{programmeNames.map((name) => <optgroup key={name} label={name}>{cohorts.filter((cohort) => cohort.programme_name === name).map((cohort) => <option key={cohort.id} value={cohort.id}>{cohort.label} · {cohort.semester_name} {cohort.academic_year_name}</option>)}</optgroup>)}</select></label>
            {selected ? <div className="selected-summary"><strong>{selected.programme_name}</strong><span>{selected.programme_code} · {selected.award_type.toUpperCase()} · {selected.label}</span></div> : editingApplication && selectedCohort === editingApplication.intended_cohort && <div className="selected-summary"><strong>{editingApplication.programme_name}</strong><span>{editingApplication.programme_code} · {editingApplication.cohort_label}</span></div>}
            <label>Previous school or institution<input name="previous_institution" maxLength={200} defaultValue={editingApplication?.previous_institution ?? ""} required /></label>
            <div className="field-row"><label>Highest qualification<input name="highest_qualification" maxLength={160} placeholder="e.g. WASSCE, HND" defaultValue={editingApplication?.highest_qualification ?? ""} required /></label><label>Year completed <span className="optional">Optional</span><input type="number" name="qualification_completion_year" min="1900" max="2200" defaultValue={editingApplication?.qualification_completion_year ?? ""} /></label></div>
            <button className="primary-button" type="submit" disabled={busy || (!selected && !editingApplication)}>{busy ? "Saving…" : editingApplication?.status === "returned_for_correction" ? "Save corrections" : editingApplication ? "Update application draft" : "Save application draft"}<span>→</span></button>
          </form>}
        </div>
      </section>
      <aside className="my-applications"><div className="section-heading compact"><div><p className="eyebrow">Your workspace</p><h2>My applications</h2></div><span className="count-pill">{applications.length}</span></div>
        {offers.length > 0 && <section className="saved-list"><h3>Admission offers</h3>{offers.map((offer) => <article className="saved-card offer-card" key={offer.id}><div className="saved-top"><span className={`status-badge ${offer.status}`}>{offer.status}</span><time>{new Date(offer.issued_at).toLocaleDateString()}</time></div><h3>{offer.programme_name}</h3><p>{offer.programme_code} · {offer.cohort_label}</p>{offer.response_deadline && <p>Respond by {offer.response_deadline}</p>}{offer.offer_conditions && <div className="applicant-update"><b>Offer conditions</b><p>{offer.offer_conditions}</p></div>}{offer.status === "issued" && <div className="application-actions"><button className="edit-button" disabled={busy} onClick={() => offerResponse(offer, "accept")}>Accept offer →</button><button className="edit-button" disabled={busy} onClick={() => offerResponse(offer, "decline")}>Decline</button></div>}<button className="history-toggle" onClick={() => { const escape = (value: string) => value.replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[char]!)); const printWindow = window.open("", "_blank", "width=800,height=900"); if (printWindow) { printWindow.document.write(`<html><head><title>Admission Offer</title><style>body{font:16px Arial,sans-serif;max-width:720px;margin:60px auto;line-height:1.6;color:#17231d}h1{color:#174d38}small{color:#617269}</style></head><body><small>TAKORADI TECHNICAL UNIVERSITY · ADMISSIONS</small><h1>Admission Offer</h1><p>Dear ${escape(`${offer.applicant_first_name} ${offer.applicant_last_name}`)},</p><p>We are pleased to record an offer of admission to <b>${escape(offer.programme_name)}</b> (${escape(offer.programme_code)}) for the ${escape(offer.cohort_label)} intake.</p><p>Offer status: <b>${escape(offer.status)}</b></p><p>Issued: ${escape(new Date(offer.issued_at).toLocaleDateString())}${offer.response_deadline ? ` · Please respond by ${escape(offer.response_deadline)}` : ""}</p>${offer.offer_conditions ? `<h2>Offer conditions</h2><p>${escape(offer.offer_conditions).replaceAll("\n", "<br>")}</p>` : ""}<p>Use your applicant portal to respond. This generated summary does not replace an institutionally approved letter template or terms.</p><button onclick="window.print()">Print / Save as PDF</button></body></html>`); printWindow.document.close(); } }}>Print offer summary / Save as PDF</button></article>)}</section>}
        {applications.length === 0 ? <div className="empty-card small"><span className="empty-icon">▤</span><h3>No applications yet</h3><p>Your drafts and submitted applications will appear here.</p></div> : <div className="saved-list">{applications.map((application) => {
          const offer = offers.find((item) => item.application_id === application.id);
          const statusCopy = applicantStatusCopy(application.status, offer);
          return <article className="saved-card" key={application.id}>
            <div className="saved-top"><span className={`status-badge ${application.status}`}>{statusCopy.label}</span><time>{new Date(application.created_at).toLocaleDateString()}</time></div>
            <h3>{application.programme_name}</h3><p>{application.programme_code} · {application.cohort_label}</p>
            <div className="saved-education">{application.highest_qualification} · {application.previous_institution}</div>
            <div className="applicant-status-guidance"><b>Next step</b><p>{statusCopy.nextStep}</p></div>
            {application.latest_applicant_message && <div className="applicant-update"><b>Message from admissions</b><p>{application.latest_applicant_message}</p></div>}
            <div className="application-actions">{["draft", "returned_for_correction"].includes(application.status) && <button className="edit-button" onClick={() => { setEditingApplication(application); setSelectedCohort(application.intended_cohort); }}>{application.status === "draft" ? "Edit draft" : "Respond to corrections"}<span>→</span></button>}<button className="edit-button" onClick={() => setActiveDocumentApplication((id) => id === application.id ? null : application.id)}>{activeDocumentApplication === application.id ? "Close documents" : "Documents"}<span>{activeDocumentApplication === application.id ? "−" : "＋"}</span></button></div>
            {["draft", "returned_for_correction"].includes(application.status) && <button className="submit-application-button" onClick={() => applicantWorkflowAction(application)} disabled={busy}>{busy ? "Processing…" : application.status === "draft" ? "Submit application" : "Resubmit application"}<span>→</span></button>}
            {application.status !== "draft" && <button className="history-toggle" onClick={() => setActiveHistoryApplication((id) => id === application.id ? null : application.id)}>{activeHistoryApplication === application.id ? "Hide decision history" : "View decision history"}</button>}
            {activeDocumentApplication === application.id && token && <ApplicationDocuments application={application} access={token.access} />}
            {activeHistoryApplication === application.id && token && <DecisionHistory applicationId={application.id} access={token.access} />}
          </article>;
        })}</div>}
        <div className="privacy-note"><span>◈</span><p>Draft applications and uploaded documents are private to you and authorized admissions officers.</p></div>
      </aside>
    </div> : token && currentUser && !applicant && !reviewMode && !studentMode && !studentRecordsMode && !registrationApprovalsMode && !classListsMode && !timetableMode && !auditMode && !roleAdminMode && !structureMode && !calendarMode && !curriculaMode && !offeringsMode && !lecturersMode && !registrationRulesMode ? <section className="account-workspace-state"><p className="eyebrow">Account access</p><h2>Your account is signed in</h2>{rolesWithoutWorkspace.length > 0 ? <><p>We found your active role assignment{rolesWithoutWorkspace.length === 1 ? "" : "s"}, but the matching workspace is not available in this project yet. Your sign-in is valid and remains active.</p><ul className="role-scope-list">{rolesWithoutWorkspace.map((assignment, index) => <li key={`${assignment.role}-${index}`}><strong>{assignment.role_label}</strong><span>{scopeText(assignment)}</span><small>Workspace planned; not available yet</small></li>)}</ul></> : <div className="state-panel">No active applicant profile or institutional role is assigned to this account. Contact your institution's administrator to request access.</div>}</section> : null}
    <footer className="portal-footer"><span>Takoradi Technical University · Admissions</span><span>Development portal · TTU policies pending validation</span></footer>
  </main>;
}
