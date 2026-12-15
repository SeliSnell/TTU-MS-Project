from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.http import FileResponse
from uuid import UUID
from rest_framework import status, viewsets
from rest_framework import permissions, serializers
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError as APIValidationError
from apps.core.access import active_role_assignments, institution_ids_for, is_global_platform_admin, manageable_institution_ids, read_scope, scoped_queryset
from apps.core.audit import record_audit_event
from apps.core.permissions import InstitutionalStructurePermission, LecturerAssignmentPermission
from apps.admissions.models import StudentProfile
from apps.identity.models import RoleAssignment
from .models import AcademicYear, CalendarEvent, CalendarTrack, Campus, ClassGroup, Course, CourseAnnouncement, CourseAssignment, CourseAssignmentSubmission, CourseOffering, CourseRegistration, CourseRegistrationHistory, CourseRegistrationItem, Department, DiscussionReply, DiscussionThread, Faculty, Institution, LearningMaterial, LearningSpace, LecturerAssignment, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, ProgrammeCurriculumVersion, RegistrationRule, Semester, StudentPeriodStanding, StudentProgrammeEnrolment, TimetableSession
from .serializers import AcademicYearSerializer, CalendarEventSerializer, CalendarTrackSerializer, CampusSerializer, ClassGroupSerializer, CourseAnnouncementSerializer, CourseAssignmentSerializer, CourseAssignmentSubmissionSerializer, CourseOfferingSerializer, CourseRegistrationSerializer, CourseSerializer, DepartmentSerializer, DiscussionThreadSerializer, EndStudentProgrammeEnrolmentSerializer, FacultySerializer, InstitutionSerializer, LearningMaterialSerializer, LearningSpaceSerializer, LecturerAssignmentSerializer, ProgrammeCohortSerializer, ProgrammeCurriculumCourseSerializer, ProgrammeCurriculumVersionSerializer, ProgrammeSerializer, RegistrationRuleSerializer, SemesterSerializer, StudentPeriodStandingSerializer, StudentProgrammeEnrolmentSerializer, TimetableSessionSerializer

class AdminWriteViewSet(viewsets.ModelViewSet):
    permission_classes = [InstitutionalStructurePermission]
    resource_scope = None

    def get_queryset(self):
        return scoped_queryset(super().get_queryset(), self.request.user, self.resource_scope)

    @staticmethod
    def object_institution_id(obj):
        if isinstance(obj, Institution):
            return obj.pk
        if isinstance(obj, (Campus, Faculty)):
            return obj.institution_id
        if isinstance(obj, Course):
            return obj.institution_id
        if isinstance(obj, CalendarTrack):
            return obj.institution_id
        if isinstance(obj, AcademicYear):
            return obj.calendar_track.institution_id
        if isinstance(obj, CalendarEvent):
            return obj.academic_year.calendar_track.institution_id
        if isinstance(obj, Department):
            return obj.faculty.institution_id
        if isinstance(obj, Programme):
            return obj.department.faculty.institution_id
        if isinstance(obj, ProgrammeCurriculumVersion):
            return obj.programme.department.faculty.institution_id
        if isinstance(obj, ProgrammeCohort):
            return obj.programme.department.faculty.institution_id
        if isinstance(obj, ProgrammeCurriculumCourse):
            return obj.curriculum_version.programme.department.faculty.institution_id
        if isinstance(obj, LearningSpace):
            return obj.institution_id
        if isinstance(obj, StudentProgrammeEnrolment):
            return obj.institution_id
        if isinstance(obj, StudentPeriodStanding):
            return obj.institution_id
        if isinstance(obj, Semester):
            return obj.academic_year.institution_id
        if isinstance(obj, CourseOffering):
            return obj.course.institution_id
        if isinstance(obj, ClassGroup):
            return obj.offering.course.institution_id
        if isinstance(obj, TimetableSession):
            return obj.institution_id
        if isinstance(obj, LecturerAssignment):
            return obj.institution_id
        if isinstance(obj, RegistrationRule):
            return obj.institution_id
        return None

def learning_space_participant_queryset(user):
    assignments = active_role_assignments(user)
    visible = Q(pk__in=[])
    if assignments.filter(role=RoleAssignment.Role.STUDENT).exists():
        visible |= Q(
            offering__student_registrations__registration__student=user,
            offering__student_registrations__registration__status=CourseRegistration.Status.APPROVED,
        )
    if assignments.filter(role=RoleAssignment.Role.LECTURER).exists():
        today = timezone.localdate()
        visible |= Q(offering__lecturer_assignments__lecturer=user) & (
            Q(offering__lecturer_assignments__starts_at__isnull=True)
            | Q(offering__lecturer_assignments__starts_at__lte=today)
        ) & (
            Q(offering__lecturer_assignments__ends_at__isnull=True)
            | Q(offering__lecturer_assignments__ends_at__gte=today)
        )
    return LearningSpace.objects.filter(status=LearningSpace.Status.ACTIVE).filter(visible).distinct()

def require_current_space_lecturer(user, space):
    if not active_role_assignments(user).filter(role=RoleAssignment.Role.LECTURER).exists():
        raise PermissionDenied("Only an assigned lecturer can publish course materials or announcements.")
    today = timezone.localdate()
    if not LecturerAssignment.objects.filter(offering=space.offering, lecturer=user).filter(
        Q(starts_at__isnull=True) | Q(starts_at__lte=today),
        Q(ends_at__isnull=True) | Q(ends_at__gte=today),
    ).exists():
        raise PermissionDenied("Only a lecturer with a current assignment to this course can publish course materials or announcements.")

class InstitutionViewSet(AdminWriteViewSet):
    queryset = Institution.objects.all()
    serializer_class = InstitutionSerializer
    resource_scope = "institution"
class CampusViewSet(AdminWriteViewSet):
    queryset = Campus.objects.select_related("institution")
    serializer_class = CampusSerializer
    resource_scope = "campus"
class CalendarTrackViewSet(AdminWriteViewSet):
    queryset = CalendarTrack.objects.select_related("institution")
    serializer_class = CalendarTrackSerializer
    resource_scope = "calendar_track"
class FacultyViewSet(AdminWriteViewSet):
    queryset = Faculty.objects.select_related("institution")
    serializer_class = FacultySerializer
    resource_scope = "faculty"
class DepartmentViewSet(AdminWriteViewSet):
    queryset = Department.objects.select_related("faculty", "faculty__institution")
    serializer_class = DepartmentSerializer
    resource_scope = "department"
class ProgrammeViewSet(AdminWriteViewSet):
    queryset = Programme.objects.select_related("department", "department__faculty")
    serializer_class = ProgrammeSerializer
    resource_scope = "programme"
class CourseViewSet(AdminWriteViewSet):
    queryset = Course.objects.select_related("institution")
    serializer_class = CourseSerializer
    resource_scope = "course"
    @transaction.atomic
    def perform_create(self, serializer):
        course = serializer.save()
        record_audit_event(actor=self.request.user, action="course.created", entity=course, institution_id=course.institution_id, after_state={"code": course.code, "title": course.title})
    @transaction.atomic
    def perform_update(self, serializer):
        course = serializer.instance
        before_state = {"code": course.code, "title": course.title, "is_active": course.is_active}
        has_published_curriculum = course.curriculum_entries.filter(
            curriculum_version__status__in=[ProgrammeCurriculumVersion.Status.PUBLISHED, ProgrammeCurriculumVersion.Status.RETIRED]
        ).exists()
        content_changes = set(serializer.validated_data) - {"is_active"}
        if has_published_curriculum and content_changes:
            raise PermissionDenied("This course is part of a published curriculum. Create a new catalogue course for content changes.")
        serializer.save()
        record_audit_event(actor=self.request.user, action="course.updated", entity=course, institution_id=course.institution_id, before_state=before_state, after_state={"code": course.code, "title": course.title, "is_active": course.is_active})
class ProgrammeCurriculumVersionViewSet(AdminWriteViewSet):
    queryset = ProgrammeCurriculumVersion.objects.select_related("programme", "programme__department", "programme__department__faculty")
    serializer_class = ProgrammeCurriculumVersionSerializer
    resource_scope = "curriculum_version"
    @transaction.atomic
    def perform_create(self, serializer):
        version = serializer.save()
        institution_id = version.programme.department.faculty.institution_id
        record_audit_event(actor=self.request.user, action="curriculum_version.created", entity=version, institution_id=institution_id, after_state={"programme_id": str(version.programme_id), "version": version.version, "status": version.status})
    def perform_update(self, serializer):
        if serializer.instance.status != ProgrammeCurriculumVersion.Status.DRAFT:
            raise PermissionDenied("Published or retired curriculum versions cannot be edited. Create a new version for changes.")
        serializer.save()
    @transaction.atomic
    def _transition(self, pk, target_status):
        version = self.get_object()
        before_state = {"status": version.status}
        try:
            version.transition_to(target_status)
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)
        record_audit_event(actor=self.request.user, action=f"curriculum_version.{target_status}", entity=version, institution_id=version.programme.department.faculty.institution_id, before_state=before_state, after_state={"status": version.status})
        return Response(self.get_serializer(version).data)
    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        return self._transition(pk, ProgrammeCurriculumVersion.Status.PUBLISHED)
    @action(detail=True, methods=["post"])
    def retire(self, request, pk=None):
        return self._transition(pk, ProgrammeCurriculumVersion.Status.RETIRED)
