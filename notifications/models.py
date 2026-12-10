from django.db import models
from django.conf import settings
class Notification(models.Model):
    recipient=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="notifications")
    title=models.CharField(max_length=200); message=models.TextField(); link=models.CharField(max_length=300,blank=True)
    is_read=models.BooleanField(default=False); created_at=models.DateTimeField(auto_now_add=True)
