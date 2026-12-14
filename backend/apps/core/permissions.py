from rest_framework.permissions import BasePermission, SAFE_METHODS

from .access import can_manage_institution, can_manage_role_assignments, can_view_audit_events, is_global_platform_admin, manageable_institution_ids, read_scope


class InstitutionalStructurePermission(BasePermission):
    """Read within assigned organizational scope; write only within manager scope."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            scope = read_scope(user)
            return scope["global"] or bool(scope["institutions"] or scope["faculties"] or scope["departments"])
        if getattr(view, "resource_scope", None) == "institution" and view.action in {"create", "destroy"}:
            return is_global_platform_admin(user)
        if view.action == "destroy":
            return is_global_platform_admin(user)
        ids = manageable_institution_ids(user)
        return ids is None or bool(ids)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if view.action == "destroy":
            return is_global_platform_admin(request.user)
        institution_id = view.object_institution_id(obj)
        return institution_id is not None and can_manage_institution(request.user, institution_id)


class RoleAssignmentPermission(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and can_manage_role_assignments(request.user))


class LecturerAssignmentPermission(BasePermission):
    """Lecturers read their own assignments; institutional managers create and end them."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        ids = manageable_institution_ids(request.user)
        return ids is None or bool(ids)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            if obj.lecturer_id == request.user.pk:
                return True
            institution_id = obj.institution_id
            ids = manageable_institution_ids(request.user)
            return ids is None or institution_id in ids
        institution_id = obj.institution_id
        ids = manageable_institution_ids(request.user)
        return ids is None or institution_id in ids


class AuditEventPermission(BasePermission):
    """Audit history is visible to platform admins and institution-level academic managers."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and can_view_audit_events(request.user))

