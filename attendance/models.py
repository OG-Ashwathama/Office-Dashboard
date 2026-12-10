from django.db import models
from django.conf import settings
from employees.models import Employee
from shifts.models import Shift
class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT="present","Present"; ABSENT="absent","Absent"; HALF_DAY="half_day","Half Day"; LATE="late","Late"
        ON_LEAVE="on_leave","On Leave"; HOLIDAY="holiday","Holiday"; WEEKLY_OFF="weekly_off","Weekly Off"; WFH="wfh","Work From Home"
    employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="attendance_records")
    shift=models.ForeignKey(Shift,on_delete=models.PROTECT); work_date=models.DateField(); status=models.CharField(max_length=20,choices=Status.choices)
    check_in=models.DateTimeField(null=True,blank=True); check_out=models.DateTimeField(null=True,blank=True)
    break_minutes=models.PositiveIntegerField(default=0); working_minutes=models.PositiveIntegerField(default=0)
    correction_requested=models.BooleanField(default=False); created_at=models.DateTimeField(auto_now_add=True)
    class Meta: unique_together=("employee","shift","work_date")
class AttendanceCorrection(models.Model):
    attendance=models.ForeignKey(Attendance,on_delete=models.PROTECT,related_name="corrections")
    requested_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    requested_check_in=models.DateTimeField(null=True,blank=True); requested_check_out=models.DateTimeField(null=True,blank=True)
    reason=models.TextField(); status=models.CharField(max_length=20,choices=[("pending","Pending"),("approved","Approved"),("rejected","Rejected")],default="pending")
    reviewed_by=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.PROTECT,related_name="reviewed_attendance_corrections")
