from django.db import models
from django.conf import settings
class BackupHistory(models.Model):
    initiated_by=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.SET_NULL)
    status=models.CharField(max_length=20,choices=[("started","Started"),("success","Success"),("failed","Failed")])
    destination=models.CharField(max_length=255); size_bytes=models.PositiveBigIntegerField(null=True,blank=True)
    encrypted=models.BooleanField(default=True); verified=models.BooleanField(default=False); error_message=models.TextField(blank=True)
    created_at=models.DateTimeField(auto_now_add=True); completed_at=models.DateTimeField(null=True,blank=True)