class ProgrammeCurriculumCourseViewSet(AdminWriteViewSet):
    queryset = ProgrammeCurriculumCourse.objects.select_related(
        "curriculum_version", "curriculum_version__programme", "curriculum_version__programme__department",
        "curriculum_version__programme__department__faculty", "course", "course__institution",
    )
    serializer_class = ProgrammeCurriculumCourseSerializer
    resource_scope = "curriculum_course"
    @transaction.atomic
    def perform_create(self, serializer):
        if serializer.validated_data["curriculum_version"].status != ProgrammeCurriculumVersion.Status.DRAFT:
            raise PermissionDenied("Only draft curriculum versions can be changed.")
        entry = serializer.save()
        record_audit_event(actor=self.request.user, action="curriculum_course.created", entity=entry, institution_id=entry.curriculum_version.programme.department.faculty.institution_id, after_state={"curriculum_version_id": str(entry.curriculum_version_id), "course_id": str(entry.course_id), "level": entry.recommended_level, "period": entry.recommended_period, "credits": str(entry.credits), "is_required": entry.is_required})
    @transaction.atomic
    def perform_update(self, serializer):
        version = serializer.instance.curriculum_version
        target_version = serializer.validated_data.get("curriculum_version", version)
        if version.status != ProgrammeCurriculumVersion.Status.DRAFT or target_version.status != ProgrammeCurriculumVersion.Status.DRAFT:
            raise PermissionDenied("Only draft curriculum versions can be changed.")
        entry = serializer.save()
        record_audit_event(actor=self.request.user, action="curriculum_course.updated", entity=entry, institution_id=entry.curriculum_version.programme.department.faculty.institution_id, after_state={"course_id": str(entry.course_id), "level": entry.recommended_level, "period": entry.recommended_period, "credits": str(entry.credits), "is_required": entry.is_required})
    def perform_destroy(self, instance):
        if instance.curriculum_version.status != ProgrammeCurriculumVersion.Status.DRAFT:
            raise PermissionDenied("Published or retired curriculum requirements cannot be removed.")
        super().perform_destroy(instance)
class AcademicYearViewSet(AdminWriteViewSet):
    queryset = AcademicYear.objects.select_related("calendar_track", "calendar_track__institution")
    serializer_class = AcademicYearSerializer
    resource_scope = "academic_year"
    @transaction.atomic
    def perform_create(self, serializer):
        year = serializer.save()
        record_audit_event(actor=self.request.user, action="academic_year.created", entity=year, institution_id=year.calendar_track.institution_id, after_state={"calendar_track_id": str(year.calendar_track_id), "name": year.name, "starts_on": year.starts_on.isoformat(), "ends_on": year.ends_on.isoformat(), "status": year.status})
    def perform_update(self, serializer):
        if serializer.instance.status != AcademicYear.Status.DRAFT:
            raise PermissionDenied("Published or closed academic years cannot be edited. Create a new year or use an approved amendment process.")
        serializer.save()
    @transaction.atomic
    def _transition(self, request, pk, target_status):
        year = self.get_object()
        before_state = {"status": year.status}
        try:
            year.transition_to(target_status)
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)
        record_audit_event(actor=request.user, action=f"academic_year.{target_status}", entity=year, institution_id=year.calendar_track.institution_id, before_state=before_state, after_state={"status": year.status})
        return Response(self.get_serializer(year).data)
    @action(detail=True, methods=["post"])
    @transaction.atomic
    def publish(self, request, pk=None):
        return self._transition(request, pk, AcademicYear.Status.PUBLISHED)
    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        return self._transition(request, pk, AcademicYear.Status.CLOSED)
class SemesterViewSet(AdminWriteViewSet):
    queryset = Semester.objects.select_related("academic_year", "academic_year__calendar_track")
    serializer_class = SemesterSerializer
    resource_scope = "semester"

class CourseOfferingViewSet(AdminWriteViewSet):
    queryset = CourseOffering.objects.select_related(
        "course", "semester", "semester__academic_year", "semester__academic_year__calendar_track", "programme",
        "curriculum_requirement", "curriculum_requirement__curriculum_version",
    ).prefetch_related("class_groups")
    serializer_class = CourseOfferingSerializer
    resource_scope = "course_offering"

    @transaction.atomic
    def perform_create(self, serializer):
        offering = serializer.save()
        record_audit_event(actor=self.request.user, action="course_offering.created", entity=offering,
            institution_id=offering.institution_id, after_state={"course_id": str(offering.course_id),
            "semester_id": str(offering.semester_id), "programme_id": str(offering.programme_id) if offering.programme_id else None,
            "offering_code": offering.offering_code, "status": offering.status})

    @transaction.atomic
    def perform_update(self, serializer):
        offering = serializer.instance
        if offering.status != CourseOffering.Status.PLANNED:
            raise PermissionDenied("Only planned course offerings can be edited. Close the offering to prevent further changes.")
        before = {"offering_code": offering.offering_code, "course_id": str(offering.course_id), "semester_id": str(offering.semester_id)}
        offering = serializer.save()
        record_audit_event(actor=self.request.user, action="course_offering.updated", entity=offering,
            institution_id=offering.institution_id, before_state=before,
            after_state={"offering_code": offering.offering_code, "course_id": str(offering.course_id), "semester_id": str(offering.semester_id)})

    @transaction.atomic
    def _transition(self, pk, target_status):
        offering = self.get_object()
        before = {"status": offering.status}
        try:
            offering.transition_to(target_status)
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)
        record_audit_event(actor=self.request.user, action=f"course_offering.{target_status}", entity=offering,
            institution_id=offering.institution_id, before_state=before, after_state={"status": offering.status})
        return Response(self.get_serializer(offering).data)

    @action(detail=True, methods=["post"])
    def open(self, request, pk=None):
        return self._transition(pk, CourseOffering.Status.OPEN)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        return self._transition(pk, CourseOffering.Status.CLOSED)

