from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.admissions.models import StudentIdentifierRule, StudentProfile
from apps.identity.models import RoleAssignment, User
from apps.core.models import AuditEvent
from .models import AcademicYear, CalendarEvent, CalendarTrack, ClassGroup, Course, CourseOffering, CourseRegistration, CourseRegistrationHistory, Department, Faculty, Institution, LecturerAssignment, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, ProgrammeCurriculumVersion, RegistrationRule, Semester, StudentPeriodStanding, StudentProgrammeEnrolment


class InstitutionalScopePermissionTests(APITestCase):
    def setUp(self):
        self.ttu = Institution.objects.create(name="Demo Technical University", code="DEMO")
        self.other = Institution.objects.create(name="Other University", code="OTHER")
        self.ttu_track = CalendarTrack.objects.create(institution=self.ttu, name="Main calendar", code="MAIN")
        self.other_track = CalendarTrack.objects.create(institution=self.other, name="Main calendar", code="MAIN")
        self.ttu_faculty = Faculty.objects.create(institution=self.ttu, name="Applied Science", code="AS")
        self.ttu_other_faculty = Faculty.objects.create(institution=self.ttu, name="Business", code="BUS")
        self.other_faculty = Faculty.objects.create(institution=self.other, name="Business", code="BUS")
        self.ttu_department = Department.objects.create(faculty=self.ttu_faculty, name="Computing", code="COMP")
        self.ttu_other_department = Department.objects.create(faculty=self.ttu_faculty, name="Engineering", code="ENG")
        self.other_ttu_department = Department.objects.create(faculty=self.ttu_other_faculty, name="Accounting", code="ACC")
        self.other_department = Department.objects.create(faculty=self.other_faculty, name="Accounting", code="ACC")
        self.ttu_programme = Programme.objects.create(department=self.ttu_department, name="HND Computing", code="HND-COMP", award_type="hnd")
        self.ttu_other_programme = Programme.objects.create(department=self.ttu_other_department, name="HND Engineering", code="HND-ENG", award_type="hnd")
        self.other_programme = Programme.objects.create(department=self.other_department, name="BTech Accounting", code="BTECH-ACC", award_type="btech")
        self.year = AcademicYear.objects.create(calendar_track=self.ttu_track, name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31))

        self.registrar = self.make_user("registrar@example.test")
        self.assign(self.registrar, RoleAssignment.Role.REGISTRAR, RoleAssignment.Scope.INSTITUTION, institution=self.ttu)
        self.dean = self.make_user("dean@example.test")
        self.assign(self.dean, RoleAssignment.Role.DEAN, RoleAssignment.Scope.FACULTY, faculty=self.ttu_faculty)
        self.hod = self.make_user("hod@example.test")
        self.assign(self.hod, RoleAssignment.Role.HOD, RoleAssignment.Scope.DEPARTMENT, department=self.ttu_department)
        self.student = self.make_user("student@example.test")
        self.assign(self.student, RoleAssignment.Role.STUDENT, RoleAssignment.Scope.INSTITUTION, institution=self.ttu)
        self.unassigned = self.make_user("unassigned@example.test")
        self.technical_staff = self.make_user("technical-staff@example.test", is_staff=True)

    @staticmethod
    def make_user(email, **kwargs):
        return User.objects.create_user(email=email, password="NotARealPassword-123", **kwargs)

    @staticmethod
    def assign(user, role, scope, **kwargs):
        return RoleAssignment.objects.create(user=user, role=role, scope=scope, **kwargs)

    def authenticate_as(self, user):
        self.client.force_authenticate(user=user)

    def create_open_cohort(self, label="2026 intake"):
        self.year.transition_to(AcademicYear.Status.PUBLISHED)
        semester = Semester.objects.create(academic_year=self.year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        course = Course.objects.create(institution=self.ttu, code=f"COMP{len(label)}01", title="Illustrative Computing Course")
        version = ProgrammeCurriculumVersion.objects.create(programme=self.ttu_programme, version="2026.1", name="Illustrative curriculum", effective_from=date(2026, 9, 1))
        ProgrammeCurriculumCourse.objects.create(curriculum_version=version, course=course, recommended_level=1, recommended_period=1, credits="3.00")
        version.transition_to(ProgrammeCurriculumVersion.Status.PUBLISHED)
        cohort = ProgrammeCohort.objects.create(programme=self.ttu_programme, curriculum_version=version, entry_semester=semester, label=label)
        cohort.transition_to(ProgrammeCohort.Status.OPEN)
        return cohort, semester

    def test_registrar_reads_only_assigned_institution(self):
        self.authenticate_as(self.registrar)
        response = self.client.get(reverse("institution-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data["results"]], [str(self.ttu.id)])

        response = self.client.get(reverse("faculty-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(self.ttu_faculty.id), str(self.ttu_other_faculty.id)})

        response = self.client.get(reverse("calendar-track-list"))
        self.assertEqual([item["id"] for item in response.data["results"]], [str(self.ttu_track.id)])
        response = self.client.get(reverse("academic-year-list"))
        self.assertEqual([item["id"] for item in response.data["results"]], [str(self.year.id)])

    def test_registrar_can_write_inside_scope_but_not_outside_it(self):
        self.authenticate_as(self.registrar)
        response = self.client.post(reverse("institution-list"), {"name": "Unauthorized Institution", "code": "NOPE"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.post(reverse("faculty-list"), {"institution": str(self.ttu.id), "name": "Engineering", "code": "ENG"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        response = self.client.post(reverse("faculty-list"), {"institution": str(self.other.id), "name": "Health", "code": "HLTH"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.delete(reverse("faculty-detail", args=[self.ttu_faculty.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_dean_can_read_assigned_faculty_but_cannot_write(self):
        self.authenticate_as(self.dean)
        response = self.client.get(reverse("faculty-list"))
        self.assertEqual([item["id"] for item in response.data["results"]], [str(self.ttu_faculty.id)])
        response = self.client.get(reverse("department-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(self.ttu_department.id), str(self.ttu_other_department.id)})

        response = self.client.get(reverse("programme-list"))
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(self.ttu_programme.id), str(self.ttu_other_programme.id)})
        response = self.client.post(reverse("department-list"), {"faculty": str(self.ttu_faculty.id), "name": "New Department", "code": "NEW"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hod_is_limited_to_assigned_department(self):
        self.authenticate_as(self.hod)
        response = self.client.get(reverse("department-list"))
        self.assertEqual([item["id"] for item in response.data["results"]], [str(self.ttu_department.id)])
        response = self.client.get(reverse("programme-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data["results"]], [str(self.ttu_programme.id)])
        response = self.client.get(reverse("programme-detail", args=[self.other_programme.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_student_can_read_structure_for_assigned_institution_but_cannot_write(self):
        self.authenticate_as(self.student)
        response = self.client.get(reverse("programme-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(self.ttu_programme.id), str(self.ttu_other_programme.id)})
        response = self.client.post(reverse("programme-list"), {"department": str(self.ttu_department.id), "name": "Unauthorized", "code": "NOPE", "award_type": "hnd"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unassigned_and_unauthenticated_users_cannot_read_structure(self):
        self.authenticate_as(self.unassigned)
        response = self.client.get(reverse("institution-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(user=None)
        response = self.client.get(reverse("institution-list"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_django_staff_flag_alone_does_not_grant_institutional_access(self):
        self.authenticate_as(self.technical_staff)
        response = self.client.get(reverse("faculty-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.get(reverse("role-assignment-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_registrar_cannot_assign_roles(self):
        self.authenticate_as(self.registrar)
        response = self.client.get(reverse("role-assignment-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_platform_admin_can_assign_roles_within_scope_but_not_admin_role(self):
        platform_admin = self.make_user("platform@example.test")
        self.assign(platform_admin, RoleAssignment.Role.PLATFORM_ADMIN, RoleAssignment.Scope.INSTITUTION, institution=self.ttu)
        self.authenticate_as(platform_admin)
        payload = {"user": str(self.unassigned.id), "role": "registrar", "scope": "institution", "institution": str(self.ttu.id)}
        response = self.client.post(reverse("role-assignment-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(AuditEvent.objects.filter(action="role_assignment.created", actor=platform_admin).exists())

        payload["role"] = "platform_admin"
        response = self.client.post(reverse("role-assignment-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registrar_can_create_track_and_academic_year_only_in_assigned_institution(self):
        self.authenticate_as(self.registrar)
        response = self.client.post(reverse("calendar-track-list"), {"institution": str(self.ttu.id), "name": "Weekend calendar", "code": "WKND"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        track_id = response.data["id"]
        response = self.client.post(reverse("calendar-track-list"), {"institution": str(self.other.id), "name": "Other calendar", "code": "OTHER"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(reverse("academic-year-list"), {"calendar_track": track_id, "name": "2027/28", "starts_on": "2027-09-01", "ends_on": "2028-08-31"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], AcademicYear.Status.DRAFT)
        response = self.client.post(reverse("academic-year-list"), {"calendar_track": str(self.other_track.id), "name": "2027/28", "starts_on": "2027-09-01", "ends_on": "2028-08-31"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_academic_year_lifecycle_and_current_flag_are_derived(self):
        self.authenticate_as(self.registrar)
        publish_url = reverse("academic-year-publish", args=[self.year.id])
        close_url = reverse("academic-year-close", args=[self.year.id])
        response = self.client.post(publish_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], AcademicYear.Status.PUBLISHED)
        self.assertTrue(response.data["is_current"])

        response = self.client.patch(reverse("academic-year-detail", args=[self.year.id]), {"starts_on": "2026-08-01"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        response = self.client.post(close_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], AcademicYear.Status.CLOSED)
        self.assertFalse(response.data["is_current"])
        response = self.client.post(publish_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_calendar_events_must_fit_their_academic_year_and_semester(self):
        self.authenticate_as(self.registrar)
        semester = Semester.objects.create(academic_year=self.year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15), registration_opens_on=date(2026, 8, 15), registration_closes_on=date(2026, 9, 20))
        payload = {"academic_year": str(self.year.id), "semester": str(semester.id), "title": "Examination period", "event_type": "examination", "starts_on": "2027-01-10", "ends_on": "2027-01-15"}
        response = self.client.post(reverse("calendar-event-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        event = CalendarEvent.objects.get(id=response.data["id"])
        response = self.client.post(reverse("calendar-event-publish", args=[event.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.patch(reverse("calendar-event-detail", args=[event.id]), {"title": "Changed"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        payload["starts_on"] = "2027-01-16"
        payload["ends_on"] = "2027-01-20"
        response = self.client.post(reverse("calendar-event-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registrar_reads_only_assigned_curricula_and_cohorts(self):
        other_year = AcademicYear.objects.create(calendar_track=self.other_track, name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31))
        other_semester = Semester.objects.create(academic_year=other_year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        own_semester = Semester.objects.create(academic_year=self.year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        own_version = ProgrammeCurriculumVersion.objects.create(programme=self.ttu_programme, version="2026.1", name="Illustrative curriculum", effective_from=date(2026, 9, 1))
        other_version = ProgrammeCurriculumVersion.objects.create(programme=self.other_programme, version="2026.1", name="Other curriculum", effective_from=date(2026, 9, 1))
        own_cohort = ProgrammeCohort.objects.create(programme=self.ttu_programme, curriculum_version=own_version, entry_semester=own_semester, label="2026 intake")
        other_cohort = ProgrammeCohort.objects.create(programme=self.other_programme, curriculum_version=other_version, entry_semester=other_semester, label="2026 intake")

        self.authenticate_as(self.registrar)
        response = self.client.get(reverse("curriculum-version-list"))
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(own_version.id)})
        response = self.client.get(reverse("cohort-list"))
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(own_cohort.id)})

    def test_curriculum_version_lifecycle_and_immutability(self):
        self.authenticate_as(self.registrar)
        payload = {"programme": str(self.ttu_programme.id), "version": "2026.1", "name": "Illustrative curriculum"}
        response = self.client.post(reverse("curriculum-version-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        version_id = response.data["id"]
        publish_url = reverse("curriculum-version-publish", args=[version_id])
        response = self.client.post(publish_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.patch(reverse("curriculum-version-detail", args=[version_id]), {"effective_from": "2026-09-01"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.post(publish_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        course_response = self.client.post(reverse("course-list"), {"institution": str(self.ttu.id), "code": "COMP101", "title": "Computing Foundations"}, format="json")
        self.assertEqual(course_response.status_code, status.HTTP_201_CREATED)
        entry_response = self.client.post(reverse("curriculum-course-list"), {
            "curriculum_version": version_id, "course": course_response.data["id"], "recommended_level": 1,
            "recommended_period": 1, "credits": "3.00", "is_required": True,
        }, format="json")
        self.assertEqual(entry_response.status_code, status.HTTP_201_CREATED)
        response = self.client.post(publish_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], ProgrammeCurriculumVersion.Status.PUBLISHED)
        response = self.client.patch(reverse("curriculum-version-detail", args=[version_id]), {"name": "Mutated curriculum"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.patch(reverse("curriculum-course-detail", args=[entry_response.data["id"]]), {"credits": "4.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.patch(reverse("course-detail", args=[course_response.data["id"]]), {"title": "Renamed course"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.patch(reverse("course-detail", args=[course_response.data["id"]]), {"is_active": False}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.post(reverse("curriculum-version-retire", args=[version_id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], ProgrammeCurriculumVersion.Status.RETIRED)
        response = self.client.post(publish_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cohort_requires_matching_programme_curriculum_and_effective_entry_date(self):
        other_version = ProgrammeCurriculumVersion.objects.create(programme=self.ttu_other_programme, version="2026.1", name="Other programme", effective_from=date(2026, 9, 1))
        semester = Semester.objects.create(academic_year=self.year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        self.authenticate_as(self.registrar)
        payload = {"programme": str(self.ttu_programme.id), "curriculum_version": str(other_version.id), "entry_semester": str(semester.id), "label": "2026 intake"}
        response = self.client.post(reverse("cohort-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        version = ProgrammeCurriculumVersion.objects.create(programme=self.ttu_programme, version="2026.1", name="Current curriculum", effective_from=date(2027, 1, 1))
        payload["curriculum_version"] = str(version.id)
        response = self.client.post(reverse("cohort-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cohort_can_open_only_after_curriculum_and_entry_year_are_published(self):
        version = ProgrammeCurriculumVersion.objects.create(programme=self.ttu_programme, version="2026.1", name="Illustrative curriculum", effective_from=date(2026, 9, 1))
        course = Course.objects.create(institution=self.ttu, code="COMP101", title="Computing Foundations")
        ProgrammeCurriculumCourse.objects.create(curriculum_version=version, course=course, recommended_level=1, recommended_period=1, credits="3.00")
        semester = Semester.objects.create(academic_year=self.year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        cohort = ProgrammeCohort.objects.create(programme=self.ttu_programme, curriculum_version=version, entry_semester=semester, label="2026 intake")
        self.authenticate_as(self.registrar)
        open_url = reverse("cohort-open", args=[cohort.id])
        response = self.client.post(open_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(reverse("curriculum-version-publish", args=[version.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.post(open_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(reverse("academic-year-publish", args=[self.year.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.post(open_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], ProgrammeCohort.Status.OPEN)
        response = self.client.patch(reverse("cohort-detail", args=[cohort.id]), {"label": "Changed"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.post(reverse("cohort-close", args=[cohort.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], ProgrammeCohort.Status.CLOSED)

    def test_registrar_can_create_and_end_effective_dated_student_enrolment(self):
        cohort, semester = self.create_open_cohort()
        earlier_year = AcademicYear.objects.create(calendar_track=self.ttu_track, name="2025/26", starts_on=date(2025, 9, 1), ends_on=date(2026, 8, 31))
        earlier_semester = Semester.objects.create(academic_year=earlier_year, name="Semester 2", number=2, starts_on=date(2026, 1, 10), ends_on=date(2026, 6, 30))
        self.authenticate_as(self.registrar)
        payload = {"student": str(self.student.id), "cohort": str(cohort.id), "start_semester": str(semester.id), "effective_from": "2026-09-01"}
        response = self.client.post(reverse("student-enrolment-list"), {**payload, "start_semester": str(earlier_semester.id)}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.post(reverse("student-enrolment-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], StudentProgrammeEnrolment.Status.ACTIVE)
        self.assertEqual(response.data["created_by"], self.registrar.id)
        self.assertTrue(AuditEvent.objects.filter(action="student_enrolment.created", actor=self.registrar).exists())
        enrolment_id = response.data["id"]

        response = self.client.post(reverse("student-enrolment-list"), {**payload, "effective_from": "2026-10-01"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.patch(reverse("student-enrolment-detail", args=[enrolment_id]), {"effective_from": "2026-08-01"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.post(reverse("student-enrolment-end", args=[enrolment_id]), {
            "status": "withdrawn", "effective_to": "2027-01-14", "end_semester": str(semester.id), "end_reason": "Illustrative withdrawal",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], StudentProgrammeEnrolment.Status.WITHDRAWN)
        self.assertEqual(response.data["effective_to"], "2027-01-14")
        self.assertTrue(AuditEvent.objects.filter(action="student_enrolment.withdrawn", actor=self.registrar).exists())

    def test_audit_events_are_append_only(self):
        event = AuditEvent.objects.create(
            actor=self.registrar,
            institution=self.ttu,
            entity_type="institutions.programme",
            entity_id=str(self.ttu_programme.id),
            action="programme.updated",
            after_state={"code": self.ttu_programme.code},
        )
        event.action = "programme.deleted"
        with self.assertRaises(ValidationError):
            event.save()
        with self.assertRaises(ValidationError):
            event.delete()

    def test_student_can_read_only_own_enrolment_and_period_standing(self):
        cohort, semester = self.create_open_cohort()
        other_student = self.make_user("another-student@example.test")
        self.assign(other_student, RoleAssignment.Role.STUDENT, RoleAssignment.Scope.INSTITUTION, institution=self.ttu)
        own_enrolment = StudentProgrammeEnrolment.objects.create(student=self.student, cohort=cohort, start_semester=semester, effective_from=date(2026, 9, 1))
        other_enrolment = StudentProgrammeEnrolment.objects.create(student=other_student, cohort=cohort, start_semester=semester, effective_from=date(2026, 9, 1))
        own_standing = StudentPeriodStanding.objects.create(enrolment=own_enrolment, semester=semester, level=1, standing="good_standing")
        StudentPeriodStanding.objects.create(enrolment=other_enrolment, semester=semester, level=2, standing="probation")

        self.authenticate_as(self.student)
        response = self.client.get(reverse("student-enrolment-list"))
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(own_enrolment.id)})
        response = self.client.get(reverse("student-enrolment-detail", args=[other_enrolment.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        response = self.client.get(reverse("period-standing-list"))
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(own_standing.id)})

    def test_period_standing_must_be_within_the_enrolment_period(self):
        cohort, semester = self.create_open_cohort()
        enrolment = StudentProgrammeEnrolment.objects.create(student=self.student, cohort=cohort, start_semester=semester, effective_from=date(2026, 9, 1))
        earlier_year = AcademicYear.objects.create(calendar_track=self.ttu_track, name="2025/26", starts_on=date(2025, 9, 1), ends_on=date(2026, 8, 31))
        earlier_semester = Semester.objects.create(academic_year=earlier_year, name="Semester 2", number=2, starts_on=date(2026, 1, 10), ends_on=date(2026, 6, 30))
        self.authenticate_as(self.registrar)
        response = self.client.post(reverse("period-standing-list"), {
            "enrolment": str(enrolment.id), "semester": str(earlier_semester.id), "level": 1, "standing": "good_standing",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_course_catalogue_and_curriculum_entries_are_institution_scoped(self):
        self.authenticate_as(self.registrar)
        own_course_payload = {"institution": str(self.ttu.id), "code": "COMP101", "title": "Computing Foundations"}
        response = self.client.post(reverse("course-list"), own_course_payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        own_course = Course.objects.get(id=response.data["id"])
        other_course = Course.objects.create(institution=self.other, code="OTHER101", title="Other course")
        response = self.client.post(reverse("course-list"), {"institution": str(self.other.id), "code": "OTHER102", "title": "Outside course"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.get(reverse("course-list"))
        self.assertEqual({item["id"] for item in response.data["results"]}, {str(own_course.id)})

        version = ProgrammeCurriculumVersion.objects.create(programme=self.ttu_programme, version="2026.1", name="Curriculum", effective_from=date(2026, 9, 1))
        payload = {"curriculum_version": str(version.id), "course": str(own_course.id), "recommended_level": 1, "recommended_period": 1, "credits": "3.00", "is_required": True}
        response = self.client.post(reverse("curriculum-course-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        payload["course"] = str(other_course.id)
        response = self.client.post(reverse("curriculum-course-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_role_assignments_must_match_the_role_scope(self):
        superuser = User.objects.create_superuser(email="root@example.test", password="NotARealPassword-123", first_name="Root", last_name="Admin")
        self.authenticate_as(superuser)
        payload = {"user": str(self.unassigned.id), "role": "dean", "scope": "department", "institution": str(self.ttu.id), "department": str(self.ttu_department.id)}
        response = self.client.post(reverse("role-assignment-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        payload["role"] = "registrar"
        payload["institution"] = str(self.other.id)
        response = self.client.post(reverse("role-assignment-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_superuser_can_read_across_institutions(self):
        superuser = User.objects.create_superuser(email="root@example.test", password="NotARealPassword-123", first_name="Root", last_name="Admin")
        self.authenticate_as(superuser)
        response = self.client.get(reverse("institution-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)


class CourseOfferingTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(name="Takoradi Demo University", code="TTU-OFFER")
        self.other_institution = Institution.objects.create(name="Other Demo University", code="OTHER-OFFER")
        self.faculty = Faculty.objects.create(institution=self.institution, name="Applied Science", code="AS")
        self.department = Department.objects.create(faculty=self.faculty, name="Computing", code="COMP")
        self.programme = Programme.objects.create(department=self.department, name="HND Computing", code="HND-COMP", award_type="hnd")
        self.track = CalendarTrack.objects.create(institution=self.institution, name="Main calendar", code="MAIN")
        self.year = AcademicYear.objects.create(calendar_track=self.track, name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31))
        self.semester = Semester.objects.create(academic_year=self.year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        self.course = Course.objects.create(institution=self.institution, code="COMP101", title="Computing Foundations")
        self.registrar = User.objects.create_user(email="offering-registrar@example.test", password="NotARealPassword-123")
        RoleAssignment.objects.create(user=self.registrar, role=RoleAssignment.Role.REGISTRAR, scope=RoleAssignment.Scope.INSTITUTION, institution=self.institution)
        self.client.force_authenticate(self.registrar)

    def offering_payload(self, **overrides):
        return {
            "course": str(self.course.pk),
            "semester": str(self.semester.pk),
            "programme": str(self.programme.pk),
            "offering_code": "COMP101-A",
            **overrides,
        }

    def test_registrar_creates_opens_closes_and_pauses_offering_class_groups_with_audit(self):
        self.year.transition_to(AcademicYear.Status.PUBLISHED)
        response = self.client.post(reverse("course-offering-list"), self.offering_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        offering_id = response.data["id"]
        self.assertEqual(response.data["course_code"], self.course.code)
        self.assertEqual(response.data["status"], CourseOffering.Status.PLANNED)

        group = self.client.post(reverse("class-group-list"), {
            "offering": offering_id, "code": "A", "name": "Class A", "capacity": 45,
        }, format="json")
        self.assertEqual(group.status_code, status.HTTP_201_CREATED, group.data)
        group_id = group.data["id"]
        self.assertEqual(group.data["offering_code"], "COMP101-A")
        self.assertTrue(group.data["is_available"])

        opened = self.client.post(reverse("course-offering-open", args=[offering_id]), {}, format="json")
        self.assertEqual(opened.status_code, status.HTTP_200_OK, opened.data)
        self.assertEqual(opened.data["status"], CourseOffering.Status.OPEN)
        paused = self.client.post(reverse("class-group-availability", args=[group_id]), {"is_available": False}, format="json")
        self.assertEqual(paused.status_code, status.HTTP_200_OK, paused.data)
        self.assertFalse(paused.data["is_available"])
        changed = self.client.patch(reverse("class-group-detail", args=[group_id]), {"name": "Class A2"}, format="json")
        self.assertEqual(changed.status_code, status.HTTP_400_BAD_REQUEST)
        resumed = self.client.post(reverse("class-group-availability", args=[group_id]), {"is_available": True}, format="json")
        self.assertEqual(resumed.status_code, status.HTTP_200_OK, resumed.data)
        closed = self.client.post(reverse("course-offering-close", args=[offering_id]), {}, format="json")
        self.assertEqual(closed.status_code, status.HTTP_200_OK, closed.data)
        self.assertEqual(closed.data["status"], CourseOffering.Status.CLOSED)
        self.assertEqual(ClassGroup.objects.get(pk=group_id).is_available, True)
        self.assertEqual(set(AuditEvent.objects.values_list("action", flat=True)), {
            "course_offering.created", "class_group.created", "course_offering.open",
            "class_group.availability_changed", "course_offering.closed",
        })

    def test_offerings_and_groups_are_limited_to_assigned_institution(self):
        self.year.transition_to(AcademicYear.Status.PUBLISHED)
        own = CourseOffering.objects.create(course=self.course, semester=self.semester, programme=self.programme, offering_code="COMP101-A")
        own_group = ClassGroup.objects.create(offering=own, code="A", name="Class A")
        other_track = CalendarTrack.objects.create(institution=self.other_institution, name="Main calendar", code="MAIN")
        other_year = AcademicYear.objects.create(calendar_track=other_track, name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31))
        other_semester = Semester.objects.create(academic_year=other_year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        other_course = Course.objects.create(institution=self.other_institution, code="OTHER101", title="Other course")
        other = CourseOffering.objects.create(course=other_course, semester=other_semester, offering_code="OTHER101-A")
        other_group = ClassGroup.objects.create(offering=other, code="A", name="Other Class A")

        self.assertEqual({row["id"] for row in self.client.get(reverse("course-offering-list")).data["results"]}, {str(own.pk)})
        self.assertEqual({row["id"] for row in self.client.get(reverse("class-group-list")).data["results"]}, {str(own_group.pk)})
        self.assertEqual(self.client.get(reverse("course-offering-detail", args=[other.pk])).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(reverse("class-group-detail", args=[other_group.pk])).status_code, status.HTTP_404_NOT_FOUND)

    def test_offering_rejects_cross_institution_period_and_cannot_open_unpublished_year(self):
        cross = self.client.post(reverse("course-offering-list"), self.offering_payload(semester=str(Semester.objects.create(
            academic_year=AcademicYear.objects.create(
                calendar_track=CalendarTrack.objects.create(institution=self.other_institution, name="Other", code="OTHER"),
                name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31),
            ), name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15),
        ).pk)), format="json")
        self.assertEqual(cross.status_code, status.HTTP_400_BAD_REQUEST)

        created = self.client.post(reverse("course-offering-list"), self.offering_payload(), format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        response = self.client.post(reverse("course-offering-open", args=[created.data["id"]]), {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("semester", response.data)
        self.assertEqual(CourseOffering.objects.get(pk=created.data["id"]).status, CourseOffering.Status.PLANNED)

    def test_offering_code_is_unique_per_semester_and_group_capacity_must_be_positive(self):
        self.year.transition_to(AcademicYear.Status.PUBLISHED)
        first = self.client.post(reverse("course-offering-list"), self.offering_payload(), format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED, first.data)
        duplicate = self.client.post(reverse("course-offering-list"), self.offering_payload(course=str(Course.objects.create(institution=self.institution, code="COMP102", title="Second course").pk)), format="json")
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        invalid_group = self.client.post(reverse("class-group-list"), {
            "offering": first.data["id"], "code": "A", "name": "Class A", "capacity": 0,
        }, format="json")
        self.assertEqual(invalid_group.status_code, status.HTTP_400_BAD_REQUEST)


class LecturerAssignmentTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(name="Lecturer Demo University", code="LECTURE-DEMO")
        self.other_institution = Institution.objects.create(name="Other Lecturer University", code="LECTURE-OTHER")
        self.faculty = Faculty.objects.create(institution=self.institution, name="Applied Science", code="AS")
        self.department = Department.objects.create(faculty=self.faculty, name="Computing", code="COMP")
        self.other_faculty = Faculty.objects.create(institution=self.institution, name="Business", code="BUS")
        self.other_department = Department.objects.create(faculty=self.other_faculty, name="Accounting", code="ACC")
        self.programme = Programme.objects.create(department=self.department, name="HND Computing", code="HND-COMP", award_type="hnd")
        self.track = CalendarTrack.objects.create(institution=self.institution, name="Main", code="MAIN")
        self.year = AcademicYear.objects.create(calendar_track=self.track, name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31))
        self.semester = Semester.objects.create(academic_year=self.year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        self.course = Course.objects.create(institution=self.institution, code="COMP101", title="Computing Foundations")
        self.offering = CourseOffering.objects.create(course=self.course, semester=self.semester, programme=self.programme, offering_code="COMP101-A")

        self.registrar = User.objects.create_user(email="lecturer-registrar@example.test", password="NotARealPassword-123")
        RoleAssignment.objects.create(user=self.registrar, role=RoleAssignment.Role.REGISTRAR, scope=RoleAssignment.Scope.INSTITUTION, institution=self.institution)
        self.lecturer = User.objects.create_user(email="lecturer@example.test", password="NotARealPassword-123", first_name="Ada", last_name="Lecturer")
        RoleAssignment.objects.create(user=self.lecturer, role=RoleAssignment.Role.LECTURER, scope=RoleAssignment.Scope.DEPARTMENT, department=self.department)
        self.other_lecturer = User.objects.create_user(email="other-lecturer@example.test", password="NotARealPassword-123")
        RoleAssignment.objects.create(user=self.other_lecturer, role=RoleAssignment.Role.LECTURER, scope=RoleAssignment.Scope.DEPARTMENT, department=self.other_department)

    def authenticate_as(self, user):
        self.client.force_authenticate(user=user)

    def test_registrar_assigns_lecturer_and_lecturer_can_read_only_own_assignment(self):
        self.authenticate_as(self.registrar)
        response = self.client.post(reverse("lecturer-assignment-list"), {
            "offering": str(self.offering.pk),
            "lecturer": str(self.lecturer.pk),
            "is_primary": True,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        assignment_id = response.data["id"]
        self.assertTrue(AuditEvent.objects.filter(action="lecturer_assignment.created", entity_id=assignment_id).exists())

        self.authenticate_as(self.lecturer)
        own = self.client.get(reverse("lecturer-assignment-list"))
        self.assertEqual(own.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in own.data["results"]], [assignment_id])
        self.assertEqual(self.client.patch(reverse("lecturer-assignment-detail", args=[assignment_id]), {"is_primary": False}, format="json").status_code, status.HTTP_403_FORBIDDEN)

        self.authenticate_as(self.other_lecturer)
        self.assertEqual(self.client.get(reverse("lecturer-assignment-list")).data["results"], [])
        self.assertEqual(self.client.get(reverse("lecturer-assignment-detail", args=[assignment_id])).status_code, status.HTTP_404_NOT_FOUND)

    def test_assignment_requires_active_lecturer_role_and_end_dates_must_be_valid(self):
        unassigned = User.objects.create_user(email="not-lecturer@example.test", password="NotARealPassword-123")
        self.authenticate_as(self.registrar)
        response = self.client.post(reverse("lecturer-assignment-list"), {
            "offering": str(self.offering.pk),
            "lecturer": str(unassigned.pk),
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(reverse("lecturer-assignment-list"), {
            "offering": str(self.offering.pk),
            "lecturer": str(self.lecturer.pk),
            "starts_at": "2026-10-01",
            "ends_at": "2026-09-01",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class RegistrationRuleTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(name="Registration Demo University", code="REG-DEMO")
        self.other_institution = Institution.objects.create(name="Other Registration University", code="REG-OTHER")
        self.faculty = Faculty.objects.create(institution=self.institution, name="Applied Science", code="AS")
        self.department = Department.objects.create(faculty=self.faculty, name="Computing", code="COMP")
        self.programme = Programme.objects.create(department=self.department, name="HND Computing", code="HND-COMP", award_type="hnd")
        self.track = CalendarTrack.objects.create(institution=self.institution, name="Main", code="MAIN")
        self.year = AcademicYear.objects.create(calendar_track=self.track, name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31))
        self.semester = Semester.objects.create(academic_year=self.year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        self.registrar = User.objects.create_user(email="registration-registrar@example.test", password="NotARealPassword-123")
        RoleAssignment.objects.create(user=self.registrar, role=RoleAssignment.Role.REGISTRAR, scope=RoleAssignment.Scope.INSTITUTION, institution=self.institution)
        self.client.force_authenticate(self.registrar)

    def test_registrar_creates_updates_and_audits_registration_rule(self):
        response = self.client.post(reverse("registration-rule-list"), {
            "institution": str(self.institution.pk),
            "programme": str(self.programme.pk),
            "semester": str(self.semester.pk),
            "name": "HND 2026 Semester 1",
            "opens_on": "2026-09-01",
            "closes_on": "2026-09-15",
            "maximum_credits": "18",
            "require_prerequisites": True,
            "require_prior_passes": True,
            "require_financial_clearance": True,
            "approval_mode": "hod",
            "is_active": True,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        rule_id = response.data["id"]
        self.assertTrue(AuditEvent.objects.filter(action="registration_rule.created", entity_id=rule_id).exists())

        updated = self.client.patch(reverse("registration-rule-detail", args=[rule_id]), {
            "approval_mode": "automatic",
            "maximum_credits": "21",
        }, format="json")
        self.assertEqual(updated.status_code, status.HTTP_200_OK, updated.data)
        self.assertEqual(updated.data["approval_mode"], "automatic")
        self.assertTrue(AuditEvent.objects.filter(action="registration_rule.updated", entity_id=rule_id).exists())

    def test_registration_rule_rejects_invalid_dates_cross_institution_scope_and_negative_credits(self):
        invalid_dates = self.client.post(reverse("registration-rule-list"), {
            "institution": str(self.institution.pk),
            "programme": str(self.programme.pk),
            "semester": str(self.semester.pk),
            "name": "Invalid dates",
            "opens_on": "2026-09-20",
            "closes_on": "2026-09-10",
        }, format="json")
        self.assertEqual(invalid_dates.status_code, status.HTTP_400_BAD_REQUEST)

        negative = self.client.post(reverse("registration-rule-list"), {
            "institution": str(self.institution.pk),
            "name": "Negative credits",
            "maximum_credits": "-1",
        }, format="json")
        self.assertEqual(negative.status_code, status.HTTP_400_BAD_REQUEST)

        other_track = CalendarTrack.objects.create(institution=self.other_institution, name="Other", code="MAIN")
        other_year = AcademicYear.objects.create(calendar_track=other_track, name="2026/27", starts_on=date(2026, 9, 1), ends_on=date(2027, 8, 31))
        other_semester = Semester.objects.create(academic_year=other_year, name="Semester 1", number=1, starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 15))
        cross = self.client.post(reverse("registration-rule-list"), {
            "institution": str(self.institution.pk),
            "semester": str(other_semester.pk),
            "name": "Cross-institution",
        }, format="json")
        self.assertEqual(cross.status_code, status.HTTP_400_BAD_REQUEST)


class CourseRegistrationWorkflowTests(APITestCase):
    def setUp(self):
        today = timezone.localdate()
        self.semester_start = today - timedelta(days=30)
        self.semester_end = today + timedelta(days=120)
        self.institution = Institution.objects.create(name="Registration Workflow University", code="REG-WF")
        self.faculty = Faculty.objects.create(institution=self.institution, name="Applied Science", code="AS")
        self.department = Department.objects.create(faculty=self.faculty, name="Computing", code="COMP")
        self.other_department = Department.objects.create(faculty=self.faculty, name="Engineering", code="ENG")
        self.programme = Programme.objects.create(department=self.department, name="HND Computing", code="HND-COMP", award_type="hnd")
        self.track = CalendarTrack.objects.create(institution=self.institution, name="Main", code="MAIN")
        self.year = AcademicYear.objects.create(
            calendar_track=self.track, name="Registration Test Year",
            starts_on=today - timedelta(days=180), ends_on=today + timedelta(days=180),
        )
        self.year.transition_to(AcademicYear.Status.PUBLISHED)
        self.semester = Semester.objects.create(
            academic_year=self.year, name="Semester 1", number=1,
            starts_on=self.semester_start, ends_on=self.semester_end,
        )

        self.registrar = self.make_user("workflow-registrar@example.test")
        self.assign(self.registrar, RoleAssignment.Role.REGISTRAR, RoleAssignment.Scope.INSTITUTION, institution=self.institution)
        self.dean = self.make_user("workflow-dean@example.test")
        self.assign(self.dean, RoleAssignment.Role.DEAN, RoleAssignment.Scope.FACULTY, faculty=self.faculty)
        self.hod = self.make_user("workflow-hod@example.test")
        self.assign(self.hod, RoleAssignment.Role.HOD, RoleAssignment.Scope.DEPARTMENT, department=self.department)
        self.other_hod = self.make_user("workflow-other-hod@example.test")
        self.assign(self.other_hod, RoleAssignment.Role.HOD, RoleAssignment.Scope.DEPARTMENT, department=self.other_department)
        self.lecturer = self.make_user("workflow-lecturer@example.test")
        self.assign(self.lecturer, RoleAssignment.Role.LECTURER, RoleAssignment.Scope.DEPARTMENT, department=self.department)
        self.unassigned = self.make_user("workflow-unassigned@example.test")

        self.curriculum = ProgrammeCurriculumVersion.objects.create(
            programme=self.programme, version="WF-1", name="Workflow curriculum",
            effective_from=self.semester_start,
        )
        self.course = Course.objects.create(institution=self.institution, code="WF-COMP-101", title="Workflow Computing")
        self.second_course = Course.objects.create(institution=self.institution, code="WF-COMP-102", title="Workflow Networks")
        ProgrammeCurriculumCourse.objects.create(
            curriculum_version=self.curriculum, course=self.course,
            recommended_level=1, recommended_period=1, credits="3.00",
        )
        ProgrammeCurriculumCourse.objects.create(
            curriculum_version=self.curriculum, course=self.second_course,
            recommended_level=1, recommended_period=1, credits="3.00",
        )
        self.curriculum.transition_to(ProgrammeCurriculumVersion.Status.PUBLISHED)
        self.cohort = ProgrammeCohort.objects.create(
            programme=self.programme, curriculum_version=self.curriculum,
            entry_semester=self.semester, label="Workflow intake",
        )
        self.cohort.transition_to(ProgrammeCohort.Status.OPEN)
        self.student = self.make_student("workflow-student@example.test")
        self.enrolment = self.student.programme_enrolments.get(cohort=self.cohort)
        self.offering = self.make_open_offering(self.course, "WF-COMP-101-A")
        self.second_offering = self.make_open_offering(self.second_course, "WF-COMP-102-A")
        self.duplicate_course_offering = self.make_open_offering(self.course, "WF-COMP-101-B")
        LecturerAssignment.objects.create(offering=self.offering, lecturer=self.lecturer, is_primary=True)
        self.rule = RegistrationRule.objects.create(
            institution=self.institution, programme=self.programme, semester=self.semester,
            name="Workflow HOD approval", maximum_credits="18.00",
            require_prerequisites=False, require_prior_passes=False,
            require_financial_clearance=False, approval_mode=RegistrationRule.ApprovalMode.HOD,
        )

        self.foreign_institution = Institution.objects.create(name="Foreign University", code="REG-FOR")
        foreign_track = CalendarTrack.objects.create(institution=self.foreign_institution, name="Main", code="MAIN")
        self.foreign_year = AcademicYear.objects.create(
            calendar_track=foreign_track, name="Foreign Test Year",
            starts_on=today - timedelta(days=180), ends_on=today + timedelta(days=180),
        )
        self.foreign_year.transition_to(AcademicYear.Status.PUBLISHED)
        foreign_semester = Semester.objects.create(
            academic_year=self.foreign_year, name="Semester 1", number=1,
            starts_on=self.semester_start, ends_on=self.semester_end,
        )
        foreign_course = Course.objects.create(institution=self.foreign_institution, code="OTHER-101", title="Foreign Course")
        self.foreign_offering = CourseOffering.objects.create(
            course=foreign_course, semester=foreign_semester, offering_code="OTHER-101-A",
        )
        self.foreign_offering.transition_to(CourseOffering.Status.OPEN)

    @staticmethod
    def make_user(email):
        return User.objects.create_user(email=email, password="NotARealPassword-123")

    @staticmethod
    def assign(user, role, scope, **kwargs):
        return RoleAssignment.objects.create(user=user, role=role, scope=scope, **kwargs)

    def make_student(self, email):
        user = self.make_user(email)
        self.assign(user, RoleAssignment.Role.STUDENT, RoleAssignment.Scope.INSTITUTION, institution=self.institution)
        identifier_rule, _ = StudentIdentifierRule.objects.get_or_create(
            institution=self.institution, version="WF-1",
            defaults={
                "components": ["sequence"], "effective_from": self.semester_start,
                "created_by": self.registrar,
            },
        )
        StudentProfile.objects.create(
            institution=self.institution, user=user,
            student_identifier=f"WF-{User.objects.count():06d}",
            identifier_rule=identifier_rule, identifier_rule_version=identifier_rule.version,
            created_by=self.registrar,
        )
        StudentProgrammeEnrolment.objects.create(
            student=user, cohort=self.cohort, start_semester=self.semester,
            effective_from=self.semester_start, created_by=self.registrar,
        )
        return user

    def make_open_offering(self, course, code):
        offering = CourseOffering.objects.create(
            course=course, semester=self.semester, programme=self.programme,
            offering_code=code,
        )
        offering.transition_to(CourseOffering.Status.OPEN)
        return offering

    def authenticate_as(self, user):
        self.client.force_authenticate(user=user)

    def preview(self, student, offering_ids):
        self.authenticate_as(student)
        return self.client.post(
            reverse("student-registration-eligibility"),
            {"offering_ids": [str(value) for value in offering_ids]}, format="json",
        )

    def submit(self, student, offering_ids):
        self.authenticate_as(student)
        return self.client.post(
            reverse("student-course-registrations"),
            {"offering_ids": [str(value) for value in offering_ids]}, format="json",
        )

    def test_student_preview_is_scoped_non_persistent_and_fails_closed(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(reverse("student-registration-eligibility"), {"offering_ids": [str(self.offering.pk)]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.authenticate_as(self.unassigned)
        response = self.client.post(reverse("student-registration-eligibility"), {"offering_ids": [str(self.offering.pk)]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        response = self.preview(self.student, [self.foreign_offering.pk])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.preview(self.student, [self.offering.pk, self.duplicate_course_offering.pk])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.preview(self.student, [self.offering.pk, self.offering.pk])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.preview(self.student, [self.offering.pk])
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertTrue(response.data["can_submit"])
        self.assertEqual(response.data["status"], "needs_review")
        self.assertEqual(CourseRegistration.objects.count(), 0, "An eligibility preview must not create a registration.")

        profile = StudentProfile.objects.get(user=self.student, institution=self.institution)
        profile.status = StudentProfile.Status.INACTIVE
        profile.save(update_fields=["status"])
        response = self.preview(self.student, [self.offering.pk])
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "blocked")
        self.assertFalse(response.data["can_submit"])
        profile.status = StudentProfile.Status.ACTIVE
        profile.save(update_fields=["status"])

        self.rule.require_prerequisites = True
        self.rule.save(update_fields=["require_prerequisites"])
        response = self.preview(self.student, [self.offering.pk])
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["can_submit"], "Required evidence that is not available must fail closed.")
        prerequisite_check = next(check for check in response.data["results"][0]["checks"] if check["code"] == "prerequisites")
        self.assertEqual(prerequisite_check["status"], "pending")
        self.assertEqual(CourseRegistration.objects.count(), 0)

    def test_hod_approval_updates_only_scoped_class_lists_and_student_timetable(self):
        response = self.submit(self.student, [self.offering.pk])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        registration_id = response.data["id"]
        self.assertEqual(response.data["status"], CourseRegistration.Status.PENDING)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["history"][0]["event_type"], CourseRegistrationHistory.EventType.SUBMITTED)
        self.assertEqual(response.data["policy_snapshot"]["approval_mode"], RegistrationRule.ApprovalMode.HOD)
        self.assertTrue(AuditEvent.objects.filter(action="course_registration.submitted", entity_id=registration_id).exists())

        self.authenticate_as(self.student)
        self.assertEqual(len(self.client.get(reverse("student-course-registrations")).data), 1)
        self.assertEqual(self.client.get(reverse("course-class-lists")).data, [])

        self.authenticate_as(self.registrar)
        schedule = self.client.post(reverse("timetable-session-list"), {
            "offering": str(self.offering.pk), "activity_type": "lecture", "day_of_week": 0,
            "starts_at": "09:00", "ends_at": "10:00", "venue": "Workflow Room",
        }, format="json")
        self.assertEqual(schedule.status_code, status.HTTP_201_CREATED, schedule.data)

        self.authenticate_as(self.student)
        self.assertEqual(self.client.get(reverse("timetable-session-list")).data["results"], [])
        self.authenticate_as(self.other_hod)
        self.assertEqual(self.client.get(reverse("registration-approval-queue")).data, [])
        wrong_decision = self.client.post(reverse("course-registration-decision", args=[registration_id, "approve"]), {}, format="json")
        self.assertEqual(wrong_decision.status_code, status.HTTP_404_NOT_FOUND)

        self.authenticate_as(self.hod)
        queue = self.client.get(reverse("registration-approval-queue"))
        self.assertEqual(queue.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in queue.data], [registration_id])
        missing_message = self.client.post(reverse("course-registration-decision", args=[registration_id, "reject"]), {}, format="json")
        self.assertEqual(missing_message.status_code, status.HTTP_400_BAD_REQUEST)
        approved = self.client.post(reverse("course-registration-decision", args=[registration_id, "approve"]), {}, format="json")
        self.assertEqual(approved.status_code, status.HTTP_200_OK, approved.data)
        self.assertEqual(approved.data["status"], CourseRegistration.Status.APPROVED)
        self.assertTrue(AuditEvent.objects.filter(action="course_registration.approved", entity_id=registration_id).exists())

        self.authenticate_as(self.student)
        sessions = self.client.get(reverse("timetable-session-list"))
        self.assertEqual(sessions.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in sessions.data["results"]], [schedule.data["id"]])
        duplicate = self.client.post(reverse("student-course-registrations"), {"offering_ids": [str(self.offering.pk)]}, format="json")
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)

        self.authenticate_as(self.lecturer)
        class_lists = self.client.get(reverse("course-class-lists"))
        self.assertEqual(class_lists.status_code, status.HTTP_200_OK)
        self.assertEqual(len(class_lists.data), 1)
        self.assertEqual(class_lists.data[0]["enrollment_count"], 1)
        self.assertEqual(class_lists.data[0]["students"][0]["student_email"], self.student.email)
        self.assertEqual([item["id"] for item in self.client.get(reverse("timetable-session-list")).data["results"]], [schedule.data["id"]])

    def test_change_request_requires_message_and_resubmission_keeps_each_snapshot(self):
        submitted = self.submit(self.student, [self.offering.pk])
        registration_id = submitted.data["id"]
        self.authenticate_as(self.hod)
        path = reverse("course-registration-decision", args=[registration_id, "reject"])
        response = self.client.post(path, {"message": "  "}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        returned = self.client.post(path, {"message": "Please select the correct course."}, format="json")
        self.assertEqual(returned.status_code, status.HTTP_200_OK)
        self.assertEqual(returned.data["status"], CourseRegistration.Status.REJECTED)

        self.rule.approval_mode = RegistrationRule.ApprovalMode.AUTOMATIC
        self.rule.save(update_fields=["approval_mode"])
        resubmitted = self.submit(self.student, [self.second_offering.pk])
        self.assertEqual(resubmitted.status_code, status.HTTP_201_CREATED, resubmitted.data)
        self.assertEqual(resubmitted.data["id"], registration_id)
        self.assertEqual(resubmitted.data["status"], CourseRegistration.Status.APPROVED)
        self.assertEqual([item["course_code"] for item in resubmitted.data["items"]], [self.second_course.code])
        events = resubmitted.data["history"]
        self.assertEqual([event["event_type"] for event in events], [
            CourseRegistrationHistory.EventType.SUBMITTED,
            CourseRegistrationHistory.EventType.REJECTED,
            CourseRegistrationHistory.EventType.RESUBMITTED,
            CourseRegistrationHistory.EventType.AUTO_APPROVED,
        ])
        first_snapshot = events[0]["details"]
        second_snapshot = events[2]["details"]
        self.assertEqual(first_snapshot["offerings"][0]["course_code"], self.course.code)
        self.assertEqual(first_snapshot["policy_snapshot"]["approval_mode"], RegistrationRule.ApprovalMode.HOD)
        self.assertEqual(second_snapshot["offerings"][0]["course_code"], self.second_course.code)
        self.assertEqual(second_snapshot["policy_snapshot"]["approval_mode"], RegistrationRule.ApprovalMode.AUTOMATIC)

    def test_dean_and_registrar_approval_modes_enforce_matching_authority(self):
        cases = [
            (RegistrationRule.ApprovalMode.DEAN, self.hod, self.dean),
            (RegistrationRule.ApprovalMode.REGISTRAR, self.dean, self.registrar),
        ]
        for index, (mode, wrong_approver, correct_approver) in enumerate(cases):
            with self.subTest(mode=mode):
                student = self.make_student(f"workflow-{mode}-{index}@example.test")
                self.rule.approval_mode = mode
                self.rule.save(update_fields=["approval_mode"])
                response = self.submit(student, [self.offering.pk])
                self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
                registration_id = response.data["id"]
                decision_url = reverse("course-registration-decision", args=[registration_id, "approve"])
                self.authenticate_as(wrong_approver)
                forbidden = self.client.post(decision_url, {}, format="json")
                self.assertEqual(forbidden.status_code, status.HTTP_404_NOT_FOUND)
                self.authenticate_as(correct_approver)
                approved = self.client.post(decision_url, {}, format="json")
                self.assertEqual(approved.status_code, status.HTTP_200_OK, approved.data)
                self.assertEqual(approved.data["status"], CourseRegistration.Status.APPROVED)

    def test_registration_history_is_private_to_each_student(self):
        second_student = self.make_student("workflow-second-student@example.test")
        first = self.submit(self.student, [self.offering.pk])
        second = self.submit(second_student, [self.second_offering.pk])
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_201_CREATED)

        self.authenticate_as(self.student)
        first_rows = self.client.get(reverse("student-course-registrations"))
        self.assertEqual([row["id"] for row in first_rows.data], [first.data["id"]])
        self.assertEqual(first_rows.data[0]["student_email"], self.student.email)
        self.authenticate_as(second_student)
        second_rows = self.client.get(reverse("student-course-registrations"))
        self.assertEqual([row["id"] for row in second_rows.data], [second.data["id"]])
        self.assertEqual(second_rows.data[0]["student_email"], second_student.email)

        self.authenticate_as(self.lecturer)
        denied = self.client.get(reverse("student-course-registrations"))
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)
