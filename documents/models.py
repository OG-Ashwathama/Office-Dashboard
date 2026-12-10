from django.db import models
from django.conf import settings
from employees.models import Employee
class EmployeeDocument(models.Model):
    employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="documents")
    category=models.CharField(max_length=100); title=models.CharField(max_length=200)
    file=models.FileField(upload_to="employee_documents/")
    expiry_date=models.DateField(null=True,blank=True); version=models.PositiveIntegerField(default=1)
    uploaded_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT); uploaded_at=models.DateTimeField(auto_now_add=True)