class LearningSpaceViewSet(AdminWriteViewSet):
    queryset = LearningSpace.objects.select_related(
        "offering", "offering__course", "offering__semester", "offering__semester__academic_year", "created_by",
    )
    serializer_class = LearningSpaceSerializer
    resource_scope = "learning_space"

    def get_queryset(self):
        queryset = super().get_queryset()
        assignments = active_role_assignments(self.request.user)
        institutional_roles = [RoleAssignment.Role.PLATFORM_ADMIN, RoleAssignment.Role.REGISTRAR,
            RoleAssignment.Role.ACADEMIC_AFFAIRS, RoleAssignment.Role.DEAN, RoleAssignment.Role.HOD]
        if is_global_platform_admin(self.request.user) or assignments.filter(role__in=institutional_roles).exists():
            return queryset

        visible = Q(pk__in=[])
        if assignments.filter(role=RoleAssignment.Role.STUDENT).exists():
            visible |= Q(
                offering__student_registrations__registration__student=self.request.user,
                offering__student_registrations__registration__status=CourseRegistration.Status.APPROVED,
            )
        if assignments.filter(role=RoleAssignment.Role.LECTURER).exists():
            today = timezone.localdate()
            visible |= Q(offering__lecturer_assignments__lecturer=self.request.user) & (
                Q(offering__lecturer_assignments__starts_at__isnull=True)
                | Q(offering__lecturer_assignments__starts_at__lte=today)
            ) & (
                Q(offering__lecturer_assignments__ends_at__isnull=True)
                | Q(offering__lecturer_assignments__ends_at__gte=today)
            )
        return queryset.filter(status=LearningSpace.Status.ACTIVE).filter(visible).distinct()

    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        space = self.get_object()
        assignments = active_role_assignments(request.user)
        institutional_roles = [RoleAssignment.Role.PLATFORM_ADMIN, RoleAssignment.Role.REGISTRAR,
            RoleAssignment.Role.ACADEMIC_AFFAIRS, RoleAssignment.Role.DEAN, RoleAssignment.Role.HOD]
        is_manager = is_global_platform_admin(request.user) or assignments.filter(role__in=institutional_roles).exists()
        is_assigned_lecturer = assignments.filter(role=RoleAssignment.Role.LECTURER).exists() and LecturerAssignment.objects.filter(
            offering=space.offering, lecturer=request.user,
        ).filter(Q(starts_at__isnull=True) | Q(starts_at__lte=timezone.localdate())).filter(
            Q(ends_at__isnull=True) | Q(ends_at__gte=timezone.localdate()),
        ).exists()
        is_registered_student = assignments.filter(role=RoleAssignment.Role.STUDENT).exists() and CourseRegistrationItem.objects.filter(
            offering=space.offering, registration__student=request.user,
            registration__status=CourseRegistration.Status.APPROVED,
        ).exists()
        if not (is_manager or is_assigned_lecturer or is_registered_student):
            raise PermissionDenied("Only institutionally authorized staff or a current course member can view this membership.")

        members = []
        if is_manager or is_assigned_lecturer:
            registrations = CourseRegistrationItem.objects.filter(
                offering=space.offering, registration__status=CourseRegistration.Status.APPROVED,
            ).select_related("registration", "registration__student")
            for item in registrations:
                student = item.registration.student
                members.append({"user_id": str(student.pk), "email": student.email,
                    "name": " ".join(part for part in [student.first_name, student.last_name] if part) or student.email,
                    "role": "student", "source": "approved_registration",
                    "source_id": str(item.registration_id),
                    "active_since": item.registration.submitted_at.isoformat() if item.registration.submitted_at else None})

            today = timezone.localdate()
            lecturer_assignments = LecturerAssignment.objects.filter(offering=space.offering).filter(
                Q(starts_at__isnull=True) | Q(starts_at__lte=today),
                Q(ends_at__isnull=True) | Q(ends_at__gte=today),
            ).select_related("lecturer")
            for assignment in lecturer_assignments:
                lecturer = assignment.lecturer
                members.append({"user_id": str(lecturer.pk), "email": lecturer.email,
                    "name": " ".join(part for part in [lecturer.first_name, lecturer.last_name] if part) or lecturer.email,
                    "role": "lecturer", "source": "active_lecturer_assignment",
                    "source_id": str(assignment.pk),
                    "active_since": assignment.starts_at.isoformat() if assignment.starts_at else assignment.created_at.isoformat()})
        elif is_registered_student:
            members.append({"user_id": str(request.user.pk), "email": request.user.email,
                "name": " ".join(part for part in [request.user.first_name, request.user.last_name] if part) or request.user.email,
                "role": "student", "source": "approved_registration",
                "source_id": str(CourseRegistrationItem.objects.get(
                    offering=space.offering, registration__student=request.user,
                    registration__status=CourseRegistration.Status.APPROVED,
                ).registration_id), "active_since": None})

        student_count = sum(1 for member in members if member["role"] == "student")
        lecturer_count = sum(1 for member in members if member["role"] == "lecturer")
        return Response({"space_id": str(space.pk), "synchronization_status": "in_sync",
            "synchronization_mode": "live", "checked_at": timezone.now().isoformat(),
            "student_count": student_count, "lecturer_count": lecturer_count, "members": members})

    @transaction.atomic
    def perform_create(self, serializer):
        space = serializer.save(created_by=self.request.user)
        record_audit_event(actor=self.request.user, action="learning_space.created", entity=space,
            institution_id=space.institution_id, after_state={"offering_id": str(space.offering_id),
            "offering_code": space.offering.offering_code, "title": space.title, "status": space.status})

    @transaction.atomic
    def perform_update(self, serializer):
        before = {"title": serializer.instance.title, "description": serializer.instance.description}
        space = serializer.save()
        record_audit_event(actor=self.request.user, action="learning_space.updated", entity=space,
            institution_id=space.institution_id, before_state=before,
            after_state={"title": space.title, "description": space.description, "status": space.status})

class LearningSpaceContentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset().filter(
            learning_space__in=learning_space_participant_queryset(self.request.user),
        )
        space_id = self.request.query_params.get("learning_space")
        if space_id:
            try:
                space_id = UUID(space_id)
            except ValueError:
                return queryset.none()
            queryset = queryset.filter(learning_space_id=space_id)
        return queryset

    @staticmethod
    def prevent_space_change(serializer):
        target_space = serializer.validated_data.get("learning_space", serializer.instance.learning_space)
        if target_space.pk != serializer.instance.learning_space_id:
            raise APIValidationError({"learning_space": "Course content cannot be moved to another learning space."})

class LearningMaterialViewSet(LearningSpaceContentViewSet):
    queryset = LearningMaterial.objects.select_related("learning_space", "created_by", "learning_space__offering__course")
    serializer_class = LearningMaterialSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        space = serializer.validated_data["learning_space"]
        require_current_space_lecturer(self.request.user, space)
        material = serializer.save(created_by=self.request.user)
        record_audit_event(actor=self.request.user, action="learning_material.created", entity=material,
            after_state={"learning_space_id": str(space.pk), "title": material.title,
                "has_external_url": bool(material.external_url)})

    @transaction.atomic
    def perform_update(self, serializer):
        self.prevent_space_change(serializer)
        require_current_space_lecturer(self.request.user, serializer.instance.learning_space)
        before = {"title": serializer.instance.title}
        material = serializer.save()
        record_audit_event(actor=self.request.user, action="learning_material.updated", entity=material,
            before_state=before, after_state={"title": material.title, "has_external_url": bool(material.external_url)})

class CourseAnnouncementViewSet(LearningSpaceContentViewSet):
    queryset = CourseAnnouncement.objects.select_related("learning_space", "created_by", "learning_space__offering__course")
    serializer_class = CourseAnnouncementSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        space = serializer.validated_data["learning_space"]
        require_current_space_lecturer(self.request.user, space)
        announcement = serializer.save(created_by=self.request.user)
        record_audit_event(actor=self.request.user, action="course_announcement.created", entity=announcement,
            after_state={"learning_space_id": str(space.pk), "title": announcement.title})

    @transaction.atomic
    def perform_update(self, serializer):
        self.prevent_space_change(serializer)
        require_current_space_lecturer(self.request.user, serializer.instance.learning_space)
        before = {"title": serializer.instance.title}
        announcement = serializer.save()
        record_audit_event(actor=self.request.user, action="course_announcement.updated", entity=announcement,
            before_state=before, after_state={"title": announcement.title})

class DiscussionThreadViewSet(LearningSpaceContentViewSet):
    queryset = DiscussionThread.objects.select_related("learning_space", "created_by").prefetch_related("replies", "replies__created_by")
    serializer_class = DiscussionThreadSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        space = serializer.validated_data["learning_space"]
        if not learning_space_participant_queryset(self.request.user).filter(pk=space.pk).exists():
            raise PermissionDenied("Only an approved student or currently assigned lecturer can start a discussion in this course space.")
        thread = serializer.save(created_by=self.request.user)
        record_audit_event(actor=self.request.user, action="discussion_thread.created", entity=thread,
            after_state={"learning_space_id": str(space.pk), "title": thread.title})

    @transaction.atomic
    def perform_update(self, serializer):
        self.prevent_space_change(serializer)
        if serializer.instance.created_by_id != self.request.user.pk:
            raise PermissionDenied("Only the discussion author can edit this topic.")
        before = {"title": serializer.instance.title}
        thread = serializer.save()
        record_audit_event(actor=self.request.user, action="discussion_thread.updated", entity=thread,
            before_state=before, after_state={"title": thread.title})

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def reply(self, request, pk=None):
        thread = self.get_object()
        body = request.data.get("body", "")
        if not isinstance(body, str) or not body.strip():
            raise APIValidationError({"body": "Reply text is required."})
        reply = DiscussionReply(thread=thread, body=body.strip(), created_by=request.user)
        try:
            reply.full_clean()
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise APIValidationError(detail) from error
        reply.save()
        getattr(thread, "_prefetched_objects_cache", {}).pop("replies", None)
        record_audit_event(actor=request.user, action="discussion_reply.created", entity=reply,
            after_state={"thread_id": str(thread.pk), "learning_space_id": str(thread.learning_space_id)})
        return Response(self.get_serializer(thread).data, status=status.HTTP_201_CREATED)

class CourseAssignmentViewSet(LearningSpaceContentViewSet):
    queryset = CourseAssignment.objects.select_related(
        "learning_space", "learning_space__offering", "learning_space__offering__course", "created_by",
    )
    serializer_class = CourseAssignmentSerializer
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        roles = active_role_assignments(user)
        visible = Q(pk__in=[])
        if roles.filter(role=RoleAssignment.Role.LECTURER).exists():
            today = timezone.localdate()
            assigned_spaces = LearningSpace.objects.filter(
                offering__lecturer_assignments__lecturer=user,
            ).filter(
                Q(offering__lecturer_assignments__starts_at__isnull=True)
                | Q(offering__lecturer_assignments__starts_at__lte=today),
                Q(offering__lecturer_assignments__ends_at__isnull=True)
                | Q(offering__lecturer_assignments__ends_at__gte=today),
            )
            visible |= Q(learning_space__in=assigned_spaces)
        if roles.filter(role=RoleAssignment.Role.STUDENT).exists():
            visible |= Q(
                learning_space__in=learning_space_participant_queryset(user),
                status=CourseAssignment.Status.PUBLISHED,
            )
        return queryset.filter(visible).distinct()

    @transaction.atomic
    def perform_create(self, serializer):
        space = serializer.validated_data["learning_space"]
        if not learning_space_participant_queryset(self.request.user).filter(pk=space.pk).exists():
            raise PermissionDenied("Only a current course member can configure an assignment in this learning space.")
        require_current_space_lecturer(self.request.user, space)
        assignment = serializer.save(created_by=self.request.user)
        record_audit_event(actor=self.request.user, action="course_assignment.created", entity=assignment,
            after_state={"learning_space_id": str(space.pk), "title": assignment.title,
                "status": assignment.status, "opens_at": assignment.opens_at.isoformat() if assignment.opens_at else None,
                "due_at": assignment.due_at.isoformat() if assignment.due_at else None,
                "allowed_formats": assignment.allowed_formats})

    @transaction.atomic
    def perform_update(self, serializer):
        assignment = serializer.instance
        target_space = serializer.validated_data.get("learning_space", assignment.learning_space)
        if target_space.pk != assignment.learning_space_id:
            raise APIValidationError({"learning_space": "An assignment cannot be moved to another learning space."})
        require_current_space_lecturer(self.request.user, assignment.learning_space)
        before_state = {"title": assignment.title, "status": assignment.status,
            "opens_at": assignment.opens_at.isoformat() if assignment.opens_at else None,
            "due_at": assignment.due_at.isoformat() if assignment.due_at else None,
            "allowed_formats": assignment.allowed_formats}
        assignment = serializer.save()
        record_audit_event(actor=self.request.user, action="course_assignment.updated", entity=assignment,
            before_state=before_state, after_state={"title": assignment.title, "status": assignment.status,
                "opens_at": assignment.opens_at.isoformat() if assignment.opens_at else None,
                "due_at": assignment.due_at.isoformat() if assignment.due_at else None,
                "allowed_formats": assignment.allowed_formats})

