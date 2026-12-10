"""Configurable settings: one typed definition per key, stored in SystemSetting.

Every default here is a deliberate, documented, changeable choice.
"""
import ipaddress
import zoneinfo

from django import forms

from .models import SystemSetting

WEEKDAYS = [("0", "Monday"), ("1", "Tuesday"), ("2", "Wednesday"), ("3", "Thursday"),
            ("4", "Friday"), ("5", "Saturday"), ("6", "Sunday")]


def _timezone(value):
    if value not in zoneinfo.available_timezones():
        raise forms.ValidationError("Unknown timezone. Example: Asia/Kolkata")


def _ip_list(value):
    for part in filter(None, (p.strip() for p in value.split(","))):
        try:
            ipaddress.ip_network(part, strict=False)
        except ValueError:
            raise forms.ValidationError(f"'{part}' is not a valid IP address or network.")


def char(label, default, **kw):
    kw.setdefault("required", False)
    return default, forms.CharField(label=label, max_length=500, **kw)


def integer(label, default, low, high, help_text=""):
    return default, forms.IntegerField(label=label, min_value=low, max_value=high, help_text=help_text)


def boolean(label, default, help_text=""):
    return default, forms.BooleanField(label=label, required=False, help_text=help_text)


# group -> {key: (default, form field)}
SYSTEM_GROUPS = {
    "Organization": {
        "org_name": char("Organization name", "My Organization", required=True),
        "org_address": char("Address", "", widget=forms.Textarea(attrs={"rows": 2})),
        "org_contact": char("Contact details", ""),
        "timezone": char("Office timezone", "UTC", required=True, validators=[_timezone]),
    },
    "Working time and attendance": {
        "working_days": (["0", "1", "2", "3", "4"], forms.MultipleChoiceField(
            label="Default working days", choices=WEEKDAYS, widget=forms.CheckboxSelectMultiple,
            help_text="Used for employees without a shift.")),
        "half_day_minutes": integer("Minimum minutes for a half day", 240, 30, 720),
        "full_day_minutes": integer("Minimum minutes for a full day", 420, 60, 960,
                                    "Less than this (but at least a half day) counts as a half day."),
        "max_shift_hours": integer("Hours after which an open check-in is a missed checkout", 18, 8, 36),
        "early_checkin_minutes": integer("How early staff may check in before shift start", 120, 0, 480),
        "wfh_enabled": boolean("Allow work-from-home check-in", False),
        "attendance_allowed_ips": char("Allowed office IPs for check-in", "", validators=[_ip_list],
                                       help_text="Comma separated. Leave empty to allow any network."),
    },
    "Leave and payroll": {
        "payroll_attendance_deduction": boolean(
            "Deduct pay for absences and unpaid leave", False,
            "Applies loss-of-pay to monthly payroll."),
        "payroll_month_days": integer("Days used to calculate one day's pay", 30, 20, 31),
        "currency": char("Currency code", "INR", required=True),
    },
    "Dashboard and notifications": {
        "show_birthdays": boolean("Show upcoming birthdays on the dashboard", False),
        "email_notifications": boolean("Send email notifications", False,
                                       "Needs an email provider configured in the environment."),
        "document_expiry_days": integer("Warn this many days before a document expires", 30, 1, 180),
    },
    "Backups": {
        "backup_enabled": boolean("Run scheduled backups", True),
        "backup_interval_hours": integer("Hours between backups", 24, 1, 168),
        "backup_keep_daily_days": integer("Keep daily backups for (days)", 30, 7, 365),
        "backup_keep_weekly_weeks": integer("Keep weekly backups for (weeks)", 12, 0, 104),
        "backup_keep_monthly_months": integer("Keep monthly backups for (months)", 12, 0, 120),
    },
}

SECURITY_GROUPS = {
    "Sign-in and sessions": {
        "session_timeout_minutes": integer("Sign out after minutes of inactivity", 30, 5, 720),
        "login_max_failures": integer("Failed sign-ins before temporary lock", 5, 3, 20),
        "login_lock_minutes": integer("Lock duration (minutes)", 15, 1, 1440),
        "mfa_required_roles": ([], forms.MultipleChoiceField(
            label="Roles that must use multi-factor authentication", required=False,
            widget=forms.CheckboxSelectMultiple, choices=[
                ("super_admin", "Super Admin"), ("hr_manager", "HR Manager"),
                ("office_manager", "Office Manager"), ("department_manager", "Department Manager"),
                ("team_leader", "Team Leader"), ("accountant", "Accountant"),
                ("employee", "Employee"), ("auditor", "Auditor")])),
    },
    "Retention": {
        "audit_retention_days": integer("Keep audit logs for (days)", 2555, 365, 3650,
                                        "Older entries are removed only by the audit_prune command."),
    },
}

DEFAULTS = {key: spec[0] for groups in (SYSTEM_GROUPS, SECURITY_GROUPS)
            for fields in groups.values() for key, spec in fields.items()}


def get(key):
    row = SystemSetting.objects.filter(key=key).values_list("value", flat=True).first()
    return DEFAULTS[key] if row is None else row


def set_value(key, value):
    if key not in DEFAULTS:
        raise KeyError(key)
    SystemSetting.objects.update_or_create(key=key, defaults={"value": value})
