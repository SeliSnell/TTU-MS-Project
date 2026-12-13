from django.db.models import Q
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import FileResponse
from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError as APIValidationError
from rest_framework.generics import CreateAPIView, RetrieveAPIView
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.access import active_role_assignments
from apps.core.audit import record_audit_event
from apps.identity.models import RoleAssignment
from apps.institutions.models import Institution, ProgrammeCohort, StudentProgrammeEnrolment
from .models import AdmissionApplication, AdmissionOffer, AdmissionOfferEvent, ApplicantProfile, ApplicationDecision, ApplicationDocument, ApplicationDocumentRequirement, StudentIdentifierRule, StudentIdentifierCounter, StudentProfile, StudentOnboarding
from .serializers import (
    AdmissionApplicationSerializer,
    AdmissionOfferIssueSerializer,
    AdmissionOfferResponseSerializer,
    AdmissionOfferSerializer,
    StudentIdentifierRuleSerializer,
    ApplicantProfileSerializer,
    ApplicantRegistrationSerializer,
    ApplicationDocumentRequirementSerializer,
    ApplicationDocumentSerializer,
    ApplicantDecisionHistorySerializer,
    AdmissionsDecisionHistorySerializer,
    PublicCohortSerializer,
    PublicDocumentRequirementSerializer,
    ReviewActionSerializer,
    document_requirement_manager_institution_ids,
)
from .student_identifiers import allocate_student_identifier


def admissions_officer_institution_ids(user):
    return set(active_role_assignments(user).filter(
        role=RoleAssignment.Role.ADMISSIONS_OFFICER,
        scope=RoleAssignment.Scope.INSTITUTION,
        institution__isnull=False,
    ).values_list("institution_id", flat=True))


def registrar_institution_ids(user):
    return set(active_role_assignments(user).filter(
        role=RoleAssignment.Role.REGISTRAR,
        scope=RoleAssignment.Scope.INSTITUTION,
        institution__isnull=False,
    ).values_list("institution_id", flat=True))


class StudentIdentifierRulePermission(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (
            registrar_institution_ids(request.user)
        ))


class StudentIdentifierRuleViewSet(viewsets.ModelViewSet):
    serializer_class = StudentIdentifierRuleSerializer
    permission_classes = [permissions.IsAuthenticated, StudentIdentifierRulePermission]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        queryset = StudentIdentifierRule.objects.select_related("institution", "created_by")
        ids = registrar_institution_ids(self.request.user)
        return queryset if ids is None else queryset.filter(institution_id__in=ids)

    @transaction.atomic
    def perform_create(self, serializer):
        institution = serializer.validated_data["institution"]
        Institution.objects.select_for_update().get(pk=institution.pk)
        rule = StudentIdentifierRule(created_by=self.request.user, **serializer.validated_data)
        try:
            rule.full_clean(exclude=["created_by"])
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise APIValidationError(detail) from error
        rule.save()
        record_audit_event(actor=self.request.user, action="student_identifier_rule.created", entity=rule,
            institution_id=rule.institution_id, after_state={"version": rule.version, "components": rule.components,
            "sequence_scope": rule.sequence_scope, "effective_from": rule.effective_from.isoformat(), "is_active": rule.is_active})

    @transaction.atomic
    def perform_update(self, serializer):
        rule = self.get_object()
        Institution.objects.select_for_update().get(pk=rule.institution_id)
        before = {"version": rule.version, "is_active": rule.is_active, "effective_from": rule.effective_from.isoformat(), "effective_to": rule.effective_to.isoformat() if rule.effective_to else None}
        try:
            for name, value in serializer.validated_data.items():
                setattr(rule, name, value)
            rule.full_clean(exclude=["created_by"])
            updated = serializer.save()
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise APIValidationError(detail) from error
        record_audit_event(actor=self.request.user, action="student_identifier_rule.updated", entity=updated,
            institution_id=updated.institution_id, before_state=before,
            after_state={"version": updated.version, "is_active": updated.is_active, "effective_from": updated.effective_from.isoformat(), "effective_to": updated.effective_to.isoformat() if updated.effective_to else None})


def is_admissions_officer_for(user, application):
    if application.applicant.user_id == user.pk:
        return False
    return application.programme.department.faculty.institution_id in admissions_officer_institution_ids(user)


class ApplicantRegistrationView(CreateAPIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = ApplicantRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            "user": {"id": str(user.pk), "email": user.email, "first_name": user.first_name, "last_name": user.last_name},
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)


