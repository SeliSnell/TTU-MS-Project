import hashlib
import re
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.core.audit import record_audit_event
from apps.core.access import is_global_platform_admin, active_role_assignments
from apps.identity.models import RoleAssignment
from apps.institutions.models import Institution, ProgrammeCohort
from .models import AdmissionApplication, AdmissionOffer, ApplicantProfile, ApplicationDecision, ApplicationDocument, ApplicationDocumentRequirement, StudentIdentifierRule

User = get_user_model()
MAX_APPLICATION_DOCUMENT_BYTES = 10 * 1024 * 1024
DOCUMENT_SIGNATURES = {
    ".pdf": ("application/pdf", lambda head: head.startswith(b"%PDF-")),
    ".jpg": ("image/jpeg", lambda head: head.startswith(b"\xff\xd8\xff")),
    ".jpeg": ("image/jpeg", lambda head: head.startswith(b"\xff\xd8\xff")),
    ".png": ("image/png", lambda head: head.startswith(b"\x89PNG\r\n\x1a\n")),
}


def clean_original_filename(filename):
    filename = filename.replace("\\", "/").rsplit("/", 1)[-1]
    filename = re.sub(r"[^\w. -]", "_", filename, flags=re.UNICODE).strip(" .")
    return (filename or "application-document")[:180]


def document_mime_type(upload):
    if upload.size <= 0:
        raise serializers.ValidationError("The selected file is empty.")
    if upload.size > MAX_APPLICATION_DOCUMENT_BYTES:
        raise serializers.ValidationError("Files must be 10 MB or smaller.")
    filename = clean_original_filename(upload.name)
    suffix = Path(filename).suffix.lower()
    signature = DOCUMENT_SIGNATURES.get(suffix)
    if signature is None:
        raise serializers.ValidationError("Upload a PDF, JPG or PNG file.")
    header = upload.read(16)
    upload.seek(0)
    mime_type, matches = signature
    if not matches(header):
        raise serializers.ValidationError("The file extension does not match its contents.")
    return mime_type


def document_sha256(upload):
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return digest.hexdigest()


def document_requirement_manager_institution_ids(user):
    if is_global_platform_admin(user):
        return None
    return set(active_role_assignments(user).filter(
        role__in=[RoleAssignment.Role.ADMISSIONS_OFFICER, RoleAssignment.Role.REGISTRAR],
        scope=RoleAssignment.Scope.INSTITUTION,
        institution__isnull=False,
    ).values_list("institution_id", flat=True))


class ApplicantRegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone_number = serializers.CharField(max_length=40)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    address = serializers.CharField(max_length=240, required=False, allow_blank=True)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_date_of_birth(self, value):
        if value is not None and value > timezone.localdate():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(list(error.messages)) from error
        return value

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop("password")
        phone_number = validated_data.pop("phone_number")
        date_of_birth = validated_data.pop("date_of_birth", None)
        address = validated_data.pop("address", "")
        user = User.objects.create_user(password=password, **validated_data)
        profile = ApplicantProfile.objects.create(
            user=user, phone_number=phone_number, date_of_birth=date_of_birth, address=address,
        )
        record_audit_event(
            actor=user,
            action="applicant.account_created",
            entity=profile,
            after_state={"user_id": str(user.pk), "profile_id": str(profile.pk)},
        )
        return user


class ApplicantProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)

    class Meta:
        model = ApplicantProfile
        fields = ["id", "email", "first_name", "last_name", "phone_number", "date_of_birth", "address", "is_active", "created_at"]
        read_only_fields = fields


class PublicCohortSerializer(serializers.ModelSerializer):
    programme_name = serializers.CharField(source="programme.name", read_only=True)
    programme_code = serializers.CharField(source="programme.code", read_only=True)
    award_type = serializers.CharField(source="programme.award_type", read_only=True)
    department_name = serializers.CharField(source="programme.department.name", read_only=True)
    faculty_name = serializers.CharField(source="programme.department.faculty.name", read_only=True)
    semester_name = serializers.CharField(source="entry_semester.name", read_only=True)
    academic_year_name = serializers.CharField(source="entry_semester.academic_year.name", read_only=True)
    institution_id = serializers.UUIDField(source="programme.department.faculty.institution_id", read_only=True)

    class Meta:
        model = ProgrammeCohort
        fields = ["id", "label", "programme_id", "programme_name", "programme_code", "award_type", "department_name", "faculty_name", "semester_name", "academic_year_name", "institution_id"]


