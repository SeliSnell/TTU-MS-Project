from django.contrib import admin
from .models import AcademicYear, CalendarEvent, CalendarTrack, Campus, ClassGroup, Course, CourseAnnouncement, CourseAssignment, CourseOffering, Department, DiscussionReply, DiscussionThread, Faculty, Institution, LearningMaterial, LearningSpace, LecturerAssignment, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, ProgrammeCurriculumVersion, RegistrationRule, Semester, StudentPeriodStanding, StudentProgrammeEnrolment
for model in (Institution, Campus, CalendarTrack, Faculty, Department, Programme, Course, CourseOffering, LearningSpace, LearningMaterial, CourseAnnouncement, DiscussionThread, DiscussionReply, CourseAssignment, ClassGroup, LecturerAssignment, RegistrationRule, ProgrammeCurriculumVersion, ProgrammeCurriculumCourse, ProgrammeCohort, StudentProgrammeEnrolment, StudentPeriodStanding, AcademicYear, Semester, CalendarEvent):
    admin.site.register(model)

