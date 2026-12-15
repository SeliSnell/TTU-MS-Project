import hashlib
import re
import zipfile
from pathlib import Path
from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.core.access import active_role_assignments, manageable_institution_ids
from apps.identity.models import RoleAssignment
from .models import AcademicYear, CalendarEvent, CalendarTrack, Campus, ClassGroup, Course, CourseAnnouncement, CourseAssignment, CourseAssignmentSubmission, CourseOffering, CourseRegistration, CourseRegistrationHistory, CourseRegistrationItem, Department, DiscussionReply, DiscussionThread, Faculty, Institution, LearningMaterial, LearningSpace, LecturerAssignment, Programme, ProgrammeCohort, ProgrammeCurriculumCourse, ProgrammeCurriculumVersion, RegistrationRule, Semester, StudentPeriodStanding, StudentProgrammeEnrolment, TimetableSession

MAX_COURSE_SUBMISSION_BYTES = 10 * 1024 * 1024
COURSE_SUBMISSION_MIME_TYPES = {
    "pdf": "application/pdf",
    "doc": "application/msword",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xls": "application/vnd.ms-excel",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "ppt": "application/vnd.ms-powerpoint",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "txt": "text/plain",
}


def clean_submission_filename(filename):
    filename = filename.replace("\\", "/").rsplit("/", 1)[-1]
    filename = re.sub(r"[^\w. -]", "_", filename, flags=re.UNICODE).strip(" .")
    return (filename or "assignment-submission")[:180]


def validate_course_submission_file(upload, assignment):
    if upload.size <= 0:
        raise serializers.ValidationError("The selected file is empty.")
    if upload.size > MAX_COURSE_SUBMISSION_BYTES:
        raise serializers.ValidationError("Submissions must be 10 MB or smaller.")
    filename = clean_submission_filename(upload.name)
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in CourseAssignment.ALLOWED_FORMATS:
        raise serializers.ValidationError("This file type is not supported.")
    if extension not in assignment.allowed_formats:
        allowed = ", ".join(item.upper() for item in assignment.allowed_formats)
        raise serializers.ValidationError(f"This assignment accepts: {allowed}.")

    upload.seek(0)
    header = upload.read(16)
    upload.seek(0)
    if extension == "pdf" and not header.startswith(b"%PDF-"):
        raise serializers.ValidationError("The file extension does not match its PDF contents.")
    if extension in {"doc", "xls", "ppt"} and not header.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        raise serializers.ValidationError("The file extension does not match a legacy Office document.")
    if extension in {"docx", "xlsx", "pptx"}:
        required_entry = {"docx": "word/document.xml", "xlsx": "xl/workbook.xml", "pptx": "ppt/presentation.xml"}[extension]
        try:
            with zipfile.ZipFile(upload) as archive:
                entries = archive.infolist()
                if len(entries) > 2000 or sum(entry.file_size for entry in entries) > 100 * 1024 * 1024:
                    raise serializers.ValidationError("This Office document contains too much expanded data.")
                if required_entry not in archive.namelist():
                    raise serializers.ValidationError("The file extension does not match its Office document contents.")
        except (zipfile.BadZipFile, OSError, RuntimeError) as error:
            raise serializers.ValidationError("Upload a valid Office document.") from error
        finally:
            upload.seek(0)
    if extension == "txt":
        try:
            content = upload.read().decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise serializers.ValidationError("Text submissions must use UTF-8 encoding.") from error
        finally:
            upload.seek(0)
        if "\x00" in content:
            raise serializers.ValidationError("The selected text file contains binary data.")

    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return {
        "original_filename": filename,
        "size_bytes": upload.size,
        "mime_type": COURSE_SUBMISSION_MIME_TYPES[extension],
        "sha256": digest.hexdigest(),
    }

class ScopedForeignKeySerializer(serializers.ModelSerializer):
    scoped_relations = {}

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return fields
        ids = manageable_institution_ids(request.user)
        if ids is None:
            return fields
        for name, (model, path) in self.scoped_relations.items():
            if name in fields:
                queryset = model.objects.all()
                fields[name].queryset = queryset.filter(**{f"{path}__in": ids}) if ids else queryset.none()
        return fields

    @staticmethod
    def validate_model(instance):
        try:
            instance.clean()
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise serializers.ValidationError(detail) from error

