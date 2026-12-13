from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from apps.core.access import scoped_queryset
from apps.core.audit import record_audit_event
from apps.core.permissions import InstitutionalStructurePermission
from .models import AcademicYear, CalendarEvent, CalendarTrack, Campus, ClassGroup, Course, CourseOffering, Department, Faculty, Institution, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, ProgrammeCurriculumVersion, Semester, StudentPeriodStanding, StudentProgrammeEnrolment
from .serializers import AcademicYearSerializer, CalendarEventSerializer, CalendarTrackSerializer, CampusSerializer, ClassGroupSerializer, CourseOfferingSerializer, CourseSerializer, DepartmentSerializer, EndStudentProgrammeEnrolmentSerializer, FacultySerializer, InstitutionSerializer, ProgrammeCohortSerializer, ProgrammeCurriculumCourseSerializer, ProgrammeCurriculumVersionSerializer, ProgrammeSerializer, SemesterSerializer, StudentPeriodStandingSerializer, StudentProgrammeEnrolmentSerializer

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
        return None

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

