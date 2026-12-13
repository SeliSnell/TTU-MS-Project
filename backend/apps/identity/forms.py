from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from .models import User

class InstitutionalUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")

class InstitutionalUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")

