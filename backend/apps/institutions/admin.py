from django.contrib import admin
from .models import AcademicYear, CalendarEvent, CalendarTrack, Campus, ClassGroup, Course, CourseOffering, Department, Faculty, Institution, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, ProgrammeCurriculumVersion, Semester, StudentPeriodStanding, StudentProgrammeEnrolment
for model in (Institution, Campus, CalendarTrack, Faculty, Department, Programme, Course, CourseOffering, ClassGroup, ProgrammeCurriculumVersion, ProgrammeCurriculumCourse, ProgrammeCohort, StudentProgrammeEnrolment, StudentPeriodStanding, AcademicYear, Semester, CalendarEvent):
    admin.site.register(model)

