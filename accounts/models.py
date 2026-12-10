from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator
from django.db import models

AVATAR_CHOICES=(
    ("","Generated initials"),
    ("photo","Uploaded image"),
    ("fox","Fox"),
    ("astronaut","Astronaut"),
    ("robot","Robot"),
    ("panda","Panda"),
)


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN="super_admin","Super Admin"; HR_MANAGER="hr_manager","HR Manager"
        OFFICE_MANAGER="office_manager","Office Manager"; DEPARTMENT_MANAGER="department_manager","Department Manager"
        TEAM_LEADER="team_leader","Team Leader"; ACCOUNTANT="accountant","Accountant"
        EMPLOYEE="employee","Employee"; AUDITOR="auditor","Auditor"
    role=models.CharField(max_length=32,choices=Role.choices,default=Role.EMPLOYEE)
    phone=models.CharField(max_length=32,blank=True)
    avatar=models.ImageField(
        upload_to="user_avatars/",
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["jpg","jpeg","png","webp"])],
    )
    avatar_choice=models.CharField(max_length=20,choices=AVATAR_CHOICES,blank=True,default="")
    mfa_secret=models.CharField(max_length=64,blank=True)
    mfa_enabled=models.BooleanField(default=False)
    must_change_password=models.BooleanField(default=False)
