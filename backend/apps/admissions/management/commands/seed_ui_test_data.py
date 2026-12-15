import getpass
import hashlib
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.management import BaseCommand, CommandError, call_command
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone

from apps.identity.models import RoleAssignment
from apps.institutions.models import AcademicYear, CourseAssignment, CourseAssignmentSubmission, CourseOffering, CourseRegistration, Institution, LearningSpace, LecturerAssignment, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, RegistrationRule, Semester, StudentProgrammeEnrolment
from apps.admissions.models import (
    AdmissionApplication,
    ApplicantProfile,
    ApplicationDecision,
    ApplicationDocument,
    ApplicationDocumentRequirement,
    StudentIdentifierRule,
    StudentProfile,
)


class Command(BaseCommand):
    help = "Create/reset local illustrative admissions UI personas and workflow data (DEBUG only)."

    PERSONAS = (
        ("applicant.ui-demo@example.test", "Ama", "Demo", "applicant"),
        ("admissions.ui-demo@example.test", "Ato", "Review", "admissions"),
        ("registrar.ui-demo@example.test", "Esi", "Registrar", "registrar"),
        ("dean.ui-demo@example.test", "Kofi", "Dean", "dean"),
        ("hod.ui-demo@example.test", "Abena", "HOD", "hod"),
        ("lecturer.ui-demo@example.test", "Kwame", "Lecturer", "lecturer"),
        ("student.ui-demo@example.test", "Akosua", "Student", "student"),
    )
    SAMPLE_PDF = b"%PDF-1.7\nIllustrative UI test document only. Not a real academic record.\n%%EOF"

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("This command is only available when DEBUG=true.")
        password = self.read_password()
        try:
            for email, first_name, last_name, _ in self.PERSONAS:
                validate_password(password, user=get_user_model()(email=email, first_name=first_name, last_name=last_name))
        except ValidationError as error:
            raise CommandError("The selected test password does not meet the configured password rules: " + " ".join(error.messages)) from error

        call_command("seed_demo_data", stdout=self.stdout)
        institution = Institution.objects.get(code="TTU-DEMO")
        faculty = institution.faculties.get(code="DEMO-FAS")
        department = faculty.departments.get(code="DEMO-COMP")
        programme = Programme.objects.get(department__faculty__institution=institution, code="DEMO-HND-COMP")
        cohort = ProgrammeCohort.objects.get(programme=programme, label="2026 Intake (Illustrative Demo)")

        with transaction.atomic():
            users = {}
            for email, first_name, last_name, role_kind in self.PERSONAS:
                user = self.get_or_create_persona(email, first_name, last_name, password)
                users[role_kind] = user
                if role_kind == "applicant":
                    ApplicantProfile.objects.get_or_create(
                        user=user,
                        defaults={"phone_number": "+233 20 000 0000", "address": "Illustrative UI test profile"},
                    )
                else:
                    if role_kind in {"admissions", "registrar"}:
                        role = RoleAssignment.Role.ADMISSIONS_OFFICER if role_kind == "admissions" else RoleAssignment.Role.REGISTRAR
                        RoleAssignment.objects.get_or_create(
                            user=user, role=role, scope=RoleAssignment.Scope.INSTITUTION,
                            institution=institution,
                        )
                    elif role_kind == "dean":
                        RoleAssignment.objects.get_or_create(
                            user=user, role=RoleAssignment.Role.DEAN, scope=RoleAssignment.Scope.FACULTY,
                            faculty=faculty,
                        )
                    elif role_kind == "hod":
                        RoleAssignment.objects.get_or_create(
                            user=user, role=RoleAssignment.Role.HOD, scope=RoleAssignment.Scope.DEPARTMENT,
                            department=department,
                        )
                    elif role_kind == "lecturer":
                        RoleAssignment.objects.get_or_create(
                            user=user, role=RoleAssignment.Role.LECTURER, scope=RoleAssignment.Scope.DEPARTMENT,
                            department=department,
                        )
                    elif role_kind == "student":
                        RoleAssignment.objects.get_or_create(
                            user=user, role=RoleAssignment.Role.STUDENT, scope=RoleAssignment.Scope.INSTITUTION,
                            institution=institution,
                        )

            applicant = users["applicant"]
            applicant_profile = ApplicantProfile.objects.get(user=applicant)
            requirement, _ = ApplicationDocumentRequirement.objects.get_or_create(
                institution=institution,
                code="ui-demo-prior-results",
                defaults={
                    "name": "Prior results slip (UI demo)",
                    "description": "Illustrative requirement for local UI testing only.",
                    "is_required": True,
                    "is_active": True,
                    "created_by": users["admissions"],
                },
            )

            AdmissionApplication.objects.get_or_create(
                applicant=applicant_profile,
                programme=programme,
                intended_cohort=cohort,
                previous_institution="Illustrative Demo School",
                highest_qualification="WASSCE (UI demo)",
                defaults={"qualification_completion_year": 2025},
            )
            workflow_application, created = AdmissionApplication.objects.get_or_create(
                applicant=applicant_profile,
                programme=programme,
                intended_cohort=cohort,
                previous_institution="UI Test Senior High (Illustrative)",
                highest_qualification="WASSCE (UI test)",
                defaults={"qualification_completion_year": 2025},
            )
            if not workflow_application.documents.filter(requirement=requirement).exists():
                if workflow_application.status not in {
                    AdmissionApplication.Status.DRAFT,
                    AdmissionApplication.Status.RETURNED_FOR_CORRECTION,
                }:
                    raise CommandError(
                        "The existing UI workflow application has no sample document and is no longer editable. "
                        "Create a new application in the applicant UI for another walkthrough."
                    )
                document = ApplicationDocument(
                    application=workflow_application,
                    requirement=requirement,
                    original_filename="illustrative-prior-results.pdf",
                    size_bytes=len(self.SAMPLE_PDF),
                    mime_type="application/pdf",
                    sha256=hashlib.sha256(self.SAMPLE_PDF).hexdigest(),
                    uploaded_by=applicant,
                )
                document.file.save("illustrative-prior-results.pdf", ContentFile(self.SAMPLE_PDF), save=False)
                document.full_clean(exclude=["file"])
                document.save()

            if workflow_application.status == AdmissionApplication.Status.DRAFT and not workflow_application.decisions.exists():
                workflow_application.transition_to(AdmissionApplication.Status.SUBMITTED)
                ApplicationDecision.objects.create(
                    application=workflow_application,
                    actor=applicant,
                    event_type=ApplicationDecision.EventType.SUBMITTED,
                    from_status=AdmissionApplication.Status.DRAFT,
                    to_status=AdmissionApplication.Status.SUBMITTED,
                    submission_version=workflow_application.submission_version,
                    applicant_message="Illustrative application submitted for local UI testing.",
                    visible_to_applicant=True,
                )

            identifier_rule, _ = StudentIdentifierRule.objects.get_or_create(
                institution=institution,
                version="UI-DEMO-2026.1",
                defaults={
                    "prefix": "DEMO",
                    "components": ["entry_year", "sequence"],
                    "separator": "-",
                    "sequence_width": 4,
                    "sequence_scope": StudentIdentifierRule.SequenceScope.ENTRY_YEAR,
                    "effective_from": cohort.entry_semester.starts_on,
                    "is_active": True,
                    "created_by": users["registrar"],
                },
            )

            student = users["student"]
            StudentProfile.objects.get_or_create(
                institution=institution,
                user=student,
                defaults={
                    "student_identifier": "UI-DEMO-2026-0001",
                    "identifier_rule": identifier_rule,
                    "identifier_rule_version": identifier_rule.version,
                    "created_by": users["registrar"],
                },
            )
            start_semester = cohort.entry_semester
            StudentProgrammeEnrolment.objects.get_or_create(
                student=student,
                cohort=cohort,
                defaults={
                    "start_semester": start_semester,
                    "effective_from": start_semester.starts_on,
                    "created_by": users["registrar"],
                },
            )

            # This is disposable local test data. Remove date bounds so the
            # eligibility preview is usable regardless of today's date.
            start_semester.registration_opens_on = None
            start_semester.registration_closes_on = None
            start_semester.full_clean()
            start_semester.save(update_fields=["registration_opens_on", "registration_closes_on"])
            academic_year = start_semester.academic_year
            if academic_year.status == AcademicYear.Status.DRAFT:
                academic_year.transition_to(AcademicYear.Status.PUBLISHED)
            requirement = ProgrammeCurriculumCourse.objects.get(
                curriculum_version=cohort.curriculum_version,
                course__institution=institution,
                course__code="DEMO-COMP-101",
            )
            offering, _ = CourseOffering.objects.get_or_create(
                course=requirement.course,
                semester=start_semester,
                offering_code="UI-DEMO-COMP-101-A",
                defaults={
                    "programme": programme,
                    "curriculum_requirement": requirement,
                },
            )
            if offering.status == CourseOffering.Status.PLANNED:
                offering.transition_to(CourseOffering.Status.OPEN)
            LecturerAssignment.objects.get_or_create(
                offering=offering,
                lecturer=users["lecturer"],
                defaults={"is_primary": True},
            )
            registration_rule, _ = RegistrationRule.objects.get_or_create(
                institution=institution,
                programme=programme,
                semester=start_semester,
                name="UI demo eligibility rule",
                defaults={
                    "maximum_credits": "18.00",
                    "require_prerequisites": False,
                    "require_prior_passes": False,
                    "require_financial_clearance": False,
                    "approval_mode": RegistrationRule.ApprovalMode.HOD,
                    "is_active": True,
                },
            )
            if not student.course_registrations.filter(semester=start_semester).exists():
                registration_rule.maximum_credits = "18.00"
                registration_rule.require_prerequisites = False
                registration_rule.require_prior_passes = False
                registration_rule.require_financial_clearance = False
                registration_rule.approval_mode = RegistrationRule.ApprovalMode.HOD
                registration_rule.is_active = True
                registration_rule.save(update_fields=[
                    "maximum_credits", "require_prerequisites", "require_prior_passes",
                    "require_financial_clearance", "approval_mode", "is_active",
                ])

            # Keep a separate, unused period available for a fresh registration
            # walkthrough without disturbing the student's Semester 1 history.
            semester_two = Semester.objects.get(academic_year=academic_year, number=2)
            semester_two.registration_opens_on = None
            semester_two.registration_closes_on = None
            semester_two.full_clean()
            semester_two.save(update_fields=["registration_opens_on", "registration_closes_on"])
            semester_two_offering, _ = CourseOffering.objects.get_or_create(
                course=requirement.course,
                semester=semester_two,
                offering_code="UI-DEMO-COMP-101-S2",
                defaults={
                    "programme": programme,
                    "curriculum_requirement": requirement,
                },
            )
            if semester_two_offering.status == CourseOffering.Status.PLANNED:
                semester_two_offering.transition_to(CourseOffering.Status.OPEN)
            LecturerAssignment.objects.get_or_create(
                offering=semester_two_offering,
                lecturer=users["lecturer"],
                defaults={"is_primary": True},
            )
            learning_space, _ = LearningSpace.objects.get_or_create(
                offering=semester_two_offering,
                defaults={
                    "title": "UI demo course space",
                    "description": "Illustrative local course space for the LMS walkthrough.",
                    "created_by": users["registrar"],
                },
            )
            sample_assignment, _ = CourseAssignment.objects.get_or_create(
                learning_space=learning_space,
                title="UI demo assignment",
                defaults={
                    "instructions": "Illustrative local assignment. Use only a fake PDF or Office document; never upload real student work.",
                    "opens_at": timezone.now(),
                    "due_at": timezone.now() + timedelta(days=30),
                    "allowed_formats": ["pdf", "docx"],
                    "status": CourseAssignment.Status.PUBLISHED,
                    "created_by": users["lecturer"],
                },
            )
            approved_demo_registration = CourseRegistration.objects.filter(
                student=student,
                semester=semester_two,
                status=CourseRegistration.Status.APPROVED,
                items__offering=semester_two_offering,
            ).first()
            now = timezone.now()
            if (
                approved_demo_registration
                and sample_assignment.status == CourseAssignment.Status.PUBLISHED
                and (sample_assignment.opens_at is None or sample_assignment.opens_at <= now)
                and (sample_assignment.due_at is None or sample_assignment.due_at >= now)
                and not CourseAssignmentSubmission.objects.filter(assignment=sample_assignment, student=student).exists()
            ):
                sample_submission = CourseAssignmentSubmission(
                    assignment=sample_assignment,
                    student=student,
                    submission_number=1,
                    original_filename="illustrative-assignment-submission.pdf",
                    size_bytes=len(self.SAMPLE_PDF),
                    mime_type="application/pdf",
                    sha256=hashlib.sha256(self.SAMPLE_PDF).hexdigest(),
                )
                sample_submission.full_clean(exclude=["file"])
                sample_submission.file.save(
                    "illustrative-assignment-submission.pdf", ContentFile(self.SAMPLE_PDF), save=False,
                )
                sample_submission.save()
            semester_two_rule, _ = RegistrationRule.objects.get_or_create(
                institution=institution,
                programme=programme,
                semester=semester_two,
                name="UI demo Semester 2 registration rule",
                defaults={
                    "maximum_credits": "18.00",
                    "require_prerequisites": False,
                    "require_prior_passes": False,
                    "require_financial_clearance": False,
                    "approval_mode": RegistrationRule.ApprovalMode.HOD,
                    "is_active": True,
                },
            )
            if not student.course_registrations.filter(semester=semester_two).exists():
                semester_two_rule.maximum_credits = "18.00"
                semester_two_rule.require_prerequisites = False
                semester_two_rule.require_prior_passes = False
                semester_two_rule.require_financial_clearance = False
                semester_two_rule.approval_mode = RegistrationRule.ApprovalMode.HOD
                semester_two_rule.is_active = True
                semester_two_rule.save(update_fields=[
                    "maximum_credits", "require_prerequisites", "require_prior_passes",
                    "require_financial_clearance", "approval_mode", "is_active",
                ])

        self.stdout.write(self.style.SUCCESS("Local illustrative UI test personas are ready."))
        self.stdout.write("Applicant: applicant.ui-demo@example.test")
        self.stdout.write("Admissions officer: admissions.ui-demo@example.test")
        self.stdout.write("Registrar: registrar.ui-demo@example.test")
        self.stdout.write("Dean (faculty-scoped): dean.ui-demo@example.test")
        self.stdout.write("HOD (department-scoped): hod.ui-demo@example.test")
        self.stdout.write("Lecturer (department-scoped): lecturer.ui-demo@example.test")
        self.stdout.write("Student (institution-scoped): student.ui-demo@example.test")
        self.stdout.write("Use the password entered at the prompt for all seven accounts.")
        self.stdout.write("Demo data includes a student profile, cohort enrolment, open course offerings and clearly illustrative eligibility rules, an LMS space with a published sample assignment and (after approved Semester 2 registration) one private illustrative submission, and an application workflow and demo identifier rule.")
        self.stdout.write("Rerunning this command reuses these accounts and records; it does not rewind workflow history.")

    def read_password(self):
        password = getpass.getpass("Choose a local-only password for all seven UI test accounts: ")
        if not password:
            raise CommandError("A non-empty local-only test password is required.")
        confirmation = getpass.getpass("Confirm the local-only password: ")
        if password != confirmation:
            raise CommandError("The passwords did not match; no test personas were created.")
        return password

    @staticmethod
    def get_or_create_persona(email, first_name, last_name, password):
        User = get_user_model()
        user, created = User.objects.get_or_create(
            email=email,
            defaults={"first_name": first_name, "last_name": last_name},
        )
        if user.is_staff or user.is_superuser:
            raise CommandError(f"Reserved UI test persona {email} is a staff/superuser account; refusing to modify it.")
        user.first_name = first_name
        user.last_name = last_name
        user.is_active = True
        user.set_password(password)
        user.save(update_fields=["first_name", "last_name", "is_active", "password"])
        return user