class CourseAssignmentSubmissionViewSet(viewsets.ModelViewSet):
    queryset = CourseAssignmentSubmission.objects.select_related(
        "assignment", "assignment__learning_space", "assignment__learning_space__offering__course", "student",
    )
    serializer_class = CourseAssignmentSubmissionSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        roles = active_role_assignments(user)
        visible = Q(pk__in=[])
        if roles.filter(role=RoleAssignment.Role.STUDENT).exists():
            enrolled_spaces = LearningSpace.objects.filter(
                status=LearningSpace.Status.ACTIVE,
                offering__student_registrations__registration__student=user,
                offering__student_registrations__registration__status=CourseRegistration.Status.APPROVED,
            )
            visible |= Q(student=user, assignment__learning_space__in=enrolled_spaces)
        if roles.filter(role=RoleAssignment.Role.LECTURER).exists():
            today = timezone.localdate()
            assigned_spaces = LearningSpace.objects.filter(
                status=LearningSpace.Status.ACTIVE,
                offering__lecturer_assignments__lecturer=user,
            ).filter(
                Q(offering__lecturer_assignments__starts_at__isnull=True)
                | Q(offering__lecturer_assignments__starts_at__lte=today),
                Q(offering__lecturer_assignments__ends_at__isnull=True)
                | Q(offering__lecturer_assignments__ends_at__gte=today),
            )
            visible |= Q(assignment__learning_space__in=assigned_spaces)
        queryset = self.queryset.filter(visible).distinct()
        assignment_id = self.request.query_params.get("assignment")
        if assignment_id:
            queryset = queryset.filter(assignment_id=assignment_id)
        learning_space_id = self.request.query_params.get("learning_space")
        if learning_space_id:
            queryset = queryset.filter(assignment__learning_space_id=learning_space_id)
        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        user = self.request.user
        if not active_role_assignments(user).filter(role=RoleAssignment.Role.STUDENT).exists():
            raise PermissionDenied("Only an active student can submit course assignment work.")
        assignment = CourseAssignment.objects.select_for_update().select_related("learning_space").get(
            pk=serializer.validated_data["assignment"].pk,
        )
        if assignment.status != CourseAssignment.Status.PUBLISHED:
            raise APIValidationError({"assignment": "Only published assignments accept submissions."})
        if assignment.learning_space.status != LearningSpace.Status.ACTIVE:
            raise APIValidationError({"assignment": "This course space is not active."})
        if not CourseRegistrationItem.objects.filter(
            offering=assignment.learning_space.offering,
            registration__student=user,
            registration__status=CourseRegistration.Status.APPROVED,
        ).exists():
            raise PermissionDenied("An approved course registration is required to submit this assignment.")
        now = timezone.now()
        if assignment.opens_at and now < assignment.opens_at:
            raise APIValidationError({"assignment": "This assignment is not open for submissions yet."})
        if assignment.due_at and now > assignment.due_at:
            raise APIValidationError({"assignment": "The submission deadline has passed."})
        submission = serializer.save(student=user)
        record_audit_event(actor=user, action="course_assignment_submission.created", entity=submission,
            after_state={"assignment_id": str(assignment.pk), "submission_number": submission.submission_number,
                "size_bytes": submission.size_bytes, "sha256": submission.sha256,
                "submitted_at": submission.submitted_at.isoformat()})

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        submission = self.get_object()
        try:
            file_handle = submission.file.open("rb")
        except (FileNotFoundError, OSError, ValueError) as error:
            raise NotFound("The stored submission is unavailable.") from error
        record_audit_event(actor=request.user, action="course_assignment_submission.downloaded", entity=submission,
            metadata={"assignment_id": str(submission.assignment_id),
                "student_id": str(submission.student_id), "submission_number": submission.submission_number})
        response = FileResponse(file_handle, as_attachment=True, filename=submission.original_filename,
            content_type=submission.mime_type)
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Security-Policy"] = "default-src 'none'; sandbox"
        return response

class TimetableSessionViewSet(AdminWriteViewSet):
    queryset = TimetableSession.objects.select_related(
        "offering", "offering__course", "offering__semester", "offering__semester__academic_year",
        "class_group",
    )
    serializer_class = TimetableSessionSerializer
    resource_scope = "timetable_session"

    def get_queryset(self):
        user = self.request.user
        if is_global_platform_admin(user):
            return self.queryset.all()
        assignments = active_role_assignments(user)
        visible = Q(pk__in=[])
        can_view = False

        if assignments.filter(role=RoleAssignment.Role.STUDENT).exists():
            visible |= Q(
                offering__student_registrations__registration__student=user,
                offering__student_registrations__registration__status=CourseRegistration.Status.APPROVED,
            )
            can_view = True

        if assignments.filter(role=RoleAssignment.Role.LECTURER).exists():
            today = timezone.localdate()
            assigned_offerings = LecturerAssignment.objects.filter(lecturer=user).filter(
                Q(starts_at__isnull=True) | Q(starts_at__lte=today),
                Q(ends_at__isnull=True) | Q(ends_at__gte=today),
            ).values_list("offering_id", flat=True)
            visible |= Q(offering_id__in=assigned_offerings)
            can_view = True

        institution_ids = assignments.filter(
            role__in=[RoleAssignment.Role.REGISTRAR, RoleAssignment.Role.ACADEMIC_AFFAIRS],
            scope=RoleAssignment.Scope.INSTITUTION,
            institution__isnull=False,
        ).values_list("institution_id", flat=True)
        if institution_ids.exists():
            visible |= Q(offering__course__institution_id__in=institution_ids)
            can_view = True

        faculty_ids = assignments.filter(
            role=RoleAssignment.Role.DEAN, scope=RoleAssignment.Scope.FACULTY, faculty__isnull=False,
        ).values_list("faculty_id", flat=True)
        if faculty_ids.exists():
            visible |= Q(offering__programme__department__faculty_id__in=faculty_ids) | Q(
                offering__student_registrations__registration__status=CourseRegistration.Status.APPROVED,
                offering__student_registrations__registration__enrolment__cohort__programme__department__faculty_id__in=faculty_ids,
            )
            can_view = True

        department_ids = assignments.filter(
            role=RoleAssignment.Role.HOD, scope=RoleAssignment.Scope.DEPARTMENT, department__isnull=False,
        ).values_list("department_id", flat=True)
        if department_ids.exists():
            visible |= Q(offering__programme__department_id__in=department_ids) | Q(
                offering__student_registrations__registration__status=CourseRegistration.Status.APPROVED,
                offering__student_registrations__registration__enrolment__cohort__programme__department_id__in=department_ids,
            )
            can_view = True

        if not can_view:
            return self.queryset.none()
        return self.queryset.filter(visible).distinct()

    @staticmethod
    def session_state(session):
        return {
            "offering_id": str(session.offering_id),
            "class_group_id": str(session.class_group_id) if session.class_group_id else None,
            "activity_type": session.activity_type,
            "day_of_week": session.day_of_week,
            "starts_at": session.starts_at.isoformat() if session.starts_at else None,
            "ends_at": session.ends_at.isoformat() if session.ends_at else None,
            "venue": session.venue,
            "is_cancelled": session.is_cancelled,
        }

    @transaction.atomic
    def perform_create(self, serializer):
        session = serializer.save()
        record_audit_event(
            actor=self.request.user, action="timetable_session.created", entity=session,
            institution_id=session.institution_id, after_state=self.session_state(session),
        )

    @transaction.atomic
    def perform_update(self, serializer):
        session = serializer.instance
        before_state = self.session_state(session)
        session = serializer.save()
        record_audit_event(
            actor=self.request.user, action="timetable_session.updated", entity=session,
            institution_id=session.institution_id, before_state=before_state,
            after_state=self.session_state(session),
        )

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def cancel(self, request, pk=None):
        session = self.get_object()
        if session.is_cancelled:
            return Response(self.get_serializer(session).data)
        before_state = self.session_state(session)
        session.is_cancelled = True
        session.save(update_fields=["is_cancelled"])
        record_audit_event(
            actor=request.user, action="timetable_session.cancelled", entity=session,
            institution_id=session.institution_id, before_state=before_state,
            after_state=self.session_state(session),
        )
        return Response(self.get_serializer(session).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def restore(self, request, pk=None):
        session = self.get_object()
        if not session.is_cancelled:
            return Response(self.get_serializer(session).data)
        before_state = self.session_state(session)
        session.is_cancelled = False
        try:
            session.full_clean()
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)
        session.save(update_fields=["is_cancelled"])
        record_audit_event(
            actor=request.user, action="timetable_session.restored", entity=session,
            institution_id=session.institution_id, before_state=before_state,
            after_state=self.session_state(session),
        )
        return Response(self.get_serializer(session).data)

    def perform_destroy(self, instance):
        raise PermissionDenied("Timetable sessions are retained for history. Cancel the session instead.")

