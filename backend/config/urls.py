from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from apps.core.views import AuditEventViewSet, HealthView
from apps.admissions.views import AdmissionApplicationViewSet, AdmissionOfferViewSet, ApplicantProfileView, ApplicantRegistrationView, ApplicationDocumentRequirementViewSet, ApplicationDocumentViewSet, PublicApplicationDocumentRequirementListView, PublicOpenCohortListView, StudentIdentifierRuleViewSet, StudentWorkspaceView
from apps.identity.views import AccountDirectoryView, CurrentUserView, RoleAssignmentViewSet
from apps.institutions.views import AcademicYearViewSet, CalendarEventViewSet, CalendarTrackViewSet, CampusViewSet, ClassGroupViewSet, CourseAnnouncementViewSet, CourseAssignmentSubmissionViewSet, CourseAssignmentViewSet, CourseClassListView, CourseOfferingViewSet, CourseRegistrationDecisionView, CourseViewSet, DepartmentViewSet, DiscussionThreadViewSet, FacultyViewSet, InstitutionViewSet, LearningMaterialViewSet, LearningSpaceViewSet, LecturerAccountListView, LecturerAssignmentViewSet, ProgrammeCohortViewSet, ProgrammeCurriculumCourseViewSet, ProgrammeCurriculumVersionViewSet, ProgrammeViewSet, RegistrationApprovalQueueView, RegistrationRuleViewSet, SemesterViewSet, StudentCourseRegistrationView, StudentPeriodStandingViewSet, StudentProgrammeEnrolmentViewSet, StudentRegistrationEligibilityView, TimetableSessionViewSet

router = DefaultRouter()
router.register("audit-events", AuditEventViewSet, basename="audit-event")
router.register("role-assignments", RoleAssignmentViewSet, basename="role-assignment")
router.register("admission-applications", AdmissionApplicationViewSet, basename="admission-application")
router.register("admission-offers", AdmissionOfferViewSet, basename="admission-offer")
router.register("student-identifier-rules", StudentIdentifierRuleViewSet, basename="student-identifier-rule")
router.register("admission-documents", ApplicationDocumentViewSet, basename="admission-document")
router.register("application-document-requirements", ApplicationDocumentRequirementViewSet, basename="application-document-requirement")
router.register("institutions", InstitutionViewSet)
router.register("campuses", CampusViewSet)
router.register("calendar-tracks", CalendarTrackViewSet, basename="calendar-track")
router.register("faculties", FacultyViewSet)
router.register("departments", DepartmentViewSet)
router.register("programmes", ProgrammeViewSet)
router.register("courses", CourseViewSet, basename="course")
router.register("course-offerings", CourseOfferingViewSet, basename="course-offering")
router.register("learning-spaces", LearningSpaceViewSet, basename="learning-space")
router.register("learning-materials", LearningMaterialViewSet, basename="learning-material")
router.register("course-announcements", CourseAnnouncementViewSet, basename="course-announcement")
router.register("discussion-threads", DiscussionThreadViewSet, basename="discussion-thread")
router.register("course-assignments", CourseAssignmentViewSet, basename="course-assignment")
router.register("course-assignment-submissions", CourseAssignmentSubmissionViewSet, basename="course-assignment-submission")
router.register("class-groups", ClassGroupViewSet, basename="class-group")
router.register("timetable-sessions", TimetableSessionViewSet, basename="timetable-session")
router.register("lecturer-assignments", LecturerAssignmentViewSet, basename="lecturer-assignment")
router.register("registration-rules", RegistrationRuleViewSet, basename="registration-rule")
router.register("curriculum-versions", ProgrammeCurriculumVersionViewSet, basename="curriculum-version")
router.register("curriculum-courses", ProgrammeCurriculumCourseViewSet, basename="curriculum-course")
router.register("cohorts", ProgrammeCohortViewSet, basename="cohort")
router.register("student-enrolments", StudentProgrammeEnrolmentViewSet, basename="student-enrolment")
router.register("period-standings", StudentPeriodStandingViewSet, basename="period-standing")
router.register("academic-years", AcademicYearViewSet, basename="academic-year")
router.register("semesters", SemesterViewSet)
router.register("calendar-events", CalendarEventViewSet, basename="calendar-event")
urlpatterns = [path("admin/", admin.site.urls), path("api/v1/health/", HealthView.as_view(), name="health"), path("api/v1/auth/token/", TokenObtainPairView.as_view(), name="token-obtain-pair"), path("api/v1/auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"), path("api/v1/auth/applicant-register/", ApplicantRegistrationView.as_view(), name="applicant-register"), path("api/v1/me/", CurrentUserView.as_view(), name="current-user"), path("api/v1/users/", AccountDirectoryView.as_view(), name="account-directory"), path("api/v1/lecturer-accounts/", LecturerAccountListView.as_view(), name="lecturer-account-list"), path("api/v1/applicant-profile/", ApplicantProfileView.as_view(), name="applicant-profile"), path("api/v1/student-workspace/", StudentWorkspaceView.as_view(), name="student-workspace"), path("api/v1/student-registration-eligibility/", StudentRegistrationEligibilityView.as_view(), name="student-registration-eligibility"), path("api/v1/student-course-registrations/", StudentCourseRegistrationView.as_view(), name="student-course-registrations"), path("api/v1/registration-approval-queue/", RegistrationApprovalQueueView.as_view(), name="registration-approval-queue"), path("api/v1/course-class-lists/", CourseClassListView.as_view(), name="course-class-lists"), path("api/v1/student-course-registrations/<uuid:registration_id>/<str:decision>/", CourseRegistrationDecisionView.as_view(), name="course-registration-decision"), path("api/v1/public/open-cohorts/", PublicOpenCohortListView.as_view(), name="public-open-cohorts"), path("api/v1/public/institutions/<uuid:institution_id>/application-document-requirements/", PublicApplicationDocumentRequirementListView.as_view(), name="public-document-requirements"), path("api/v1/", include(router.urls))]

