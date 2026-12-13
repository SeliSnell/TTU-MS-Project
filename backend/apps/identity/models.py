import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models

class UserManager(BaseUserManager):
    use_in_migrations = True
    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            raise ValueError("A superuser must have is_staff=True and is_superuser=True.")
        return self._create_user(email, password, **extra_fields)

class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None
    email = models.EmailField(unique=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]
    objects = UserManager()
    def __str__(self):
        return self.get_full_name() or self.email

class RoleAssignment(models.Model):
    class Role(models.TextChoices):
        PLATFORM_ADMIN = "platform_admin", "Platform administrator"
        REGISTRAR = "registrar", "Registrar"
        ACADEMIC_AFFAIRS = "academic_affairs", "Academic Affairs"
        ADMISSIONS_OFFICER = "admissions_officer", "Admissions officer"
        FINANCE_OFFICER = "finance_officer", "Finance officer"
        DEAN = "dean", "Dean"
        HOD = "hod", "Head of department"
        LECTURER = "lecturer", "Lecturer"
        STUDENT = "student", "Student"
    class Scope(models.TextChoices):
        INSTITUTION = "institution", "Institution"
        FACULTY = "faculty", "Faculty"
        DEPARTMENT = "department", "Department"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="role_assignments")
    role = models.CharField(max_length=32, choices=Role.choices)
    scope = models.CharField(max_length=16, choices=Scope.choices, default=Scope.INSTITUTION)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, null=True, blank=True, related_name="role_assignments")
    faculty = models.ForeignKey("institutions.Faculty", on_delete=models.CASCADE, null=True, blank=True, related_name="role_assignments")
    department = models.ForeignKey("institutions.Department", on_delete=models.CASCADE, null=True, blank=True, related_name="role_assignments")
    starts_at = models.DateField(null=True, blank=True)
    ends_at = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["role", "scope"]

    def clean(self):
        super().clean()
        if self.ends_at and self.starts_at and self.ends_at < self.starts_at:
            raise ValidationError({"ends_at": "The end date must be on or after the start date."})
        if self.scope == self.Scope.INSTITUTION and (self.faculty_id or self.department_id):
            raise ValidationError("Institution-scoped roles cannot specify a faculty or department.")
        if self.scope == self.Scope.FACULTY and (not self.faculty_id or self.department_id):
            raise ValidationError("Faculty-scoped roles require a faculty and cannot specify a department.")
        if self.scope == self.Scope.DEPARTMENT and not self.department_id:
            raise ValidationError("Department-scoped roles require a department.")
        if self.scope == self.Scope.INSTITUTION and self.role != self.Role.PLATFORM_ADMIN and not self.institution_id:
            raise ValidationError({"institution": "Institution-scoped roles require an institution."})
        if self.role == self.Role.PLATFORM_ADMIN and self.scope != self.Scope.INSTITUTION:
            raise ValidationError({"scope": "Platform administrator roles must be institution-scoped."})
        if self.role == self.Role.DEAN and self.scope != self.Scope.FACULTY:
            raise ValidationError({"scope": "Dean roles must be faculty-scoped."})
        if self.role == self.Role.HOD and self.scope != self.Scope.DEPARTMENT:
            raise ValidationError({"scope": "HOD roles must be department-scoped."})
        if self.role in {self.Role.REGISTRAR, self.Role.ACADEMIC_AFFAIRS, self.Role.ADMISSIONS_OFFICER, self.Role.FINANCE_OFFICER} and self.scope != self.Scope.INSTITUTION:
            raise ValidationError({"scope": "This role must be institution-scoped."})
        if self.faculty_id and self.institution_id and self.faculty.institution_id != self.institution_id:
            raise ValidationError({"faculty": "The faculty must belong to the selected institution."})
        if self.department_id:
            if self.faculty_id and self.department.faculty_id != self.faculty_id:
                raise ValidationError({"department": "The department must belong to the selected faculty."})
            if self.institution_id and self.department.faculty.institution_id != self.institution_id:
                raise ValidationError({"department": "The department must belong to the selected institution."})

