from django.contrib import admin

from .models import AuditEvent


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action", "entity_type", "entity_id", "actor", "institution")
    list_filter = ("action", "entity_type", "institution")
    search_fields = ("entity_type", "entity_id", "actor__email", "institution__code")
    readonly_fields = ("id", "actor", "institution", "entity_type", "entity_id", "action", "before_state", "after_state", "metadata", "created_at")
    ordering = ("-created_at",)

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