class ClassGroupViewSet(AdminWriteViewSet):
    queryset = ClassGroup.objects.select_related("offering", "offering__course", "offering__semester")
    serializer_class = ClassGroupSerializer
    resource_scope = "class_group"

    @transaction.atomic
    def perform_create(self, serializer):
        offering = serializer.validated_data["offering"]
        if offering.status != CourseOffering.Status.PLANNED:
            raise PermissionDenied("Class groups can only be added while the course offering is planned.")
        group = serializer.save()
        record_audit_event(actor=self.request.user, action="class_group.created", entity=group,
            institution_id=group.institution_id, after_state={"offering_id": str(offering.pk), "code": group.code,
            "name": group.name, "capacity": group.capacity, "is_available": group.is_available})

    @transaction.atomic
    def perform_update(self, serializer):
        group = serializer.instance
        if group.offering.status != CourseOffering.Status.PLANNED:
            raise PermissionDenied("Class group details are locked after the offering opens. Use the availability action to pause a group.")
        before = {"code": group.code, "name": group.name, "capacity": group.capacity, "is_available": group.is_available}
        group = serializer.save()
        record_audit_event(actor=self.request.user, action="class_group.updated", entity=group,
            institution_id=group.institution_id, before_state=before,
            after_state={"code": group.code, "name": group.name, "capacity": group.capacity, "is_available": group.is_available})

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def availability(self, request, pk=None):
        group = self.get_object()
        if group.offering.status != CourseOffering.Status.OPEN:
            return Response({"detail": "Group availability can only be changed while its offering is open."}, status=status.HTTP_400_BAD_REQUEST)
        value = request.data.get("is_available")
        if not isinstance(value, bool):
            return Response({"is_available": "Provide true or false."}, status=status.HTTP_400_BAD_REQUEST)
        before = {"is_available": group.is_available}
        group.is_available = value
        group.save(update_fields=["is_available"])
        record_audit_event(actor=request.user, action="class_group.availability_changed", entity=group,
            institution_id=group.institution_id, before_state=before, after_state={"is_available": group.is_available})
        return Response(self.get_serializer(group).data)

class LecturerAssignmentViewSet(viewsets.ModelViewSet):
    queryset = LecturerAssignment.objects.select_related(
        "offering", "offering__course", "offering__semester", "offering__semester__academic_year",
        "lecturer",
    )
    serializer_class = LecturerAssignmentSerializer
    permission_classes = [LecturerAssignmentPermission]

    def get_queryset(self):
        return scoped_queryset(super().get_queryset(), self.request.user, "lecturer_assignment")

    @transaction.atomic
    def perform_create(self, serializer):
        assignment = serializer.save()
        record_audit_event(
            actor=self.request.user,
            action="lecturer_assignment.created",
            entity=assignment,
            institution_id=assignment.institution_id,
            after_state={
                "offering_id": str(assignment.offering_id),
                "lecturer_id": str(assignment.lecturer_id),
                "is_primary": assignment.is_primary,
                "starts_at": assignment.starts_at.isoformat() if assignment.starts_at else None,
                "ends_at": assignment.ends_at.isoformat() if assignment.ends_at else None,
            },
        )

    @transaction.atomic
    def perform_update(self, serializer):
        before = serializer.instance
        before_state = {
            "is_primary": before.is_primary,
            "starts_at": before.starts_at.isoformat() if before.starts_at else None,
            "ends_at": before.ends_at.isoformat() if before.ends_at else None,
        }
        assignment = serializer.save()
        record_audit_event(
            actor=self.request.user,
            action="lecturer_assignment.updated",
            entity=assignment,
            institution_id=assignment.institution_id,
            before_state=before_state,
            after_state={
                "is_primary": assignment.is_primary,
                "starts_at": assignment.starts_at.isoformat() if assignment.starts_at else None,
                "ends_at": assignment.ends_at.isoformat() if assignment.ends_at else None,
            },
        )
class RegistrationRuleViewSet(AdminWriteViewSet):
    queryset = RegistrationRule.objects.select_related(
        "institution", "programme", "programme__department", "programme__department__faculty",
        "semester", "semester__academic_year", "semester__academic_year__calendar_track",
    )
    serializer_class = RegistrationRuleSerializer
    resource_scope = "registration_rule"

    @transaction.atomic
    def perform_create(self, serializer):
        rule = serializer.save()
        record_audit_event(
            actor=self.request.user,
            action="registration_rule.created",
            entity=rule,
            institution_id=rule.institution_id,
            after_state={
                "name": rule.name,
                "programme_id": str(rule.programme_id) if rule.programme_id else None,
                "semester_id": str(rule.semester_id) if rule.semester_id else None,
                "opens_on": rule.opens_on.isoformat() if rule.opens_on else None,
                "closes_on": rule.closes_on.isoformat() if rule.closes_on else None,
                "maximum_credits": str(rule.maximum_credits),
                "require_prerequisites": rule.require_prerequisites,
                "require_prior_passes": rule.require_prior_passes,
                "require_financial_clearance": rule.require_financial_clearance,
                "approval_mode": rule.approval_mode,
                "is_active": rule.is_active,
            },
        )

    @transaction.atomic
    def perform_update(self, serializer):
        before = serializer.instance
        before_state = {
            "name": before.name,
            "opens_on": before.opens_on.isoformat() if before.opens_on else None,
            "closes_on": before.closes_on.isoformat() if before.closes_on else None,
            "maximum_credits": str(before.maximum_credits),
            "require_prerequisites": before.require_prerequisites,
            "require_prior_passes": before.require_prior_passes,
            "require_financial_clearance": before.require_financial_clearance,
            "approval_mode": before.approval_mode,
            "is_active": before.is_active,
        }
        rule = serializer.save()
        record_audit_event(
            actor=self.request.user,
            action="registration_rule.updated",
            entity=rule,
            institution_id=rule.institution_id,
            before_state=before_state,
            after_state={
                "name": rule.name,
                "opens_on": rule.opens_on.isoformat() if rule.opens_on else None,
                "closes_on": rule.closes_on.isoformat() if rule.closes_on else None,
                "maximum_credits": str(rule.maximum_credits),
                "require_prerequisites": rule.require_prerequisites,
                "require_prior_passes": rule.require_prior_passes,
                "require_financial_clearance": rule.require_financial_clearance,
                "approval_mode": rule.approval_mode,
                "is_active": rule.is_active,
            },
        )


