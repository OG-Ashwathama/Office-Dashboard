from django.db import models
class Branch(models.Model):
    name=models.CharField(max_length=150); code=models.CharField(max_length=20,unique=True)
    address=models.TextField(blank=True); is_active=models.BooleanField(default=True)
    def __str__(self): return self.name
class Department(models.Model):
    branch=models.ForeignKey(Branch,on_delete=models.PROTECT,related_name="departments")
    name=models.CharField(max_length=150); code=models.CharField(max_length=20); is_active=models.BooleanField(default=True)
    class Meta: unique_together=("branch","code")
    def __str__(self): return self.name
class Designation(models.Model):
    department=models.ForeignKey(Department,on_delete=models.PROTECT,related_name="designations")
    name=models.CharField(max_length=150); is_active=models.BooleanField(default=True)
    def __str__(self): return self.name
