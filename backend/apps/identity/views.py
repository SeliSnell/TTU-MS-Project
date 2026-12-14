from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import permissions, serializers, viewsets
from rest_framework.generics import ListAPIView, RetrieveAPIView
from apps.core.access import visible_role_assignments
from apps.core.audit import record_audit_event
from apps.core.access import active_role_assignments
from apps.core.permissions import RoleAssignmentPermission
from .models import RoleAssignment
from .serializers import RoleAssignmentSerializer
from apps.core.access import can_manage_role_assignments, can_view_audit_events, is_global_platform_admin, manageable_institution_ids, read_scope

class CurrentUserSerializer(serializers.ModelSerializer):
    role_assignments = serializers.SerializerMethodField()
    can_manage_role_assignments = serializers.SerializerMethodField()
    can_assign_platform_admin = serializers.SerializerMethodField()
    can_view_institution_structure = serializers.SerializerMethodField()
    can_manage_institution_structure = serializers.SerializerMethodField()
    can_create_institution = serializers.SerializerMethodField()
    can_review_admissions = serializers.SerializerMethodField()
    can_onboard_students = serializers.SerializerMethodField()
    can_access_student_workspace = serializers.SerializerMethodField()
    can_view_audit_events = serializers.SerializerMethodField()
    can_access_assigned_courses = serializers.SerializerMethodField()
    can_manage_lecturer_assignments = serializers.SerializerMethodField()

    class Meta:
        model = get_user_model()
        fields = ["id", "email", "first_name", "last_name", "role_assignments", "can_manage_role_assignments", "can_assign_platform_admin", "can_view_institution_structure", "can_manage_institution_structure", "can_create_institution", "can_review_admissions", "can_onboard_students", "can_access_student_workspace", "can_view_audit_events", "can_access_assigned_courses", "can_manage_lecturer_assignments"]
        read_only_fields = fields

    def get_role_assignments(self, user):
        assignments = active_role_assignments(user).select_related(
            "institution", "faculty", "department", "department__faculty__institution",
        )
        rows = []
        for assignment in assignments:
            institution = assignment.institution
            faculty = assignment.faculty
            department = assignment.department
            if institution is None and faculty is not None:
                institution = faculty.institution
            if institution is None and department is not None:
                institution = department.faculty.institution
            rows.append({
                "role": assignment.role,
                "role_label": assignment.get_role_display(),
                "scope": assignment.scope,
                "scope_label": assignment.get_scope_display(),
                "institution_name": institution.name if institution else None,
                "faculty_name": faculty.name if faculty else None,
                "department_name": department.name if department else None,
            })
        return rows

    def get_can_review_admissions(self, user):
        return active_role_assignments(user).filter(role=RoleAssignment.Role.ADMISSIONS_OFFICER).exists()

    def get_can_onboard_students(self, user):
        return active_role_assignments(user).filter(role=RoleAssignment.Role.REGISTRAR).exists()

    def get_can_access_student_workspace(self, user):
        return active_role_assignments(user).filter(
            role=RoleAssignment.Role.STUDENT,
            scope=RoleAssignment.Scope.INSTITUTION,
            institution__isnull=False,
        ).exists()

    def get_can_manage_role_assignments(self, user):
        return can_manage_role_assignments(user)

    def get_can_assign_platform_admin(self, user):
        return user.is_superuser

    def get_can_view_institution_structure(self, user):
        scope = read_scope(user)
        return scope["global"] or bool(scope["institutions"] or scope["faculties"] or scope["departments"])

    def get_can_manage_institution_structure(self, user):
        ids = manageable_institution_ids(user)
        return ids is None or bool(ids)

    def get_can_create_institution(self, user):
        return is_global_platform_admin(user)

    def get_can_view_audit_events(self, user):
        return can_view_audit_events(user)

    def get_can_access_assigned_courses(self, user):
        return active_role_assignments(user).filter(role=RoleAssignment.Role.LECTURER).exists()

    def get_can_manage_lecturer_assignments(self, user):
        ids = manageable_institution_ids(user)
        return ids is None or bool(ids)

class CurrentUserView(RetrieveAPIView):
    serializer_class = CurrentUserSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_object(self):
        return self.request.user


class AccountOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ["id", "email", "first_name", "last_name"]
        read_only_fields = fields


class AccountDirectoryView(ListAPIView):
    serializer_class = AccountOptionSerializer
    permission_classes = [permissions.IsAuthenticated, RoleAssignmentPermission]

    def get_queryset(self):
        return get_user_model().objects.filter(is_active=True).order_by("last_name", "first_name", "email")

class RoleAssignmentViewSet(viewsets.ModelViewSet):
    serializer_class = RoleAssignmentSerializer
    permission_classes = [RoleAssignmentPermission]
    def get_queryset(self):
        queryset = RoleAssignment.objects.select_related("user", "institution", "faculty", "department")
        return visible_role_assignments(queryset, self.request.user)

    @staticmethod
    def audit_state(assignment):
        institution_id = assignment.institution_id
        if institution_id is None and assignment.faculty_id:
            institution_id = assignment.faculty.institution_id
        if institution_id is None and assignment.department_id:
            institution_id = assignment.department.faculty.institution_id
        state = {
            "user_id": str(assignment.user_id), "role": assignment.role, "scope": assignment.scope,
            "institution_id": str(institution_id) if institution_id else None,
            "faculty_id": str(assignment.faculty_id) if assignment.faculty_id else None,
            "department_id": str(assignment.department_id) if assignment.department_id else None,
            "starts_at": assignment.starts_at.isoformat() if assignment.starts_at else None,
            "ends_at": assignment.ends_at.isoformat() if assignment.ends_at else None,
        }
        return institution_id, state

    @transaction.atomic
    def perform_create(self, serializer):
        assignment = serializer.save()
        institution_id, state = self.audit_state(assignment)
        record_audit_event(actor=self.request.user, action="role_assignment.created", entity=assignment, institution_id=institution_id, after_state=state)

    @transaction.atomic
    def perform_update(self, serializer):
        before_institution_id, before_state = self.audit_state(serializer.instance)
        assignment = serializer.save()
        institution_id, after_state = self.audit_state(assignment)
        record_audit_event(actor=self.request.user, action="role_assignment.updated", entity=assignment, institution_id=institution_id or before_institution_id, before_state=before_state, after_state=after_state)

    @transaction.atomic
    def perform_destroy(self, instance):
        institution_id, before_state = self.audit_state(instance)
        entity_id = instance.pk
        instance.delete()
        record_audit_event(actor=self.request.user, action="role_assignment.deleted", entity=instance, institution_id=institution_id, before_state=before_state, metadata={"deleted_entity_id": str(entity_id)})