class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ["id", "name", "code", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]

class CampusSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"institution": (Institution, "pk")}
    class Meta:
        model = Campus
        fields = ["id", "institution", "name", "code", "is_active"]
        read_only_fields = ["id"]

class CalendarTrackSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"institution": (Institution, "pk")}
    class Meta:
        model = CalendarTrack
        fields = ["id", "institution", "name", "code", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]

class FacultySerializer(ScopedForeignKeySerializer):
    scoped_relations = {"institution": (Institution, "pk")}
    class Meta:
        model = Faculty
        fields = ["id", "institution", "name", "code", "is_active"]
        read_only_fields = ["id"]

class DepartmentSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"faculty": (Faculty, "institution_id")}
    institution = serializers.UUIDField(source="faculty.institution_id", read_only=True)
    class Meta:
        model = Department
        fields = ["id", "faculty", "institution", "name", "code", "is_active"]
        read_only_fields = ["id", "institution"]

class ProgrammeSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"department": (Department, "faculty__institution_id")}
    class Meta:
        model = Programme
        fields = ["id", "department", "name", "code", "award_type", "is_active"]
        read_only_fields = ["id"]

class CourseSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"institution": (Institution, "pk")}
    class Meta:
        model = Course
        fields = ["id", "institution", "code", "title", "description", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]

class ProgrammeCurriculumCourseSerializer(ScopedForeignKeySerializer):
    scoped_relations = {
        "curriculum_version": (ProgrammeCurriculumVersion, "programme__department__faculty__institution_id"),
        "course": (Course, "institution_id"),
    }
    class Meta:
        model = ProgrammeCurriculumCourse
        fields = ["id", "curriculum_version", "course", "recommended_level", "recommended_period", "credits", "is_required", "notes"]
        read_only_fields = ["id"]
    def validate(self, attrs):
        instance = self.instance or ProgrammeCurriculumCourse()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class ProgrammeCurriculumVersionSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"programme": (Programme, "department__faculty__institution_id")}
    class Meta:
        model = ProgrammeCurriculumVersion
        fields = ["id", "programme", "version", "name", "effective_from", "effective_to", "status", "created_at"]
        read_only_fields = ["id", "status", "created_at"]
    def validate(self, attrs):
        instance = self.instance or ProgrammeCurriculumVersion()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class AcademicYearSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"calendar_track": (CalendarTrack, "institution_id")}
    institution = serializers.UUIDField(source="calendar_track.institution_id", read_only=True)
    is_current = serializers.BooleanField(read_only=True)
    class Meta:
        model = AcademicYear
        fields = ["id", "calendar_track", "institution", "name", "starts_on", "ends_on", "status", "is_current"]
        read_only_fields = ["id", "institution", "status", "is_current"]
    def validate(self, attrs):
        instance = self.instance or AcademicYear()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class SemesterSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"academic_year": (AcademicYear, "calendar_track__institution_id")}
    class Meta:
        model = Semester
        fields = ["id", "academic_year", "name", "number", "starts_on", "ends_on", "registration_opens_on", "registration_closes_on"]
        read_only_fields = ["id"]
    def validate(self, attrs):
        instance = self.instance or Semester()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class CourseOfferingSerializer(ScopedForeignKeySerializer):
    scoped_relations = {
        "course": (Course, "institution_id"),
        "semester": (Semester, "academic_year__calendar_track__institution_id"),
        "programme": (Programme, "department__faculty__institution_id"),
        "curriculum_requirement": (ProgrammeCurriculumCourse, "curriculum_version__programme__department__faculty__institution_id"),
    }
    course_code = serializers.CharField(source="course.code", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    academic_year_name = serializers.CharField(source="semester.academic_year.name", read_only=True)
    institution = serializers.UUIDField(source="course.institution_id", read_only=True)
    is_available = serializers.BooleanField(read_only=True)

    class Meta:
        model = CourseOffering
        fields = ["id", "institution", "course", "course_code", "course_title", "semester", "semester_name", "academic_year_name", "programme", "curriculum_requirement", "offering_code", "status", "is_available", "created_at"]
        read_only_fields = ["id", "institution", "status", "is_available", "created_at"]

    def validate(self, attrs):
        instance = self.instance or CourseOffering()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class LearningSpaceSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"offering": (CourseOffering, "course__institution_id")}
    institution = serializers.UUIDField(source="offering.course.institution_id", read_only=True)
    offering_code = serializers.CharField(source="offering.offering_code", read_only=True)
    course_code = serializers.CharField(source="offering.course.code", read_only=True)
    course_title = serializers.CharField(source="offering.course.title", read_only=True)
    semester_name = serializers.CharField(source="offering.semester.name", read_only=True)
    academic_year_name = serializers.CharField(source="offering.semester.academic_year.name", read_only=True)
    my_membership_roles = serializers.SerializerMethodField()
    class Meta:
        model = LearningSpace
        fields = ["id", "institution", "offering", "offering_code", "course_code", "course_title", "semester_name", "academic_year_name", "title", "description", "status", "created_by", "created_at", "updated_at", "my_membership_roles"]
        read_only_fields = ["id", "institution", "status", "created_by", "created_at", "updated_at"]
    def get_my_membership_roles(self, space):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return []
        user = request.user
        assignments = active_role_assignments(user)
        roles = []
        if assignments.filter(role=RoleAssignment.Role.STUDENT).exists() and CourseRegistrationItem.objects.filter(
            offering=space.offering, registration__student=user,
            registration__status=CourseRegistration.Status.APPROVED,
        ).exists():
            roles.append("student")
        today = timezone.localdate()
        if assignments.filter(role=RoleAssignment.Role.LECTURER).exists() and LecturerAssignment.objects.filter(
            offering=space.offering, lecturer=user,
        ).filter(Q(starts_at__isnull=True) | Q(starts_at__lte=today)).filter(
            Q(ends_at__isnull=True) | Q(ends_at__gte=today),
        ).exists():
            roles.append("lecturer")
        return roles
    def validate(self, attrs):
        instance = self.instance or LearningSpace()
        for key, value in attrs.items():
            setattr(instance, key, value)
        offering = attrs.get("offering", instance.offering if instance.offering_id else None)
        requested_title = attrs.get("title", instance.title)
        if offering and not requested_title.strip():
            attrs["title"] = f"{offering.course.code} — {offering.course.title}"
            instance.title = attrs["title"]
        self.validate_model(instance)
        return attrs

class LearningMaterialSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    class Meta:
        model = LearningMaterial
        fields = ["id", "learning_space", "title", "description", "external_url", "created_by", "author_name", "created_at", "updated_at"]
        read_only_fields = ["id", "created_by", "author_name", "created_at", "updated_at"]
    def get_author_name(self, item):
        return item.created_by.get_full_name() or item.created_by.email
    def validate(self, attrs):
        instance = self.instance or LearningMaterial()
        for key, value in attrs.items():
            setattr(instance, key, value)
        if not (instance.description or "").strip() and not (instance.external_url or "").strip():
            raise serializers.ValidationError("Provide material notes or an external resource URL.")
        return attrs

class CourseAnnouncementSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    class Meta:
        model = CourseAnnouncement
        fields = ["id", "learning_space", "title", "body", "created_by", "author_name", "created_at", "updated_at"]
        read_only_fields = ["id", "created_by", "author_name", "created_at", "updated_at"]
    def get_author_name(self, item):
        return item.created_by.get_full_name() or item.created_by.email
    def validate(self, attrs):
        body = attrs.get("body", getattr(self.instance, "body", ""))
        if not (body or "").strip():
            raise serializers.ValidationError({"body": "Announcement text is required."})
        return attrs

class DiscussionReplySerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    class Meta:
        model = DiscussionReply
        fields = ["id", "body", "created_by", "author_name", "created_at", "updated_at"]
        read_only_fields = ["id", "created_by", "author_name", "created_at", "updated_at"]
    def get_author_name(self, item):
        return item.created_by.get_full_name() or item.created_by.email

class DiscussionThreadSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    replies = DiscussionReplySerializer(many=True, read_only=True)
    class Meta:
        model = DiscussionThread
        fields = ["id", "learning_space", "title", "body", "created_by", "author_name", "created_at", "updated_at", "replies"]
        read_only_fields = ["id", "created_by", "author_name", "created_at", "updated_at", "replies"]
    def get_author_name(self, item):
        return item.created_by.get_full_name() or item.created_by.email
    def validate(self, attrs):
        body = attrs.get("body", getattr(self.instance, "body", ""))
        if not (body or "").strip():
            raise serializers.ValidationError({"body": "Discussion text is required."})
        return attrs

class CourseAssignmentSerializer(ScopedForeignKeySerializer):
    learning_space_title = serializers.CharField(source="learning_space.title", read_only=True)
    offering_code = serializers.CharField(source="learning_space.offering.offering_code", read_only=True)
    course_code = serializers.CharField(source="learning_space.offering.course.code", read_only=True)
    class Meta:
        model = CourseAssignment
        fields = ["id", "learning_space", "learning_space_title", "offering_code", "course_code", "title", "instructions", "opens_at", "due_at", "allowed_formats", "status", "created_by", "created_at", "updated_at"]
        read_only_fields = ["id", "learning_space_title", "offering_code", "course_code", "created_by", "created_at", "updated_at"]

    def validate(self, attrs):
        instance = self.instance or CourseAssignment()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class CourseAssignmentSubmissionSerializer(ScopedForeignKeySerializer):
    assignment = serializers.PrimaryKeyRelatedField(queryset=CourseAssignment.objects.filter(status=CourseAssignment.Status.PUBLISHED))
    file = serializers.FileField(write_only=True)
    assignment_title = serializers.CharField(source="assignment.title", read_only=True)
    course_code = serializers.CharField(source="assignment.learning_space.offering.course.code", read_only=True)
    student_email = serializers.EmailField(source="student.email", read_only=True)
    student_name = serializers.SerializerMethodField()
    file_name = serializers.CharField(source="original_filename", read_only=True)
    file_format = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = CourseAssignmentSubmission
        fields = ["id", "assignment", "assignment_title", "course_code", "student", "student_name", "student_email", "submission_number", "file", "file_name", "file_format", "size_bytes", "mime_type", "submitted_at", "download_url"]
        read_only_fields = ["id", "student", "student_name", "student_email", "submission_number", "file_name", "file_format", "size_bytes", "mime_type", "submitted_at", "download_url"]

    def get_student_name(self, submission):
        return submission.student.get_full_name() or submission.student.email

    def get_file_format(self, submission):
        return Path(submission.original_filename).suffix.lower().lstrip(".")

    def get_download_url(self, submission):
        from rest_framework.reverse import reverse
        return reverse("course-assignment-submission-download", args=[submission.pk], request=self.context.get("request"))

    def validate(self, attrs):
        assignment = attrs.get("assignment")
        upload = attrs.get("file")
        if assignment and assignment.status != CourseAssignment.Status.PUBLISHED:
            raise serializers.ValidationError({"assignment": "Only published assignments accept submissions."})
        if assignment and upload:
            self.file_metadata = validate_course_submission_file(upload, assignment)
        return attrs

    def create(self, validated_data):
        upload = validated_data.pop("file")
        assignment = validated_data["assignment"]
        student = validated_data["student"]
        last_number = CourseAssignmentSubmission.objects.filter(
            assignment=assignment, student=student,
        ).order_by("-submission_number").values_list("submission_number", flat=True).first() or 0
        submission = CourseAssignmentSubmission(
            **validated_data,
            **self.file_metadata,
            submission_number=last_number + 1,
            file=upload,
        )
        self.validate_model(submission)
        submission.save()
        return submission

class ClassGroupSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"offering": (CourseOffering, "course__institution_id")}
    institution = serializers.UUIDField(source="offering.course.institution_id", read_only=True)
    offering_code = serializers.CharField(source="offering.offering_code", read_only=True)
    course_code = serializers.CharField(source="offering.course.code", read_only=True)
    semester_name = serializers.CharField(source="offering.semester.name", read_only=True)
    offering_status = serializers.CharField(source="offering.status", read_only=True)

    class Meta:
        model = ClassGroup
        fields = ["id", "institution", "offering", "offering_code", "course_code", "semester_name", "offering_status", "code", "name", "capacity", "is_available", "created_at"]
        read_only_fields = ["id", "institution", "offering_code", "course_code", "semester_name", "offering_status", "created_at"]

    def validate(self, attrs):
        instance = self.instance or ClassGroup()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class TimetableSessionSerializer(ScopedForeignKeySerializer):
    scoped_relations = {
        "offering": (CourseOffering, "course__institution_id"),
        "class_group": (ClassGroup, "offering__course__institution_id"),
    }
    institution = serializers.UUIDField(source="offering.course.institution_id", read_only=True)
    offering_code = serializers.CharField(source="offering.offering_code", read_only=True)
    course_code = serializers.CharField(source="offering.course.code", read_only=True)
    course_title = serializers.CharField(source="offering.course.title", read_only=True)
    semester_name = serializers.CharField(source="offering.semester.name", read_only=True)
    academic_year_name = serializers.CharField(source="offering.semester.academic_year.name", read_only=True)
    class_group_code = serializers.CharField(source="class_group.code", read_only=True, allow_null=True)
    day_label = serializers.CharField(source="get_day_of_week_display", read_only=True)
    activity_label = serializers.CharField(source="get_activity_type_display", read_only=True)

    class Meta:
        model = TimetableSession
        fields = ["id", "institution", "offering", "offering_code", "course_code", "course_title", "semester_name", "academic_year_name", "class_group", "class_group_code", "activity_type", "activity_label", "day_of_week", "day_label", "starts_at", "ends_at", "venue", "is_cancelled", "created_at"]
        read_only_fields = ["id", "institution", "offering_code", "course_code", "course_title", "semester_name", "academic_year_name", "class_group_code", "day_label", "activity_label", "is_cancelled", "created_at"]

    def validate(self, attrs):
        instance = self.instance or TimetableSession()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class LecturerAssignmentSerializer(ScopedForeignKeySerializer):
    scoped_relations = {"offering": (CourseOffering, "course__institution_id")}
    institution = serializers.UUIDField(source="offering.course.institution_id", read_only=True)
    offering_code = serializers.CharField(source="offering.offering_code", read_only=True)
    course_code = serializers.CharField(source="offering.course.code", read_only=True)
    course_title = serializers.CharField(source="offering.course.title", read_only=True)
    semester_name = serializers.CharField(source="offering.semester.name", read_only=True)
    lecturer_name = serializers.SerializerMethodField()
    lecturer_email = serializers.EmailField(source="lecturer.email", read_only=True)

    class Meta:
        model = LecturerAssignment
        fields = ["id", "institution", "offering", "offering_code", "course_code", "course_title", "semester_name", "lecturer", "lecturer_name", "lecturer_email", "is_primary", "starts_at", "ends_at", "created_at"]
        read_only_fields = ["id", "institution", "offering_code", "course_code", "course_title", "semester_name", "lecturer_name", "lecturer_email", "created_at"]

    def get_lecturer_name(self, assignment):
        return assignment.lecturer.get_full_name() or assignment.lecturer.email

    def validate(self, attrs):
        instance = self.instance or LecturerAssignment()
        for key, value in attrs.items():
            setattr(instance, key, value)
        lecturer = attrs.get("lecturer") if "lecturer" in attrs else instance.lecturer
        if lecturer and not active_role_assignments(lecturer).filter(role=RoleAssignment.Role.LECTURER).exists():
            raise serializers.ValidationError({"lecturer": "The selected account must have an active lecturer role."})
        self.validate_model(instance)
        return attrs

