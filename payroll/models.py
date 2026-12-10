from django.db import models
from django.conf import settings
from decimal import Decimal
from employees.models import Employee
class SalaryStructure(models.Model):
    name=models.CharField(max_length=100); basic_salary=models.DecimalField(max_digits=12,decimal_places=2); is_active=models.BooleanField(default=True)
class SalaryComponent(models.Model):
    structure=models.ForeignKey(SalaryStructure,on_delete=models.CASCADE,related_name="components")
    name=models.CharField(max_length=100); component_type=models.CharField(max_length=20,choices=[("earning","Earning"),("deduction","Deduction")])
    amount=models.DecimalField(max_digits=12,decimal_places=2,default=Decimal("0")); is_percentage=models.BooleanField(default=False)
class Payroll(models.Model):
    employee=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name="payrolls"); period_year=models.PositiveIntegerField(); period_month=models.PositiveIntegerField()
    basic_salary=models.DecimalField(max_digits=12,decimal_places=2); allowances=models.DecimalField(max_digits=12,decimal_places=2,default=0)
    bonuses=models.DecimalField(max_digits=12,decimal_places=2,default=0); overtime=models.DecimalField(max_digits=12,decimal_places=2,default=0)
    deductions=models.DecimalField(max_digits=12,decimal_places=2,default=0); advance_salary=models.DecimalField(max_digits=12,decimal_places=2,default=0)
    gross_salary=models.DecimalField(max_digits=12,decimal_places=2); net_salary=models.DecimalField(max_digits=12,decimal_places=2)
    status=models.CharField(max_length=20,choices=[("draft","Draft"),("approved","Approved"),("paid","Paid")],default="draft")
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.PROTECT); created_at=models.DateTimeField(auto_now_add=True)
    class Meta: unique_together=("employee","period_year","period_month")
class SalaryPayment(models.Model):
    payroll=models.OneToOneField(Payroll,on_delete=models.PROTECT,related_name="payment"); amount=models.DecimalField(max_digits=12,decimal_places=2)
    payment_date=models.DateField(); reference=models.CharField(max_length=150,blank=True)
