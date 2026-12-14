import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('institutions', '0008_lecturerassignment'),
    ]

    operations = [
        migrations.CreateModel(
            name='RegistrationRule',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=160)),
                ('opens_on', models.DateField(blank=True, null=True)),
                ('closes_on', models.DateField(blank=True, null=True)),
                ('maximum_credits', models.DecimalField(decimal_places=2, default=24, max_digits=6)),
                ('require_prerequisites', models.BooleanField(default=True)),
                ('require_prior_passes', models.BooleanField(default=True)),
                ('require_financial_clearance', models.BooleanField(default=False)),
                ('approval_mode', models.CharField(choices=[('automatic', 'Automatic approval'), ('hod', 'HOD approval'), ('dean', 'Dean approval'), ('registrar', 'Registrar approval')], default='hod', max_length=16)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('institution', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='registration_rules', to='institutions.institution')),
                ('programme', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='registration_rules', to='institutions.programme')),
                ('semester', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='registration_rules', to='institutions.semester')),
            ],
            options={'ordering': ['institution__name', 'name']},
        ),
    ]