class RegistrationRuleSerializer(ScopedForeignKeySerializer):
    scoped_relations = {
        "institution": (Institution, "pk"),
        "programme": (Programme, "department__faculty__institution_id"),
        "semester": (Semester, "academic_year__calendar_track__institution_id"),
    }
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    institution_code = serializers.CharField(source="institution.code", read_only=True)
    programme_name = serializers.CharField(source="programme.name", read_only=True)
    programme_code = serializers.CharField(source="programme.code", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    academic_year_name = serializers.CharField(source="semester.academic_year.name", read_only=True)

    class Meta:
        model = RegistrationRule
        fields = ["id", "institution", "institution_name", "institution_code", "programme", "programme_name", "programme_code", "semester", "semester_name", "academic_year_name", "name", "opens_on", "closes_on", "maximum_credits", "require_prerequisites", "require_prior_passes", "require_financial_clearance", "approval_mode", "is_active", "created_at"]
        read_only_fields = ["id", "institution_name", "institution_code", "programme_name", "programme_code", "semester_name", "academic_year_name", "created_at"]

    def validate(self, attrs):
        instance = self.instance or RegistrationRule()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class CourseRegistrationItemSerializer(serializers.ModelSerializer):
    offering_code = serializers.CharField(source="offering.offering_code", read_only=True)
    course_code = serializers.CharField(source="offering.course.code", read_only=True)
    course_title = serializers.CharField(source="offering.course.title", read_only=True)
    class Meta:
        model = CourseRegistrationItem
        fields = ["id", "offering", "offering_code", "course_code", "course_title", "created_at"]
        read_only_fields = fields

class CourseRegistrationHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()
    event_label = serializers.CharField(source="get_event_type_display", read_only=True)
    class Meta:
        model = CourseRegistrationHistory
        fields = ["id", "event_type", "event_label", "from_status", "to_status", "message", "details", "actor_name", "created_at"]
        read_only_fields = fields
    def get_actor_name(self, obj):
        return obj.actor.get_full_name() or obj.actor.email

class CourseRegistrationSerializer(serializers.ModelSerializer):
    student_email = serializers.EmailField(source="student.email", read_only=True)
    student_name = serializers.SerializerMethodField()
    programme_name = serializers.CharField(source="enrolment.cohort.programme.name", read_only=True)
    programme_code = serializers.CharField(source="enrolment.cohort.programme.code", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    academic_year_name = serializers.CharField(source="semester.academic_year.name", read_only=True)
    approval_label = serializers.CharField(source="get_approval_mode_display", read_only=True)
    items = CourseRegistrationItemSerializer(many=True, read_only=True)
    history = CourseRegistrationHistorySerializer(many=True, read_only=True)
    class Meta:
        model = CourseRegistration
        fields = ["id", "student", "student_email", "student_name", "enrolment", "programme_name", "programme_code", "semester", "semester_name", "academic_year_name", "registration_rule", "approval_mode", "approval_label", "policy_snapshot", "status", "submitted_at", "reviewed_by", "reviewed_at", "review_message", "created_at", "updated_at", "items", "history"]
        read_only_fields = fields
    def get_student_name(self, obj):
        return obj.student.get_full_name() or obj.student.email

class CalendarEventSerializer(ScopedForeignKeySerializer):
    scoped_relations = {
        "academic_year": (AcademicYear, "calendar_track__institution_id"),
        "semester": (Semester, "academic_year__calendar_track__institution_id"),
    }
    class Meta:
        model = CalendarEvent
        fields = ["id", "academic_year", "semester", "title", "event_type", "starts_on", "ends_on", "description", "is_published"]
        read_only_fields = ["id", "is_published"]
    def validate(self, attrs):
        instance = self.instance or CalendarEvent()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class ProgrammeCohortSerializer(ScopedForeignKeySerializer):
    scoped_relations = {
        "programme": (Programme, "department__faculty__institution_id"),
        "curriculum_version": (ProgrammeCurriculumVersion, "programme__department__faculty__institution_id"),
        "entry_semester": (Semester, "academic_year__calendar_track__institution_id"),
    }
    class Meta:
        model = ProgrammeCohort
        fields = ["id", "programme", "curriculum_version", "entry_semester", "label", "status", "created_at"]
        read_only_fields = ["id", "status", "created_at"]
    def validate(self, attrs):
        instance = self.instance or ProgrammeCohort()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

class StudentProgrammeEnrolmentSerializer(ScopedForeignKeySerializer):
    scoped_relations = {
        "student": (get_user_model(), "role_assignments__institution_id"),
        "cohort": (ProgrammeCohort, "programme__department__faculty__institution_id"),
        "start_semester": (Semester, "academic_year__calendar_track__institution_id"),
        "end_semester": (Semester, "academic_year__calendar_track__institution_id"),
    }
    student_email = serializers.EmailField(source="student.email", read_only=True)
    student_first_name = serializers.CharField(source="student.first_name", read_only=True)
    student_last_name = serializers.CharField(source="student.last_name", read_only=True)
    cohort_label = serializers.CharField(source="cohort.label", read_only=True)
    programme_name = serializers.CharField(source="cohort.programme.name", read_only=True)
    programme_code = serializers.CharField(source="cohort.programme.code", read_only=True)
    start_period_name = serializers.CharField(source="start_semester.name", read_only=True)
    start_period_year = serializers.CharField(source="start_semester.academic_year.name", read_only=True)
    end_period_name = serializers.CharField(source="end_semester.name", read_only=True, allow_null=True)
    end_period_year = serializers.CharField(source="end_semester.academic_year.name", read_only=True, allow_null=True)
    class Meta:
        model = StudentProgrammeEnrolment
        fields = ["id", "student", "student_email", "student_first_name", "student_last_name", "cohort", "cohort_label", "programme_name", "programme_code", "start_semester", "start_period_name", "start_period_year", "effective_from", "end_semester", "end_period_name", "end_period_year", "effective_to", "status", "end_reason", "created_by", "created_at"]
        read_only_fields = ["id", "end_semester", "effective_to", "status", "end_reason", "created_by", "created_at"]
    def validate(self, attrs):
        instance = self.instance or StudentProgrammeEnrolment()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        if instance.cohort_id and instance.cohort.status != ProgrammeCohort.Status.OPEN:
            raise serializers.ValidationError({"cohort": "Only open cohorts can receive student enrolments."})
        if instance.student_id and instance.cohort_id and instance.effective_from:
            institution_id = instance.cohort.programme.department.faculty.institution_id
            assignment_exists = RoleAssignment.objects.filter(
                user_id=instance.student_id,
                role=RoleAssignment.Role.STUDENT,
                institution_id=institution_id,
            ).filter(
                Q(starts_at__isnull=True) | Q(starts_at__lte=instance.effective_from),
                Q(ends_at__isnull=True) | Q(ends_at__gte=instance.effective_from),
            ).exists()
            if not assignment_exists:
                raise serializers.ValidationError({"student": "The user must have an active student role at this institution on the enrolment start date."})
        return attrs

class EndStudentProgrammeEnrolmentSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[
        StudentProgrammeEnrolment.Status.SUSPENDED,
        StudentProgrammeEnrolment.Status.COMPLETED,
        StudentProgrammeEnrolment.Status.WITHDRAWN,
        StudentProgrammeEnrolment.Status.TRANSFERRED,
    ])
    effective_to = serializers.DateField()
    end_semester = serializers.PrimaryKeyRelatedField(queryset=Semester.objects.all(), required=False, allow_null=True)
    end_reason = serializers.CharField(required=False, allow_blank=True, default="")

class StudentPeriodStandingSerializer(ScopedForeignKeySerializer):
    scoped_relations = {
        "enrolment": (StudentProgrammeEnrolment, "cohort__programme__department__faculty__institution_id"),
        "semester": (Semester, "academic_year__calendar_track__institution_id"),
    }
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    academic_year_name = serializers.CharField(source="semester.academic_year.name", read_only=True)
    enrolment_student_email = serializers.EmailField(source="enrolment.student.email", read_only=True)
    enrolment_cohort_label = serializers.CharField(source="enrolment.cohort.label", read_only=True)
    class Meta:
        model = StudentPeriodStanding
        fields = ["id", "enrolment", "semester", "semester_name", "academic_year_name", "enrolment_student_email", "enrolment_cohort_label", "level", "standing", "notes", "recorded_by", "recorded_at"]
        read_only_fields = ["id", "recorded_by", "recorded_at"]
    def validate(self, attrs):
        instance = self.instance or StudentPeriodStanding()
        for key, value in attrs.items():
            setattr(instance, key, value)
        self.validate_model(instance)
        return attrs

