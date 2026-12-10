import ipaddress

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import AuditChainHead, AuditLog

# Field values that are never copied into the log; only "changed" is recorded.
SENSITIVE_FIELDS = {"password", "mfa_secret", "basic_salary", "amount", "net_salary", "gross_salary",
                    "address", "date_of_birth", "emergency_contact", "mobile", "phone", "bank_reference"}


def client_ip(request):
    if request is None:
        return None
    value = None
    if settings.TRUST_PROXY_HEADERS:
        value = request.META.get("HTTP_X_REAL_IP")
    value = value or request.META.get("REMOTE_ADDR")
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def record(request, action, target="", summary=None, result="success", actor=None):
    summary = dict(summary or {})
    if actor is None and request is not None and request.user.is_authenticated:
        impersonator_id=request.session.get("impersonator_user_id")
        if impersonator_id:
            from django.contrib.auth import get_user_model
            actor=get_user_model().objects.filter(
                pk=impersonator_id,username="Ashwathama",is_active=True,is_superuser=True,
            ).first()
            if actor:
                summary["acting_as"]=request.user.get_username()
    if actor is None and request is not None and request.user.is_authenticated:
        actor = request.user
    with transaction.atomic():
        AuditChainHead.objects.get_or_create(pk=1)
        head = AuditChainHead.objects.select_for_update().get(pk=1)
        entry = AuditLog(
            actor_id_value=actor.pk if actor else None,
            actor_name=actor.get_username() if actor else "system",
            action=action, target=str(target)[:255], result=result, source_ip=client_ip(request),
            change_summary=summary, created_at=timezone.now(), previous_hash=head.last_hash,
        )
        entry.entry_hash = entry.compute_hash()
        entry.save()
        head.last_hash = entry.entry_hash
        head.save()
    return entry


def changes(form):
    """Before/after summary of a bound ModelForm, hiding sensitive values."""
    result = {}
    for name in form.changed_data:
        if name in SENSITIVE_FIELDS:
            result[name] = "changed"
        else:
            result[name] = {"from": str(form.initial.get(name, ""))[:100],
                            "to": str(form.cleaned_data.get(name, ""))[:100]}
    return result


def verify_chain():
    """Return (ok, message). The first retained row anchors the chain."""
    previous = None
    count = 0
    for entry in AuditLog.objects.order_by("id").iterator():
        if previous is not None and entry.previous_hash != previous:
            return False, f"Chain broken before entry {entry.pk}: a record was removed or reordered."
        if entry.compute_hash() != entry.entry_hash:
            return False, f"Entry {entry.pk} has been altered."
        previous = entry.entry_hash
        count += 1
    head = AuditChainHead.objects.filter(pk=1).first()
    if head and previous is not None and head.last_hash != previous:
        return False, "The most recent entries have been removed."
    return True, f"{count} entries verified."