class AdmissionApplicationSerializer(serializers.ModelSerializer):
    programme_name = serializers.CharField(source="programme.name", read_only=True)
    programme_code = serializers.CharField(source="programme.code", read_only=True)
    cohort_label = serializers.CharField(source="intended_cohort.label", read_only=True)
    institution_id = serializers.UUIDField(source="programme.department.faculty.institution_id", read_only=True)
    applicant_first_name = serializers.CharField(source="applicant.user.first_name", read_only=True)
    applicant_last_name = serializers.CharField(source="applicant.user.last_name", read_only=True)
    applicant_email = serializers.EmailField(source="applicant.user.email", read_only=True)
    latest_applicant_message = serializers.SerializerMethodField()

    class Meta:
        model = AdmissionApplication
        fields = ["id", "programme", "programme_name", "programme_code", "intended_cohort", "cohort_label", "institution_id", "applicant_first_name", "applicant_last_name", "applicant_email", "previous_institution", "highest_qualification", "qualification_completion_year", "status", "submission_version", "latest_applicant_message", "created_at", "updated_at"]
        read_only_fields = ["id", "programme_name", "programme_code", "cohort_label", "institution_id", "applicant_first_name", "applicant_last_name", "applicant_email", "status", "submission_version", "latest_applicant_message", "created_at", "updated_at"]

    def get_latest_applicant_message(self, application):
        decisions = application.decisions.all()
        decision = next((item for item in reversed(list(decisions)) if item.visible_to_applicant), None)
        return decision.applicant_message if decision else ""

    def validate(self, attrs):
        instance = self.instance or AdmissionApplication()
        for key, value in attrs.items():
            setattr(instance, key, value)
        try:
            instance.full_clean(exclude=["applicant"])
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise serializers.ValidationError(detail) from error
        return attrs

    def validate_qualification_completion_year(self, value):
        if value is not None and not 1900 <= value <= 2200:
            raise serializers.ValidationError("Enter a valid completion year.")
        return value


