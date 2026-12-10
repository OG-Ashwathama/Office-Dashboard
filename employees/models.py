from django.db import models
from django.conf import settings
from departments.models import Branch,Department,Designation
class Employee(models.Model):
    class Status(models.TextChoices):
        ACTIVE="active","Active"; ON_LEAVE="on_leave","On Leave"; SUSPENDED="suspended","Suspended"
        RESIGNED="resigned","Resigned"; TERMINATED="terminated","Terminated"; ARCHIVED="archived","Archived"
    user=models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="employee")
    employee_id=models.CharField(max_length=30,unique=True,editable=False)
    full_name=models.CharField(max_length=200); photograph=models.ImageField(upload_to="employee_photos/",blank=True)
    mobile=models.CharField(max_length=32); address=models.TextField(blank=True); date_of_birth=models.DateField(null=True,blank=True)
    emergency_contact=models.CharField(max_length=200,blank=True)
    department=models.ForeignKey(Department,on_delete=models.PROTECT); designation=models.ForeignKey(Designation,on_delete=models.PROTECT)
    employment_type=models.CharField(max_length=20,choices=[("full_time","Full Time"),("part_time","Part Time"),("contract","Contract"),("intern","Intern")])
    date_of_joining=models.DateField()
    reporting_manager=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.SET_NULL,related_name="direct_reports")
    branch=models.ForeignKey(Branch,on_delete=models.PROTECT); employment_status=models.CharField(max_length=20,choices=Status.choices,default=Status.ACTIVE)
    created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
    def save(self,*args,**kwargs):
        if not self.employee_id: self.employee_id=f"EMP-{Employee.objects.count()+1:05d}"
        super().save(*args,**kwargs)
    def __str__(self): return f"{self.employee_id} - {self.full_name}"
