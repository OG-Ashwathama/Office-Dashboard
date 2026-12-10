from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from employees.models import Employee
from work_management.models import DailyWorkReport
from leave_management.models import LeaveApplication
from accounts.models import User
from employees.models import Employee

class LoginForm(AuthenticationForm):
    username=forms.CharField(widget=forms.TextInput(attrs={"class":"form-control","autofocus":True}))
    password=forms.CharField(widget=forms.PasswordInput(attrs={"class":"form-control"}))

class EmployeeForm(forms.ModelForm):
    class Meta:
        model=Employee
        exclude=("employee_id","created_at","updated_at")
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for name,field in self.fields.items():
            field.widget.attrs.setdefault("class","form-control")
            if name in ("date_of_birth","date_of_joining"): field.widget=forms.DateInput(attrs={"type":"date","class":"form-control"})

class WorkReportForm(forms.ModelForm):
    class Meta:
        model=DailyWorkReport
        exclude=("employee","submitted_at","manager_comments")
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for name,field in self.fields.items():
            field.widget.attrs.setdefault("class","form-control")
            if name=="reporting_date": field.widget=forms.DateInput(attrs={"type":"date","class":"form-control"})
            if name=="start_time" or name=="end_time": field.widget=forms.TimeInput(attrs={"type":"time","class":"form-control"})

class LeaveApplicationForm(forms.ModelForm):
    class Meta:
        model=LeaveApplication
        fields=("leave_type","start_date","end_date","reason","document")
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for name,field in self.fields.items():
            field.widget.attrs.setdefault("class","form-control")
            if name in ("start_date","end_date"): field.widget=forms.DateInput(attrs={"type":"date","class":"form-control"})


class UserProfileForm(forms.ModelForm):
    class Meta:
        model=User
        fields=("first_name","last_name","email","phone","avatar","avatar_choice")
        widgets={"avatar_choice":forms.RadioSelect(attrs={"class":"avatar-choice-input"})}
        labels={"avatar":"Profile image","avatar_choice":"Avatar style"}

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for name,field in self.fields.items():
            if name!="avatar_choice":
                field.widget.attrs["class"]="form-control"
        self.fields["avatar"].widget.attrs["accept"]="image/jpeg,image/png,image/webp"
        self.fields["avatar"].help_text="JPG, PNG, or WebP; maximum size 5 MB. Clear the file to use your generated avatar."
        self.fields["avatar_choice"].help_text="Choose an animated cartoon avatar, or use your uploaded image."

    def clean_avatar_choice(self):
        choice=self.cleaned_data.get("avatar_choice")
        if choice=="photo" and not self.files.get("avatar") and not self.instance.avatar:
            raise forms.ValidationError("Upload a profile image before choosing this option.")
        return choice

    def clean_avatar(self):
        avatar=self.cleaned_data.get("avatar")
        if avatar and avatar.size>5*1024*1024:
            raise forms.ValidationError("Profile images must be 5 MB or smaller.")
        return avatar

    def save(self,commit=True):
        user=super().save(commit=False)
        if self.files.get("avatar"):
            user.avatar_choice="photo"
        elif "avatar_choice" in self.changed_data:
            user.avatar=""
        elif "avatar" in self.changed_data and not user.avatar:
            user.avatar_choice=""
        if commit:
            user.save()
        return user


class EmployeeProfileForm(forms.ModelForm):
    class Meta:
        model=Employee
        fields=("full_name","photograph","mobile","address","date_of_birth","emergency_contact")
        widgets={"date_of_birth":forms.DateInput(attrs={"type":"date"})}

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"]="form-control"


class SuperiorUserCreationForm(forms.ModelForm):
    password1=forms.CharField(label="Initial password",widget=forms.PasswordInput(attrs={"class":"form-control"}))
    password2=forms.CharField(label="Confirm initial password",widget=forms.PasswordInput(attrs={"class":"form-control"}))

    class Meta:
        model=User
        fields=("username","first_name","last_name","email","role")

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class","form-control")
        self.fields["role"].choices=[
            choice for choice in self.fields["role"].choices
            if choice[0]!=User.Role.SUPER_ADMIN
        ]

    def clean(self):
        cleaned=super().clean()
        password=cleaned.get("password1")
        confirmation=cleaned.get("password2")
        if password and confirmation:
            if password != confirmation:
                self.add_error("password2","The passwords do not match.")
            else:
                candidate=User(
                    username=cleaned.get("username",""),
                    first_name=cleaned.get("first_name",""),
                    last_name=cleaned.get("last_name",""),
                    email=cleaned.get("email",""),
                )
                validate_password(password,candidate)
        return cleaned

    def save(self,commit=True):
        user=super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        user.must_change_password=True
        if commit:
            user.save()
        return user


class EmployeeSwitchForm(forms.Form):
    username=forms.CharField(label="Superior username",widget=forms.TextInput(attrs={"class":"form-control","autocomplete":"username"}))
    password=forms.CharField(label="Superior password",widget=forms.PasswordInput(attrs={"class":"form-control","autocomplete":"current-password"}))
    employee=forms.ModelChoiceField(queryset=Employee.objects.none(),label="Employee account")

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields["employee"].queryset=Employee.objects.filter(
            employment_status=Employee.Status.ACTIVE,
            user__is_active=True,
            user__is_superuser=False,
            user__role__in=[role for role,_ in User.Role.choices if role!=User.Role.SUPER_ADMIN],
            user__must_change_password=False,
        ).select_related("user").order_by("full_name")
        self.fields["employee"].label_from_instance=lambda employee: (
            f"{employee.employee_id} - {employee.full_name} (@{employee.user.username})"
        )
        self.fields["employee"].widget.attrs["class"]="form-select"
