import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class Institution(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=32, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["name"]
    def __str__(self):
        return self.name

class CalendarTrack(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="calendar_tracks")
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=32)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["institution", "code"], name="unique_calendar_track_per_institution")]
    def __str__(self):
        return f"{self.institution.code} — {self.name}"

class Campus(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="campuses")
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=32)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["institution", "code"], name="unique_campus_code_per_institution")]
    def __str__(self):
        return f"{self.name} ({self.institution.code})"

class Faculty(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="faculties")
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=32)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["institution", "code"], name="unique_faculty_code_per_institution")]
    def __str__(self):
        return self.name

class Department(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    faculty = models.ForeignKey(Faculty, on_delete=models.PROTECT, related_name="departments")
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=32)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["faculty", "code"], name="unique_department_code_per_faculty")]
    @property
    def institution(self):
        return self.faculty.institution
    def __str__(self):
        return self.name

class Programme(models.Model):
    class AwardType(models.TextChoices):
        HND = "hnd", "HND"
        BTECH = "btech", "BTech"
        OTHER = "other", "Other"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="programmes")
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=32)
    award_type = models.CharField(max_length=16, choices=AwardType.choices, default=AwardType.OTHER)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["department", "code"], name="unique_programme_code_per_department")]
    def __str__(self):
        return self.name

class Course(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="courses")
    code = models.CharField(max_length=32)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["institution", "code"], name="unique_course_code_per_institution")]
    def __str__(self):
        return f"{self.code} — {self.title}"

class ProgrammeCurriculumVersion(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        RETIRED = "retired", "Retired"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, related_name="curriculum_versions")
    version = models.CharField(max_length=32)
    name = models.CharField(max_length=160)
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["programme__name", "-effective_from", "version"]
        constraints = [models.UniqueConstraint(fields=["programme", "version"], name="unique_curriculum_version_per_programme")]
    def clean(self):
        super().clean()
        if self.effective_from and self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "The curriculum version must end on or after its effective date."})
    def transition_to(self, new_status):
        allowed = {
            self.Status.DRAFT: {self.Status.PUBLISHED},
            self.Status.PUBLISHED: {self.Status.RETIRED},
            self.Status.RETIRED: set(),
        }
        if new_status == self.status:
            return
        if new_status not in allowed.get(self.status, set()):
            raise ValidationError({"status": f"A curriculum version cannot move from {self.status} to {new_status}."})
        if new_status == self.Status.PUBLISHED and not self.effective_from:
            raise ValidationError({"effective_from": "Set an effective date before publishing this curriculum version."})
        if new_status == self.Status.PUBLISHED and not self.curriculum_courses.exists():
            raise ValidationError({"courses": "Add at least one course requirement before publishing this curriculum version."})
        self.status = new_status
        self.full_clean()
        self.save(update_fields=["status"])
    def __str__(self):
        return f"{self.programme.code} — {self.version}: {self.name}"

class ProgrammeCurriculumCourse(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    curriculum_version = models.ForeignKey(ProgrammeCurriculumVersion, on_delete=models.PROTECT, related_name="curriculum_courses")
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="curriculum_entries")
    recommended_level = models.PositiveSmallIntegerField(null=True, blank=True)
    recommended_period = models.PositiveSmallIntegerField(null=True, blank=True)
    credits = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_required = models.BooleanField(default=True)
    notes = models.CharField(max_length=240, blank=True)
    class Meta:
        ordering = ["recommended_level", "recommended_period", "course__code"]
        constraints = [models.UniqueConstraint(fields=["curriculum_version", "course"], name="unique_course_per_curriculum_version")]
    def clean(self):
        super().clean()
        if self.recommended_level is not None and self.recommended_level < 1:
            raise ValidationError({"recommended_level": "Recommended level must be a positive number."})
        if self.recommended_period is not None and self.recommended_period < 1:
            raise ValidationError({"recommended_period": "Recommended period must be a positive number."})
        if self.credits is not None and self.credits < 0:
            raise ValidationError({"credits": "Credits cannot be negative."})
        if self.curriculum_version_id and self.course_id:
            programme_institution = self.curriculum_version.programme.department.faculty.institution_id
            if self.course.institution_id != programme_institution:
                raise ValidationError({"course": "The course and curriculum programme must belong to the same institution."})
    def __str__(self):
        return f"{self.curriculum_version} — {self.course.code}"

