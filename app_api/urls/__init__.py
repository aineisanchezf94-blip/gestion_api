from django.urls import include, path

from app_api.urls.api import api_urlpatterns
from app_api.urls.web import web_urlpatterns

urlpatterns = web_urlpatterns + [
    path("api-auth/", include("rest_framework.urls")),
    *api_urlpatterns,
]
