from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator,MaxValueValidator
from employees.models import Employee
class Task(models.Model):
    title=models.CharField(max_length=200); description=models.TextField(); assignee=models.ForeignKey(Employee,on_delete=models.PROTECT)
    assigned_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    status=models.CharField(max_length=20,choices=[("not_started","Not Started"),("in_progress","In Progress"),("completed","Completed"),("pending","Pending"),("on_hold","On Hold"),("cancelled","Cancelled")],default="not_started")
    priority=models.CharField(max_length=20,choices=[("low","Low"),("medium","Medium"),("high","High"),("urgent","Urgent")],default="medium")
    progress=models.PositiveSmallIntegerField(default=0,validators=[MinValueValidator(0),MaxValueValidator(100)])
    deadline=models.DateTimeField(null=True,blank=True); created_at=models.DateTimeField(auto_now_add=True)
class DailyWorkReport(models.Model):
    employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="work_reports"); reporting_date=models.DateField()
    task_title=models.CharField(max_length=200); task_description=models.TextField(); start_time=models.TimeField(); end_time=models.TimeField()
    priority=models.CharField(max_length=20,choices=[("low","Low"),("medium","Medium"),("high","High"),("urgent","Urgent")],default="medium")
    status=models.CharField(max_length=20,choices=[("not_started","Not Started"),("in_progress","In Progress"),("completed","Completed"),("pending","Pending"),("on_hold","On Hold"),("cancelled","Cancelled")],default="in_progress")
    progress=models.PositiveSmallIntegerField(validators=[MinValueValidator(0),MaxValueValidator(100)])
    remarks=models.TextField(blank=True); manager_comments=models.TextField(blank=True); attachments=models.FileField(upload_to="work_attachments/",blank=True)
    submitted_at=models.DateTimeField(auto_now_add=True)
class TaskComment(models.Model):
    task=models.ForeignKey(Task,on_delete=models.CASCADE,related_name="comments"); author=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    comment=models.TextField(); created_at=models.DateTimeField(auto_now_add=True)
