from django.core.exceptions import ValidationError
from django.db import transaction

from .models import StudentIdentifierCounter, StudentIdentifierRule


@transaction.atomic
def allocate_student_identifier(*, institution, programme, entry_date):
    rules = StudentIdentifierRule.objects.select_for_update().filter(
        institution=institution, is_active=True, effective_from__lte=entry_date,
    ).filter(
        models_q_end_date(entry_date),
    )
    matches = list(rules.order_by("-effective_from", "-created_at")[:2])
    if not matches:
        raise ValidationError("No active student identifier rule covers this student's cohort entry date.")
    if len(matches) > 1:
        raise ValidationError("More than one active student identifier rule covers this date; resolve the overlapping configuration.")
    rule = matches[0]
    year = str(entry_date.year)
    bucket = year if rule.sequence_scope == StudentIdentifierRule.SequenceScope.ENTRY_YEAR else "institution"
    counter, created = StudentIdentifierCounter.objects.get_or_create(rule=rule, bucket=bucket, defaults={"next_value": 2})
    if created:
        sequence = 1
    else:
        counter = StudentIdentifierCounter.objects.select_for_update().get(pk=counter.pk)
        sequence = counter.next_value
        counter.next_value += 1
        counter.save(update_fields=["next_value"])

    values = {
        "institution_code": institution.code,
        "entry_year": year,
        "programme_code": programme.code,
        "sequence": str(sequence).zfill(rule.sequence_width),
    }
    parts = ([rule.prefix] if rule.prefix else []) + [values[component] for component in rule.components]
    identifier = rule.separator.join(parts)
    if len(identifier) > 100:
        raise ValidationError("The configured identifier exceeds the maximum supported length of 100 characters.")
    return identifier, rule


def models_q_end_date(entry_date):
    from django.db.models import Q

    return Q(effective_to__isnull=True) | Q(effective_to__gte=entry_date)