class AcademicYear(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CLOSED = "closed", "Closed"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    calendar_track = models.ForeignKey(CalendarTrack, on_delete=models.PROTECT, related_name="academic_years")
    name = models.CharField(max_length=32)
    starts_on = models.DateField()
    ends_on = models.DateField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    class Meta:
        ordering = ["-starts_on"]
        constraints = [models.UniqueConstraint(fields=["calendar_track", "name"], name="unique_academic_year_per_track")]
    @property
    def institution(self):
        return self.calendar_track.institution
    @property
    def institution_id(self):
        return self.calendar_track.institution_id
    @property
    def is_current(self):
        from django.utils import timezone
        today = timezone.localdate()
        return self.status == self.Status.PUBLISHED and self.starts_on <= today <= self.ends_on
    def clean(self):
        super().clean()
        if self.ends_on and self.starts_on and self.ends_on < self.starts_on:
            raise ValidationError({"ends_on": "The academic year must end on or after its start date."})
    def transition_to(self, new_status):
        allowed = {
            self.Status.DRAFT: {self.Status.PUBLISHED},
            self.Status.PUBLISHED: {self.Status.CLOSED},
            self.Status.CLOSED: set(),
        }
        if new_status == self.status:
            return
        if new_status not in allowed.get(self.status, set()):
            raise ValidationError({"status": f"An academic year cannot move from {self.status} to {new_status}."})
        self.status = new_status
        self.full_clean()
        self.save(update_fields=["status"])
    def __str__(self):
        return f"{self.calendar_track.name} — {self.name}"

class Semester(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="semesters")
    name = models.CharField(max_length=64)
    number = models.PositiveSmallIntegerField()
    starts_on = models.DateField()
    ends_on = models.DateField()
    registration_opens_on = models.DateField(null=True, blank=True)
    registration_closes_on = models.DateField(null=True, blank=True)
    class Meta:
        ordering = ["academic_year__starts_on", "number"]
        constraints = [models.UniqueConstraint(fields=["academic_year", "number"], name="unique_semester_number_per_year")]
    def clean(self):
        super().clean()
        if self.ends_on and self.starts_on and self.ends_on < self.starts_on:
            raise ValidationError({"ends_on": "The semester must end on or after its start date."})
        if self.academic_year_id and self.starts_on and self.ends_on:
            year = self.academic_year
            if self.starts_on < year.starts_on or self.ends_on > year.ends_on:
                raise ValidationError("The semester dates must fall within the academic year.")
        if self.registration_opens_on and self.registration_closes_on and self.registration_closes_on < self.registration_opens_on:
            raise ValidationError({"registration_closes_on": "Registration must close on or after it opens."})
        if self.registration_opens_on and self.starts_on and self.registration_opens_on > self.starts_on:
            raise ValidationError({"registration_opens_on": "Registration cannot open after the semester starts."})
        if self.registration_closes_on and self.ends_on and self.registration_closes_on > self.ends_on:
            raise ValidationError({"registration_closes_on": "Registration cannot close after the semester ends."})
    def __str__(self):
        return f"{self.academic_year.name} — {self.name}"

class CourseOffering(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        OPEN = "open", "Open for registration"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="offerings")
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="course_offerings")
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, null=True, blank=True, related_name="course_offerings")
    curriculum_requirement = models.ForeignKey(ProgrammeCurriculumCourse, on_delete=models.PROTECT, null=True, blank=True, related_name="course_offerings")
    offering_code = models.CharField(max_length=48)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PLANNED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["semester__starts_on", "course__code", "offering_code"]
        constraints = [models.UniqueConstraint(fields=["semester", "offering_code"], name="unique_offering_code_per_semester")]

    @property
    def institution_id(self):
        return self.course.institution_id

    @property
    def is_available(self):
        return self.status == self.Status.OPEN

    def clean(self):
        super().clean()
        if self.course_id and self.semester_id and self.course.institution_id != self.semester.academic_year.calendar_track.institution_id:
            raise ValidationError({"semester": "The course and academic period must belong to the same institution."})
        if self.programme_id and self.course_id and self.programme.department.faculty.institution_id != self.course.institution_id:
            raise ValidationError({"programme": "The programme and course must belong to the same institution."})
        if self.curriculum_requirement_id:
            requirement = self.curriculum_requirement
            if self.course_id and requirement.course_id != self.course_id:
                raise ValidationError({"curriculum_requirement": "The curriculum requirement must refer to this course."})
            curriculum = requirement.curriculum_version
            if self.programme_id and curriculum.programme_id != self.programme_id:
                raise ValidationError({"curriculum_requirement": "The curriculum requirement must belong to the selected programme."})
            if not self.programme_id:
                raise ValidationError({"programme": "Select the programme associated with this curriculum requirement."})
            if curriculum.status != ProgrammeCurriculumVersion.Status.PUBLISHED:
                raise ValidationError({"curriculum_requirement": "Only a published curriculum requirement can be linked to an offering."})
            if self.semester_id:
                period_start = self.semester.starts_on
                if curriculum.effective_from and period_start < curriculum.effective_from:
                    raise ValidationError({"curriculum_requirement": "The curriculum is not effective for this academic period."})
                if curriculum.effective_to and period_start > curriculum.effective_to:
                    raise ValidationError({"curriculum_requirement": "The curriculum is no longer effective for this academic period."})

    def transition_to(self, new_status):
        allowed = {
            self.Status.PLANNED: {self.Status.OPEN},
            self.Status.OPEN: {self.Status.CLOSED},
            self.Status.CLOSED: set(),
        }
        if new_status == self.status:
            return
        if new_status not in allowed.get(self.status, set()):
            raise ValidationError({"status": f"A course offering cannot move from {self.status} to {new_status}."})
        if new_status == self.Status.OPEN:
            if not self.course.is_active:
                raise ValidationError({"course": "An inactive catalogue course cannot be offered."})
            if self.semester.academic_year.status != AcademicYear.Status.PUBLISHED:
                raise ValidationError({"semester": "Publish the academic year before opening its course offerings."})
        self.status = new_status
        self.full_clean()
        self.save(update_fields=["status"])

    def __str__(self):
        return f"{self.offering_code} — {self.course.code} ({self.semester})"

