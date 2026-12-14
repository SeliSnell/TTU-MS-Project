from django.contrib import admin
from .models import AcademicYear, CalendarEvent, CalendarTrack, Campus, ClassGroup, Course, CourseOffering, Department, Faculty, Institution, LearningSpace, LecturerAssignment, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, ProgrammeCurriculumVersion, RegistrationRule, Semester, StudentPeriodStanding, StudentProgrammeEnrolment
for model in (Institution, Campus, CalendarTrack, Faculty, Department, Programme, Course, CourseOffering, LearningSpace, ClassGroup, LecturerAssignment, RegistrationRule, ProgrammeCurriculumVersion, ProgrammeCurriculumCourse, ProgrammeCohort, StudentProgrammeEnrolment, StudentPeriodStanding, AcademicYear, Semester, CalendarEvent):
    admin.site.register(model)

