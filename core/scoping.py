"""Record-level access: which employees a user is allowed to see."""
from django.db.models import Q

from employees.models import Employee
from accounts.access import is_superior

# These roles work across the whole organisation.
ORG_WIDE = {"hr_manager", "accountant", "auditor"}


def own_employee(user):
    return Employee.objects.filter(user=user).first() if user.is_authenticated else None


def visible_employees(user):
    """Employees in the user's scope. Always includes the user's own record."""
    qs = Employee.objects.all()
    role_code=getattr(user,"role_code",getattr(user,"role",None))
    if is_superior(user) or role_code in ORG_WIDE:
        return qs
    me = own_employee(user)
    mine = Q(user=user)
    if role_code == "office_manager" and me:
        return qs.filter(mine | Q(branch=me.branch))
    if role_code == "department_manager":
        scope = mine | Q(reporting_manager=user) | Q(department__manager=user)
        return qs.filter(scope)
    if role_code == "team_leader":
        return qs.filter(mine | Q(reporting_manager=user))
    return qs.filter(mine)


def team_employees(user):
    """Visible employees other than the user: the people they may act upon."""
    return visible_employees(user).exclude(user=user)


def can_see_employee(user, employee):
    return visible_employees(user).filter(pk=employee.pk).exists()


def scoped(queryset, user, field="employee"):
    """Limit a queryset with an FK to Employee to the user's scope."""
    return queryset.filter(**{f"{field}__in": visible_employees(user)})