class ClassGroup(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    offering = models.ForeignKey(CourseOffering, on_delete=models.PROTECT, related_name="class_groups")
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=120)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["offering__offering_code", "code"]
        constraints = [models.UniqueConstraint(fields=["offering", "code"], name="unique_class_group_code_per_offering")]

    @property
    def institution_id(self):
        return self.offering.institution_id

    def clean(self):
        super().clean()
        if self.capacity is not None and self.capacity < 1:
            raise ValidationError({"capacity": "Class group capacity must be a positive number."})
        if self.offering_id and self.offering.status != CourseOffering.Status.PLANNED:
            raise ValidationError({"offering": "Class groups can only be configured while the offering is planned."})

    def __str__(self):
        return f"{self.offering.offering_code} — {self.code}: {self.name}"

class CalendarEvent(models.Model):
    class EventType(models.TextChoices):
        TEACHING = "teaching", "Teaching period"
        ADD_DROP = "add_drop", "Add/drop window"
        EXAMINATION = "examination", "Examination period"
        BREAK = "break", "Break"
        ORIENTATION = "orientation", "Orientation"
        DEADLINE = "deadline", "Deadline"
        OTHER = "other", "Other"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="events")
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT, null=True, blank=True, related_name="events")
    title = models.CharField(max_length=160)
    event_type = models.CharField(max_length=24, choices=EventType.choices, default=EventType.OTHER)
    starts_on = models.DateField()
    ends_on = models.DateField()
    description = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)
    class Meta:
        ordering = ["starts_on", "title"]
    def clean(self):
        super().clean()
        if self.ends_on and self.starts_on and self.ends_on < self.starts_on:
            raise ValidationError({"ends_on": "The event must end on or after it starts."})
        if self.academic_year_id and self.starts_on and self.ends_on:
            year = self.academic_year
            if self.starts_on < year.starts_on or self.ends_on > year.ends_on:
                raise ValidationError("The event dates must fall within the academic year.")
        if self.semester_id and self.academic_year_id and self.semester.academic_year_id != self.academic_year_id:
            raise ValidationError({"semester": "The semester must belong to the selected academic year."})
        if self.semester_id and self.starts_on and self.ends_on:
            semester = self.semester
            if self.starts_on < semester.starts_on or self.ends_on > semester.ends_on:
                raise ValidationError("The event dates must fall within the selected semester.")
    def __str__(self):
        return self.title

