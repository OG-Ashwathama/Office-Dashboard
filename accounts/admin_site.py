from django.contrib import admin
from django.contrib.admin import AdminSite

from accounts.access import is_superior


class SuperiorAdminSite(AdminSite):
    def has_permission(self, request):
        return is_superior(request.user)


superior_admin_site = SuperiorAdminSite(name="superior_admin")
for model, model_admin in admin.site._registry.items():
    superior_admin_site.register(model, model_admin.__class__)
