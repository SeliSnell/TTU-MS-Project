import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('institutions', '0007_courseoffering_classgroup_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='LecturerAssignment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('is_primary', models.BooleanField(default=True)),
                ('starts_at', models.DateField(blank=True, null=True)),
                ('ends_at', models.DateField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('lecturer', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='course_offering_assignments', to=settings.AUTH_USER_MODEL)),
                ('offering', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='lecturer_assignments', to='institutions.courseoffering')),
            ],
            options={
                'ordering': ['offering__offering_code', '-is_primary', 'lecturer__last_name', 'lecturer__first_name'],
            },
        ),
        migrations.AddConstraint(
            model_name='lecturerassignment',
            constraint=models.UniqueConstraint(fields=('offering', 'lecturer'), name='unique_lecturer_per_offering'),
        ),
    ]
