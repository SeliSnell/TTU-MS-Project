import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

from .storage import PrivateDocumentStorage

private_document_storage = PrivateDocumentStorage()


def application_document_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"admission-documents/{instance.application_id}/{instance.pk}{extension}"


class ApplicantProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="applicant_profile")
    phone_number = models.CharField(max_length=40)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.CharField(max_length=240, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user__last_name", "user__first_name"]

    def __str__(self):
        return f"Applicant: {self.user}"


class AdmissionApplication(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under review"
        RETURNED_FOR_CORRECTION = "returned_for_correction", "Returned for correction"
        APPROVED_FOR_OFFER = "approved_for_offer", "Approved for offer"
        REJECTED = "rejected", "Rejected"
        ONBOARDED = "onboarded", "Onboarded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    applicant = models.ForeignKey(ApplicantProfile, on_delete=models.PROTECT, related_name="applications")
    programme = models.ForeignKey("institutions.Programme", on_delete=models.PROTECT, related_name="admission_applications")
    intended_cohort = models.ForeignKey("institutions.ProgrammeCohort", on_delete=models.PROTECT, related_name="admission_applications")
    previous_institution = models.CharField(max_length=200)
    highest_qualification = models.CharField(max_length=160)
    qualification_completion_year = models.PositiveSmallIntegerField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT, editable=False)
    submission_version = models.PositiveSmallIntegerField(default=0, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        super().clean()
        if self.programme_id and self.intended_cohort_id and self.intended_cohort.programme_id != self.programme_id:
            raise ValidationError({"intended_cohort": "Choose an intake cohort belonging to the selected programme."})
        if self.intended_cohort_id and self.intended_cohort.status != "open":
            same_existing_cohort = self.pk and AdmissionApplication.objects.filter(pk=self.pk, intended_cohort_id=self.intended_cohort_id).exists()
            if not same_existing_cohort:
                raise ValidationError({"intended_cohort": "New applications can only target an open intake cohort."})
        if self.programme_id and not self.programme.is_active:
            raise ValidationError({"programme": "Choose an active programme."})
        if self.programme_id and not self.programme.department.faculty.institution.is_active:
            raise ValidationError({"programme": "Applications are not available for this institution."})

    def __str__(self):
        return f"{self.applicant.user} — {self.programme} ({self.status})"

    def transition_to(self, new_status):
        allowed = {
            self.Status.DRAFT: {self.Status.SUBMITTED},
            self.Status.SUBMITTED: {self.Status.UNDER_REVIEW},
            self.Status.UNDER_REVIEW: {self.Status.RETURNED_FOR_CORRECTION, self.Status.APPROVED_FOR_OFFER, self.Status.REJECTED},
            self.Status.RETURNED_FOR_CORRECTION: {self.Status.SUBMITTED},
            self.Status.APPROVED_FOR_OFFER: {self.Status.ONBOARDED},
            self.Status.REJECTED: set(),
            self.Status.ONBOARDED: set(),
        }
        if new_status not in allowed.get(self.status, set()):
            raise ValidationError({"status": f"An application cannot move from {self.status} to {new_status}."})
        self.status = new_status
        update_fields = ["status", "updated_at"]
        if new_status == self.Status.SUBMITTED:
            self.submission_version += 1
            update_fields.append("submission_version")
        self.save(update_fields=update_fields)


class ApplicationDecision(models.Model):
    class EventType(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        RESUBMITTED = "resubmitted", "Resubmitted"
        REVIEW_STARTED = "review_started", "Review started"
        RETURNED_FOR_CORRECTION = "returned_for_correction", "Returned for correction"
        APPROVED_FOR_OFFER = "approved_for_offer", "Approved for offer"
        REJECTED = "rejected", "Rejected"
        ONBOARDED = "onboarded", "Onboarded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(AdmissionApplication, on_delete=models.PROTECT, related_name="decisions")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="admission_decisions")
    event_type = models.CharField(max_length=32, choices=EventType.choices)
    from_status = models.CharField(max_length=24, choices=AdmissionApplication.Status.choices, blank=True)
    to_status = models.CharField(max_length=24, choices=AdmissionApplication.Status.choices)
    submission_version = models.PositiveSmallIntegerField(default=0)
    internal_note = models.TextField(blank=True)
    applicant_message = models.TextField(blank=True)
    visible_to_applicant = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def save(self, *args, **kwargs):
        if not self._state.adding and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Admissions decision history is immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Admissions decision history cannot be deleted.")

    def __str__(self):
        return f"{self.application_id}: {self.event_type}"


class AdmissionOffer(models.Model):
    class Status(models.TextChoices):
        ISSUED = "issued", "Issued"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        EXPIRED = "expired", "Expired"
        WITHDRAWN = "withdrawn", "Withdrawn"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.OneToOneField(AdmissionApplication, on_delete=models.PROTECT, related_name="offer")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ISSUED, editable=False)
    response_deadline = models.DateField(null=True, blank=True)
    offer_conditions = models.TextField(blank=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="issued_admission_offers")
    issued_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issued_at"]


class AdmissionOfferEvent(models.Model):
    class EventType(models.TextChoices):
        ISSUED = "issued", "Issued"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        EXPIRED = "expired", "Expired"
        WITHDRAWN = "withdrawn", "Withdrawn"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    offer = models.ForeignKey(AdmissionOffer, on_delete=models.PROTECT, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="admission_offer_events")
    event_type = models.CharField(max_length=16, choices=EventType.choices)
    from_status = models.CharField(max_length=16, choices=AdmissionOffer.Status.choices, blank=True)
    to_status = models.CharField(max_length=16, choices=AdmissionOffer.Status.choices)
    applicant_message = models.TextField(blank=True)
    internal_note = models.TextField(blank=True)
    visible_to_applicant = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def save(self, *args, **kwargs):
        if not self._state.adding and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Admission offer history is immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Admission offer history cannot be deleted.")


class StudentIdentifierRule(models.Model):
    class SequenceScope(models.TextChoices):
        INSTITUTION = "institution", "Institution"
        ENTRY_YEAR = "entry_year", "Entry year"

    ALLOWED_COMPONENTS = {"institution_code", "entry_year", "programme_code", "sequence"}

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.PROTECT, related_name="student_identifier_rules")
    version = models.CharField(max_length=40)
    prefix = models.CharField(max_length=32, blank=True)
    components = models.JSONField(default=list, help_text="Ordered list: institution_code, entry_year, programme_code and sequence.")
    separator = models.CharField(max_length=8, default="-")
    sequence_width = models.PositiveSmallIntegerField(default=6)
    sequence_scope = models.CharField(max_length=16, choices=SequenceScope.choices, default=SequenceScope.INSTITUTION)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_student_identifier_rules")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["institution__name", "effective_from", "version"]
        constraints = [models.UniqueConstraint(fields=["institution", "version"], name="unique_student_identifier_rule_version")]

    def clean(self):
        super().clean()
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "The rule end date must be on or after its effective date."})
        if not isinstance(self.components, list) or not self.components or any(
            not isinstance(item, str) or item not in self.ALLOWED_COMPONENTS for item in self.components
        ):
            raise ValidationError({"components": "Use a non-empty ordered list of supported identifier components."})
        if len(set(self.components)) != len(self.components):
            raise ValidationError({"components": "Each identifier component can appear only once."})
        if "sequence" not in self.components:
            raise ValidationError({"components": "The identifier rule must include a sequence component."})
        if not 1 <= self.sequence_width <= 18:
            raise ValidationError({"sequence_width": "Sequence width must be between 1 and 18 digits."})
        if self.pk:
            overlapping = type(self).objects.filter(institution_id=self.institution_id, is_active=True)
            if self.effective_to:
                overlapping = overlapping.filter(effective_from__lte=self.effective_to)
            else:
                overlapping = overlapping.filter(Q(effective_to__isnull=True) | Q(effective_to__gte=self.effective_from))
            if self.effective_to:
                overlapping = overlapping.filter(Q(effective_to__isnull=True) | Q(effective_to__gte=self.effective_from))
            overlapping = overlapping.exclude(pk=self.pk)
            if self.is_active and overlapping.exists():
                raise ValidationError("Active identifier rules for an institution cannot have overlapping effective dates.")

    def save(self, *args, **kwargs):
        if not self._state.adding and type(self).objects.filter(pk=self.pk, counters__isnull=False).exists():
            raise ValidationError("An identifier rule cannot be changed after it has allocated identifiers.")
        return super().save(*args, **kwargs)


