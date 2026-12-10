from django.contrib import messages
from django.contrib.auth import authenticate,login,logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import BACKEND_SESSION_KEY
from django.db import transaction
from django.db.models import Count,Q
from django.shortcuts import get_object_or_404,redirect,render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from employees.models import Employee
from attendance.models import Attendance
from shifts.models import Shift
from leave_management.models import LeaveApplication
from work_management.models import DailyWorkReport
from notifications.models import Notification
from audit.models import AuditLog
from accounts.models import User
from accounts.access import SUPERIOR_USERNAME,is_superior
from .forms import LoginForm,EmployeeForm,WorkReportForm,LeaveApplicationForm,UserProfileForm,EmployeeProfileForm,SuperiorUserCreationForm,EmployeeSwitchForm
from audit.services import changes as audit_changes, record as record_audit

ADMIN={"super_admin","hr_manager","office_manager","department_manager","team_leader"}

def role_ok(user,*roles):
    if not user.is_authenticated:
        return False
    permitted_roles=tuple(role for role in roles if role!="super_admin")
    return is_superior(user) or user.role in permitted_roles

def safe_next_url(request,candidate=None):
    candidate=candidate or request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate,allowed_hosts={request.get_host()},require_https=request.is_secure(),
    ):
        return candidate
    return None

def login_view(request):
    next_url=safe_next_url(request)
    if request.user.is_authenticated:return redirect(next_url or "dashboard")
    form=LoginForm(request,data=request.POST or None)
    if request.method=="POST" and form.is_valid():
        user=form.get_user()
        login(request,user)
        if next_url and user.must_change_password:
            request.session["post_login_next"]=next_url
        return redirect(next_url or "dashboard")
    return render(request,"accounts/login.html",{"form":form,"next":next_url})

@login_required
@require_POST
def logout_view(request):
    record_audit(request,"logout",f"user:{request.user.pk}")
    logout(request)
    return redirect("login")

@login_required
def dashboard(request):
    today=timezone.localdate()
    context={
        "today":today,
        "unread_notifications":Notification.objects.filter(recipient=request.user,is_read=False).count(),
        "is_superior":is_superior(request.user),
    }
    if role_ok(request.user,*ADMIN):
        context.update(total_employees=Employee.objects.exclude(employment_status="archived").count(),
            active_employees=Employee.objects.filter(employment_status="active").count(),
            present_today=Attendance.objects.filter(work_date=today,status="present").count(),
            absent_today=Attendance.objects.filter(work_date=today,status="absent").count(),
            pending_leave=LeaveApplication.objects.filter(status="pending").count(),
            pending_reports=DailyWorkReport.objects.filter(reporting_date=today).count(),
            departments=Employee.objects.exclude(employment_status="archived").values("department__name").annotate(total=Count("id")))
    else:
        employee=getattr(request.user,"employee",None)
        context["employee"]=employee
        if employee:
            context.update(today_attendance=Attendance.objects.filter(employee=employee,work_date=today).first(),
                assigned_tasks=DailyWorkReport.objects.filter(employee=employee).count(),
                leave_balance=sum((x.remaining for x in employee.leave_balances.all()),0))
    return render(request,"dashboard.html",context)

@login_required
def profile(request):
    employee=getattr(request.user,"employee",None)
    if request.method=="POST":
        user_form=UserProfileForm(request.POST,request.FILES,instance=request.user)
        employee_form=EmployeeProfileForm(request.POST,request.FILES,instance=employee) if employee else None
        if user_form.is_valid() and (employee_form is None or employee_form.is_valid()):
            summary={"account":audit_changes(user_form)}
            if employee_form:
                summary["employee"]=audit_changes(employee_form)
            with transaction.atomic():
                user_form.save()
                if employee_form:
                    employee_form.save()
                record_audit(request,"profile_update",f"user:{request.user.pk}",summary)
            messages.success(request,"Your profile was updated.")
            return redirect("profile")
    else:
        user_form=UserProfileForm(instance=request.user)
        employee_form=EmployeeProfileForm(instance=employee) if employee else None
    return render(request,"accounts/profile.html",{"user_form":user_form,"employee_form":employee_form,"employee":employee})

@login_required
def password_change(request):
    form=PasswordChangeForm(request.user,request.POST or None)
    if request.method=="POST" and form.is_valid():
        with transaction.atomic():
            user=form.save()
            user.must_change_password=False
            user.save(update_fields=["must_change_password"])
            update_session_auth_hash(request,user)
            record_audit(request,"password_change",f"user:{user.pk}",{"password":"changed"})
        messages.success(request,"Your password has been changed.")
        next_url=request.session.pop("post_login_next",None)
        if safe_next_url(request,next_url):
            return redirect(next_url)
        return redirect("dashboard")
    return render(request,"accounts/password_change.html",{"form":form})

