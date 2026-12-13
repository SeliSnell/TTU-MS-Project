from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.identity.models import RoleAssignment
from apps.institutions.models import Department, Faculty, Institution
from .models import AuditEvent


class AuditEventAccessTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(name="Audit Demo University", code="AUDIT-DEMO")
        self.other_institution = Institution.objects.create(name="Other Demo University", code="AUDIT-OTHER")
        faculty = Faculty.objects.create(institution=self.institution, name="Demo Faculty", code="DEMO-FAC")
        department = Department.objects.create(faculty=faculty, name="Demo Department", code="DEMO-DEP")
        self.registrar = get_user_model().objects.create_user(email="audit-registrar@example.test", password="LocalOnly-12345")
        RoleAssignment.objects.create(
            user=self.registrar,
            role=RoleAssignment.Role.REGISTRAR,
            scope=RoleAssignment.Scope.INSTITUTION,
            institution=self.institution,
        )
        self.hod = get_user_model().objects.create_user(email="audit-hod@example.test", password="LocalOnly-12345")
        RoleAssignment.objects.create(
            user=self.hod,
            role=RoleAssignment.Role.HOD,
            scope=RoleAssignment.Scope.DEPARTMENT,
            department=department,
        )
        self.global_admin = get_user_model().objects.create_superuser(
            email="audit-admin@example.test",
            password="LocalOnly-12345",
            first_name="Audit",
            last_name="Admin",
        )
        self.institution_event = AuditEvent.objects.create(
            actor=self.registrar,
            institution=self.institution,
            entity_type="course",
            entity_id="course-demo-id",
            action="course.created",
            after_state={"code": "AUD-101"},
        )
        self.other_event = AuditEvent.objects.create(
            institution=self.other_institution,
            entity_type="role_assignment",
            entity_id="role-other-id",
            action="role_assignment.created",
            metadata={"source": "illustrative test"},
        )

    def test_registrar_lists_and_opens_only_events_for_assigned_institution(self):
        self.client.force_authenticate(self.registrar)
        response = self.client.get(reverse("audit-event-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [str(self.institution_event.id)])
        self.assertEqual(response.data["results"][0]["actor_email"], self.registrar.email)

        detail = self.client.get(reverse("audit-event-detail", args=[self.institution_event.id]))
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["after_state"], {"code": "AUD-101"})

        hidden_detail = self.client.get(reverse("audit-event-detail", args=[self.other_event.id]))
        self.assertEqual(hidden_detail.status_code, status.HTTP_404_NOT_FOUND)

    def test_global_platform_admin_can_view_all_institution_events(self):
        self.client.force_authenticate(self.global_admin)
        response = self.client.get(reverse("audit-event-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual({row["id"] for row in response.data["results"]}, {str(self.institution_event.id), str(self.other_event.id)})

    def test_department_scoped_hod_cannot_view_institution_audit_feed(self):
        self.client.force_authenticate(self.hod)
        response = self.client.get(reverse("audit-event-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_audit_feed_is_read_only(self):
        self.client.force_authenticate(self.registrar)
        response = self.client.post(reverse("audit-event-list"), {"action": "tampered"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_search_filters_only_within_assigned_scope(self):
        self.client.force_authenticate(self.registrar)
        response = self.client.get(reverse("audit-event-list"), {"q": "course.created"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [str(self.institution_event.id)])