class ProgrammeCohort(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, related_name="cohorts")
    curriculum_version = models.ForeignKey(ProgrammeCurriculumVersion, on_delete=models.PROTECT, related_name="cohorts")
    entry_semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="cohorts")
    label = models.CharField(max_length=120)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PLANNED)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-entry_semester__starts_on", "programme__name", "label"]
        constraints = [
            models.UniqueConstraint(fields=["programme", "entry_semester"], name="unique_programme_cohort_per_entry_semester"),
            models.UniqueConstraint(fields=["programme", "label"], name="unique_cohort_label_per_programme"),
        ]
    def clean(self):
        super().clean()
        if self.programme_id and self.curriculum_version_id and self.curriculum_version.programme_id != self.programme_id:
            raise ValidationError({"curriculum_version": "The curriculum version must belong to the selected programme."})
        if self.curriculum_version_id and self.entry_semester_id:
            version = self.curriculum_version
            if version.effective_from and self.entry_semester.starts_on < version.effective_from:
                raise ValidationError({"curriculum_version": "The curriculum is not effective by the cohort's entry date."})
            if version.effective_to and self.entry_semester.starts_on > version.effective_to:
                raise ValidationError({"curriculum_version": "The curriculum is no longer effective by the cohort's entry date."})
    def transition_to(self, new_status):
        allowed = {
            self.Status.PLANNED: {self.Status.OPEN},
            self.Status.OPEN: {self.Status.CLOSED},
            self.Status.CLOSED: set(),
        }
        if new_status == self.status:
            return
        if new_status not in allowed.get(self.status, set()):
            raise ValidationError({"status": f"A cohort cannot move from {self.status} to {new_status}."})
        if new_status == self.Status.OPEN:
            if self.curriculum_version.status != ProgrammeCurriculumVersion.Status.PUBLISHED:
                raise ValidationError({"curriculum_version": "Publish the curriculum version before opening this cohort."})
            if self.entry_semester.academic_year.status != AcademicYear.Status.PUBLISHED:
                raise ValidationError({"entry_semester": "The entry academic year must be published before opening this cohort."})
        self.status = new_status
        self.full_clean()
        self.save(update_fields=["status"])
    def __str__(self):
        return f"{self.programme.code} — {self.label}"

