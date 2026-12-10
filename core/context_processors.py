from . import config
from .permissions import permissions_for

# (label, url name, any-of permissions or None for everyone signed in)
MENU = [
    ("Dashboard", "dashboard", None),
    ("Employees", "employee_list", ("employees.view",)),
    ("Attendance", "attendance", None),
    ("Daily Work", "work_reports", None),
    ("Tasks", "task_list", None),
    ("Leave Management", "leave_list", None),
    ("Shifts", "shift_list", ("shifts.manage",)),
    ("Payroll", "payroll_list", None),
    ("Documents", "document_list", None),
    ("Reports", "report_index", ("reports.view",)),
    ("Notifications", "notification_list", None),
    ("Organization", "branch_list", ("org.manage",)),
    ("Users & Roles", "user_list", ("users.manage",)),
    ("Audit Logs", "audit_list", ("audit.view",)),
    ("Backup Management", "backup_dashboard", ("backups.manage",)),
    ("Security Settings", "security_settings", ("security.manage",)),
    ("System Settings", "system_settings", ("settings.manage",)),
]


def application(request):
    user = getattr(request, "user", None)
    context = {"org_name": config.get("org_name")}
    if user is not None and user.is_authenticated:
        held = permissions_for(user)
        context["menu"] = [(label, url) for label, url, needed in MENU
                           if needed is None or held.intersection(needed)]
        context["perms_held"] = {code.replace(".", "_"): True for code in held}
        context["unread_count"] = user.notifications.filter(is_read=False).count()
    return context
