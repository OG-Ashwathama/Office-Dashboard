from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from accounts.admin_site import superior_admin_site

urlpatterns = [path("admin/", superior_admin_site.urls), path("", include("accounts.urls"))]
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