class StudentProgrammeEnrolment(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"
        COMPLETED = "completed", "Completed"
        WITHDRAWN = "withdrawn", "Withdrawn"
        TRANSFERRED = "transferred", "Transferred"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="programme_enrolments")
    cohort = models.ForeignKey(ProgrammeCohort, on_delete=models.PROTECT, related_name="student_enrolments")
    start_semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="programme_enrolment_starts")
    effective_from = models.DateField()
    end_semester = models.ForeignKey(Semester, on_delete=models.PROTECT, null=True, blank=True, related_name="programme_enrolment_ends")
    effective_to = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    end_reason = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_programme_enrolments")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-effective_from", "student__email"]
        constraints = [
            models.UniqueConstraint(fields=["student", "cohort", "effective_from"], name="unique_student_cohort_enrolment_start"),
            models.UniqueConstraint(fields=["student", "cohort"], condition=models.Q(status="active"), name="unique_active_student_cohort_enrolment"),
        ]
    @property
    def institution_id(self):
        return self.cohort.programme.department.faculty.institution_id
    def clean(self):
        super().clean()
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "An enrolment cannot end before it starts."})
        if self.status == self.Status.ACTIVE and (self.effective_to or self.end_semester_id or self.end_reason):
            raise ValidationError({"effective_to": "Active enrolments cannot have end-period details."})
        if self.status != self.Status.ACTIVE and not self.effective_to:
            raise ValidationError({"effective_to": "A non-active enrolment requires an effective end date."})
        if self.student_id and self.cohort_id and self.effective_from:
            overlapping = type(self).objects.filter(student_id=self.student_id, cohort_id=self.cohort_id).exclude(pk=self.pk)
            overlapping = overlapping.filter(models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=self.effective_from))
            if self.effective_to:
                overlapping = overlapping.filter(effective_from__lte=self.effective_to)
            if overlapping.exists():
                raise ValidationError({"effective_from": "This student already has an overlapping enrolment history record for this cohort."})
        if self.start_semester_id and self.cohort_id:
            entry_semester = self.cohort.entry_semester
            cohort_track_id = entry_semester.academic_year.calendar_track_id
            start_track_id = self.start_semester.academic_year.calendar_track_id
            if start_track_id != cohort_track_id:
                raise ValidationError({"start_semester": "The start period must use the cohort's calendar track."})
            if self.start_semester.starts_on < entry_semester.starts_on:
                raise ValidationError({"start_semester": "The enrolment start period cannot precede the cohort entry period."})
            if self.effective_from > self.start_semester.ends_on:
                raise ValidationError({"effective_from": "The enrolment start date must fall on or before the end of its start period."})
        if self.end_semester_id and self.cohort_id:
            end_track_id = self.end_semester.academic_year.calendar_track_id
            if end_track_id != self.cohort.entry_semester.academic_year.calendar_track_id:
                raise ValidationError({"end_semester": "The end period must use the cohort's calendar track."})
            if self.end_semester.starts_on < self.start_semester.starts_on:
                raise ValidationError({"end_semester": "The end period cannot precede the start period."})
            if self.effective_to and self.effective_to < self.end_semester.starts_on:
                raise ValidationError({"effective_to": "The enrolment end date cannot precede its end period."})
    def end_enrolment(self, status, effective_to, end_semester=None, reason=""):
        if self.status != self.Status.ACTIVE or status not in {
            self.Status.SUSPENDED, self.Status.COMPLETED, self.Status.WITHDRAWN, self.Status.TRANSFERRED,
        }:
            raise ValidationError({"status": f"An enrolment cannot move from {self.status} to {status}. Start a new record for a later enrolment."})
        self.status = status
        self.effective_to = effective_to
        self.end_semester = end_semester
        self.end_reason = reason
        self.full_clean()
        self.save(update_fields=["status", "effective_to", "end_semester", "end_reason"])
    def __str__(self):
        return f"{self.student} — {self.cohort} ({self.status})"

class StudentPeriodStanding(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrolment = models.ForeignKey(StudentProgrammeEnrolment, on_delete=models.PROTECT, related_name="period_standings")
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="student_standings")
    level = models.PositiveSmallIntegerField()
    standing = models.CharField(max_length=64, help_text="Institution-defined standing code; TTU values are pending confirmation.")
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="recorded_period_standings")
    recorded_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["semester__starts_on", "enrolment__student__email"]
        constraints = [models.UniqueConstraint(fields=["enrolment", "semester"], name="unique_enrolment_standing_per_semester")]
    @property
    def institution_id(self):
        return self.enrolment.institution_id
    def clean(self):
        super().clean()
        if self.level < 1:
            raise ValidationError({"level": "Academic level must be a positive number."})
        if self.enrolment_id and self.semester_id:
            enrolment = self.enrolment
            cohort_track_id = enrolment.cohort.entry_semester.academic_year.calendar_track_id
            semester_track_id = self.semester.academic_year.calendar_track_id
            if semester_track_id != cohort_track_id:
                raise ValidationError({"semester": "The standing period must use the enrolment cohort's calendar track."})
            if self.semester.starts_on < enrolment.start_semester.starts_on:
                raise ValidationError({"semester": "A standing period cannot precede the enrolment's start period."})
            if enrolment.effective_to and self.semester.starts_on > enrolment.effective_to:
                raise ValidationError({"semester": "A standing period cannot follow the enrolment end date."})
    def __str__(self):
        return f"{self.enrolment.student} — {self.semester}: {self.standing}"

