"""Role-based access control.

`PERMISSIONS` is the catalogue; `ROLE_DEFAULTS` seeds the database once. After
that the Super Admin may change role permissions in the UI. A permission says
*what* a user may do; core.scoping says *whose records* they may do it to.
"""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from accounts.access import is_superior

PERMISSIONS = {
    "users.manage": "Create, disable and assign roles to users",
    "roles.manage": "Change role permissions",
    "org.manage": "Manage branches, departments and designations",
    "settings.manage": "Configure office settings",
    "security.manage": "Configure security policies",
    "audit.view": "View audit logs",
    "backups.manage": "Run, verify and review backups",
    "health.view": "View system health",
    "employees.view": "View employee records in scope",
    "employees.manage": "Add, edit, import and archive employees",
    "employees.export": "Export employee records",
    "attendance.view": "View attendance in scope",
    "attendance.manage": "Record and adjust attendance",
    "attendance.approve": "Approve attendance corrections",
    "shifts.manage": "Manage shifts and holidays",
    "tasks.assign": "Assign and monitor tasks",
    "work.view": "View work reports in scope",
    "work.review": "Review and comment on work reports",
    "leave.view": "View leave applications in scope",
    "leave.approve_manager": "First-level leave approval for own team",
    "leave.approve_hr": "Final HR leave approval",
    "leave.configure": "Configure leave types and balances",
    "payroll.view": "View payroll records",
    "payroll.manage": "Manage salaries, generate payroll, record payments",
    "payroll.approve": "Approve payroll",
    "documents.view": "View and download employee documents in scope",
    "documents.manage": "Upload and manage employee documents",
    "reports.view": "Run operational reports",
    "reports.export": "Export reports",
    "announcements.send": "Send announcements",
}

ROLE_NAMES = {
    "super_admin": "Super Admin",
    "hr_manager": "HR Manager",
    "office_manager": "Office Manager",
    "department_manager": "Department Manager",
    "team_leader": "Team Leader",
    "accountant": "Accountant",
    "employee": "Employee",
    "auditor": "Auditor",
}

ROLE_DEFAULTS = {
    "super_admin": list(PERMISSIONS),
    "hr_manager": [
        "employees.view", "employees.manage", "employees.export", "attendance.view",
        "attendance.manage", "attendance.approve", "shifts.manage", "work.view", "leave.view",
        "leave.approve_manager", "leave.approve_hr", "leave.configure", "documents.view",
        "documents.manage", "reports.view", "reports.export", "announcements.send",
    ],
    "office_manager": ["employees.view", "attendance.view", "work.view", "leave.view",
                       "reports.view", "reports.export"],
    "department_manager": [
        "employees.view", "attendance.view", "attendance.approve", "tasks.assign", "work.view",
        "work.review", "leave.view", "leave.approve_manager", "reports.view", "reports.export",
    ],
    "team_leader": ["employees.view", "attendance.view", "tasks.assign", "work.view",
                    "work.review", "reports.view"],
    "accountant": ["payroll.view", "payroll.manage", "reports.view", "reports.export"],
    "employee": [],
    # Read-only. Grant further *.view permissions per organisation.
    "auditor": ["audit.view", "employees.view", "attendance.view", "reports.view", "reports.export"],
}

# The auditor role can never be given anything outside this set.
READ_ONLY_PERMISSIONS = {p for p in PERMISSIONS if p.endswith((".view", ".export"))}


def permissions_for(user):
    if not user.is_authenticated or not user.is_active:
        return frozenset()
    cached = getattr(user, "_permission_cache", None)
    if cached is None:
        if is_superior(user):
            cached = frozenset(PERMISSIONS)
        elif isinstance(getattr(user,"role",None),str):
            role_code=user.role
            cached=frozenset(ROLE_DEFAULTS.get(role_code,[])) if role_code!="super_admin" else frozenset()
            if role_code == "auditor":
                cached &= READ_ONLY_PERMISSIONS
        elif getattr(user,"role",None):
            cached = frozenset(user.role.permissions.values_list("code", flat=True))
            if user.role.code == "auditor":
                cached &= READ_ONLY_PERMISSIONS
        else:
            cached = frozenset()
        user._permission_cache = cached
    return cached


def has_perm(user, *codes):
    """True when the user holds at least one of the codes."""
    return bool(permissions_for(user).intersection(codes))


def require(user, *codes):
    if not has_perm(user, *codes):
        raise PermissionDenied


def permission_required(*codes):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            require(request.user, *codes)
            return view(request, *args, **kwargs)

        return wrapper

    return decorator
