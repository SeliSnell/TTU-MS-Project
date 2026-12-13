import getpass
import hashlib

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.management import BaseCommand, CommandError, call_command
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from apps.identity.models import RoleAssignment
from apps.institutions.models import Institution, Programme, ProgrammeCohort
from apps.admissions.models import (
    AdmissionApplication,
    ApplicantProfile,
    ApplicationDecision,
    ApplicationDocument,
    ApplicationDocumentRequirement,
    StudentIdentifierRule,
)


class Command(BaseCommand):
    help = "Create/reset local illustrative admissions UI personas and workflow data (DEBUG only)."

    PERSONAS = (
        ("applicant.ui-demo@example.test", "Ama", "Demo", "applicant"),
        ("admissions.ui-demo@example.test", "Ato", "Review", "admissions"),
        ("registrar.ui-demo@example.test", "Esi", "Registrar", "registrar"),
        ("dean.ui-demo@example.test", "Kofi", "Dean", "dean"),
        ("hod.ui-demo@example.test", "Abena", "HOD", "hod"),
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

            StudentIdentifierRule.objects.get_or_create(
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

        self.stdout.write(self.style.SUCCESS("Local illustrative UI test personas are ready."))
        self.stdout.write("Applicant: applicant.ui-demo@example.test")
        self.stdout.write("Admissions officer: admissions.ui-demo@example.test")
        self.stdout.write("Registrar: registrar.ui-demo@example.test")
        self.stdout.write("Dean (faculty-scoped): dean.ui-demo@example.test")
        self.stdout.write("HOD (department-scoped): hod.ui-demo@example.test")
        self.stdout.write("Use the password entered at the prompt for all five accounts.")
        self.stdout.write("Demo data includes one draft application, one submitted application with a private sample PDF, and a clearly illustrative identifier rule.")
        self.stdout.write("Rerunning this command reuses these accounts and records; it does not rewind workflow history.")

    def read_password(self):
        password = getpass.getpass("Choose a local-only password for all five UI test accounts: ")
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
