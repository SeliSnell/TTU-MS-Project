from django.db.models import Q
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.identity.models import RoleAssignment
from .access import institution_ids_for, is_global_platform_admin
from .models import AuditEvent
from .permissions import AuditEventPermission

class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def get(self, request):
        return Response({"status": "ok", "service": "ttu-platform-api"})


class AuditEventSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()
    actor_email = serializers.EmailField(source="actor.email", read_only=True, allow_null=True)
    institution_name = serializers.CharField(source="institution.name", read_only=True, allow_null=True)
    institution_code = serializers.CharField(source="institution.code", read_only=True, allow_null=True)

    class Meta:
        model = AuditEvent
        fields = ["id", "actor_name", "actor_email", "institution", "institution_name", "institution_code", "entity_type", "entity_id", "action", "before_state", "after_state", "metadata", "created_at"]
        read_only_fields = fields

    def get_actor_name(self, event):
        if not event.actor_id:
            return "System"
        return event.actor.get_full_name() or event.actor.email


class AuditEventViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditEventSerializer
    permission_classes = [IsAuthenticated, AuditEventPermission]
    queryset = AuditEvent.objects.select_related("actor", "institution").all()

    def get_queryset(self):
        user = self.request.user
        queryset = self.queryset
        if not is_global_platform_admin(user):
            permitted_institutions = institution_ids_for(user, roles={
                RoleAssignment.Role.PLATFORM_ADMIN,
                RoleAssignment.Role.REGISTRAR,
                RoleAssignment.Role.ACADEMIC_AFFAIRS,
            })
            queryset = queryset.filter(institution_id__in=permitted_institutions)
        action = self.request.query_params.get("action")
        entity_type = self.request.query_params.get("entity_type")
        search = self.request.query_params.get("q", "").strip()
        if action:
            queryset = queryset.filter(action=action)
        if entity_type:
            queryset = queryset.filter(entity_type=entity_type)
        if search:
            queryset = queryset.filter(
                Q(action__icontains=search)
                | Q(entity_type__icontains=search)
                | Q(entity_id__icontains=search)
                | Q(actor__email__icontains=search)
                | Q(institution__name__icontains=search)
                | Q(institution__code__icontains=search)
            )
        return queryset.order_by("-created_at")

