import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("institutions", "0006_studentprogrammeenrolment_unique_active_student_cohort_enrolment"),
    ]

    operations = [
        migrations.CreateModel(
            name="ApplicantProfile",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("phone_number", models.CharField(max_length=40)),
                ("date_of_birth", models.DateField(blank=True, null=True)),
                ("address", models.CharField(blank=True, max_length=240)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="applicant_profile", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["user__last_name", "user__first_name"]},
        ),
        migrations.CreateModel(
            name="AdmissionApplication",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("previous_institution", models.CharField(max_length=200)),
                ("highest_qualification", models.CharField(max_length=160)),
                ("qualification_completion_year", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("status", models.CharField(choices=[("draft", "Draft")], default="draft", editable=False, max_length=24)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("applicant", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="applications", to="admissions.applicantprofile")),
                ("intended_cohort", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="admission_applications", to="institutions.programmecohort")),
                ("programme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="admission_applications", to="institutions.programme")),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