class StudentRegistrationEligibilityView(APIView):
    """Self-only, non-persistent preview of course registration eligibility."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        offering_ids = request.data.get("offering_ids")
        if not isinstance(offering_ids, list) or not offering_ids or len(offering_ids) > 30:
            raise APIValidationError({"offering_ids": "Select between 1 and 30 course offerings."})
        try:
            offering_ids = [UUID(str(value)) for value in offering_ids]
        except (TypeError, ValueError, AttributeError) as error:
            raise APIValidationError({"offering_ids": "Every selected offering must have a valid identifier."}) from error
        if len(set(map(str, offering_ids))) != len(offering_ids):
            raise APIValidationError({"offering_ids": "A course offering can only be selected once."})

        student_roles = active_role_assignments(request.user).filter(
            role=RoleAssignment.Role.STUDENT,
            scope=RoleAssignment.Scope.INSTITUTION,
            institution__isnull=False,
        )
        institution_ids = set(student_roles.values_list("institution_id", flat=True))
        if not institution_ids:
            raise PermissionDenied("An active student role is required to check registration eligibility.")

        offerings = list(CourseOffering.objects.filter(
            pk__in=offering_ids,
            course__institution_id__in=institution_ids,
        ).select_related(
            "course", "semester", "semester__academic_year", "programme",
            "semester__academic_year__calendar_track",
        ).prefetch_related("class_groups"))
        by_id = {str(offering.pk): offering for offering in offerings}
        if len(by_id) != len(offering_ids):
            raise APIValidationError({"offering_ids": "One or more selected offerings are unavailable in your student institution scope."})
        course_periods = [(str(by_id[str(item)].course_id), str(by_id[str(item)].semester_id)) for item in offering_ids]
        if len(set(course_periods)) != len(course_periods):
            raise APIValidationError({"offering_ids": "Select a course only once per semester, even if it has multiple class offerings."})

        today = timezone.localdate()
        results = []
        total_credits = 0
        applicable_limits = []
        for offering_id in map(str, offering_ids):
            offering = by_id[offering_id]
            semester = offering.semester
            institution_id = offering.course.institution_id
            checks = []

            def add(code, state, message):
                checks.append({"code": code, "status": state, "message": message})

            profile = StudentProfile.objects.filter(
                user=request.user, institution_id=institution_id,
                status=StudentProfile.Status.ACTIVE,
            ).first()
            if profile is None:
                add("student_status", "blocked", "No active student profile exists for this institution.")
                enrolment = None
            else:
                enrolments = list(StudentProgrammeEnrolment.objects.filter(
                    student=request.user,
                    cohort__programme__department__faculty__institution_id=institution_id,
                    status=StudentProgrammeEnrolment.Status.ACTIVE,
                    effective_from__lte=semester.ends_on,
                ).filter(Q(effective_to__isnull=True) | Q(effective_to__gte=semester.starts_on)).select_related(
                    "cohort", "cohort__programme", "cohort__curriculum_version",
                ))
                if offering.programme_id:
                    enrolments = [item for item in enrolments if item.cohort.programme_id == offering.programme_id]
                if len(enrolments) == 1:
                    enrolment = enrolments[0]
                    add("student_status", "pass", "Active student profile and programme enrolment found for this period.")
                elif not enrolments:
                    enrolment = None
                    add("student_status", "blocked", "An active programme enrolment matching this course and period is required.")
                else:
                    enrolment = None
                    add("student_status", "blocked", "More than one active programme enrolment matches; contact the registrar to resolve the record.")

            if offering.status != CourseOffering.Status.OPEN:
                add("availability", "blocked", "This course offering is not open for registration.")
            elif not offering.course.is_active or semester.academic_year.status != AcademicYear.Status.PUBLISHED:
                add("availability", "blocked", "The course or academic year is not currently available for registration.")
            elif offering.class_groups.exists() and not offering.class_groups.filter(is_available=True).exists():
                add("availability", "blocked", "No class group is currently available for this course offering.")
            else:
                add("availability", "pass", "The course offering is open and has an available class group or does not require group selection.")

            if today > semester.ends_on:
                add("registration_window", "blocked", "This semester has ended.")
            elif semester.registration_opens_on and today < semester.registration_opens_on:
                add("registration_window", "blocked", f"The semester registration window opens on {semester.registration_opens_on}.")
            elif semester.registration_closes_on and today > semester.registration_closes_on:
                add("registration_window", "blocked", f"The semester registration window closed on {semester.registration_closes_on}.")
            else:
                add("registration_window", "pass", "The semester registration window is open or has no configured date boundary.")

            rule = None
            if enrolment:
                candidates = list(RegistrationRule.objects.filter(
                    institution_id=institution_id,
                    is_active=True,
                ).filter(Q(programme__isnull=True) | Q(programme_id=enrolment.cohort.programme_id)
                ).filter(Q(semester__isnull=True) | Q(semester_id=semester.pk)))
                candidates.sort(key=lambda item: (bool(item.semester_id), bool(item.programme_id)), reverse=True)
                if candidates and len(candidates) > 1 and (candidates[0].semester_id, candidates[0].programme_id) == (candidates[1].semester_id, candidates[1].programme_id):
                    add("policy", "blocked", "Multiple active registration rules have the same scope. Ask an administrator to resolve the configuration.")
                elif candidates:
                    rule = candidates[0]
                else:
                    add("policy", "blocked", "No active registration rule applies to this programme and semester.")

            credits = None
            curriculum_item = None
            if enrolment:
                curriculum_item = enrolment.cohort.curriculum_version.curriculum_courses.filter(course_id=offering.course_id).first()
                if curriculum_item is None:
                    add("curriculum", "blocked", "This course is not part of the student's cohort curriculum.")
                else:
                    credits = curriculum_item.credits
                    total_credits += credits
                    add("curriculum", "pass", "This course is included in the student's cohort curriculum.")
            if rule:
                applicable_limits.append(rule.maximum_credits)
                if rule.opens_on and today < rule.opens_on:
                    add("rule_window", "blocked", f"This registration rule opens on {rule.opens_on}.")
                elif rule.closes_on and today > rule.closes_on:
                    add("rule_window", "blocked", f"This registration rule closed on {rule.closes_on}.")
                else:
                    add("rule_window", "pass", "The applicable rule's date window is open or has no configured date boundary.")
                approval_state = "pass" if rule.approval_mode == RegistrationRule.ApprovalMode.AUTOMATIC else "pending"
                add("approval", approval_state, "Eligible requests are configured for automatic approval." if approval_state == "pass" else f"If otherwise eligible, this request requires {rule.get_approval_mode_display().lower()}.")
                add("prerequisites", "pending" if rule.require_prerequisites else "not_required", "Prerequisite relationships are not configured yet." if rule.require_prerequisites else "Prerequisite checking is not required by this rule.")
                add("prior_passes", "pending" if rule.require_prior_passes else "not_required", "Official result history is not available yet." if rule.require_prior_passes else "Prior-pass checking is not required by this rule.")
                add("financial_clearance", "pending" if rule.require_financial_clearance else "not_required", "Financial clearance records are not available yet." if rule.require_financial_clearance else "Financial clearance is not required by this rule.")
            else:
                add("approval", "pending", "Approval path cannot be determined until an active rule is configured.")
                add("prerequisites", "pending", "Prerequisite policy cannot be determined until an active rule is configured.")
                add("prior_passes", "pending", "Prior-pass policy cannot be determined until an active rule is configured.")
                add("financial_clearance", "pending", "Clearance policy cannot be determined until an active rule is configured.")

            results.append({
                "offering_id": offering_id,
                "semester_id": str(semester.pk),
                "course_code": offering.course.code,
                "course_title": offering.course.title,
                "semester": semester.name,
                "academic_year": semester.academic_year.name,
                "credits": str(credits) if credits is not None else None,
                "rule_name": rule.name if rule else None,
                "registration_rule_id": str(rule.pk) if rule else None,
                "approval_mode": rule.approval_mode if rule else None,
                "checks": checks,
            })

        limit = min(applicable_limits) if applicable_limits else None
        credit_state = "pass" if limit is not None and total_credits <= limit else "blocked" if limit is not None else "pending"
        credit_message = f"Selected courses total {total_credits} credits against a {limit} credit limit." if limit is not None else "A credit limit cannot be confirmed until an active registration rule applies."
        summary = {"total_credits": str(total_credits), "maximum_credits": str(limit) if limit is not None else None, "status": credit_state, "message": credit_message}
        statuses = [check["status"] for row in results for check in row["checks"]] + [credit_state]
        overall = "blocked" if "blocked" in statuses else "needs_review" if "pending" in statuses else "eligible"
        unresolved = any(check["status"] == "pending" and check["code"] != "approval" for row in results for check in row["checks"])
        can_submit = "blocked" not in statuses and not unresolved and credit_state == "pass"
        return Response({"status": overall, "can_submit": can_submit, "checked_on": today, "credit_summary": summary, "results": results})


def registration_approver_can_review(user, registration):
    assignments = active_role_assignments(user)
    institution_id = registration.institution_id
    department = registration.enrolment.cohort.programme.department
    if registration.approval_mode == RegistrationRule.ApprovalMode.REGISTRAR:
        return assignments.filter(role=RoleAssignment.Role.REGISTRAR, scope=RoleAssignment.Scope.INSTITUTION, institution_id=institution_id).exists()
    if registration.approval_mode == RegistrationRule.ApprovalMode.DEAN:
        return assignments.filter(role=RoleAssignment.Role.DEAN, scope=RoleAssignment.Scope.FACULTY, faculty_id=department.faculty_id).exists()
    if registration.approval_mode == RegistrationRule.ApprovalMode.HOD:
        return assignments.filter(role=RoleAssignment.Role.HOD, scope=RoleAssignment.Scope.DEPARTMENT, department_id=department.pk).exists()
    return False


def registration_queryset():
    return CourseRegistration.objects.select_related(
        "student", "enrolment", "enrolment__cohort", "enrolment__cohort__programme",
        "enrolment__cohort__programme__department", "enrolment__cohort__programme__department__faculty",
        "semester", "semester__academic_year", "registration_rule", "reviewed_by",
    ).prefetch_related("items__offering__course", "history__actor")


class StudentCourseRegistrationView(APIView):
    """Student-owned course registration submissions and status history."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        has_student_role = active_role_assignments(request.user).filter(
            role=RoleAssignment.Role.STUDENT, scope=RoleAssignment.Scope.INSTITUTION,
            institution__isnull=False,
        ).exists()
        if not has_student_role:
            raise PermissionDenied("An active student role is required to view course registrations.")
        rows = registration_queryset().filter(student=request.user)
        return Response(CourseRegistrationSerializer(rows, many=True).data)

    @transaction.atomic
    def post(self, request):
        preview = StudentRegistrationEligibilityView().post(request)
        if not preview.data.get("can_submit"):
            raise APIValidationError({"detail": "Resolve blocked or unverified eligibility checks before submitting.", "eligibility": preview.data})

        results = preview.data["results"]
        semester_ids = {row["semester_id"] for row in results}
        rule_ids = {row["registration_rule_id"] for row in results}
        approval_modes = {row["approval_mode"] for row in results}
        if len(semester_ids) != 1:
            raise APIValidationError({"offering_ids": "Submit courses for one semester at a time."})
        if len(rule_ids) != 1 or None in rule_ids:
            raise APIValidationError({"offering_ids": "All selected courses must use one applicable registration rule."})
        if len(approval_modes) != 1 or None in approval_modes:
            raise APIValidationError({"offering_ids": "All selected courses must use one approval path."})

        selected_ids = [UUID(row["offering_id"]) for row in results]
        offerings = list(CourseOffering.objects.filter(pk__in=selected_ids).select_related("semester", "course"))
        if len(offerings) != len(selected_ids):
            raise APIValidationError({"offering_ids": "A selected course offering is no longer available."})
        first = offerings[0]
        institution_id = first.course.institution_id
        programme_ids = {item.programme_id for item in offerings if item.programme_id}
        if len({item.course.institution_id for item in offerings}) != 1 or len({str(item.semester_id) for item in offerings}) != 1 or len(programme_ids) > 1:
            raise APIValidationError({"offering_ids": "Select offerings from one institution, semester and programme."})

        enrolments = StudentProgrammeEnrolment.objects.filter(
            student=request.user, status=StudentProgrammeEnrolment.Status.ACTIVE,
            cohort__programme__department__faculty__institution_id=institution_id,
            effective_from__lte=first.semester.ends_on,
        ).filter(Q(effective_to__isnull=True) | Q(effective_to__gte=first.semester.starts_on))
        if programme_ids:
            enrolments = enrolments.filter(cohort__programme_id=next(iter(programme_ids)))
        enrolments = list(enrolments.select_related("cohort", "cohort__programme"))
        if len(enrolments) != 1:
            raise APIValidationError({"detail": "A single active programme enrolment must match the selected courses."})
        rule = RegistrationRule.objects.get(pk=next(iter(rule_ids)))
        mode = next(iter(approval_modes))
        policy_snapshot = {
            "rule_id": str(rule.pk),
            "name": rule.name,
            "programme_id": str(rule.programme_id) if rule.programme_id else None,
            "semester_id": str(rule.semester_id) if rule.semester_id else None,
            "opens_on": rule.opens_on.isoformat() if rule.opens_on else None,
            "closes_on": rule.closes_on.isoformat() if rule.closes_on else None,
            "maximum_credits": str(rule.maximum_credits),
            "require_prerequisites": rule.require_prerequisites,
            "require_prior_passes": rule.require_prior_passes,
            "require_financial_clearance": rule.require_financial_clearance,
            "approval_mode": rule.approval_mode,
        }

        registration, created = CourseRegistration.objects.select_for_update().get_or_create(
            student=request.user,
            semester=first.semester,
            defaults={
                "enrolment": enrolments[0],
                "registration_rule": rule,
                "approval_mode": mode,
                "policy_snapshot": policy_snapshot,
                "status": CourseRegistration.Status.PENDING,
                "submitted_at": timezone.now(),
            },
        )
        previous_status = "" if created else registration.status
        if registration and registration.status in {CourseRegistration.Status.PENDING, CourseRegistration.Status.APPROVED}:
            if not created:
                raise APIValidationError({"detail": "A course registration for this semester is already awaiting a decision or has been approved."})
        if not created:
            registration.enrolment = enrolments[0]
            registration.registration_rule = rule
            registration.approval_mode = mode
            registration.policy_snapshot = policy_snapshot
            registration.status = CourseRegistration.Status.PENDING
            registration.submitted_at = timezone.now()
            registration.reviewed_by = None
            registration.reviewed_at = None
            registration.review_message = ""
            registration.full_clean()
            registration.save()
            registration.items.all().delete()
        registration.full_clean()
        if created:
            registration.save()

        for offering in offerings:
            item = CourseRegistrationItem(registration=registration, offering=offering)
            item.full_clean()
            item.save()
        CourseRegistrationHistory.objects.create(
            registration=registration, actor=request.user,
            event_type=CourseRegistrationHistory.EventType.RESUBMITTED if previous_status else CourseRegistrationHistory.EventType.SUBMITTED,
            from_status=previous_status,
            to_status=CourseRegistration.Status.PENDING,
            details={"offerings": [{"id": str(item.pk), "offering_code": item.offering_code, "course_code": item.course.code, "course_title": item.course.title} for item in offerings], "policy_snapshot": policy_snapshot},
        )

        if mode == RegistrationRule.ApprovalMode.AUTOMATIC:
            registration.status = CourseRegistration.Status.APPROVED
            registration.reviewed_at = timezone.now()
            registration.save(update_fields=["status", "reviewed_at", "updated_at"])
            CourseRegistrationHistory.objects.create(
                registration=registration, actor=request.user,
                event_type=CourseRegistrationHistory.EventType.AUTO_APPROVED,
                from_status=CourseRegistration.Status.PENDING,
                to_status=CourseRegistration.Status.APPROVED,
                message="Automatically approved by the applicable registration rule.",
            )
        record_audit_event(
            actor=request.user,
            action="course_registration.submitted",
            entity=registration,
            institution_id=institution_id,
            before_state={"status": previous_status} if previous_status else None,
            after_state={"status": registration.status, "semester_id": str(registration.semester_id), "offering_ids": [str(item.pk) for item in offerings]},
        )
        return Response(CourseRegistrationSerializer(registration_queryset().get(pk=registration.pk)).data, status=status.HTTP_201_CREATED)