@login_required
def user_management(request):
    if not is_superior(request.user):
        messages.error(request,"Only the superior administrator can create accounts.")
        return redirect("dashboard")
    form=SuperiorUserCreationForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        with transaction.atomic():
            user=form.save()
            record_audit(request,"user_created",f"user:{user.pk}",{"username":user.username,"role":user.role})
        messages.success(request,f"Account {user.username} created. The user must change the initial password after signing in.")
        return redirect("user_management")
    users=User.objects.order_by("username")
    return render(request,"accounts/user_management.html",{"form":form,"users":users})

@login_required
@ratelimit(key="ip",rate="5/m",method="POST",block=False)
def switch_employee_account(request):
    if not is_superior(request.user) or request.session.get("impersonator_user_id"):
        messages.error(request,"Only a signed-in superior can start an employee account switch.")
        return redirect("dashboard")
    if getattr(request,"limited",False):
        messages.error(request,"Too many account-switch attempts. Wait a minute before trying again.")
        return redirect("switch_employee_account")
    form=EmployeeSwitchForm(request.POST or None,initial={"username":request.user.username})
    if request.method=="POST" and form.is_valid():
        employee=form.cleaned_data["employee"]
        superior=request.user
        authenticated_superior=authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if not authenticated_superior or authenticated_superior.pk!=superior.pk or not is_superior(authenticated_superior):
            record_audit(
                request,
                "account_switch_failed",
                f"user:{superior.pk}",
                {"reason":"superior_reauthentication_failed"},
                result="failure",
                actor=superior,
            )
            form.add_error("password","Superior credentials could not be verified.")
            return render(request,"accounts/switch_account.html",{
                "form":form,
                "has_employees":form.fields["employee"].queryset.exists(),
            })
        backend=request.session.get(BACKEND_SESSION_KEY)
        if not backend:
            messages.error(request,"Your sign-in session is invalid. Sign in again before switching accounts.")
            return redirect("login")
        with transaction.atomic():
            record_audit(request,"account_switch_start",f"employee:{employee.pk}",{
                "employee_id":employee.employee_id,"employee_username":employee.user.username,
            },actor=superior)
            login(request,employee.user,backend=backend)
            request.session["impersonator_user_id"]=superior.pk
            request.session["impersonator_username"]=superior.get_username()
            request.session["impersonator_backend"]=backend
            request.session.modified=True
        messages.info(request,f"You are now viewing the app as {employee.full_name}.")
        return redirect("dashboard")
    return render(request,"accounts/switch_account.html",{
        "form":form,
        "has_employees":form.fields["employee"].queryset.exists(),
    })

@login_required
@require_POST
def stop_employee_account(request):
    superior_id=request.session.get("impersonator_user_id")
    backend=request.session.get("impersonator_backend")
    if not superior_id or not backend:
        messages.error(request,"There is no active employee account switch.")
        return redirect("dashboard")
    superior=User.objects.filter(
        pk=superior_id,username=SUPERIOR_USERNAME,is_active=True,is_superuser=True,
    ).first()
    if not superior:
        logout(request)
        messages.error(request,"The superior account is no longer available. Please sign in again.")
        return redirect("login")
    acting_user=request.user
    with transaction.atomic():
        record_audit(request,"account_switch_stop",f"user:{acting_user.pk}",{
            "employee_username":acting_user.get_username(),
        },actor=superior)
        login(request,superior,backend=backend)
    messages.success(request,"Returned to the superior account.")
    return redirect("dashboard")

@login_required
def employee_list(request):
    if not role_ok(request.user,*{"super_admin","hr_manager","office_manager"}):return redirect("dashboard")
    employees=Employee.objects.select_related("department","designation","branch","user").exclude(employment_status="archived")
    q=request.GET.get("q","").strip()
    if q: employees=employees.filter(Q(full_name__icontains=q)|Q(employee_id__icontains=q)|Q(user__email__icontains=q))
    return render(request,"employees/list.html",{"employees":employees[:100],"query":q})

@login_required
def employee_create(request):
    if not role_ok(request.user,*{"super_admin","hr_manager"}):return redirect("dashboard")
    form=EmployeeForm(request.POST or None,request.FILES or None)
    if request.method=="POST" and form.is_valid():
        form.save();messages.success(request,"Employee created successfully.");return redirect("employee_list")
    return render(request,"employees/form.html",{"form":form})