class ApplicationDocumentRequirementSerializer(serializers.ModelSerializer):
    institution = serializers.PrimaryKeyRelatedField(queryset=Institution.objects.all())

    class Meta:
        model = ApplicationDocumentRequirement
        fields = ["id", "institution", "code", "name", "description", "is_required", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            ids = document_requirement_manager_institution_ids(request.user)
            if ids is not None:
                fields["institution"].queryset = Institution.objects.filter(pk__in=ids) if ids else Institution.objects.none()
        if self.instance:
            fields["institution"].read_only = True
            fields["code"].read_only = True
        return fields


class PublicDocumentRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationDocumentRequirement
        fields = ["id", "code", "name", "description", "is_required"]


class ApplicationDocumentSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)
    requirement_name = serializers.CharField(source="requirement.name", read_only=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = ApplicationDocument
        fields = ["id", "application", "requirement", "requirement_name", "file", "original_filename", "size_bytes", "mime_type", "created_at", "download_url"]
        read_only_fields = ["id", "requirement_name", "original_filename", "size_bytes", "mime_type", "created_at", "download_url"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            fields["application"].queryset = AdmissionApplication.objects.filter(
                applicant__user=request.user,
                applicant__is_active=True,
                status__in=[AdmissionApplication.Status.DRAFT, AdmissionApplication.Status.RETURNED_FOR_CORRECTION],
            )
            fields["requirement"].queryset = ApplicationDocumentRequirement.objects.filter(is_active=True)
        return fields

    def get_download_url(self, document):
        from rest_framework.reverse import reverse

        return reverse("admission-document-download", args=[document.pk], request=self.context.get("request"))

    def validate_file(self, upload):
        self.validated_mime_type = document_mime_type(upload)
        return upload

    def validate(self, attrs):
        application = attrs.get("application")
        requirement = attrs.get("requirement")
        if application and requirement:
            institution_id = application.programme.department.faculty.institution_id
            if requirement.institution_id != institution_id:
                raise serializers.ValidationError({"requirement": "Choose a document requirement for this application's institution."})
        return attrs

    def create(self, validated_data):
        upload = validated_data["file"]
        validated_data["original_filename"] = clean_original_filename(upload.name)
        validated_data["size_bytes"] = upload.size
        validated_data["mime_type"] = self.validated_mime_type
        validated_data["sha256"] = document_sha256(upload)
        document = ApplicationDocument(**validated_data)
        try:
            document.full_clean(exclude=["file"])
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise serializers.ValidationError(detail) from error
        document.save()
        return document


class ReviewActionSerializer(serializers.Serializer):
    internal_note = serializers.CharField(required=False, allow_blank=True, max_length=5000)
    applicant_message = serializers.CharField(required=False, allow_blank=True, max_length=5000)

    def validate(self, attrs):
        event_type = self.context.get("event_type")
        if event_type in {ApplicationDecision.EventType.RETURNED_FOR_CORRECTION, ApplicationDecision.EventType.REJECTED}:
            if not attrs.get("applicant_message", "").strip():
                raise serializers.ValidationError({"applicant_message": "Provide an explanation visible to the applicant."})
        if event_type == ApplicationDecision.EventType.APPROVED_FOR_OFFER and not (
            attrs.get("applicant_message", "").strip() or attrs.get("internal_note", "").strip()
        ):
            raise serializers.ValidationError({"internal_note": "Record a reason for approving this application."})
        return attrs


class ApplicantDecisionHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationDecision
        fields = ["id", "event_type", "from_status", "to_status", "submission_version", "applicant_message", "created_at"]


class AdmissionsDecisionHistorySerializer(ApplicantDecisionHistorySerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta(ApplicantDecisionHistorySerializer.Meta):
        fields = [*ApplicantDecisionHistorySerializer.Meta.fields, "actor_name", "internal_note"]

    def get_actor_name(self, decision):
        return decision.actor.get_full_name() or decision.actor.email


class AdmissionOfferSerializer(serializers.ModelSerializer):
    application_id = serializers.UUIDField(read_only=True)
    programme_name = serializers.CharField(source="application.programme.name", read_only=True)
    programme_code = serializers.CharField(source="application.programme.code", read_only=True)
    cohort_label = serializers.CharField(source="application.intended_cohort.label", read_only=True)
    applicant_first_name = serializers.CharField(source="application.applicant.user.first_name", read_only=True)
    applicant_last_name = serializers.CharField(source="application.applicant.user.last_name", read_only=True)

    class Meta:
        model = AdmissionOffer
        fields = ["id", "application_id", "status", "response_deadline", "offer_conditions", "issued_at", "responded_at", "programme_name", "programme_code", "cohort_label", "applicant_first_name", "applicant_last_name"]
        read_only_fields = ["id", "application_id", "status", "issued_at", "responded_at", "programme_name", "programme_code", "cohort_label", "applicant_first_name", "applicant_last_name"]

    def validate_response_deadline(self, value):
        if value and value < timezone.localdate():
            raise serializers.ValidationError("The response deadline cannot be in the past.")
        return value


class AdmissionOfferIssueSerializer(serializers.Serializer):
    application = serializers.PrimaryKeyRelatedField(queryset=AdmissionApplication.objects.all())
    response_deadline = serializers.DateField(required=False, allow_null=True)
    offer_conditions = serializers.CharField(required=False, allow_blank=True, max_length=5000)

    def validate(self, attrs):
        application = attrs["application"]
        if application.status != AdmissionApplication.Status.APPROVED_FOR_OFFER:
            raise serializers.ValidationError({"application": "Only an application approved for offer can receive an offer."})
        if hasattr(application, "offer"):
            raise serializers.ValidationError({"application": "An offer has already been issued for this application."})
        deadline = attrs.get("response_deadline")
        if deadline and deadline < timezone.localdate():
            raise serializers.ValidationError({"response_deadline": "The response deadline cannot be in the past."})
        return attrs


class AdmissionOfferResponseSerializer(serializers.Serializer):
    applicant_message = serializers.CharField(required=False, allow_blank=True, max_length=3000)


class StudentIdentifierRuleSerializer(serializers.ModelSerializer):
    institution = serializers.PrimaryKeyRelatedField(queryset=Institution.objects.all())

    class Meta:
        model = StudentIdentifierRule
        fields = ["id", "institution", "version", "prefix", "components", "separator", "sequence_width", "sequence_scope", "effective_from", "effective_to", "is_active", "created_by", "created_at"]
        read_only_fields = ["id", "created_by", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            ids = set(active_role_assignments(request.user).filter(
                role=RoleAssignment.Role.REGISTRAR,
                scope=RoleAssignment.Scope.INSTITUTION,
                institution__isnull=False,
            ).values_list("institution_id", flat=True))
            fields["institution"].queryset = Institution.objects.filter(pk__in=ids) if ids else Institution.objects.none()
        if self.instance:
            fields["institution"].read_only = True
            fields["version"].read_only = True
        return fields

    def validate(self, attrs):
        instance = self.instance or StudentIdentifierRule(created_by=self.context["request"].user)
        for name, value in attrs.items():
            setattr(instance, name, value)
        try:
            instance.full_clean(exclude=["created_by"])
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise serializers.ValidationError(detail) from error
        return attrs
