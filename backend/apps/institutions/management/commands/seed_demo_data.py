from datetime import date

from django.core.management.base import BaseCommand

from apps.institutions.models import (
    AcademicYear,
    CalendarTrack,
    Course,
    Department,
    Faculty,
    Institution,
    Programme,
    ProgrammeCohort,
    ProgrammeCurriculumCourse,
    ProgrammeCurriculumVersion,
    Semester,
)


class Command(BaseCommand):
    help = "Create clearly labelled illustrative Takoradi Technical University demo records."

    def handle(self, *args, **options):
        institution, _ = Institution.objects.get_or_create(
            code="TTU-DEMO",
            defaults={"name": "Takoradi Technical University (Illustrative Demo)"},
        )
        faculty, _ = Faculty.objects.get_or_create(
            institution=institution,
            code="DEMO-FAS",
            defaults={"name": "Faculty of Applied Sciences (Demo)"},
        )
        department, _ = Department.objects.get_or_create(
            faculty=faculty,
            code="DEMO-COMP",
            defaults={"name": "Department of Computing (Demo)"},
        )
        programme, _ = Programme.objects.get_or_create(
            department=department,
            code="DEMO-HND-COMP",
            defaults={"name": "HND Computing (Illustrative Programme)", "award_type": Programme.AwardType.HND},
        )
        track, _ = CalendarTrack.objects.get_or_create(
            institution=institution,
            code="DEMO-MAIN",
            defaults={"name": "Main Academic Calendar (Demo)"},
        )
        year, _ = AcademicYear.objects.get_or_create(
            calendar_track=track,
            name="2026/27-demo",
            defaults={
                "starts_on": date(2026, 9, 1),
                "ends_on": date(2027, 8, 31),
                "status": AcademicYear.Status.PUBLISHED,
            },
        )
        semesters = []
        for name, number, starts, ends, opens, closes in (
            ("Semester 1 (Demo)", 1, date(2026, 9, 1), date(2027, 1, 15), date(2026, 8, 15), date(2026, 9, 20)),
            ("Semester 2 (Demo)", 2, date(2027, 1, 16), date(2027, 8, 31), date(2027, 1, 5), date(2027, 2, 5)),
        ):
            semester, _ = Semester.objects.get_or_create(
                academic_year=year,
                number=number,
                defaults={
                    "name": name,
                    "starts_on": starts,
                    "ends_on": ends,
                    "registration_opens_on": opens,
                    "registration_closes_on": closes,
                },
            )
            semesters.append(semester)

        course, _ = Course.objects.get_or_create(
            institution=institution,
            code="DEMO-COMP-101",
            defaults={
                "title": "Computing Foundations (Illustrative Course)",
                "description": "Sample catalogue entry for development demonstrations; not an official TTU course record.",
            },
        )
        curriculum, _ = ProgrammeCurriculumVersion.objects.get_or_create(
            programme=programme,
            version="DEMO-2026.1",
            defaults={
                "name": "HND Computing Curriculum (Illustrative)",
                "effective_from": date(2026, 9, 1),
                "status": ProgrammeCurriculumVersion.Status.PUBLISHED,
            },
        )
        ProgrammeCurriculumCourse.objects.get_or_create(
            curriculum_version=curriculum,
            course=course,
            defaults={"recommended_level": 1, "recommended_period": 1, "credits": "3.00", "is_required": True},
        )
        cohort, _ = ProgrammeCohort.objects.get_or_create(
            programme=programme,
            entry_semester=semesters[0],
            defaults={
                "curriculum_version": curriculum,
                "label": "2026 Intake (Illustrative Demo)",
                "status": ProgrammeCohort.Status.OPEN,
            },
        )

        self.stdout.write(self.style.SUCCESS(
            "Seeded illustrative TTU demo structure: institution, programme, calendar, semesters, course, curriculum and intake cohort."
        ))
        self.stdout.write("No student accounts, official identifiers or institutional policy values were created.")
