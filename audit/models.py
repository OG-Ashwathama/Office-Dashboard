"""Append-only, hash-chained audit log.

Each row stores a hash of its content plus the previous row's hash, so editing
or removing a row in the database is detectable with `manage.py audit_verify`.
"""
import hashlib
import json

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import models


class AuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise PermissionDenied("Audit logs cannot be modified.")

    def delete(self):
        raise PermissionDenied("Audit logs cannot be deleted.")


class AuditLog(models.Model):
    # Plain integer + name snapshot: removing a user must never rewrite history.
    actor_id_value = models.PositiveBigIntegerField(null=True, blank=True, db_index=True)
    actor_name = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=100)
    target = models.CharField(max_length=255, blank=True)
    result = models.CharField(max_length=20, default="success")
    source_ip = models.GenericIPAddressField(null=True, blank=True)
    change_summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField()
    previous_hash = models.CharField(max_length=64, blank=True)
    entry_hash = models.CharField(max_length=64)

    objects = AuditQuerySet.as_manager()

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["action", "created_at"]), models.Index(fields=["created_at"])]

    def compute_hash(self):
        payload = json.dumps(
            [self.previous_hash, self.actor_id_value, self.actor_name, self.action, self.target,
             self.result, self.source_ip, self.change_summary, self.created_at.isoformat()],
            sort_keys=True, default=str,
        )
        secret = settings.SECRET_KEY.encode()
        return hashlib.sha256(secret + payload.encode()).hexdigest()

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionDenied("Audit logs cannot be modified.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("Audit logs cannot be deleted.")


class AuditChainHead(models.Model):
    """Single locked row that serialises appends to the chain."""

    last_hash = models.CharField(max_length=64, blank=True)
