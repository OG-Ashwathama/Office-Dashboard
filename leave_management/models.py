from django.db import models
from django.conf import settings
from employees.models import Employee
class LeaveType(models.Model):
    name=models.CharField(max_length=100,unique=True); annual_quota=models.PositiveIntegerField(default=0)
    is_paid=models.BooleanField(default=True); is_active=models.BooleanField(default=True)
    def __str__(self): return self.name
class LeaveBalance(models.Model):
    employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="leave_balances")
    leave_type=models.ForeignKey(LeaveType,on_delete=models.PROTECT); year=models.PositiveIntegerField()
    opening=models.DecimalField(max_digits=6,decimal_places=2,default=0); used=models.DecimalField(max_digits=6,decimal_places=2,default=0)
    class Meta: unique_together=("employee","leave_type","year")
    @property
    def remaining(self): return self.opening-self.used
class LeaveApplication(models.Model):
    employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="leave_applications")
    leave_type=models.ForeignKey(LeaveType,on_delete=models.PROTECT); start_date=models.DateField(); end_date=models.DateField()
    reason=models.TextField(); document=models.FileField(upload_to="leave_documents/",blank=True)
    status=models.CharField(max_length=20,choices=[("pending","Pending"),("approved","Approved"),("rejected","Rejected"),("cancelled","Cancelled")],default="pending")
    reporting_manager=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.PROTECT)
    hr_reviewer=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.PROTECT,related_name="reviewed_leaves")
    decision_at=models.DateTimeField(null=True,blank=True); created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
