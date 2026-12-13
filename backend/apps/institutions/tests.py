from datetime import date

from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.identity.models import RoleAssignment, User
from apps.core.models import AuditEvent
from .models import AcademicYear, CalendarEvent, CalendarTrack, ClassGroup, Course, CourseOffering, Department, Faculty, Institution, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, ProgrammeCurriculumVersion, Semester, StudentPeriodStanding, StudentProgrammeEnrolment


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