class RegistrationApprovalQueueView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        pending = registration_queryset().filter(status=CourseRegistration.Status.PENDING)
        reviewable = [registration for registration in pending if registration_approver_can_review(request.user, registration)]
        if not reviewable and not active_role_assignments(request.user).filter(role__in=[RoleAssignment.Role.REGISTRAR, RoleAssignment.Role.DEAN, RoleAssignment.Role.HOD]).exists():
            raise PermissionDenied("An active HOD, Dean or Registrar role is required to access registration approvals.")
        return Response(CourseRegistrationSerializer(reviewable, many=True).data)


class CourseClassListView(APIView):
    """Read-only class lists derived from approved registrations, scoped to the caller."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        assignments = active_role_assignments(user)
        today = timezone.localdate()
        scope = read_scope(user)
        registration_filter = Q(pk__in=[])
        allowed = False

        if assignments.filter(role=RoleAssignment.Role.STUDENT).exists():
            registration_filter |= Q(student=user)
            allowed = True

        lecturer_offerings = LecturerAssignment.objects.filter(
            lecturer=user,
        ).filter(
            Q(starts_at__isnull=True) | Q(starts_at__lte=today),
            Q(ends_at__isnull=True) | Q(ends_at__gte=today),
        ).values_list("offering_id", flat=True)
        if assignments.filter(role=RoleAssignment.Role.LECTURER).exists():
            registration_filter |= Q(items__offering_id__in=lecturer_offerings)
            allowed = True

        if is_global_platform_admin(user):
            registration_filter = Q()
            allowed = True
        else:
            institution_roles = assignments.filter(
                role__in=[RoleAssignment.Role.REGISTRAR, RoleAssignment.Role.ACADEMIC_AFFAIRS],
                scope=RoleAssignment.Scope.INSTITUTION,
            ).values_list("institution_id", flat=True)
            institution_ids = set(institution_roles)
            if institution_ids:
                registration_filter |= Q(enrolment__cohort__programme__department__faculty__institution_id__in=institution_ids)
                allowed = True
            if scope["faculty_scopes"]:
                registration_filter |= Q(enrolment__cohort__programme__department__faculty_id__in=scope["faculty_scopes"])
                allowed = True
            if scope["departments"]:
                registration_filter |= Q(enrolment__cohort__programme__department_id__in=scope["departments"])
                allowed = True

        if not allowed:
            raise PermissionDenied("An active student, lecturer or academic role is required to view class lists.")

        registrations = CourseRegistration.objects.filter(
            registration_filter, status=CourseRegistration.Status.APPROVED,
        ).select_related(
            "student", "enrolment__cohort__programme", "semester__academic_year",
        ).prefetch_related("items__offering__course").distinct()

        offerings = {}
        for registration in registrations:
            for item in registration.items.all():
                offering = item.offering
                row = offerings.setdefault(str(offering.pk), {
                    "offering_id": str(offering.pk),
                    "offering_code": offering.offering_code,
                    "course_code": offering.course.code,
                    "course_title": offering.course.title,
                    "semester_name": registration.semester.name,
                    "academic_year_name": registration.semester.academic_year.name,
                    "enrollment_count": 0,
                    "students": [],
                })
                row["enrollment_count"] += 1
                row["students"].append({
                    "student_id": str(registration.student_id),
                    "student_name": registration.student.get_full_name() or registration.student.email,
                    "student_email": registration.student.email,
                    "programme_name": registration.enrolment.cohort.programme.name,
                })
        return Response(sorted(offerings.values(), key=lambda row: (row["academic_year_name"], row["semester_name"], row["course_code"])))


class CourseRegistrationDecisionView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, registration_id, decision):
        try:
            registration = CourseRegistration.objects.select_for_update().select_related(
                "enrolment", "enrolment__cohort__programme__department__faculty",
            ).get(pk=registration_id, status=CourseRegistration.Status.PENDING)
        except CourseRegistration.DoesNotExist as error:
            raise NotFound("This pending registration could not be found.") from error
        if not registration_approver_can_review(request.user, registration):
            raise NotFound("This pending registration could not be found.")
        message = str(request.data.get("message", "")).strip()
        if decision == "reject" and not message:
            raise APIValidationError({"message": "Explain what the student needs to correct before returning this registration."})
        if decision not in {"approve", "reject"}:
            raise NotFound("Unknown registration decision.")

        before_status = registration.status
        next_status = CourseRegistration.Status.APPROVED if decision == "approve" else CourseRegistration.Status.REJECTED
        registration.status = next_status
        registration.reviewed_by = request.user
        registration.reviewed_at = timezone.now()
        registration.review_message = message
        registration.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_message", "updated_at"])
        CourseRegistrationHistory.objects.create(
            registration=registration,
            actor=request.user,
            event_type=CourseRegistrationHistory.EventType.APPROVED if decision == "approve" else CourseRegistrationHistory.EventType.REJECTED,
            from_status=before_status,
            to_status=next_status,
            message=message,
        )
        record_audit_event(
            actor=request.user,
            action=f"course_registration.{decision}d" if decision == "approve" else "course_registration.changes_requested",
            entity=registration,
            institution_id=registration.institution_id,
            before_state={"status": before_status},
            after_state={"status": next_status, "review_message": message},
        )
        return Response(CourseRegistrationSerializer(registration_queryset().get(pk=registration.pk)).data)


class LecturerAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ["id", "email", "first_name", "last_name"]


class LecturerAccountListView(ListAPIView):
    serializer_class = LecturerAccountSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        institution_ids = institution_ids_for(self.request.user)
        return get_user_model().objects.filter(
            Q(role_assignments__institution_id__in=institution_ids)
            | Q(role_assignments__faculty__institution_id__in=institution_ids)
            | Q(role_assignments__department__faculty__institution_id__in=institution_ids),
            role_assignments__role=RoleAssignment.Role.LECTURER,
            is_active=True,
        ).distinct().order_by("last_name", "first_name", "email")

class CalendarEventViewSet(AdminWriteViewSet):
    queryset = CalendarEvent.objects.select_related("academic_year", "academic_year__calendar_track", "semester")
    serializer_class = CalendarEventSerializer
    resource_scope = "calendar_event"
    @transaction.atomic
    def perform_create(self, serializer):
        event = serializer.save()
        record_audit_event(actor=self.request.user, action="calendar_event.created", entity=event, institution_id=event.academic_year.calendar_track.institution_id, after_state={"academic_year_id": str(event.academic_year_id), "semester_id": str(event.semester_id) if event.semester_id else None, "title": event.title, "starts_on": event.starts_on.isoformat(), "ends_on": event.ends_on.isoformat()})
    def perform_update(self, serializer):
        if serializer.instance.is_published:
            raise PermissionDenied("Published calendar events cannot be edited. Create a new event or use an approved amendment process.")
        serializer.save()
    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        event = self.get_object()
        event.full_clean()
        before_state = {"is_published": event.is_published}
        event.is_published = True
        event.save(update_fields=["is_published"])
        record_audit_event(actor=request.user, action="calendar_event.published", entity=event, institution_id=event.academic_year.calendar_track.institution_id, before_state=before_state, after_state={"is_published": event.is_published})
        return Response(self.get_serializer(event).data)
class ProgrammeCohortViewSet(AdminWriteViewSet):
    queryset = ProgrammeCohort.objects.select_related(
        "programme", "programme__department", "programme__department__faculty",
        "curriculum_version", "entry_semester", "entry_semester__academic_year",
    )
    serializer_class = ProgrammeCohortSerializer
    resource_scope = "programme_cohort"
    @transaction.atomic
    def perform_create(self, serializer):
        cohort = serializer.save()
        record_audit_event(actor=self.request.user, action="cohort.created", entity=cohort, institution_id=cohort.programme.department.faculty.institution_id, after_state={"programme_id": str(cohort.programme_id), "curriculum_version_id": str(cohort.curriculum_version_id), "entry_semester_id": str(cohort.entry_semester_id), "label": cohort.label, "status": cohort.status})
    def perform_update(self, serializer):
        if serializer.instance.status != ProgrammeCohort.Status.PLANNED:
            raise PermissionDenied("Open or closed cohorts cannot be edited.")
        serializer.save()
    @transaction.atomic
    def _transition(self, pk, target_status):
        cohort = self.get_object()
        before_state = {"status": cohort.status}
        try:
            cohort.transition_to(target_status)
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)
        record_audit_event(actor=self.request.user, action=f"cohort.{target_status}", entity=cohort, institution_id=cohort.programme.department.faculty.institution_id, before_state=before_state, after_state={"status": cohort.status})
        return Response(self.get_serializer(cohort).data)
    @action(detail=True, methods=["post"])
    def open(self, request, pk=None):
        return self._transition(pk, ProgrammeCohort.Status.OPEN)
    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        return self._transition(pk, ProgrammeCohort.Status.CLOSED)

class StudentProgrammeEnrolmentViewSet(AdminWriteViewSet):
    queryset = StudentProgrammeEnrolment.objects.select_related(
        "student", "cohort", "cohort__programme", "cohort__programme__department",
        "cohort__programme__department__faculty", "cohort__entry_semester", "start_semester", "end_semester", "created_by",
    )
    serializer_class = StudentProgrammeEnrolmentSerializer
    resource_scope = "student_enrolment"
    @transaction.atomic
    def perform_create(self, serializer):
        enrolment = serializer.save(created_by=self.request.user)
        record_audit_event(actor=self.request.user, action="student_enrolment.created", entity=enrolment, institution_id=enrolment.institution_id, after_state={"student_id": str(enrolment.student_id), "cohort_id": str(enrolment.cohort_id), "start_semester_id": str(enrolment.start_semester_id), "effective_from": enrolment.effective_from.isoformat(), "status": enrolment.status})
    def perform_update(self, serializer):
        raise PermissionDenied("Enrolment history is immutable. Use the end action and create a new record for a later enrolment.")
    @action(detail=True, methods=["post"])
    @transaction.atomic
    def end(self, request, pk=None):
        enrolment = self.get_object()
        before_state = {"status": enrolment.status, "effective_to": enrolment.effective_to.isoformat() if enrolment.effective_to else None}
        serializer = EndStudentProgrammeEnrolmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        try:
            enrolment.end_enrolment(
                status=values["status"], effective_to=values["effective_to"],
                end_semester=values.get("end_semester"), reason=values.get("end_reason", ""),
            )
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            return Response(detail, status=status.HTTP_400_BAD_REQUEST)
        record_audit_event(actor=request.user, action=f"student_enrolment.{enrolment.status}", entity=enrolment, institution_id=enrolment.institution_id, before_state=before_state, after_state={"status": enrolment.status, "effective_to": enrolment.effective_to.isoformat(), "end_semester_id": str(enrolment.end_semester_id) if enrolment.end_semester_id else None, "end_reason": enrolment.end_reason})
        return Response(self.get_serializer(enrolment).data)

class StudentPeriodStandingViewSet(AdminWriteViewSet):
    queryset = StudentPeriodStanding.objects.select_related(
        "enrolment", "enrolment__student", "enrolment__cohort", "enrolment__cohort__programme",
        "enrolment__cohort__programme__department", "enrolment__cohort__programme__department__faculty",
        "semester", "recorded_by",
    )
    serializer_class = StudentPeriodStandingSerializer
    resource_scope = "period_standing"
    @transaction.atomic
    def perform_create(self, serializer):
        standing = serializer.save(recorded_by=self.request.user)
        record_audit_event(actor=self.request.user, action="period_standing.recorded", entity=standing, institution_id=standing.institution_id, after_state={"enrolment_id": str(standing.enrolment_id), "semester_id": str(standing.semester_id), "level": standing.level, "standing": standing.standing})
    def perform_update(self, serializer):
        raise PermissionDenied("Period standing records are immutable after recording. An authorized correction workflow will be added with audit support.")

