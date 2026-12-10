from django.db import models
from django.conf import settings
from departments.models import Department
class Shift(models.Model):
    name=models.CharField(max_length=100); start_time=models.TimeField(); end_time=models.TimeField()
    break_minutes=models.PositiveIntegerField(default=60); grace_minutes=models.PositiveIntegerField(default=15)
    weekly_working_days=models.JSONField(default=list); departments=models.ManyToManyField(Department,blank=True)
    is_active=models.BooleanField(default=True)
    def __str__(self): return self.name
class ShiftAssignment(models.Model):
    employee=models.ForeignKey("employees.Employee",on_delete=models.PROTECT,related_name="shift_assignments")
    shift=models.ForeignKey(Shift,on_delete=models.PROTECT); effective_from=models.DateField(); effective_to=models.DateField(null=True,blank=True)
    assigned_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
class Holiday(models.Model):
    name=models.CharField(max_length=150); date=models.DateField(); department=models.ForeignKey(Department,null=True,blank=True,on_delete=models.PROTECT)