class StudentIdentifierCounter(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rule = models.ForeignKey(StudentIdentifierRule, on_delete=models.PROTECT, related_name="counters")
    bucket = models.CharField(max_length=32)
    next_value = models.PositiveBigIntegerField(default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["rule", "bucket"], name="unique_student_identifier_counter_bucket")]


class StudentProfile(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.PROTECT, related_name="student_profiles")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="student_profiles")
    student_identifier = models.CharField(max_length=100)
    identifier_rule = models.ForeignKey(StudentIdentifierRule, on_delete=models.PROTECT, related_name="issued_profiles")
    identifier_rule_version = models.CharField(max_length=40)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_student_profiles")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["student_identifier"]
        constraints = [
            models.UniqueConstraint(fields=["institution", "user"], name="unique_student_profile_per_institution_user"),
            models.UniqueConstraint(fields=["institution", "student_identifier"], name="unique_student_identifier_per_institution"),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            original = type(self).objects.filter(pk=self.pk).values(
                "institution_id", "user_id", "student_identifier", "identifier_rule_id", "identifier_rule_version",
            ).first()
            if original and any(original[field] != getattr(self, field) for field in original):
                raise ValidationError("A student's institution, identity, identifier and identifier rule are immutable once issued.")
        return super().save(*args, **kwargs)


class StudentOnboarding(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.OneToOneField(AdmissionApplication, on_delete=models.PROTECT, related_name="onboarding")
    offer = models.OneToOneField(AdmissionOffer, on_delete=models.PROTECT, related_name="onboarding")
    student_profile = models.ForeignKey(StudentProfile, on_delete=models.PROTECT, related_name="onboardings")
    programme_enrolment = models.ForeignKey("institutions.StudentProgrammeEnrolment", on_delete=models.PROTECT, related_name="admission_onboardings")
    completed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="completed_student_onboardings")
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self._state.adding and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Completed student onboarding records are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Completed student onboarding records cannot be deleted.")


class ApplicationDocumentRequirement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.PROTECT, related_name="application_document_requirements")
    code = models.SlugField(max_length=48, validators=[RegexValidator(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", "Use a lowercase slug with hyphens.")])
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=240, blank=True)
    is_required = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_document_requirements")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["institution", "code"], name="unique_document_requirement_code_per_institution")]

    def __str__(self):
        return f"{self.institution.code}: {self.name}"


class ApplicationDocument(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(AdmissionApplication, on_delete=models.PROTECT, related_name="documents")
    requirement = models.ForeignKey(ApplicationDocumentRequirement, on_delete=models.PROTECT, related_name="documents")
    file = models.FileField(storage=private_document_storage, upload_to=application_document_path, max_length=500)
    original_filename = models.CharField(max_length=180)
    size_bytes = models.PositiveBigIntegerField()
    mime_type = models.CharField(max_length=80)
    sha256 = models.CharField(max_length=64)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="uploaded_application_documents")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["requirement__name", "-created_at"]

    def clean(self):
        super().clean()
        if self.application_id and self.requirement_id:
            institution_id = self.application.programme.department.faculty.institution_id
            if self.requirement.institution_id != institution_id:
                raise ValidationError({"requirement": "The document requirement must belong to the application's institution."})
            if not self.requirement.is_active:
                raise ValidationError({"requirement": "This document requirement is no longer active."})
        if self.application_id and self.application.status not in {
            AdmissionApplication.Status.DRAFT,
            AdmissionApplication.Status.RETURNED_FOR_CORRECTION,
        }:
            raise ValidationError({"application": "Documents can only be uploaded while an application is a draft or returned for correction."})