@login_required
def attendance_page(request):
    employee=getattr(request.user,"employee",None)
    records=Attendance.objects.select_related("employee","shift").filter(work_date=timezone.localdate())
    if employee:records=records.filter(employee=employee)
    return render(request,"attendance/page.html",{"records":records,"today":timezone.localdate()})

@login_required
def check_in(request):
    employee=getattr(request.user,"employee",None)
    if not employee:messages.error(request,"No employee profile is linked.");return redirect("attendance")
    today=timezone.localdate()
    assignment=employee.shift_assignments.filter(effective_from__lte=today).filter(Q(effective_to__isnull=True)|Q(effective_to__gte=today)).select_related("shift").first()
    shift=assignment.shift if assignment else Shift.objects.filter(is_active=True).first()
    if not shift:messages.error(request,"No active shift is assigned.");return redirect("attendance")
    record=Attendance.objects.filter(employee=employee,shift=shift,work_date=today).first()
    if record and record.check_in:messages.warning(request,"Already checked in.");return redirect("attendance")
    with transaction.atomic():
        record,_=Attendance.objects.select_for_update().get_or_create(employee=employee,shift=shift,work_date=today,
            defaults={"status":"present","check_in":timezone.now()})
        if not record.check_in:record.check_in=timezone.now();record.save(update_fields=["check_in"])
    messages.success(request,"Checked in successfully.");return redirect("attendance")

@login_required
def check_out(request):
    employee=getattr(request.user,"employee",None)
    record=Attendance.objects.filter(employee=employee,work_date=timezone.localdate(),check_in__isnull=False,check_out__isnull=True).first() if employee else None
    if not record:messages.error(request,"No valid check-in found.");return redirect("attendance")
    now=timezone.now();record.check_out=now
    record.working_minutes=max(0,int((now-record.check_in).total_seconds()//60)-record.break_minutes)
    record.save(update_fields=["check_out","working_minutes"]);messages.success(request,"Checked out successfully.")
    return redirect("attendance")

@login_required
def work_page(request):
    employee=getattr(request.user,"employee",None)
    form=WorkReportForm(request.POST or None,request.FILES or None)
    if employee and request.method=="POST" and form.is_valid():
        report=form.save(commit=False);report.employee=employee;report.save()
        messages.success(request,"Daily work report submitted.");return redirect("work")
    reports=DailyWorkReport.objects.all()
    if employee and not role_ok(request.user,*ADMIN):reports=reports.filter(employee=employee)
    return render(request,"work/page.html",{"form":form,"reports":reports.order_by("-reporting_date")[:50]})

@login_required
def leave_page(request):
    employee=getattr(request.user,"employee",None)
    form=LeaveApplicationForm(request.POST or None,request.FILES or None)
    if employee and request.method=="POST" and form.is_valid():
        app=form.save(commit=False);app.employee=employee
        if LeaveApplication.objects.filter(employee=employee,status="pending",start_date__lte=app.end_date,end_date__gte=app.start_date).exists():
            messages.error(request,"An overlapping leave request already exists.")
        else:
            app.save();messages.success(request,"Leave application submitted.");return redirect("leave")
    apps=LeaveApplication.objects.select_related("employee","leave_type").all()
    if employee and not role_ok(request.user,*ADMIN):apps=apps.filter(employee=employee)
    return render(request,"leave/page.html",{"form":form,"applications":apps.order_by("-created_at")[:100]})

@login_required
def leave_decision(request,application_id):
    if not role_ok(request.user,*ADMIN):return redirect("leave")
    app=get_object_or_404(LeaveApplication,pk=application_id)
    decision=request.POST.get("decision")
    if decision not in ("approved","rejected"):messages.error(request,"Invalid decision.");return redirect("leave")
    app.status=decision;app.hr_reviewer=request.user;app.decision_at=timezone.now()
    app.save(update_fields=["status","hr_reviewer","decision_at","updated_at"])
    messages.success(request,f"Leave application {decision}.");return redirect("leave")

@login_required
def notification_list(request):
    qs=Notification.objects.filter(recipient=request.user).order_by("-created_at")
    qs.filter(is_read=False).update(is_read=True)
    return render(request,"notifications/list.html",{"notifications":qs[:100]})

@login_required
def audit_list(request):
    if not role_ok(request.user,*{"super_admin","auditor","hr_manager"}):return redirect("dashboard")
    return render(request,"audit/list.html",{"logs":AuditLog.objects.all()[:200]})
