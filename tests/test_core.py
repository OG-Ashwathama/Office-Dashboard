from io import BytesIO
from tempfile import TemporaryDirectory

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import authenticate
from accounts.models import User
from audit.models import AuditLog
from departments.models import Branch,Department,Designation
from employees.models import Employee
from shifts.models import Shift,ShiftAssignment
from attendance.models import Attendance

class CoreWorkflowTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(username="employee",password="StrongPass!123",role="employee")
        branch=Branch.objects.create(name="Main",code="MAIN")
        department=Department.objects.create(branch=branch,name="Engineering",code="ENG")
        designation=Designation.objects.create(department=department,name="Developer")
        self.employee=Employee.objects.create(user=self.user,full_name="Test Employee",mobile="9999999999",
            department=department,designation=designation,employment_type="full_time",
            date_of_joining=timezone.localdate(),branch=branch)
        self.shift=Shift.objects.create(name="Day",start_time="09:00",end_time="18:00")
        ShiftAssignment.objects.create(employee=self.employee,shift=self.shift,effective_from=timezone.localdate(),assigned_by=self.user)

    def test_login_and_attendance_check_in_once(self):
        self.assertTrue(self.client.login(username="employee",password="StrongPass!123"))
        response=self.client.post(reverse("check_in"))
        self.assertEqual(response.status_code,302)
        response=self.client.post(reverse("check_in"))
        self.assertEqual(response.status_code,302)
        self.assertEqual(Attendance.objects.filter(employee=self.employee,work_date=timezone.localdate()).count(),1)

    def test_employee_is_not_archived_by_default(self):
        self.assertEqual(self.employee.employment_status,"active")

    def test_profile_edit_updates_only_signed_in_users_profile(self):
        self.client.login(username="employee",password="StrongPass!123")
        response=self.client.post(reverse("profile"),{
            "first_name":"Updated","last_name":"Person","email":"updated@example.com","phone":"1234567890",
            "full_name":"Updated Person","mobile":"1234567890","address":"New address",
            "date_of_birth":"","emergency_contact":"1234567890",
        })
        self.assertRedirects(response,reverse("profile"))
        self.user.refresh_from_db()
        self.employee.refresh_from_db()
        self.assertEqual(self.user.first_name,"Updated")
        self.assertEqual(self.user.role,"employee")
        self.assertEqual(self.user.username,"employee")
        self.assertEqual(self.employee.full_name,"Updated Person")

    def test_all_users_can_upload_avatar_and_get_generated_fallback(self):
        self.client.login(username="employee",password="StrongPass!123")
        dashboard=self.client.get(reverse("dashboard"))
        self.assertContains(dashboard,'class="avatar-generated"')
        self.assertContains(dashboard,"Quick access")
        self.assertContains(dashboard,"Account security")
        profile=self.client.get(reverse("profile"))
        self.assertContains(profile,"Fox")
        self.assertContains(profile,"Astronaut")
        self.assertContains(profile,"Panda")
        image_buffer=BytesIO()
        Image.new("RGB",(2,2),color="gray").save(image_buffer,format="PNG")
        upload=SimpleUploadedFile("avatar.png",image_buffer.getvalue(),content_type="image/png")
        profile_data={
            "first_name":"Updated","last_name":"Person","email":"updated@example.com","phone":"1234567890",
            "full_name":"Updated Person","mobile":"1234567890","address":"New address",
            "date_of_birth":"","emergency_contact":"",
        }
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response=self.client.post(reverse("profile"),{
                    **profile_data,"avatar":upload,"avatar_choice":"",
                })
                self.assertRedirects(response,reverse("profile"))
                self.user.refresh_from_db()
                self.assertTrue(self.user.avatar)
                self.assertEqual(self.user.avatar_choice,"photo")
                self.assertTrue(self.user.avatar.storage.exists(self.user.avatar.name))
                self.assertTrue(self.user.avatar.url.startswith("/media/user_avatars/"))
                response=self.client.post(reverse("profile"),{
                    **profile_data,"avatar-clear":"on","avatar_choice":"photo",
                })
                self.assertRedirects(response,reverse("profile"))
                self.user.refresh_from_db()
                self.assertFalse(self.user.avatar)
                self.assertEqual(self.user.avatar_choice,"")
                response=self.client.post(reverse("profile"),{
                    **profile_data,"avatar_choice":"fox",
                })
                self.assertRedirects(response,reverse("profile"))
                self.user.refresh_from_db()
                self.assertFalse(self.user.avatar)
                self.assertEqual(self.user.avatar_choice,"fox")
                self.assertContains(self.client.get(reverse("dashboard")),"avatar-cartoon--fox")
                response=self.client.post(reverse("profile"),{
                    **profile_data,"avatar_choice":"",
                })
                self.assertRedirects(response,reverse("profile"))
                self.user.refresh_from_db()
                self.assertEqual(self.user.avatar_choice,"")
                self.assertContains(self.client.get(reverse("dashboard")),'class="avatar-generated"')

    def test_initial_password_must_be_changed_before_using_app(self):
        self.user.must_change_password=True
        self.user.save(update_fields=["must_change_password"])
        self.client.login(username="employee",password="StrongPass!123")
        response=self.client.get(reverse("dashboard"))
        self.assertRedirects(response,reverse("password_change"))
        response=self.client.post(reverse("password_change"),{
            "old_password":"StrongPass!123",
            "new_password1":"DifferentSecure!Pass2026",
            "new_password2":"DifferentSecure!Pass2026",
        })
        self.assertRedirects(response,reverse("dashboard"))
        self.user.refresh_from_db()
        self.assertFalse(self.user.must_change_password)
        self.assertTrue(authenticate(username="employee",password="DifferentSecure!Pass2026"))

    def test_login_page_create_user_shortcut_preserves_superior_access_flow(self):
        superior=User.objects.create_superuser(
            username="Ashwathama",password="StrongPass!123",role=User.Role.SUPER_ADMIN,
        )
        superior.must_change_password=True
        superior.save(update_fields=["must_change_password"])
        login_page=self.client.get(reverse("login"))
        self.assertContains(login_page,"Create new user")
        self.assertContains(login_page,f'href="{reverse("user_management")}"')
        response=self.client.get(reverse("login"),{"next":reverse("user_management")})
        self.assertContains(response,f'name="next" value="{reverse("user_management")}"')
        response=self.client.post(reverse("login"),{
            "username":"Ashwathama","password":"StrongPass!123","next":reverse("user_management"),
        })
        self.assertEqual(response.status_code,302)
        self.assertEqual(response["Location"],reverse("user_management"))
        self.assertRedirects(self.client.get(reverse("user_management")),reverse("password_change"))
        response=self.client.post(reverse("password_change"),{
            "old_password":"StrongPass!123",
            "new_password1":"DifferentSecure!Pass2026",
            "new_password2":"DifferentSecure!Pass2026",
        })
        self.assertRedirects(response,reverse("user_management"))
        self.assertEqual(self.client.get(reverse("user_management")).status_code,200)
        self.client.logout()
        response=self.client.post(reverse("login"),{
            "username":"Ashwathama","password":"DifferentSecure!Pass2026","next":"https://example.com/",
        })
        self.assertRedirects(response,reverse("dashboard"))

    def test_same_account_can_have_simultaneous_sessions(self):
        first_device=self.client
        second_device=type(self.client)()
        self.assertTrue(first_device.login(username="employee",password="StrongPass!123"))
        self.assertTrue(second_device.login(username="employee",password="StrongPass!123"))
        self.assertEqual(first_device.get(reverse("dashboard")).status_code,200)
        self.assertEqual(second_device.get(reverse("dashboard")).status_code,200)

    def test_only_superuser_can_create_accounts_and_new_users_must_change_password(self):
        self.client.login(username="employee",password="StrongPass!123")
        self.assertEqual(self.client.get(reverse("user_management")).status_code,302)
        self.assertNotContains(self.client.get(reverse("dashboard")),"Create new user")
        self.client.logout()
        superior=User.objects.create_superuser(username="Ashwathama",password="StrongPass!123",role=User.Role.SUPER_ADMIN)
        self.client.login(username="Ashwathama",password="StrongPass!123")
        dashboard=self.client.get(reverse("dashboard"))
        self.assertContains(dashboard,"Create new user")
        self.assertContains(dashboard,f'href="{reverse("user_management")}"')
        self.assertContains(dashboard,"Today's overview")
        self.assertContains(dashboard,'class="department-progress"')
        response=self.client.post(reverse("user_management"),{
            "username":"newemployee","first_name":"New","last_name":"Employee","email":"new@example.com",
            "role":User.Role.EMPLOYEE,"password1":"Initial!StrongPass2026","password2":"Initial!StrongPass2026",
        })
        self.assertRedirects(response,reverse("user_management"))
        created=User.objects.get(username="newemployee")
        self.assertTrue(created.must_change_password)
        self.assertTrue(created.check_password("Initial!StrongPass2026"))

    def test_superior_can_switch_to_employee_and_return(self):
        self.client.login(username="employee",password="StrongPass!123")
        denied=self.client.get(reverse("switch_employee_account"))
        self.assertRedirects(denied,reverse("dashboard"))
        self.client.logout()
        superior=User.objects.create_superuser(username="Ashwathama",password="StrongPass!123",role=User.Role.SUPER_ADMIN)
        self.client.login(username="Ashwathama",password="StrongPass!123")
        response=self.client.post(reverse("switch_employee_account"),{
            "username":"Ashwathama","password":"wrong-password","employee":self.employee.pk,
        })
        self.assertEqual(response.status_code,200)
        self.assertEqual(self.client.get(reverse("dashboard")).wsgi_request.user,superior)
        self.assertFalse(AuditLog.objects.filter(action="account_switch_start").exists())
        self.assertTrue(AuditLog.objects.filter(
            action="account_switch_failed",actor_id_value=superior.pk,result="failure",
        ).exists())
        response=self.client.post(reverse("switch_employee_account"),{
            "username":"Ashwathama","password":"StrongPass!123","employee":self.employee.pk,
        })
        self.assertRedirects(response,reverse("dashboard"))
        response=self.client.get(reverse("dashboard"))
        self.assertEqual(response.wsgi_request.user,self.user)
        self.assertEqual(self.client.session["impersonator_user_id"],superior.pk)
        self.assertTrue(AuditLog.objects.filter(action="account_switch_start",actor_id_value=superior.pk).exists())
        response=self.client.post(reverse("stop_employee_account"))
        self.assertRedirects(response,reverse("dashboard"))
        response=self.client.get(reverse("dashboard"))
        self.assertEqual(response.wsgi_request.user,superior)
        self.assertNotIn("impersonator_user_id",self.client.session)

    def test_superior_logout_works(self):
        User.objects.create_superuser(username="Ashwathama",password="StrongPass!123",role=User.Role.SUPER_ADMIN)
        self.client.login(username="Ashwathama",password="StrongPass!123")
        dashboard=self.client.get(reverse("dashboard"))
        self.assertContains(dashboard,'aria-label="Log out"')
        self.assertContains(dashboard,'class="profile-circle"')
        self.assertContains(dashboard,f'href="{reverse("profile")}"')
        self.assertEqual(self.client.get("/admin/").status_code,200)
        response=self.client.post(reverse("logout"))
        self.assertRedirects(response,reverse("login"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code,302)

    def test_only_ashwathama_has_superior_access(self):
        other_superuser=User.objects.create_superuser(
            username="otheradmin",password="StrongPass!123",role=User.Role.SUPER_ADMIN,
        )
        self.client.login(username=other_superuser.username,password="StrongPass!123")
        self.assertRedirects(self.client.get(reverse("user_management")),reverse("dashboard"))
        self.assertRedirects(self.client.get(reverse("switch_employee_account")),reverse("dashboard"))
        self.assertRedirects(self.client.get(reverse("employee_list")),reverse("dashboard"))
        dashboard=self.client.get(reverse("dashboard"))
        self.assertNotContains(dashboard,reverse("user_management"))
        self.assertNotContains(dashboard,"Create new user")
        self.assertEqual(self.client.get("/admin/").status_code,302)

    def test_user_creation_form_cannot_assign_superior_role(self):
        from accounts.forms import SuperiorUserCreationForm
        form=SuperiorUserCreationForm()
        role_values={value for value,_ in form.fields["role"].choices}
        self.assertNotIn(User.Role.SUPER_ADMIN,role_values)
