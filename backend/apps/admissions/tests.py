from datetime import date
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.test import override_settings

from apps.core.models import AuditEvent
from apps.identity.models import RoleAssignment, User
from apps.institutions.models import (
    AcademicYear,
    CalendarTrack,
    Course,
    Department,
    Faculty,
    Institution,
    Programme,
    ProgrammeCohort,
    ProgrammeCurriculumCourse,
    ProgrammeCurriculumVersion,
    Semester,
    StudentProgrammeEnrolment,
)
from .models import AdmissionApplication, AdmissionOffer, AdmissionOfferEvent, ApplicantProfile, ApplicationDecision, ApplicationDocument, ApplicationDocumentRequirement, StudentIdentifierCounter, StudentIdentifierRule, StudentOnboarding, StudentProfile, private_document_storage


class ApplicantApplicationTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(name="Takoradi Demo Institution", code="TTU-TEST")
        self.faculty = Faculty.objects.create(institution=self.institution, name="Applied Science", code="FAS")
        self.department = Department.objects.create(faculty=self.faculty, name="Computing", code="COMP")
        self.programme = Programme.objects.create(department=self.department, name="HND Computing", code="HND-COMP", award_type="hnd")
        self.other_programme = Programme.objects.create(department=self.department, name="BTech Computing", code="BTECH-COMP", award_type="btech")
        track = CalendarTrack.objects.create(institution=self.institution, name="Main calendar", code="MAIN")
        year = AcademicYear.objects.create(calendar_track=track, name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31))
        year.transition_to(AcademicYear.Status.PUBLISHED)
        semester = Semester.objects.create(academic_year=year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        course = Course.objects.create(institution=self.institution, code="COMP101", title="Computing Foundations")
        curriculum = ProgrammeCurriculumVersion.objects.create(programme=self.programme, version="2026.1", name="Published curriculum", effective_from=date(2026, 9, 1))
        ProgrammeCurriculumCourse.objects.create(curriculum_version=curriculum, course=course, recommended_level=1, recommended_period=1, credits="3.00")
        curriculum.transition_to(ProgrammeCurriculumVersion.Status.PUBLISHED)
        self.cohort = ProgrammeCohort.objects.create(programme=self.programme, curriculum_version=curriculum, entry_semester=semester, label="2026 intake")
        self.cohort.transition_to(ProgrammeCohort.Status.OPEN)
        self.requirement = ApplicationDocumentRequirement.objects.create(
            institution=self.institution,
            code="prior-results",
            name="Prior results slip",
            description="Illustrative test requirement.",
            is_required=True,
        )
        self.media_directory = TemporaryDirectory()
        prior_location = private_document_storage.location
        private_document_storage.location = Path(self.media_directory.name)
        self.addCleanup(setattr, private_document_storage, "location", prior_location)
        self.addCleanup(self.media_directory.cleanup)

    def register(self, email="applicant@example.test"):
        return self.client.post(reverse("applicant-register"), {
            "email": email,
            "password": "A-Strong-Application-Password-248!",
            "first_name": "Ama",
            "last_name": "Mensah",
            "phone_number": "+233 20 000 0000",
            "date_of_birth": "2004-04-12",
            "address": "Takoradi",
        }, format="json")

    def test_registration_creates_account_profile_and_audit_event(self):
        response = self.register("AMA@example.test")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["email"], "ama@example.test")
        user = User.objects.get(email="ama@example.test")
        profile = ApplicantProfile.objects.get(user=user)
        self.assertEqual(profile.phone_number, "+233 20 000 0000")
        self.assertFalse(user.is_staff)
        self.assertEqual(AuditEvent.objects.filter(action="applicant.account_created").count(), 1)

    def test_registration_rejects_duplicate_email_case_insensitively(self):
        self.assertEqual(self.register().status_code, status.HTTP_201_CREATED)

        response = self.register("APPLICANT@example.test")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(User.objects.filter(email__iexact="applicant@example.test").count(), 1)

    def test_public_catalog_only_lists_open_cohorts(self):
        response = self.client.get(reverse("public-open-cohorts"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], str(self.cohort.id))
        self.assertEqual(response.data[0]["programme_name"], self.programme.name)

    def test_applicant_can_create_and_only_see_own_draft(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        self.client.force_authenticate(applicant)
        response = self.client.post(reverse("admission-application-list"), {
            "programme": str(self.programme.id),
            "intended_cohort": str(self.cohort.id),
            "previous_institution": "Takoradi Senior High School",
            "highest_qualification": "WASSCE",
            "qualification_completion_year": 2024,
            "status": "submitted",
        }, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        application = AdmissionApplication.objects.get()
        self.assertEqual(application.status, AdmissionApplication.Status.DRAFT)
        self.assertEqual(application.applicant.user, applicant)
        self.assertEqual(AuditEvent.objects.filter(action="admission_application.draft_created").count(), 1)

        stranger = User.objects.create_user(email="stranger@example.test", password="A-Strong-Application-Password-248!")
        self.client.force_authenticate(stranger)
        self.assertEqual(self.client.get(reverse("admission-application-detail", args=[application.id])).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(reverse("admission-application-list")).data["results"], [])

    def test_application_must_pair_programme_with_its_open_cohort(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        self.client.force_authenticate(applicant)

        response = self.client.post(reverse("admission-application-list"), {
            "programme": str(self.other_programme.id),
            "intended_cohort": str(self.cohort.id),
            "previous_institution": "Takoradi Senior High School",
            "highest_qualification": "WASSCE",
        }, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("intended_cohort", response.data)
        self.assertEqual(AdmissionApplication.objects.count(), 0)

    def create_application(self, user):
        profile = ApplicantProfile.objects.get(user=user)
        return AdmissionApplication.objects.create(
            applicant=profile,
            programme=self.programme,
            intended_cohort=self.cohort,
            previous_institution="Takoradi Senior High School",
            highest_qualification="WASSCE",
        )

    @staticmethod
    def pdf_upload(name="results.pdf", data=b"%PDF-1.7\nillustrative content\n%%EOF"):
        return SimpleUploadedFile(name, data, content_type="application/pdf")

    def test_applicant_upload_is_private_and_download_is_audited(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.client.force_authenticate(applicant)

        response = self.client.post(reverse("admission-document-list"), {
            "application": str(application.id),
            "requirement": str(self.requirement.id),
            "file": self.pdf_upload(),
        }, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        document = ApplicationDocument.objects.get()
        self.assertTrue(Path(document.file.path).is_relative_to(Path(self.media_directory.name)))
        self.assertEqual(Path(document.file.path).stat().st_mode & 0o777, 0o600)
        with self.assertRaises(ValueError):
            document.file.url

        listed = self.client.get(reverse("admission-document-list"), {"application": str(application.id)})
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listed.data["results"]), 1)
        downloaded = self.client.get(reverse("admission-document-download", args=[document.id]))
        self.assertEqual(downloaded.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(downloaded.streaming_content), b"%PDF-1.7\nillustrative content\n%%EOF")
        self.assertEqual(downloaded["X-Content-Type-Options"], "nosniff")
        self.assertIn("no-store", downloaded["Cache-Control"])
        self.assertEqual(AuditEvent.objects.filter(action="application_document.downloaded").count(), 1)

    def test_other_applicant_cannot_list_or_download_document(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.client.force_authenticate(applicant)
        upload_response = self.client.post(reverse("admission-document-list"), {
            "application": str(application.id), "requirement": str(self.requirement.id), "file": self.pdf_upload(),
        }, format="multipart")
        self.assertEqual(upload_response.status_code, status.HTTP_201_CREATED, upload_response.data)
        document_id = upload_response.data["id"]

        stranger = User.objects.create_user(email="stranger@example.test", password="A-Strong-Application-Password-248!")
        self.client.force_authenticate(stranger)
        self.assertEqual(self.client.get(reverse("admission-document-list"), {"application": str(application.id)}).data["results"], [])
        self.assertEqual(self.client.get(reverse("admission-document-download", args=[document_id])).status_code, status.HTTP_404_NOT_FOUND)

    def test_admissions_officer_can_retrieve_files_only_within_assigned_institution(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.client.force_authenticate(applicant)
        upload_response = self.client.post(reverse("admission-document-list"), {
            "application": str(application.id), "requirement": str(self.requirement.id), "file": self.pdf_upload(),
        }, format="multipart")
        document_id = upload_response.data["id"]
        officer = User.objects.create_user(email="admissions@example.test", password="NotARealPassword-123")
        RoleAssignment.objects.create(user=officer, role=RoleAssignment.Role.ADMISSIONS_OFFICER, scope=RoleAssignment.Scope.INSTITUTION, institution=self.institution)

        self.client.force_authenticate(officer)
        self.assertEqual(len(self.client.get(reverse("admission-document-list")).data["results"]), 1)
        self.assertEqual(self.client.get(reverse("admission-document-download", args=[document_id])).status_code, status.HTTP_200_OK)

        other_institution = Institution.objects.create(name="Other University", code="OTHER")
        RoleAssignment.objects.filter(user=officer).update(institution=other_institution)
        self.assertEqual(self.client.get(reverse("admission-document-download", args=[document_id])).status_code, status.HTTP_404_NOT_FOUND)

    def test_upload_rejects_mismatched_file_signature_and_cross_institution_requirement(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.client.force_authenticate(applicant)
        invalid_file = SimpleUploadedFile("results.png", b"%PDF-1.7\nnot really a png", content_type="image/png")
        response = self.client.post(reverse("admission-document-list"), {
            "application": str(application.id), "requirement": str(self.requirement.id), "file": invalid_file,
        }, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("file", response.data)

        other_institution = Institution.objects.create(name="Other University", code="OTHER")
        foreign_requirement = ApplicationDocumentRequirement.objects.create(institution=other_institution, code="id-document", name="Identity document")
        response = self.client.post(reverse("admission-document-list"), {
            "application": str(application.id), "requirement": str(foreign_requirement.id), "file": self.pdf_upload(),
        }, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("requirement", response.data)
        self.assertEqual(ApplicationDocument.objects.count(), 0)

    def test_document_requirements_are_publicly_readable_and_manager_configurable(self):
        public = self.client.get(reverse("public-document-requirements", args=[self.institution.id]))
        self.assertEqual(public.status_code, status.HTTP_200_OK)
        self.assertEqual(public.data[0]["code"], self.requirement.code)

        officer = User.objects.create_user(email="admissions@example.test", password="NotARealPassword-123")
        RoleAssignment.objects.create(user=officer, role=RoleAssignment.Role.ADMISSIONS_OFFICER, scope=RoleAssignment.Scope.INSTITUTION, institution=self.institution)
        self.client.force_authenticate(officer)
        response = self.client.post(reverse("application-document-requirement-list"), {
            "institution": str(self.institution.id), "code": "proof-of-address", "name": "Proof of address", "is_required": False,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

        applicant = User.objects.create_user(email="another@example.test", password="NotARealPassword-123")
        self.client.force_authenticate(applicant)
        self.assertEqual(self.client.post(reverse("application-document-requirement-list"), {
            "institution": str(self.institution.id), "code": "not-allowed", "name": "Not allowed",
        }, format="json").status_code, status.HTTP_403_FORBIDDEN)

    def submit_application(self, applicant, application):
        self.client.force_authenticate(applicant)
        upload = self.client.post(reverse("admission-document-list"), {
            "application": str(application.id),
            "requirement": str(self.requirement.id),
            "file": self.pdf_upload(),
        }, format="multipart")
        self.assertEqual(upload.status_code, status.HTTP_201_CREATED, upload.data)
        return self.client.post(reverse("admission-application-submit", args=[application.id]), {}, format="json")

    def make_admissions_officer(self, email="officer@example.test", institution=None):
        officer = User.objects.create_user(email=email, password="NotARealPassword-123")
        RoleAssignment.objects.create(
            user=officer,
            role=RoleAssignment.Role.ADMISSIONS_OFFICER,
            scope=RoleAssignment.Scope.INSTITUTION,
            institution=institution or self.institution,
        )
        return officer

    def test_required_documents_block_submission_and_valid_upload_allows_it(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.client.force_authenticate(applicant)

        missing = self.client.post(reverse("admission-application-submit", args=[application.id]), {}, format="json")
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(missing.data["missing_documents"], [self.requirement.name])
        self.assertEqual(application.__class__.objects.get(pk=application.pk).status, AdmissionApplication.Status.DRAFT)

        submitted = self.submit_application(applicant, application)
        self.assertEqual(submitted.status_code, status.HTTP_200_OK, submitted.data)
        self.assertEqual(submitted.data["status"], AdmissionApplication.Status.SUBMITTED)
        self.assertEqual(submitted.data["submission_version"], 1)
        self.assertEqual(ApplicationDecision.objects.get(application=application).event_type, ApplicationDecision.EventType.SUBMITTED)
        self.assertEqual(ApplicationDecision.objects.get(application=application).submission_version, 1)

    def test_return_correction_resubmit_and_approval_keep_private_review_history(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.assertEqual(self.submit_application(applicant, application).status_code, status.HTTP_200_OK)
        officer = self.make_admissions_officer()
        self.client.force_authenticate(officer)

        queue = self.client.get(reverse("admission-application-list"))
        self.assertEqual(queue.data["count"], 1)
        self.assertEqual(queue.data["results"][0]["applicant_email"], applicant.email)
        started = self.client.post(reverse("admission-application-start-review", args=[application.id]), {"internal_note": "Initial review"}, format="json")
        self.assertEqual(started.status_code, status.HTTP_200_OK, started.data)
        self.assertEqual(started.data["status"], AdmissionApplication.Status.UNDER_REVIEW)

        returned = self.client.post(reverse("admission-application-return-for-correction", args=[application.id]), {
            "applicant_message": "Please upload a clearer results slip.",
            "internal_note": "The uploaded scan is difficult to read.",
        }, format="json")
        self.assertEqual(returned.status_code, status.HTTP_200_OK, returned.data)
        self.assertEqual(returned.data["status"], AdmissionApplication.Status.RETURNED_FOR_CORRECTION)
        self.assertEqual(ApplicationDocument.objects.filter(application=application).count(), 1)

        self.client.force_authenticate(applicant)
        applicant_history = self.client.get(reverse("admission-application-decision-history", args=[application.id]))
        self.assertEqual(applicant_history.status_code, status.HTTP_200_OK)
        self.assertEqual(len(applicant_history.data), 2)
        self.assertEqual(applicant_history.data[-1]["applicant_message"], "Please upload a clearer results slip.")
        self.assertNotIn("internal_note", applicant_history.data[-1])
        self.assertEqual(self.client.get(reverse("admission-application-detail", args=[application.id])).data["latest_applicant_message"], "Please upload a clearer results slip.")

        edited = self.client.patch(reverse("admission-application-detail", args=[application.id]), {"highest_qualification": "WASSCE (corrected)"}, format="json")
        self.assertEqual(edited.status_code, status.HTTP_200_OK, edited.data)
        uploaded_correction = self.client.post(reverse("admission-document-list"), {
            "application": str(application.id), "requirement": str(self.requirement.id), "file": self.pdf_upload("clearer.pdf"),
        }, format="multipart")
        self.assertEqual(uploaded_correction.status_code, status.HTTP_201_CREATED, uploaded_correction.data)
        resubmitted = self.client.post(reverse("admission-application-resubmit", args=[application.id]), {}, format="json")
        self.assertEqual(resubmitted.status_code, status.HTTP_200_OK, resubmitted.data)
        self.assertEqual(resubmitted.data["status"], AdmissionApplication.Status.SUBMITTED)
        self.assertEqual(resubmitted.data["submission_version"], 2)

        self.client.force_authenticate(officer)
        self.client.post(reverse("admission-application-start-review", args=[application.id]), {}, format="json")
        approved = self.client.post(reverse("admission-application-approve", args=[application.id]), {
            "applicant_message": "Your application is approved for an offer.",
            "internal_note": "Reviewed against the current criteria.",
        }, format="json")
        self.assertEqual(approved.status_code, status.HTTP_200_OK, approved.data)
        self.assertEqual(approved.data["status"], AdmissionApplication.Status.APPROVED_FOR_OFFER)
        self.assertEqual(ApplicationDecision.objects.filter(application=application).count(), 6)
        self.assertFalse(RoleAssignment.objects.filter(user=applicant, role=RoleAssignment.Role.STUDENT).exists())
        staff_history = self.client.get(reverse("admission-application-decision-history", args=[application.id]))
        self.assertEqual(staff_history.status_code, status.HTTP_200_OK)
        self.assertEqual(staff_history.data[-1]["internal_note"], "Reviewed against the current criteria.")
        self.assertEqual(staff_history.data[-1]["submission_version"], 2)

    def test_rejection_requires_an_applicant_explanation_and_is_terminal(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.assertEqual(self.submit_application(applicant, application).status_code, status.HTTP_200_OK)
        officer = self.make_admissions_officer()
        self.client.force_authenticate(officer)
        self.client.post(reverse("admission-application-start-review", args=[application.id]), {}, format="json")

        missing_reason = self.client.post(reverse("admission-application-reject", args=[application.id]), {}, format="json")
        self.assertEqual(missing_reason.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("applicant_message", missing_reason.data)

        rejected = self.client.post(reverse("admission-application-reject", args=[application.id]), {
            "applicant_message": "This application does not meet the published admission requirements.",
            "internal_note": "Decision recorded after review.",
        }, format="json")
        self.assertEqual(rejected.status_code, status.HTTP_200_OK, rejected.data)
        self.assertEqual(rejected.data["status"], AdmissionApplication.Status.REJECTED)
        self.assertEqual(self.client.post(reverse("admission-application-approve", args=[application.id]), {}, format="json").status_code, status.HTTP_400_BAD_REQUEST)

    def test_only_assigned_officers_can_review_and_drafts_stay_out_of_the_queue(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        draft = self.create_application(applicant)
        officer = self.make_admissions_officer()
        self.client.force_authenticate(officer)
        self.assertEqual(self.client.get(reverse("admission-application-list")).data["count"], 0)
        self.assertEqual(self.client.post(reverse("admission-application-start-review", args=[draft.id]), {}, format="json").status_code, status.HTTP_404_NOT_FOUND)

        other_institution = Institution.objects.create(name="Other University", code="OTHER")
        wrong_scope = self.make_admissions_officer("other-officer@example.test", other_institution)
        self.client.force_authenticate(wrong_scope)
        self.assertEqual(self.client.get(reverse("admission-application-detail", args=[draft.id])).status_code, status.HTTP_404_NOT_FOUND)

    def test_applicant_who_also_has_an_officer_role_cannot_review_their_own_case(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.assertEqual(self.submit_application(applicant, application).status_code, status.HTTP_200_OK)
        RoleAssignment.objects.create(
            user=applicant,
            role=RoleAssignment.Role.ADMISSIONS_OFFICER,
            scope=RoleAssignment.Scope.INSTITUTION,
            institution=self.institution,
        )
        self.client.force_authenticate(applicant)

        response = self.client.post(reverse("admission-application-start-review", args=[application.id]), {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(AdmissionApplication.objects.get(pk=application.pk).status, AdmissionApplication.Status.SUBMITTED)

    def test_decision_history_cannot_be_modified_or_deleted(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        decision = ApplicationDecision.objects.create(
            application=application,
            actor=applicant,
            event_type=ApplicationDecision.EventType.SUBMITTED,
            from_status=AdmissionApplication.Status.DRAFT,
            to_status=AdmissionApplication.Status.SUBMITTED,
            visible_to_applicant=True,
        )
        decision.applicant_message = "Changed"
        with self.assertRaises(ValidationError):
            decision.save()
        with self.assertRaises(ValidationError):
            decision.delete()

    def test_approved_application_offer_can_be_issued_and_accepted_without_student_creation(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        application.status = AdmissionApplication.Status.APPROVED_FOR_OFFER
        application.save(update_fields=["status"])
        officer = self.make_admissions_officer()
        self.client.force_authenticate(officer)
        response = self.client.post(reverse("admission-offer-list"), {
            "application": str(application.id), "response_deadline": "2027-03-01", "offer_conditions": "Illustrative conditions.",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        offer_id = response.data["id"]
        self.assertEqual(AdmissionOfferEvent.objects.filter(offer_id=offer_id).count(), 1)
        self.client.force_authenticate(applicant)
        accepted = self.client.post(reverse("admission-offer-accept", args=[offer_id]), {}, format="json")
        self.assertEqual(accepted.status_code, status.HTTP_200_OK, accepted.data)
        self.assertEqual(accepted.data["status"], AdmissionOffer.Status.ACCEPTED)
        self.assertEqual(AdmissionOfferEvent.objects.filter(offer_id=offer_id).count(), 2)
        self.assertFalse(RoleAssignment.objects.filter(user=applicant, role=RoleAssignment.Role.STUDENT).exists())
        history = self.client.get(reverse("admission-offer-history", args=[offer_id]))
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertEqual([row["event_type"] for row in history.data], ["issued", "accepted"])

    def test_offer_issue_requires_assigned_officer_and_approved_application(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        self.client.force_authenticate(applicant)
        denied = self.client.post(reverse("admission-offer-list"), {"application": str(application.id)}, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)
        officer = self.make_admissions_officer()
        self.client.force_authenticate(officer)
        rejected = self.client.post(reverse("admission-offer-list"), {"application": str(application.id)}, format="json")
        self.assertEqual(rejected.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registrar_onboards_accepted_offer_with_configured_identifier_idempotently(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        self.client.force_authenticate(applicant)
        draft_response = self.client.post(reverse("admission-application-list"), {
            "programme": str(self.programme.pk),
            "intended_cohort": str(self.cohort.pk),
            "previous_institution": "Takoradi Senior High School",
            "highest_qualification": "WASSCE",
            "qualification_completion_year": 2024,
        }, format="json")
        self.assertEqual(draft_response.status_code, status.HTTP_201_CREATED, draft_response.data)
        application = AdmissionApplication.objects.get(pk=draft_response.data["id"])
        submitted = self.submit_application(applicant, application)
        self.assertEqual(submitted.status_code, status.HTTP_200_OK, submitted.data)

        officer = self.make_admissions_officer()
        self.client.force_authenticate(officer)
        started = self.client.post(reverse("admission-application-start-review", args=[application.pk]), {}, format="json")
        self.assertEqual(started.status_code, status.HTTP_200_OK, started.data)
        approved = self.client.post(reverse("admission-application-approve", args=[application.pk]), {
            "applicant_message": "Your application is approved for an offer.",
            "internal_note": "End-to-end workflow verification.",
        }, format="json")
        self.assertEqual(approved.status_code, status.HTTP_200_OK, approved.data)
        issued = self.client.post(reverse("admission-offer-list"), {"application": str(application.pk)}, format="json")
        self.assertEqual(issued.status_code, status.HTTP_201_CREATED, issued.data)
        offer_id = issued.data["id"]
        self.client.force_authenticate(applicant)
        accepted = self.client.post(reverse("admission-offer-accept", args=[offer_id]), {}, format="json")
        self.assertEqual(accepted.status_code, status.HTTP_200_OK, accepted.data)
        self.assertFalse(RoleAssignment.objects.filter(user=applicant, role=RoleAssignment.Role.STUDENT).exists())

        registrar = User.objects.create_user(email="registrar@example.test", password="NotARealPassword-123")
        RoleAssignment.objects.create(user=registrar, role=RoleAssignment.Role.REGISTRAR, scope=RoleAssignment.Scope.INSTITUTION, institution=self.institution)
        self.client.force_authenticate(registrar)
        missing_rule = self.client.post(reverse("admission-offer-onboard", args=[offer_id]), {}, format="json")
        self.assertEqual(missing_rule.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(StudentProfile.objects.count(), 0)

        configured = self.client.post(reverse("student-identifier-rule-list"), {
            "institution": str(self.institution.pk), "version": "test-v1", "prefix": "",
            "components": ["institution_code", "entry_year", "programme_code", "sequence"],
            "separator": "-", "sequence_width": 6, "sequence_scope": "institution",
            "effective_from": "2026-01-01", "is_active": True,
        }, format="json")
        self.assertEqual(configured.status_code, status.HTTP_201_CREATED, configured.data)
        self.assertEqual(StudentIdentifierRule.objects.count(), 1)

        completed = self.client.post(reverse("admission-offer-onboard", args=[offer_id]), {}, format="json")
        self.assertEqual(completed.status_code, status.HTTP_201_CREATED, completed.data)
        self.assertEqual(completed.data["student_identifier"], "TTU-TEST-2026-HND-COMP-000001")
        self.assertTrue(completed.data["created"])
        self.assertEqual(AdmissionApplication.objects.get(pk=application.pk).status, AdmissionApplication.Status.ONBOARDED)
        self.assertEqual(StudentProfile.objects.count(), 1)
        self.assertEqual(StudentOnboarding.objects.count(), 1)
        self.assertEqual(StudentProgrammeEnrolment.objects.filter(student=applicant, cohort=self.cohort).count(), 1)
        self.assertTrue(RoleAssignment.objects.filter(user=applicant, role=RoleAssignment.Role.STUDENT, institution=self.institution).exists())

        retry = self.client.post(reverse("admission-offer-onboard", args=[offer_id]), {}, format="json")
        self.assertEqual(retry.status_code, status.HTTP_200_OK, retry.data)
        self.assertFalse(retry.data["created"])
        self.assertEqual(retry.data["id"], completed.data["id"])
        self.assertEqual(StudentIdentifierCounter.objects.get().next_value, 2)
        self.client.force_authenticate(applicant)
        history = self.client.get(reverse("admission-application-decision-history", args=[application.pk]))
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertEqual(history.data[-1]["to_status"], AdmissionApplication.Status.ONBOARDED)

        capabilities = self.client.get(reverse("current-user"))
        self.assertTrue(capabilities.data["can_access_student_workspace"])
        workspace = self.client.get(reverse("student-workspace"))
        self.assertEqual(workspace.status_code, status.HTTP_200_OK, workspace.data)
        self.assertEqual(len(workspace.data["profiles"]), 1)
        self.assertEqual(workspace.data["profiles"][0]["student_identifier"], completed.data["student_identifier"])
        self.assertEqual(workspace.data["profiles"][0]["institution"]["name"], self.institution.name)
        self.assertEqual(workspace.data["profiles"][0]["programme_enrolments"][0]["programme"]["code"], self.programme.code)

        self.client.force_authenticate(registrar)
        audit_feed = self.client.get(reverse("audit-event-list"))
        self.assertEqual(audit_feed.status_code, status.HTTP_200_OK, audit_feed.data)
        workflow_actions = {
            "admission_application.draft_created",
            "admission_application.submitted",
            "admission_application.review_started",
            "admission_application.approved_for_offer",
            "admission_offer.issued",
            "admission_offer.accepted",
            "student_onboarding.completed",
        }
        app_audit_events = AuditEvent.objects.filter(institution=self.institution).order_by("created_at")
        recorded_actions = set(app_audit_events.values_list("action", flat=True))
        self.assertTrue(workflow_actions.issubset(recorded_actions), recorded_actions)
        self.assertEqual(
            AuditEvent.objects.get(action="admission_application.approved_for_offer", entity_id=str(application.pk)).after_state["status"],
            AdmissionApplication.Status.APPROVED_FOR_OFFER,
        )
        self.assertEqual(
            AuditEvent.objects.get(action="student_onboarding.completed").after_state["application_id"],
            str(application.pk),
        )
        self.assertTrue(
            workflow_actions.issubset({row["action"] for row in audit_feed.data["results"]}),
            audit_feed.data["results"],
        )

        unrelated_user = User.objects.create_user(email="unrelated@example.test", password="NotARealPassword-123")
        self.client.force_authenticate(unrelated_user)
        denied_workspace = self.client.get(reverse("student-workspace"))
        self.assertEqual(denied_workspace.status_code, status.HTTP_403_FORBIDDEN)

    def test_only_assigned_registrar_can_onboard_and_identifier_rule_is_institution_scoped(self):
        self.register()
        applicant = User.objects.get(email="applicant@example.test")
        application = self.create_application(applicant)
        application.status = AdmissionApplication.Status.APPROVED_FOR_OFFER
        application.save(update_fields=["status"])
        officer = self.make_admissions_officer()
        self.client.force_authenticate(officer)
        offer = self.client.post(reverse("admission-offer-list"), {"application": str(application.pk)}, format="json").data
        self.client.force_authenticate(applicant)
        self.client.post(reverse("admission-offer-accept", args=[offer["id"]]), {}, format="json")
        registrar = User.objects.create_user(email="registrar@example.test", password="NotARealPassword-123")
        RoleAssignment.objects.create(user=registrar, role=RoleAssignment.Role.REGISTRAR, scope=RoleAssignment.Scope.INSTITUTION, institution=self.institution)

        self.client.force_authenticate(officer)
        denied = self.client.post(reverse("admission-offer-onboard", args=[offer["id"]]), {}, format="json")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)
        foreign_rule = self.client.post(reverse("student-identifier-rule-list"), {
            "institution": str(self.institution.pk), "version": "unauthorized", "components": ["sequence"],
            "effective_from": "2026-01-01", "is_active": True,
        }, format="json")
        self.assertEqual(foreign_rule.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(StudentOnboarding.objects.count(), 0)

    @override_settings(DEBUG=True)
    def test_ui_test_persona_command_is_local_only_and_idempotent(self):
        password = "A-Strong-Local-UI-Demo-Password-248!"
        with patch("apps.admissions.management.commands.seed_ui_test_data.getpass.getpass", side_effect=[password, password] * 2):
            call_command("seed_ui_test_data", stdout=io.StringIO())
            call_command("seed_ui_test_data", stdout=io.StringIO())

        applicant = User.objects.get(email="applicant.ui-demo@example.test")
        officer = User.objects.get(email="admissions.ui-demo@example.test")
        registrar = User.objects.get(email="registrar.ui-demo@example.test")
        self.assertTrue(applicant.check_password(password))
        self.assertTrue(officer.check_password(password))
        self.assertTrue(registrar.check_password(password))
        self.assertFalse(any(user.is_staff or user.is_superuser for user in [applicant, officer, registrar]))
        self.assertEqual(ApplicantProfile.objects.filter(user=applicant).count(), 1)
        self.assertEqual(RoleAssignment.objects.filter(user=officer, role=RoleAssignment.Role.ADMISSIONS_OFFICER).count(), 1)
        self.assertEqual(RoleAssignment.objects.filter(user=registrar, role=RoleAssignment.Role.REGISTRAR).count(), 1)
        demo_application = AdmissionApplication.objects.get(applicant__user=applicant, highest_qualification="WASSCE (UI test)")
        self.assertEqual(demo_application.status, AdmissionApplication.Status.SUBMITTED)
        self.assertEqual(ApplicationDocument.objects.filter(application=demo_application).count(), 1)
        self.assertEqual(ApplicationDecision.objects.filter(application=demo_application).count(), 1)
        self.assertEqual(AdmissionApplication.objects.filter(applicant__user=applicant).count(), 2)
        self.assertEqual(StudentIdentifierRule.objects.filter(institution__code="TTU-DEMO", version="UI-DEMO-2026.1").count(), 1)
