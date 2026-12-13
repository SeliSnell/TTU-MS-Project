from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from apps.core.access import manageable_institution_ids
from apps.institutions.models import Department, Faculty, Institution
from .models import RoleAssignment

class RoleAssignmentSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return fields
        ids = manageable_institution_ids(request.user)
        if ids is None:
            return fields
        scoped_relations = {
            "institution": (Institution, "pk"),
            "faculty": (Faculty, "institution_id"),
            "department": (Department, "faculty__institution_id"),
        }
        for name, (model, path) in scoped_relations.items():
            queryset = model.objects.all()
            fields[name].queryset = queryset.filter(**{f"{path}__in": ids}) if ids else queryset.none()
        return fields

    class Meta:
        model = RoleAssignment
        fields = ["id", "user", "role", "scope", "institution", "faculty", "department", "starts_at", "ends_at", "created_at"]
        read_only_fields = ["id", "created_at"]
    def validate(self, attrs):
        instance = self.instance or RoleAssignment()
        for key, value in attrs.items():
            setattr(instance, key, value)
        request = self.context.get("request")
        if instance.role == RoleAssignment.Role.PLATFORM_ADMIN and request and not request.user.is_superuser:
            raise serializers.ValidationError({"role": "Only a Django superuser can assign the platform administrator role."})
        try:
            instance.clean()
        except DjangoValidationError as error:
            detail = error.message_dict if hasattr(error, "message_dict") else error.messages
            raise serializers.ValidationError(detail) from error
        return attrs

