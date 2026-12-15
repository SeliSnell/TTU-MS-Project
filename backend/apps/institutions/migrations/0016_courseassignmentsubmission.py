# Generated for TTU-4-05.
import apps.institutions.models
import apps.institutions.storage
import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("institutions", "0015_courseassignment"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CourseAssignmentSubmission",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("submission_number", models.PositiveSmallIntegerField()),
                ("file", models.FileField(max_length=500, storage=apps.institutions.storage.PrivateLearningSubmissionStorage(), upload_to=apps.institutions.models.course_assignment_submission_path)),
                ("original_filename", models.CharField(max_length=180)),
                ("size_bytes", models.PositiveBigIntegerField()),
                ("mime_type", models.CharField(max_length=120)),
                ("sha256", models.CharField(max_length=64)),
                ("submitted_at", models.DateTimeField(auto_now_add=True)),
                ("assignment", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="submissions", to="institutions.courseassignment")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="course_assignment_submissions", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["assignment_id", "student_id", "submission_number"]},
        ),
        migrations.AddConstraint(
            model_name="courseassignmentsubmission",
            constraint=models.UniqueConstraint(fields=("assignment", "student", "submission_number"), name="unique_course_assignment_submission_attempt"),
        ),
        migrations.AddIndex(
            model_name="courseassignmentsubmission",
            index=models.Index(fields=["assignment", "student", "submitted_at"], name="course_subm_history_idx"),
        ),
    ]
