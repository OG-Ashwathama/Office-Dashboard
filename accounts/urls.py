from django.urls import path
from . import views
urlpatterns=[
 path("login/",views.login_view,name="login"),path("logout/",views.logout_view,name="logout"),
 path("",views.dashboard,name="dashboard"),path("employees/",views.employee_list,name="employee_list"),
 path("profile/",views.profile,name="profile"),
 path("password/change/",views.password_change,name="password_change"),
 path("users/",views.user_management,name="user_management"),
 path("switch-account/",views.switch_employee_account,name="switch_employee_account"),
 path("switch-account/stop/",views.stop_employee_account,name="stop_employee_account"),
 path("employees/add/",views.employee_create,name="employee_create"),path("attendance/",views.attendance_page,name="attendance"),
 path("attendance/check-in/",views.check_in,name="check_in"),path("attendance/check-out/",views.check_out,name="check_out"),
 path("work/",views.work_page,name="work"),path("leave/",views.leave_page,name="leave"),
 path("leave/<int:application_id>/decision/",views.leave_decision,name="leave_decision"),
 path("notifications/",views.notification_list,name="notifications"),path("audit/",views.audit_list,name="audit_list"),
]
