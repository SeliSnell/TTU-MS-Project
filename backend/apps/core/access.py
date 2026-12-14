from django.db.models import Q
from django.utils import timezone

from apps.identity.models import RoleAssignment

MANAGEMENT_ROLES = {
    RoleAssignment.Role.PLATFORM_ADMIN,
    RoleAssignment.Role.REGISTRAR,
    RoleAssignment.Role.ACADEMIC_AFFAIRS,
}
AUDIT_VIEW_ROLES = {
    RoleAssignment.Role.PLATFORM_ADMIN,
    RoleAssignment.Role.REGISTRAR,
    RoleAssignment.Role.ACADEMIC_AFFAIRS,
}


def active_role_assignments(user):
    today = timezone.localdate()
    return RoleAssignment.objects.filter(user=user).filter(
        Q(starts_at__isnull=True) | Q(starts_at__lte=today),
        Q(ends_at__isnull=True) | Q(ends_at__gte=today),
    )


def is_global_platform_admin(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return active_role_assignments(user).filter(
        role=RoleAssignment.Role.PLATFORM_ADMIN,
        scope=RoleAssignment.Scope.INSTITUTION,
        institution__isnull=True,
    ).exists()


def institution_ids_for(user, roles=None):
    assignments = active_role_assignments(user)
    if roles:
        assignments = assignments.filter(role__in=roles)
    direct = assignments.exclude(institution_id=None).values_list("institution_id", flat=True)
    from_faculties = assignments.exclude(faculty_id=None).values_list("faculty__institution_id", flat=True)
    from_departments = assignments.exclude(department_id=None).values_list("department__faculty__institution_id", flat=True)
    return set(direct) | set(from_faculties) | set(from_departments)


def faculty_ids_for(user, roles=None):
    assignments = active_role_assignments(user)
    if roles:
        assignments = assignments.filter(role__in=roles)
    direct = assignments.exclude(faculty_id=None).values_list("faculty_id", flat=True)
    from_departments = assignments.exclude(department_id=None).values_list("department__faculty_id", flat=True)
    return set(direct) | set(from_departments)


def department_ids_for(user, roles=None):
    assignments = active_role_assignments(user)
    if roles:
        assignments = assignments.filter(role__in=roles)
    return set(assignments.exclude(department_id=None).values_list("department_id", flat=True))


def institution_wide_ids_for(user):
    assignments = active_role_assignments(user).filter(scope=RoleAssignment.Scope.INSTITUTION)
    return set(assignments.exclude(institution_id=None).values_list("institution_id", flat=True))


def assigned_faculty_scope_ids_for(user):
    assignments = active_role_assignments(user).filter(scope=RoleAssignment.Scope.FACULTY)
    return set(assignments.exclude(faculty_id=None).values_list("faculty_id", flat=True))


def manageable_institution_ids(user):
    if is_global_platform_admin(user):
        return None
    assignments = active_role_assignments(user).filter(
        role__in=MANAGEMENT_ROLES,
        scope=RoleAssignment.Scope.INSTITUTION,
        institution__isnull=False,
    )
    return set(assignments.values_list("institution_id", flat=True))


def can_manage_institution(user, institution_id):
    ids = manageable_institution_ids(user)
    return ids is None or institution_id in ids


def can_manage_role_assignments(user):
    return is_global_platform_admin(user) or active_role_assignments(user).filter(
        role=RoleAssignment.Role.PLATFORM_ADMIN,
        scope=RoleAssignment.Scope.INSTITUTION,
    ).exists()


def can_view_audit_events(user):
    if is_global_platform_admin(user):
        return True
    return active_role_assignments(user).filter(
        role__in=AUDIT_VIEW_ROLES,
        scope=RoleAssignment.Scope.INSTITUTION,
    ).exists()


def read_scope(user):
    return {
        "institutions": institution_ids_for(user),
        "institution_wide": institution_wide_ids_for(user),
        "faculties": faculty_ids_for(user),
        "faculty_scopes": assigned_faculty_scope_ids_for(user),
        "departments": department_ids_for(user),
        "global": is_global_platform_admin(user),
    }


def scope_queryset(queryset, user, resource):
    scope = read_scope(user)
    if scope["global"]:
        return queryset
    institutions = scope["institutions"]
    faculties = scope["faculties"]
    departments = scope["departments"]
    if resource == "institution":
        return queryset.filter(pk__in=institutions)
    if resource in {"campus", "calendar_track"}:
        return queryset.filter(institution_id__in=institutions)
    if resource == "academic_year":
        return queryset.filter(calendar_track__institution_id__in=institutions)
    if resource == "calendar_event":
        return queryset.filter(academic_year__calendar_track__institution_id__in=institutions)
    if resource == "curriculum_version":
        return queryset.filter(programme__department__faculty__institution_id__in=institutions)
    if resource == "programme_cohort":
        return queryset.filter(programme__department__faculty__institution_id__in=institutions)
    if resource == "course":
        return queryset.filter(institution_id__in=institutions)
    if resource == "curriculum_course":
        return queryset.filter(curriculum_version__programme__department__faculty__institution_id__in=institutions)
    if resource in {"student_enrolment", "period_standing"}:
        manager_ids = manageable_institution_ids(user)
        if manager_ids is None:
            return queryset
        relation = "cohort__programme__department__faculty__institution_id" if resource == "student_enrolment" else "enrolment__cohort__programme__department__faculty__institution_id"
        student_relation = "student_id" if resource == "student_enrolment" else "enrolment__student_id"
        if manager_ids:
            return queryset.filter(**{f"{relation}__in": manager_ids})
        scoped_units = Q()
        if scope["faculty_scopes"]:
            faculty_path = "cohort__programme__department__faculty_id" if resource == "student_enrolment" else "enrolment__cohort__programme__department__faculty_id"
            scoped_units |= Q(**{f"{faculty_path}__in": scope["faculty_scopes"]})
        if departments:
            department_path = "cohort__programme__department_id" if resource == "student_enrolment" else "enrolment__cohort__programme__department_id"
            scoped_units |= Q(**{f"{department_path}__in": departments})
        if scoped_units:
            return queryset.filter(scoped_units | Q(**{student_relation: user.pk})).distinct()
        return queryset.filter(**{student_relation: user.pk})
    if resource == "faculty":
        return queryset.filter(Q(institution_id__in=scope["institution_wide"]) | Q(pk__in=faculties)).distinct()
    if resource == "department":
        return queryset.filter(Q(faculty__institution_id__in=scope["institution_wide"]) | Q(faculty_id__in=scope["faculty_scopes"]) | Q(pk__in=departments)).distinct()
    if resource == "programme":
        return queryset.filter(Q(department__faculty__institution_id__in=scope["institution_wide"]) | Q(department__faculty_id__in=scope["faculty_scopes"]) | Q(department_id__in=departments)).distinct()
    if resource == "semester":
        return queryset.filter(academic_year__calendar_track__institution_id__in=institutions)
    if resource == "course_offering":
        return queryset.filter(course__institution_id__in=institutions)
    if resource == "learning_space":
        manager_ids = manageable_institution_ids(user)
        if manager_ids is None:
            return queryset
        if manager_ids:
            scoped_units = Q(offering__course__institution_id__in=manager_ids)
        else:
            scoped_units = Q(pk__in=[])
        if scope["faculty_scopes"]:
            scoped_units |= Q(offering__programme__department__faculty_id__in=scope["faculty_scopes"])
            scoped_units |= Q(offering__student_registrations__registration__status="approved",
                offering__student_registrations__registration__enrolment__cohort__programme__department__faculty_id__in=scope["faculty_scopes"])
        if departments:
            scoped_units |= Q(offering__programme__department_id__in=departments)
            scoped_units |= Q(offering__student_registrations__registration__status="approved",
                offering__student_registrations__registration__enrolment__cohort__programme__department_id__in=departments)
        assignments = active_role_assignments(user)
        if assignments.filter(role=RoleAssignment.Role.STUDENT).exists():
            scoped_units |= Q(offering__student_registrations__registration__student=user,
                offering__student_registrations__registration__status="approved")
        if assignments.filter(role=RoleAssignment.Role.LECTURER).exists():
            today = timezone.localdate()
            scoped_units |= Q(offering__lecturer_assignments__lecturer=user) & (
                Q(offering__lecturer_assignments__starts_at__isnull=True)
                | Q(offering__lecturer_assignments__starts_at__lte=today)
            ) & (
                Q(offering__lecturer_assignments__ends_at__isnull=True)
                | Q(offering__lecturer_assignments__ends_at__gte=today)
            )
        return queryset.filter(scoped_units).distinct()
    if resource == "class_group":
        return queryset.filter(offering__course__institution_id__in=institutions)
    if resource == "lecturer_assignment":
        manager_ids = manageable_institution_ids(user)
        if manager_ids is None:
            return queryset
        if manager_ids:
            institution_scope = Q(offering__course__institution_id__in=manager_ids)
        else:
            institution_scope = Q(pk__in=[])
        department_scope = Q()
        if departments:
            department_scope = Q(offering__programme__department_id__in=departments)
        if department_scope:
            institution_scope |= department_scope
        lecturer_scope = Q(lecturer_id=user.pk)
        if institution_scope.children:
            return queryset.filter(institution_scope | lecturer_scope).distinct()
        return queryset.filter(lecturer_scope).distinct()
    if resource == "registration_rule":
        return queryset.filter(institution_id__in=institutions)
    return queryset.none()


def scoped_queryset(queryset, user, resource):
    return scope_queryset(queryset, user, resource)


def manageable_queryset(queryset, user, relation_path="institution_id"):
    ids = manageable_institution_ids(user)
    if ids is None:
        return queryset
    if not ids:
        return queryset.none()
    return queryset.filter(**{f"{relation_path}__in": ids})


def visible_role_assignments(queryset, user):
    if is_global_platform_admin(user):
        return queryset
    scope = read_scope(user)
    return queryset.filter(
        Q(institution_id__in=scope["institutions"])
        | Q(faculty__institution_id__in=scope["institutions"])
        | Q(department__faculty__institution_id__in=scope["institutions"])
        | Q(faculty_id__in=scope["faculties"])
        | Q(department__faculty_id__in=scope["faculties"])
        | Q(department_id__in=scope["departments"])
    ).distinct()

