from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from core.permissions import permission_required
from core.web import action, cell, paginate, table_page

from .models import AuditLog
from .services import verify_chain


@permission_required("audit.view")
def audit_list(request):
    logs = AuditLog.objects.all()
    q = request.GET.get("q", "").strip()
    if q:
        logs = logs.filter(Q(action__icontains=q) | Q(actor_name__icontains=q) | Q(target__icontains=q))

    def row(log):
        summary = ", ".join(f"{k}: {v}" for k, v in log.change_summary.items())[:200]
        return ([cell(log.created_at), cell(log.actor_name), cell(log.action), cell(log.target),
                 cell(log.result, badge="success" if log.result == "success" else "danger"),
                 cell(log.source_ip), cell(summary)], [])

    return table_page(request, "Audit Logs",
                      ["When", "Actor", "Action", "Target", "Result", "Source IP", "Changes"],
                      paginate(request, logs, 50), row, search=q,
                      buttons=[action("Verify integrity", "audit_verify", post=True)])


@permission_required("audit.view")
@require_POST
def audit_verify(request):
    ok, message = verify_chain()
    (messages.success if ok else messages.error)(request, message)
    return redirect("audit_list")
