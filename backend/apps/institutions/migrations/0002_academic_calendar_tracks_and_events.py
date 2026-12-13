import django.db.models.deletion
import uuid
from django.db import migrations, models


def populate_calendar_tracks(apps, schema_editor):
    database = schema_editor.connection.alias
    Institution = apps.get_model("institutions", "Institution")
    CalendarTrack = apps.get_model("institutions", "CalendarTrack")
    AcademicYear = apps.get_model("institutions", "AcademicYear")

    for institution in Institution.objects.using(database).all().iterator():
        track, _ = CalendarTrack.objects.using(database).get_or_create(
            institution_id=institution.pk,
            code="MAIN",
            defaults={"name": "Main calendar", "is_active": True},
        )
        for year in AcademicYear.objects.using(database).filter(institution_id=institution.pk).iterator():
            year.calendar_track_id = track.pk
            if year.is_current:
                year.status = "published"
            year.save(using=database, update_fields=["calendar_track", "status"])


def restore_legacy_calendar_fields(apps, schema_editor):
    database = schema_editor.connection.alias
    AcademicYear = apps.get_model("institutions", "AcademicYear")
    for year in AcademicYear.objects.using(database).select_related("calendar_track").iterator():
        year.institution_id = year.calendar_track.institution_id
        year.is_current = year.status == "published"
        year.save(using=database, update_fields=["institution", "is_current"])


class Migration(migrations.Migration):
    dependencies = [("institutions", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="CalendarEvent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=160)),
                ("event_type", models.CharField(choices=[("teaching", "Teaching period"), ("add_drop", "Add/drop window"), ("examination", "Examination period"), ("break", "Break"), ("orientation", "Orientation"), ("deadline", "Deadline"), ("other", "Other")], default="other", max_length=24)),
                ("starts_on", models.DateField()),
                ("ends_on", models.DateField()),
                ("description", models.TextField(blank=True)),
                ("is_published", models.BooleanField(default=False)),
            ],
            options={"ordering": ["starts_on", "title"]},
        ),
        migrations.CreateModel(
            name="CalendarTrack",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=120)),
                ("code", models.CharField(max_length=32)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.AddField(
            model_name="calendartrack",
            name="institution",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="calendar_tracks", to="institutions.institution"),
        ),
        migrations.AddField(
            model_name="academicyear",
            name="calendar_track",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="academic_years", to="institutions.calendartrack"),
        ),
        migrations.AddField(
            model_name="academicyear",
            name="status",
            field=models.CharField(choices=[("draft", "Draft"), ("published", "Published"), ("closed", "Closed")], default="draft", max_length=16),
        ),
        migrations.RunPython(populate_calendar_tracks, restore_legacy_calendar_fields),
        migrations.RemoveConstraint(model_name="academicyear", name="unique_academic_year_per_institution"),
        migrations.RemoveField(model_name="academicyear", name="institution"),
        migrations.RemoveField(model_name="academicyear", name="is_current"),
        migrations.AlterField(
            model_name="academicyear",
            name="calendar_track",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="academic_years", to="institutions.calendartrack"),
        ),
        migrations.AddField(
            model_name="calendarevent",
            name="academic_year",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="events", to="institutions.academicyear"),
        ),
        migrations.AddField(
            model_name="calendarevent",
            name="semester",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="events", to="institutions.semester"),
        ),
        migrations.AddConstraint(
            model_name="academicyear",
            constraint=models.UniqueConstraint(fields=("calendar_track", "name"), name="unique_academic_year_per_track"),
        ),
        migrations.AddConstraint(
            model_name="calendartrack",
            constraint=models.UniqueConstraint(fields=("institution", "code"), name="unique_calendar_track_per_institution"),
        ),
    ]

