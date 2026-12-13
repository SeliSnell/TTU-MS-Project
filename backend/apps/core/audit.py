from .models import AuditEvent


def record_audit_event(*, actor, action, entity, institution_id=None, before_state=None, after_state=None, metadata=None):
    """Append a focused audit event; callers choose fields and must omit secrets."""
    if institution_id is None:
        institution_id = getattr(entity, "institution_id", None)
    return AuditEvent.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        institution_id=institution_id,
        entity_type=entity._meta.label_lower,
        entity_id=str(entity.pk),
        action=action,
        before_state=before_state,
        after_state=after_state,
        metadata=metadata or {},
    )
