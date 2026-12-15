# Generated for TTU-4-04.
import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("institutions", "0014_courseannouncement_discussionthread_discussionreply_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CourseAssignment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=180)),
                ("instructions", models.TextField(blank=True)),
                ("opens_at", models.DateTimeField(blank=True, null=True)),
                ("due_at", models.DateTimeField(blank=True, null=True)),
                ("allowed_formats", models.JSONField(default=list)),
                ("status", models.CharField(choices=[("draft", "Draft"), ("published", "Published")], default="draft", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="course_assignments", to=settings.AUTH_USER_MODEL)),
                ("learning_space", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="assignments", to="institutions.learningspace")),
            ],
            options={"ordering": ["due_at", "title"]},
        ),
    ]