class PublicOpenCohortListView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        cohorts = ProgrammeCohort.objects.filter(
            status=ProgrammeCohort.Status.OPEN,
            programme__is_active=True,
            programme__department__faculty__institution__is_active=True,
        ).select_related(
            "programme", "programme__department", "programme__department__faculty",
            "entry_semester", "entry_semester__academic_year",
        )
        return Response(PublicCohortSerializer(cohorts, many=True).data)


class PublicApplicationDocumentRequirementListView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get(self, request, institution_id):
        requirements = ApplicationDocumentRequirement.objects.filter(
            institution_id=institution_id,
            institution__is_active=True,
            is_active=True,
        )
        return Response(PublicDocumentRequirementSerializer(requirements, many=True).data)


class DocumentRequirementManagerPermission(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        ids = document_requirement_manager_institution_ids(request.user)
        return ids is None or bool(ids)


class ApplicationDocumentRequirementViewSet(viewsets.ModelViewSet):
    serializer_class = ApplicationDocumentRequirementSerializer
    permission_classes = [permissions.IsAuthenticated, DocumentRequirementManagerPermission]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        ids = document_requirement_manager_institution_ids(self.request.user)
        queryset = ApplicationDocumentRequirement.objects.select_related("institution", "created_by")
        return queryset if ids is None else queryset.filter(institution_id__in=ids)

    def perform_create(self, serializer):
        requirement = serializer.save(created_by=self.request.user)
        record_audit_event(
            actor=self.request.user,
            action="application_document_requirement.created",
            entity=requirement,
            institution_id=requirement.institution_id,
            after_state={"code": requirement.code, "name": requirement.name, "is_required": requirement.is_required, "is_active": requirement.is_active},
        )

    @transaction.atomic
    def perform_update(self, serializer):
        requirement = self.get_object()
        before = {"name": requirement.name, "is_required": requirement.is_required, "is_active": requirement.is_active}
        requirement = serializer.save()
        after = {"name": requirement.name, "is_required": requirement.is_required, "is_active": requirement.is_active}
        record_audit_event(
            actor=self.request.user,
            action="application_document_requirement.updated",
            entity=requirement,
            institution_id=requirement.institution_id,
            before_state=before,
            after_state=after,
        )


class ApplicantProfileView(RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ApplicantProfileSerializer

    def get_object(self):
        try:
            return ApplicantProfile.objects.select_related("user").get(user=self.request.user)
        except ApplicantProfile.DoesNotExist as error:
            raise PermissionDenied("This account does not have an applicant profile.") from error


class StudentWorkspaceView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @staticmethod
    def semester_data(semester):
        if semester is None:
            return None
        academic_year = semester.academic_year
        return {
            "id": str(semester.pk), "name": semester.name,
            "starts_on": semester.starts_on, "ends_on": semester.ends_on,
            "academic_year": academic_year.name,
            "academic_year_status": academic_year.status,
        }

    def get(self, request):
        institution_ids = set(active_role_assignments(request.user).filter(
            role=RoleAssignment.Role.STUDENT,
            scope=RoleAssignment.Scope.INSTITUTION,
            institution__isnull=False,
        ).values_list("institution_id", flat=True))
        if not institution_ids:
            raise PermissionDenied("An active student role is required to access the student workspace.")

        profiles = StudentProfile.objects.filter(
            user=request.user, institution_id__in=institution_ids,
        ).select_related("institution").order_by("institution__name")
        profile_rows = []
        for profile in profiles:
            enrolments = StudentProgrammeEnrolment.objects.filter(
                student=request.user,
                cohort__programme__department__faculty__institution_id=profile.institution_id,
            ).select_related(
                "cohort__programme__department__faculty",
                "cohort__entry_semester__academic_year",
                "start_semester__academic_year",
                "end_semester__academic_year",
            ).prefetch_related("period_standings__semester__academic_year").order_by("-effective_from", "id")
            enrolment_rows = []
            for enrolment in enrolments:
                cohort = enrolment.cohort
                programme = cohort.programme
                department = programme.department
                faculty = department.faculty
                entry_period = cohort.entry_semester
                period_history = [{
                    "id": str(standing.pk),
                    "period": self.semester_data(standing.semester),
                    "level": standing.level,
                    "standing": standing.standing,
                    "recorded_at": standing.recorded_at,
                } for standing in enrolment.period_standings.all()]
                enrolment_rows.append({
                    "id": str(enrolment.pk),
                    "status": enrolment.status,
                    "effective_from": enrolment.effective_from,
                    "effective_to": enrolment.effective_to,
                    "programme": {"name": programme.name, "code": programme.code, "award_type": programme.award_type},
                    "department": department.name,
                    "faculty": faculty.name,
                    "cohort": {
                        "label": cohort.label,
                        "status": cohort.status,
                        "entry_period": self.semester_data(entry_period),
                    },
                    "start_period": self.semester_data(enrolment.start_semester),
                    "end_period": self.semester_data(enrolment.end_semester),
                    "period_history": period_history,
                })
            profile_rows.append({
                "id": str(profile.pk),
                "student_identifier": profile.student_identifier,
                "status": profile.status,
                "institution": {"name": profile.institution.name, "code": profile.institution.code},
                "created_at": profile.created_at,
                "programme_enrolments": enrolment_rows,
            })

        return Response({"profiles": profile_rows})


class AdmissionApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = AdmissionApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        queryset = AdmissionApplication.objects.select_related(
            "programme", "programme__department__faculty", "intended_cohort", "applicant", "applicant__user",
        )
        applicant_access = Q(applicant__user=self.request.user)
        institutions = admissions_officer_institution_ids(self.request.user)
        registrar_institutions = registrar_institution_ids(self.request.user)
        if institutions:
            reviewer_access = Q(programme__department__faculty__institution_id__in=institutions) & ~Q(status=AdmissionApplication.Status.DRAFT)
            applicant_access |= reviewer_access
        if registrar_institutions:
            applicant_access |= Q(programme__department__faculty__institution_id__in=registrar_institutions) & ~Q(status=AdmissionApplication.Status.DRAFT)
        return queryset.filter(applicant_access).prefetch_related(
            "decisions",
        ).distinct()

    def perform_create(self, serializer):
        try:
            profile = ApplicantProfile.objects.get(user=self.request.user, is_active=True)
        except ApplicantProfile.DoesNotExist as error:
            raise PermissionDenied("An active applicant profile is required to create an application.") from error
        application = serializer.save(applicant=profile)
        record_audit_event(
            actor=self.request.user,
            action="admission_application.draft_created",
            entity=application,
            institution_id=application.programme.department.faculty.institution_id,
            after_state={"programme_id": str(application.programme_id), "intended_cohort_id": str(application.intended_cohort_id), "status": application.status},
        )

    @transaction.atomic
    def perform_update(self, serializer):
        application = self.get_object()
        if application.applicant.user_id != self.request.user.pk:
            raise PermissionDenied("Only the applicant can edit application details.")
        if application.status not in {AdmissionApplication.Status.DRAFT, AdmissionApplication.Status.RETURNED_FOR_CORRECTION}:
            raise PermissionDenied("Only draft or returned applications can be edited.")
        before = {
            "programme_id": str(application.programme_id),
            "intended_cohort_id": str(application.intended_cohort_id),
        }
        application = serializer.save()
        after = {
            "programme_id": str(application.programme_id),
            "intended_cohort_id": str(application.intended_cohort_id),
        }
        record_audit_event(
            actor=self.request.user,
            action=("admission_application.correction_updated" if application.status == AdmissionApplication.Status.RETURNED_FOR_CORRECTION else "admission_application.draft_updated"),
            entity=application,
            institution_id=application.programme.department.faculty.institution_id,
            before_state=before,
            after_state=after,
            metadata={"changed_fields": sorted(serializer.validated_data.keys())},
        )

    @staticmethod
    def require_documents(application):
        institution_id = application.programme.department.faculty.institution_id
        required = ApplicationDocumentRequirement.objects.filter(institution_id=institution_id, is_active=True, is_required=True)
        uploaded_ids = ApplicationDocument.objects.filter(application=application).values_list("requirement_id", flat=True)
        missing = list(required.exclude(pk__in=uploaded_ids).values_list("name", flat=True))
        if missing:
            raise APIValidationError({"missing_documents": missing})

    @transaction.atomic
    def record_transition(self, application, *, event_type, target_status, actor, internal_note="", applicant_message="", visible_to_applicant=False):
        application = AdmissionApplication.objects.select_for_update().select_related(
            "programme__department__faculty", "applicant__user",
        ).get(pk=application.pk)
        previous_status = application.status
        try:
            application.transition_to(target_status)
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise APIValidationError(detail) from error
        decision = ApplicationDecision.objects.create(
            application=application,
            actor=actor,
            event_type=event_type,
            from_status=previous_status,
            to_status=application.status,
            submission_version=application.submission_version,
            internal_note=internal_note,
            applicant_message=applicant_message,
            visible_to_applicant=visible_to_applicant,
        )
        record_audit_event(
            actor=actor,
            action=f"admission_application.{event_type}",
            entity=application,
            institution_id=application.programme.department.faculty.institution_id,
            before_state={"status": previous_status},
            after_state={"status": application.status, "decision_id": str(decision.pk)},
        )
        return Response(self.get_serializer(application).data)

    def applicant_transition(self, request, pk, *, expected_status, target_status, event_type):
        application = self.get_object()
        if application.applicant.user_id != request.user.pk:
            raise PermissionDenied("Only the applicant can submit or resubmit this application.")
        if not application.applicant.is_active:
            raise PermissionDenied("This applicant profile is inactive.")
        if application.status != expected_status:
            raise APIValidationError({"status": f"An application in {application.status} cannot use this action."})
        if application.status in {AdmissionApplication.Status.DRAFT, AdmissionApplication.Status.RETURNED_FOR_CORRECTION}:
            self.require_documents(application)
        return self.record_transition(
            application,
            event_type=event_type,
            target_status=target_status,
            actor=request.user,
            visible_to_applicant=True,
        )

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        return self.applicant_transition(
            request, pk,
            expected_status=AdmissionApplication.Status.DRAFT,
            target_status=AdmissionApplication.Status.SUBMITTED,
            event_type=ApplicationDecision.EventType.SUBMITTED,
        )

    @action(detail=True, methods=["post"])
    def resubmit(self, request, pk=None):
        return self.applicant_transition(
            request, pk,
            expected_status=AdmissionApplication.Status.RETURNED_FOR_CORRECTION,
            target_status=AdmissionApplication.Status.SUBMITTED,
            event_type=ApplicationDecision.EventType.RESUBMITTED,
        )

    def reviewer_transition(self, request, pk, *, event_type, target_status, allowed_status):
        application = self.get_object()
        if not is_admissions_officer_for(request.user, application):
            raise PermissionDenied("An assigned admissions officer is required to review this application.")
        if application.status != allowed_status:
            raise APIValidationError({"status": f"This action requires an application in {allowed_status}."})
        action_serializer = ReviewActionSerializer(data=request.data, context={"event_type": event_type})
        action_serializer.is_valid(raise_exception=True)
        values = action_serializer.validated_data
        visible = event_type != ApplicationDecision.EventType.REVIEW_STARTED
        return self.record_transition(
            application,
            event_type=event_type,
            target_status=target_status,
            actor=request.user,
            internal_note=values.get("internal_note", ""),
            applicant_message=values.get("applicant_message", ""),
            visible_to_applicant=visible,
        )

    @action(detail=True, methods=["post"], url_path="start-review")
    def start_review(self, request, pk=None):
        return self.reviewer_transition(
            request, pk,
            event_type=ApplicationDecision.EventType.REVIEW_STARTED,
            target_status=AdmissionApplication.Status.UNDER_REVIEW,
            allowed_status=AdmissionApplication.Status.SUBMITTED,
        )

    @action(detail=True, methods=["post"], url_path="return-for-correction")
    def return_for_correction(self, request, pk=None):
        return self.reviewer_transition(
            request, pk,
            event_type=ApplicationDecision.EventType.RETURNED_FOR_CORRECTION,
            target_status=AdmissionApplication.Status.RETURNED_FOR_CORRECTION,
            allowed_status=AdmissionApplication.Status.UNDER_REVIEW,
        )

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self.reviewer_transition(
            request, pk,
            event_type=ApplicationDecision.EventType.APPROVED_FOR_OFFER,
            target_status=AdmissionApplication.Status.APPROVED_FOR_OFFER,
            allowed_status=AdmissionApplication.Status.UNDER_REVIEW,
        )

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self.reviewer_transition(
            request, pk,
            event_type=ApplicationDecision.EventType.REJECTED,
            target_status=AdmissionApplication.Status.REJECTED,
            allowed_status=AdmissionApplication.Status.UNDER_REVIEW,
        )

    @action(detail=True, methods=["get"], url_path="decision-history")
    def decision_history(self, request, pk=None):
        application = self.get_object()
        decisions = application.decisions.select_related("actor").all()
        if is_admissions_officer_for(request.user, application):
            serializer_class = AdmissionsDecisionHistorySerializer
        elif application.applicant.user_id == request.user.pk:
            decisions = decisions.filter(visible_to_applicant=True)
            serializer_class = ApplicantDecisionHistorySerializer
        else:
            raise PermissionDenied("You cannot read this application's decision history.")
        return Response(serializer_class(decisions, many=True, context=self.get_serializer_context()).data)


class AdmissionOfferViewSet(viewsets.ModelViewSet):
    serializer_class = AdmissionOfferSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = AdmissionOffer.objects.select_related(
            "application__applicant__user", "application__programme", "application__intended_cohort",
            "application__programme__department__faculty",
        )
        staff_institutions = admissions_officer_institution_ids(self.request.user)
        registrar_institutions = registrar_institution_ids(self.request.user)
        staff_query = Q(application__programme__department__faculty__institution_id__in=staff_institutions) if staff_institutions else Q(pk__in=[])
        if registrar_institutions:
            staff_query |= Q(application__programme__department__faculty__institution_id__in=registrar_institutions)
        return queryset.filter(
            Q(application__applicant__user=self.request.user)
            | staff_query
        ).distinct()

    def create(self, request, *args, **kwargs):
        application_id = request.data.get("application")
        try:
            candidate = AdmissionApplication.objects.select_related("applicant__user", "programme__department__faculty").get(pk=application_id)
        except (AdmissionApplication.DoesNotExist, ValueError, TypeError):
            candidate = None
        if candidate is not None and not is_admissions_officer_for(request.user, candidate):
            raise PermissionDenied("An assigned admissions officer is required to issue this offer.")
        serializer = AdmissionOfferIssueSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = serializer.validated_data["application"]
        if application.applicant.user_id == request.user.pk:
            raise PermissionDenied("You cannot issue an offer to your own applicant account.")
        with transaction.atomic():
            application = AdmissionApplication.objects.select_for_update().get(pk=application.pk)
            if application.status != AdmissionApplication.Status.APPROVED_FOR_OFFER or AdmissionOffer.objects.filter(application=application).exists():
                raise APIValidationError({"application": "This application is no longer eligible for a new offer."})
            offer = AdmissionOffer.objects.create(
                application=application, issued_by=request.user,
                response_deadline=serializer.validated_data.get("response_deadline"),
                offer_conditions=serializer.validated_data.get("offer_conditions", ""),
            )
            AdmissionOfferEvent.objects.create(offer=offer, actor=request.user, event_type="issued", from_status="", to_status=offer.status)
            record_audit_event(actor=request.user, action="admission_offer.issued", entity=offer,
                institution_id=application.programme.department.faculty.institution_id,
                after_state={"application_id": str(application.pk), "status": offer.status, "response_deadline": str(offer.response_deadline or "")})
        return Response(self.get_serializer(offer).data, status=status.HTTP_201_CREATED)

    def transition(self, request, offer, target_status, event_type):
        if offer.status != AdmissionOffer.Status.ISSUED:
            raise APIValidationError({"status": "Only an issued offer can be responded to."})
        values = AdmissionOfferResponseSerializer(data=request.data)
        values.is_valid(raise_exception=True)
        application = offer.application
        if application.applicant.user_id != request.user.pk or not application.applicant.is_active:
            raise PermissionDenied("Only the active applicant can respond to this offer.")
        with transaction.atomic():
            offer = AdmissionOffer.objects.select_for_update().select_related("application__programme__department__faculty").get(pk=offer.pk)
            if offer.status != AdmissionOffer.Status.ISSUED:
                raise APIValidationError({"status": "This offer has already been responded to."})
            previous = offer.status
            offer.status = target_status
            offer.responded_at = timezone.now()
            offer.save(update_fields=["status", "responded_at", "updated_at"])
            AdmissionOfferEvent.objects.create(offer=offer, actor=request.user, event_type=event_type,
                from_status=previous, to_status=target_status,
                applicant_message=values.validated_data.get("applicant_message", ""))
            record_audit_event(actor=request.user, action=f"admission_offer.{event_type}", entity=offer,
                institution_id=offer.application.programme.department.faculty.institution_id,
                before_state={"status": previous}, after_state={"status": target_status})
        return Response(self.get_serializer(offer).data)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        return self.transition(request, self.get_object(), AdmissionOffer.Status.ACCEPTED, AdmissionOfferEvent.EventType.ACCEPTED)

    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        return self.transition(request, self.get_object(), AdmissionOffer.Status.DECLINED, AdmissionOfferEvent.EventType.DECLINED)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        offer = self.get_object()
        events = offer.events.select_related("actor")
        if offer.application.applicant.user_id != request.user.pk and not is_admissions_officer_for(request.user, offer.application):
            raise PermissionDenied("You cannot read this offer history.")
        data = [{"id": str(event.pk), "event_type": event.event_type, "from_status": event.from_status,
                 "to_status": event.to_status, "created_at": event.created_at,
                 "actor_name": event.actor.get_full_name() or event.actor.email,
                 "applicant_message": event.applicant_message} for event in events]
        return Response(data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def onboard(self, request, pk=None):
        offer = self.get_object()
        application = offer.application
        institution = application.programme.department.faculty.institution
        permitted_institutions = registrar_institution_ids(request.user)
        if institution.pk not in permitted_institutions:
            raise PermissionDenied("An active registrar assignment for this institution is required to onboard the applicant.")

        offer = AdmissionOffer.objects.select_for_update().select_related(
            "application__applicant__user", "application__programme__department__faculty__institution",
            "application__intended_cohort__entry_semester",
        ).get(pk=offer.pk)
        application = AdmissionApplication.objects.select_for_update().get(pk=offer.application_id)
        if offer.status != AdmissionOffer.Status.ACCEPTED:
            raise APIValidationError({"offer": "Only an accepted offer can be onboarded."})
        existing = StudentOnboarding.objects.select_related("student_profile", "programme_enrolment").filter(application=application).first()
        if existing:
            return Response({
                "id": str(existing.pk), "student_profile_id": str(existing.student_profile_id),
                "student_identifier": existing.student_profile.student_identifier,
                "programme_enrolment_id": str(existing.programme_enrolment_id), "created": False,
            })
        if application.status != AdmissionApplication.Status.APPROVED_FOR_OFFER:
            raise APIValidationError({"application": "This application is not in an onboardable state."})

        applicant = application.applicant
        if not applicant.is_active or not applicant.user.is_active:
            raise APIValidationError({"applicant": "An active applicant account and profile are required for onboarding."})
        user = type(applicant.user).objects.select_for_update().get(pk=applicant.user_id)
        cohort = application.intended_cohort
        institution = application.programme.department.faculty.institution
        entry_date = cohort.entry_semester.starts_on
        if not institution.is_active:
            raise APIValidationError({"institution": "The institution is inactive; onboarding is unavailable."})
        if cohort.status != ProgrammeCohort.Status.OPEN:
            raise APIValidationError({"cohort": "The applicant's intake cohort is not open for enrolment."})

        profile = StudentProfile.objects.filter(institution=institution, user=user).first()
        profile_created = False
        if profile and profile.status != StudentProfile.Status.ACTIVE:
            raise APIValidationError({"student_profile": "An existing inactive student profile requires authorized review before onboarding can continue."})
        if profile is None:
            try:
                identifier, rule = allocate_student_identifier(
                    institution=institution, programme=application.programme, entry_date=entry_date,
                )
            except DjangoValidationError as error:
                detail = error.message_dict if hasattr(error, "message_dict") else error.messages
                raise APIValidationError({"student_identifier": detail}) from error
            profile = StudentProfile.objects.create(
                institution=institution, user=user, student_identifier=identifier,
                identifier_rule=rule, identifier_rule_version=rule.version, created_by=request.user,
            )
            profile_created = True
            record_audit_event(actor=request.user, action="student_profile.created", entity=profile,
                institution_id=institution.pk,
                after_state={"user_id": str(user.pk), "student_identifier": profile.student_identifier,
                    "identifier_rule_id": str(rule.pk), "identifier_rule_version": rule.version})

        role_assignment = RoleAssignment.objects.filter(
            user=user, role=RoleAssignment.Role.STUDENT, scope=RoleAssignment.Scope.INSTITUTION,
            institution=institution,
        ).filter(Q(starts_at__isnull=True) | Q(starts_at__lte=entry_date)).filter(
            Q(ends_at__isnull=True) | Q(ends_at__gte=entry_date),
        ).first()
        if role_assignment is None:
            role_assignment = RoleAssignment.objects.create(
                user=user, role=RoleAssignment.Role.STUDENT, scope=RoleAssignment.Scope.INSTITUTION,
                institution=institution, starts_at=entry_date,
            )
            record_audit_event(actor=request.user, action="role_assignment.created", entity=role_assignment,
                institution_id=institution.pk, after_state={"user_id": str(user.pk), "role": role_assignment.role,
                    "scope": role_assignment.scope, "starts_at": entry_date.isoformat(), "source": "student_onboarding"})

        enrolment = StudentProgrammeEnrolment.objects.filter(
            student=user, cohort=cohort, status=StudentProgrammeEnrolment.Status.ACTIVE,
        ).first()
        if enrolment is None:
            enrolment = StudentProgrammeEnrolment(
                student=user, cohort=cohort, start_semester=cohort.entry_semester,
                effective_from=entry_date, created_by=request.user,
            )
            try:
                enrolment.full_clean()
            except DjangoValidationError as error:
                detail = error.message_dict if hasattr(error, "message_dict") else error.messages
                raise APIValidationError({"programme_enrolment": detail}) from error
            enrolment.save()
            record_audit_event(actor=request.user, action="student_enrolment.created", entity=enrolment,
                institution_id=institution.pk, after_state={"student_id": str(user.pk), "cohort_id": str(cohort.pk),
                    "start_semester_id": str(cohort.entry_semester_id), "effective_from": entry_date.isoformat(),
                    "status": enrolment.status, "source": "student_onboarding"})

        onboarding = StudentOnboarding.objects.create(
            application=application, offer=offer, student_profile=profile,
            programme_enrolment=enrolment, completed_by=request.user,
        )
        application.transition_to(AdmissionApplication.Status.ONBOARDED)
        ApplicationDecision.objects.create(
            application=application, actor=request.user,
            event_type=ApplicationDecision.EventType.ONBOARDED,
            from_status=AdmissionApplication.Status.APPROVED_FOR_OFFER,
            to_status=AdmissionApplication.Status.ONBOARDED,
            submission_version=application.submission_version,
            applicant_message="Your student onboarding has been completed.", visible_to_applicant=True,
        )
        record_audit_event(actor=request.user, action="student_onboarding.completed", entity=onboarding,
            institution_id=institution.pk, after_state={"application_id": str(application.pk),
                "offer_id": str(offer.pk), "student_profile_id": str(profile.pk),
                "programme_enrolment_id": str(enrolment.pk), "student_identifier_created": profile_created})
        return Response({
            "id": str(onboarding.pk), "student_profile_id": str(profile.pk),
            "student_identifier": profile.student_identifier,
            "programme_enrolment_id": str(enrolment.pk), "created": True,
        }, status=status.HTTP_201_CREATED)


class ApplicationDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = ApplicationDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = ApplicationDocument.objects.select_related(
            "application", "application__applicant", "application__applicant__user",
            "application__programme__department__faculty", "requirement", "uploaded_by",
        )
        admissions_institutions = admissions_officer_institution_ids(self.request.user)
        queryset = queryset.filter(
            Q(application__applicant__user=self.request.user)
            | Q(application__programme__department__faculty__institution_id__in=admissions_institutions)
        ).distinct()
        application_id = self.request.query_params.get("application")
        if application_id:
            queryset = queryset.filter(application_id=application_id)
        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        document = serializer.save(uploaded_by=self.request.user)
        institution_id = document.application.programme.department.faculty.institution_id
        record_audit_event(
            actor=self.request.user,
            action="application_document.uploaded",
            entity=document,
            institution_id=institution_id,
            after_state={"application_id": str(document.application_id), "requirement_id": str(document.requirement_id), "size_bytes": document.size_bytes, "sha256": document.sha256},
        )

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        document = self.get_object()
        try:
            file_handle = document.file.open("rb")
        except (FileNotFoundError, OSError) as error:
            raise NotFound("The stored document is unavailable.") from error
        record_audit_event(
            actor=request.user,
            action="application_document.downloaded",
            entity=document,
            institution_id=document.application.programme.department.faculty.institution_id,
            metadata={"application_id": str(document.application_id)},
        )
        response = FileResponse(file_handle, as_attachment=True, filename=document.original_filename, content_type=document.mime_type)
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Security-Policy"] = "default-src 'none'; sandbox"
        return response
